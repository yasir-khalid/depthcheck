import asyncio
import json
import threading
import time

import pytest

from agenticevals import Budget, Span, Task, Trace, agent, evaluate, send, span, tool


def S(id, parent, kind, start, end, name="x", **kw):
    return Span(kind, name, id=id, parent=parent, start=start, end=end, **kw)


def ok(run):
    return True


async def record(fn, **kw):
    report = await evaluate(fn, [Task("t", None, [ok], **kw)])
    return report.runs[0]


def test_parallel_subagents_are_attributed_to_the_right_parent():
    @tool
    async def look(q):
        await asyncio.sleep(0.01)
        return q * 2

    @agent
    async def worker(q):
        return await look(q)

    @agent
    async def lead(world):
        return await asyncio.gather(*(worker(i) for i in range(5)))

    run = asyncio.run(record(lambda _, w: lead(w)))
    t = run.trace
    assert run.output == [0, 2, 4, 6, 8]
    assert {t.owner(s).name for s in t.of("tool")} == {"worker"}
    assert all(t.owner(s).input == s.input for s in t.of("tool"))
    assert t.metrics()["agents"] == 6 and t.metrics()["depth"] == 2
    assert t.metrics()["critical_steps"] == 1 and t.metrics()["parallelism"] == 5
    assert t.of("agent")[0].input == {}  # `world` is not recorded as an argument


def test_sync_agents_in_threads_and_nesting():
    @tool
    def add(a, b=1):
        return a + b

    @agent
    def solo(x):
        return add(x)

    run = asyncio.run(record(lambda x, w: solo(1)))
    call = run.trace.of("tool")[0]
    assert (call.input, call.output) == ({"a": 1, "b": 1}, 2)
    assert run.trace.label(call) == "solo/add"


def test_critical_path_follows_the_slowest_branch_of_each_wave():
    # Two waves. The first has branches of 1 and 3 steps, the second one step.
    t = Trace(
        [
            S("a", None, "agent", 0, 10),
            S("b", "a", "agent", 1, 2),
            S("b1", "b", "tool", 1, 2, tokens_out=100),
            S("c", "a", "agent", 1, 5),
            *(S(f"c{i}", "c", "tool", i, i + 1, tokens_out=1) for i in range(1, 4)),
            S("d", "a", "tool", 6, 7, tokens_out=5),
        ]
    )
    m = t.metrics()
    assert (m["steps"], m["critical_steps"], m["critical_tokens"]) == (5, 4, 105)


def test_critical_path_with_overlap_that_does_not_chain():
    # b overlaps both a and c, but a finishes before c starts: a -> c is the chain.
    t = Trace([S("a", None, "tool", 0, 2), S("b", None, "tool", 1, 4), S("c", None, "tool", 3, 5)])
    assert t.metrics()["critical_steps"] == 2


def test_duplicate_work_tells_agents_apart():
    call = dict(kind="tool", name="search", input={"q": "x"})
    t = Trace(
        [
            S("a", None, "agent", 0, 9),
            S("b", None, "agent", 0, 9),
            S("1", "a", start=1, end=2, **call),
            S("2", "a", start=2, end=3, **call),
            S("3", "b", start=1, end=2, **call),
            S("4", "b", "tool", 3, 4, name="search", input={"q": "y"}),
        ]
    )
    assert t.metrics()["cross_agent_duplicates"] == 0.25
    assert t.metrics()["self_repeats"] == 0.25


def test_evidence_is_a_snapshot():
    async def a(_, world):
        messages = ["one"]
        with span("llm", "m", messages) as s:
            s.output = messages
        messages.append("two")

    run = asyncio.run(record(a))
    assert run.trace.spans[0].input == ["one"] == run.trace.spans[0].output


def test_instrumented_code_runs_outside_an_eval():
    @tool
    def f(x):
        return x

    assert f(3) == 3
    send("peer", "hi")


@pytest.mark.parametrize("group", [False, True])
def test_step_budget_beats_an_agent_that_swallows_exceptions(group):
    @tool
    async def poke():
        return 1

    async def stubborn():
        while True:
            try:
                await poke()
            except Exception:  # noqa: S110
                pass

    async def a(_, world):
        if not group:
            return await stubborn()
        async with asyncio.TaskGroup() as g:
            g.create_task(stubborn())
            g.create_task(stubborn())

    run = asyncio.run(record(a, budget=Budget(steps=5)))
    assert run.status == "fail" and "step budget" in run.error
    assert len(run.trace.spans) == 5


def test_token_budget_counts_the_last_call_too():
    async def a(_, world):
        with span("llm", "m") as s:
            s.tokens_in = 50

    run = asyncio.run(record(a, budget=Budget(tokens=10)))
    assert run.status == "fail" and "token budget" in run.error


def test_time_budget_keeps_the_partial_trace():
    async def a(_, world):
        with span("tool", "slow"):
            await asyncio.sleep(60)

    run = asyncio.run(record(a, budget=Budget(seconds=0.05)))
    assert "time budget" in run.error and run.trace.spans[0].error


def test_stragglers_cannot_touch_the_world_after_the_agent_returns():
    async def late(world):
        await asyncio.sleep(0.05)
        world.append("late")

    async def a(_, world):
        a.task = asyncio.create_task(late(world))
        return "done"

    async def patient(run):
        await asyncio.sleep(0.1)
        return run.world == []

    report = asyncio.run(evaluate(a, [Task("t", None, [patient], setup=list)]))
    assert report.runs[0].status == "pass"


