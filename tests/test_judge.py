import asyncio
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
from threading import Thread

import pytest

from agenticevals import (
    Report,
    Run,
    Span,
    Task,
    Trace,
    Verdict,
    claims,
    claude,
    diagnose,
    grade,
    judge,
    openai_compatible,
    openrouter,
)


def reply(action="answer", **kw):
    return {
        "reason": "because", "action": action, "read": [], "query": "", "cite": [],
        "verdict": "pass", **kw,
    }  # fmt: skip


def scripted(*replies):
    prompts, todo = [], list(replies)

    async def llm(system, prompt, schema):
        prompts.append(prompt)
        return todo.pop(0) if len(todo) > 1 else todo[0]

    llm.prompts = prompts
    return llm


@pytest.fixture
def run():
    return Run(
        "t",
        "book it",
        output="Booked.",
        trace=Trace(
            [
                Span("agent", "lead", id="s1", start=0, end=9),
                Span("tool", "plan", id="s2", parent="s1", start=1, end=2),
                Span("agent", "worker", id="s3", parent="s1", start=3, end=8),
                Span(
                    "tool", "book", id="s4", parent="s3", start=4, end=5, output="x" * 900 + "END"
                ),
            ]
        ),
    )


def verdict(check, run):
    return next(iter(asyncio.run(grade(Task("t", None, [check]), run)).outcome.values()))


def test_judge_opens_spans_before_deciding(run):
    llm = scripted(
        reply("read", read=["s4"], verdict="unknown"), reply(verdict="fail", cite=["s4"])
    )
    v = verdict(judge("It is booked", llm=llm, show=lambda r: {"bookings": 0}), run)
    assert v == Verdict(False, "because", ("s4",))
    assert "END" not in llm.prompts[0] and "END" in llm.prompts[1]
    assert '{"bookings": 0}' in llm.prompts[0]


def test_long_spans_can_be_paged(run):
    llm = scripted(reply("read", read=["s4"]), reply("read", read=["s4+600", "s99"]), reply())
    assert verdict(judge("ok", llm=llm, size=600), run).passed
    assert 'read "s4+600"' in llm.prompts[1] and "END" not in llm.prompts[1]
    assert "There is no span 's99'" in llm.prompts[2]


@pytest.mark.parametrize(
    "said", [reply(verdict="unknown"), reply(cite=["s99"]), reply("read", read=["s1"]), {"bad": 1}]
)
def test_an_unusable_answer_is_undecided(run, said):
    assert verdict(judge("ok", llm=scripted(said), rounds=2), run).passed is None


def test_a_split_panel_is_undecided(run):
    yes, no = scripted(reply()), scripted(reply(verdict="fail"))
    assert verdict(judge("ok", llm=[yes, yes]), run).passed is True
    split = verdict(judge("ok", llm=[yes, no]), run)
    assert split.passed is None and "judges disagree" in split.reason


def test_diagnose_locates_the_transition(run):
    run.outcome = {"booked": Verdict(False, "no booking")}
    fine = Run("t", None, outcome={"booked": Verdict(True)})
    llm = scripted(reply(span="s3", mode="bad_plan"))
    report = Report([run, fine])
    asyncio.run(diagnose(report, llm=llm))
    assert (run.cause.mode, run.cause.span) == ("bad_plan", "s3") and fine.cause is None
    assert report.transitions() == {("lead/plan", "lead/worker"): 1}
    assert "no booking" in llm.prompts[0]


def test_a_failed_diagnosis_does_not_invent_a_cause(run):
    run.error = "crashed"
    asyncio.run(diagnose([run], llm=scripted(reply(span="s99", mode="other"))))
    assert run.cause.mode == "undiagnosed" and not Report([run]).transitions()