def test_leftover_threads_are_stopped_at_their_next_step():
    seen, done = [], threading.Event()

    @tool
    def step(i):
        seen.append(i)

    def a(_, world):
        try:
            for i in range(100):
                step(i)
                time.sleep(0.02)
        finally:
            done.set()

    run = asyncio.run(record(a, budget=Budget(seconds=0.05)))
    assert run.status == "fail"
    assert done.wait(2) and len(seen) < 20


def test_outline_folds_but_admits_it():
    spans = [S("root", None, "agent", 0, 999)]
    for i in range(100):
        spans.append(S(f"w{i}", "root", "agent", i, i + 1, name="worker"))
        spans += [
            S(f"w{i}t{j}", f"w{i}", "tool", i, i + 1, input="z" * 500, error="boom" if j else None)
            for j in range(3)
        ]
    text = Trace(spans).outline(max_chars=5000)
    assert len(text) < 12_000
    assert "[w99] agent worker" in text  # breadth first: every worker shows
    assert "3 more spans, 2 with errors, not shown: w99t0 to w99t2" in text
    assert "(+340 chars)" in text


def test_outline_of_a_very_wide_level_names_what_is_hidden():
    t = Trace([S(f"s{i}", None, "tool", i, i + 1) for i in range(1000)])
    text = t.outline(max_chars=200)
    assert text.startswith("[s0]") and text.endswith("to s999")


def test_bad_trees_are_rejected():
    with pytest.raises(ValueError, match="cycle"):
        Trace([S("a", "b", "tool", 0, 1), S("b", "a", "tool", 0, 1)])
    with pytest.raises(ValueError, match="unique"):
        Trace([S("a", None, "tool", 0, 1), S("a", None, "tool", 0, 1)])


def test_from_the_opentelemetry_sdk():
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import SimpleSpanProcessor
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

    exporter, provider = InMemorySpanExporter(), TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    tracer = provider.get_tracer("x")
    op = "gen_ai.operation.name"
    used = "gen_ai.usage.input_tokens"
    agent_attrs = {op: "invoke_agent", "gen_ai.agent.name": "lead", used: 10}
    with tracer.start_as_current_span("invoke_agent lead", attributes=agent_attrs):
        with tracer.start_as_current_span("chat m", attributes={op: "chat", used: 10}):
            pass
        args = {op: "execute_tool", "gen_ai.tool.name": "pay"}
        args["gen_ai.tool.call.arguments"] = '{"id": 7}'
        with pytest.raises(RuntimeError):
            with tracer.start_as_current_span("execute_tool pay", attributes=args):
                raise RuntimeError("declined")

    t = Trace.from_otel(exporter.get_finished_spans())
    pay = t.of("tool")[0]
    assert (pay.name, pay.input, t.owner(pay).name) == ("pay", {"id": 7}, "lead")
    assert "declined" in pay.error
    assert t.metrics()["tokens"] == 10  # the agent's total is not counted again


def test_from_otlp_json():
    row = {
        "spanId": "b",
        "parentSpanId": "missing",
        "name": "chat",
        "startTimeUnixNano": "1000000000",
        "endTimeUnixNano": "2000000000",
        "attributes": [
            {"key": "gen_ai.operation.name", "value": {"stringValue": "chat"}},
            {"key": "gen_ai.usage.output_tokens", "value": {"intValue": "42"}},
        ],
        "status": {"code": 2, "message": "bad"},
    }
    data = json.loads(json.dumps({"resourceSpans": [{"scopeSpans": [{"spans": [row]}]}]}))
    s = Trace.from_otel(data).spans[0]
    assert (s.kind, s.tokens_out, s.error, s.parent) == ("llm", 42, "bad", None)


def test_the_world_is_never_recorded_whatever_it_is_called():
    @tool
    async def peek(shop, order):
        pass

    async def a(_, world):
        await peek(world, 7)
        with pytest.raises(TypeError):
            await peek(world)

    run = asyncio.run(record(a, setup=lambda: {"answer": "secret"}))
    good, bad = run.trace.of("tool")
    assert good.input == {"order": 7} and bad.input["args"] == ["<world>"]


def test_a_step_in_a_detached_thread_is_reported():
    @tool
    def hidden():
        pass

    async def a(_, world):
        await asyncio.get_running_loop().run_in_executor(None, hidden)

    with pytest.warns(UserWarning, match="not recorded"):
        asyncio.run(record(a))


def test_a_callable_object_is_awaited_before_it_counts_as_done():
    class Verify:
        async def __call__(self, order):
            raise ValueError("denied")

    async def a(_, world):
        with pytest.raises(ValueError):
            await tool(Verify())(1)

    s = asyncio.run(record(a)).trace.of("tool")[0]
    assert s.name == "Verify" and "denied" in s.error


def test_work_that_refuses_to_stop_fails_the_run(monkeypatch):
    from agenticevals import core

    real = asyncio.wait
    monkeypatch.setattr(
        core.asyncio, "wait", lambda ts, timeout=None: real(ts, timeout=min(timeout or 9, 0.1))
    )

    async def stubborn():
        for _ in range(5):
            try:
                await asyncio.sleep(0.1)
            except asyncio.CancelledError:
                pass

    async def a(_, world):
        a.task = asyncio.create_task(stubborn())
        await asyncio.sleep(0)

    assert "would not stop" in asyncio.run(record(a)).error