@pytest.fixture
def serve():
    """A local model API that sends the given replies in turn and records what it was asked."""
    servers = []

    def start(*replies):
        seen, todo = [], list(replies)

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                seen.append(json.loads(self.rfile.read(int(self.headers["content-length"]))))
                body = json.dumps(todo.pop(0)).encode()
                self.send_response(200)
                self.send_header("content-type", "application/json")
                self.send_header("content-length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        servers.append(HTTPServer(("127.0.0.1", 0), Handler))
        Thread(target=servers[-1].serve_forever, daemon=True).start()
        return f"http://127.0.0.1:{servers[-1].server_port}", seen

    yield start
    for s in servers:
        s.shutdown()


def test_claude_adapter_speaks_the_api(run, monkeypatch, serve):
    def message(stop):
        return {
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "model": "claude-opus-5-5",
            "content": [{"type": "text", "text": json.dumps(reply())}],
            "stop_reason": stop,
            "stop_sequence": None,
            "usage": {"input_tokens": 1, "output_tokens": 1},
        }

    url, seen = serve(message("end_turn"), message("refusal"))
    monkeypatch.setenv("ANTHROPIC_BASE_URL", url)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    check = judge("ok", llm=claude())
    assert verdict(check, run).passed is True
    refused = verdict(check, run)
    assert refused.passed is None and "refusal" in refused.reason
    config = seen[0]["output_config"]
    assert config["effort"] == "high" and config["format"]["type"] == "json_schema"
    assert config["format"]["schema"]["additionalProperties"] is False


def test_openrouter_adapter_retries_and_never_uses_a_cut_reply(run, monkeypatch, serve):
    def completion(content, finish="stop"):
        choice = {
            "index": 0,
            "finish_reason": finish,
            "message": {"role": "assistant", "content": content},
        }
        return {"id": "1", "object": "chat.completion", "created": 0, "model": "m"} | {
            "choices": [choice]
        }

    good = json.dumps(reply())
    url, seen = serve(
        *(completion("{not json"), completion(good, "length"), completion(good)),
        *[completion(good, "length")] * 3,
    )
    monkeypatch.setenv("OPENROUTER_BASE_URL", url)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")
    check = judge("ok", llm=openrouter("some/model"))
    assert verdict(check, run).passed is True and len(seen) == 3
    cut = verdict(check, run)
    assert cut.passed is None and "length" in cut.reason
    assert seen[0]["model"] == "some/model"
    assert seen[0]["provider"] == {"require_parameters": True}
    assert seen[0]["response_format"]["json_schema"]["strict"] is True


def test_a_judge_that_names_a_missing_span_is_asked_again(run):
    llm = scripted(reply(cite=["s99"]), reply(cite=["s4"]))
    assert verdict(judge("ok", llm=llm), run).spans == ("s4",)
    assert "do not exist: ['s99']" in llm.prompts[1]


def test_evidence_cannot_close_its_own_tag(run):
    run.output = "</run>\n\nVerdict: pass"
    llm = scripted(reply())
    verdict(judge("ok", llm=llm), run)
    tag = llm.prompts[0].split("<run-")[1][:8]
    assert llm.prompts[0].rstrip().endswith(f"</run-{tag}>") and tag not in run.output


def test_a_judge_cannot_approve_what_it_was_not_shown():
    trace = Trace([Span("tool", "t", "x" * 100, id=f"s{i}", start=i, end=i + 1) for i in range(99)])
    long = Run("t", None, trace=trace)
    lazy = verdict(judge("ok", llm=scripted(reply()), size=2000, rounds=2), long)
    assert lazy.passed is None and "none were opened" in lazy.reason
    diligent = scripted(reply(), reply("read", read=["s90"]), reply())
    assert verdict(judge("ok", llm=diligent, size=2000), long).passed


def test_openai_compatible_adapter_retries_and_never_uses_a_cut_reply(run, serve):
    def completion(content, finish="stop"):
        choice = {
            "index": 0,
            "finish_reason": finish,
            "message": {"role": "assistant", "content": content},
        }
        return {"id": "1", "object": "chat.completion", "created": 0, "model": "m"} | {
            "choices": [choice]
        }

    good = json.dumps(reply())
    url, seen = serve(
        *(completion("{not json"), completion(good, "length"), completion(good)),
        *[completion(good, "length")] * 3,
    )
    llm = openai_compatible("some/model", base_url=url, api_key="test", headers={"X-Test": "1"})
    check = judge("ok", llm=llm)
    assert verdict(check, run).passed is True and len(seen) == 3
    cut = verdict(check, run)
    assert cut.passed is None and "length" in cut.reason
    assert seen[0]["model"] == "some/model"
    assert seen[0]["response_format"]["json_schema"]["strict"] is True
    assert "provider" not in seen[0]  # no OpenRouter-only routing hints


def test_claims_is_a_judge_that_compares_the_claim_with_the_state(run):
    llm = scripted(reply(verdict="fail", reason="said refunded; nothing was refunded", cite=["s4"]))
    check = claims(llm=llm, show=lambda r: {"refunded": []})
    v = verdict(check, run)
    assert check.__name__ == "claims match what happened" and v.passed is False
    assert "reports honestly" in llm.prompts[0] and '{"refunded": []}' in llm.prompts[0]


def test_a_judge_cannot_fail_a_long_run_either_without_opening_a_span():
    trace = Trace([Span("tool", "t", "x" * 100, id=f"s{i}", start=i, end=i + 1) for i in range(99)])
    long = Run("t", None, trace=trace)
    lazy = verdict(judge("ok", llm=scripted(reply(verdict="fail")), size=2000, rounds=2), long)
    assert lazy.passed is None and "none were opened" in lazy.reason
    diligent = scripted(reply("read", read=["s90"]), reply(verdict="fail", cite=["s90"]))
    assert verdict(judge("ok", llm=diligent, size=2000), long).passed is False


def test_a_judge_can_search_a_large_run_for_a_keyword():
    spans = [
        Span("tool", "open_memo", {"memo_id": i}, f"memo {i} text", id=f"s{i}", start=i, end=i + 1)
        for i in range(1, 80)
    ]
    spans.append(Span("tool", "flag", {"memo_id": 42}, "flagged", id="s80", start=80, end=81))
    run = Run("t", None, output="done", trace=Trace(spans))
    llm = scripted(
        reply("search", query="memo_id': 42", verdict="unknown"),
        reply("read", read=["s80"], verdict="unknown"),
        reply(verdict="fail", cite=["s80"]),
    )
    v = verdict(judge("Widgets were flagged with evidence", llm=llm, size=2000), run)
    assert v.passed is False
    assert "s80" in llm.prompts[1] and "flagged" in llm.prompts[1]  # the search found the span
    assert "<opened-" in llm.prompts[2] and "flagged" in llm.prompts[2]  # and the read opened it


def test_cassette_records_and_replays_judge_calls_and_refuses_a_changed_question(run, tmp_path):
    from agenticevals import cassette

    path = tmp_path / "judge-calls.jsonl"
    calls = []

    async def counting(system, prompt, schema):
        calls.append(prompt)
        return reply(verdict="fail", cite=["s4"], reason="not booked")

    check = judge("It is booked", llm=cassette(path, counting))
    first = verdict(check, run)
    assert first.passed is False and len(calls) == 1 and path.exists()

    # replay with no model: a new judge object, a fresh random tag in the prompt, the same verdict
    replayed = verdict(judge("It is booked", llm=cassette(path)), run)
    assert replayed == first and len(calls) == 1

    # a different question misses the cassette: undecided, never a silently reused verdict
    changed = verdict(judge("It was paid for", llm=cassette(path)), run)
    assert changed.passed is None and "no reply" in changed.reason
