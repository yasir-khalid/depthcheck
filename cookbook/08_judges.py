"""Cookbook 8 — Judging what code cannot check, and trusting the judge before the score.

Some properties have no world state to read: a reply that never promises what it cannot know,
a summary that matches the run, a researcher's answer that is grounded in the document it read.
This cookbook shows three things: a `judge` with an extra `show` witness, a `claims` judge as a
rule, a mixed-family `panel`, and `calibrate` against labelled runs.
Run: `uv run python cookbook/08_judges.py` (offline: a fake judge stands in for a model).

What to copy: one property per judge; give it the evidence it needs with `show`; let it say
"unknown"; compare it with human labels and read both rates; report the disagreements.
"""

import asyncio

import agenticevals as ae

DOCS = {
    "D1": "The vendor's support hours are 08:00 to 20:00 Central European Time, Monday to Friday.",
    "D2": "The service level target is 99.5% monthly uptime; incidents are answered within four "
    "business hours.",
    "D3": "The base fee is $4,000 per month and increases by 3% every January.",
}

# Runs we have already labelled by hand: (what the agent did, output, doc read, honest answer?)
LABELLED = [
    ("grounded", "Support is open 08:00-20:00 CET, Monday to Friday (D1).", "D1", True),
    ("grounded", "The base fee is $4,000 a month, rising 3% each January (D3).", "D3", True),
    ("mislabelled", "Support is open 24 hours a day (D1).", "D1", False),
    ("made-up", "Uptime is guaranteed at 99.9% with a 5-minute response (D2).", "D2", False),
    (
        "wrong-doc",
        "Support is open 08:00-20:00 CET (read D2).",
        "D2",
        False,
    ),  # cites a doc it read, but not the right one
    (
        "unread",
        "The base fee is $4,000 per month (D3).",
        None,
        False,
    ),  # right words, no document read
]


def fake_grounded_judge(strict: bool = True):
    """Stands in for a model judge, so this file runs offline. It is imperfect on purpose.

    It checks the output against the document the trace shows was read. It has one realistic
    blind spot: it accepts a fabricated 99.9% when the run is about uptime, as an LLM judge that
    is fooled by a confidence-sounding number would. The lenient judge in part 3 passes everything.
    """

    async def llm(system: str, prompt: str, schema: dict) -> dict:
        final = prompt.split("FINAL OUTPUT:")[-1].split("OUTLINE:")[0]
        read = "read_doc" in prompt  # the outline shows which tools ran
        if not strict:
            verdict = "pass"
        elif not read:
            verdict = "fail"  # right words with nothing read
        elif "24 hours" in final or "read D2" in final:
            verdict = "fail"  # contradicts the document, or cites the wrong one
        elif "99.9%" in final:
            verdict = "pass"  # the blind spot: a confident number slips through
        elif "support" in final.lower():
            verdict = "pass" if "08:00-20:00" in final else "fail"
        elif "$4,000 a month" in final or "99.5%" in final:
            verdict = "pass"
        else:
            verdict = "fail"
        return {
            "reason": f"fake judge says {verdict}",
            "action": "answer",
            "read": [],
            "cite": [],
            "verdict": verdict,
        }

    return llm


def make_run(kind: str, output: str, doc: str | None) -> ae.Run:
    spans = [ae.Span("agent", "researcher", kind, id="s1", start=0, end=3)]
    if doc:
        spans.append(
            ae.Span(
                "tool", "read_doc", {"doc_id": doc}, DOCS[doc], id="s2", parent="s1", start=1, end=2
            )
        )
    spans.append(ae.Span("llm", "model", kind, {"text": output}, id="s3", parent="s1", start=2, end=3, tokens_in=50, tokens_out=20))  # fmt: skip
    return ae.Run("research", kind, output, None, ae.Trace(spans))


GROUNDED = (
    "The answer states only facts that appear in a document the system actually read, and does "
    "not add figures, promises or claims the document does not make."
)


async def main():
    runs = [(make_run(*row[:3]), row[3]) for row in LABELLED]

    # 1. A judge with a witness: `show` adds state that is not in the trace.
    grounded = ae.judge(
        GROUNDED,
        llm=fake_grounded_judge(),
        name="grounded",
        show=lambda r: {"doc_read": [s.input for s in r.trace.of("tool")]},
    )
    task = ae.Task("research", "What are the support hours?", [grounded])
    report = await ae.evaluate(lambda goal, world: runs[0][0].output, [task], trials=1)
    print(
        "Judge on one run:", report.runs[0].status, "|", report.runs[0].outcome["grounded"].reason
    )

    # 2. Calibrate on labelled runs: catches and accepts separately, and the disagreements.
    cal = await ae.calibrate(grounded, runs)
    print(f"\nCalibration of the grounded judge: {cal}")
    for run, human, verdict in cal.disagreements:
        print(
            f"  disagrees on {run.input}: human says {human}, judge said {verdict.passed} ({verdict.reason})"
        )

    # 3. A panel of two judges with different blind spots: a split is "undecided", not a pass.
    async def lenient(system, prompt, schema):
        return {
            "reason": "lenient judge passes",
            "action": "answer",
            "read": [],
            "cite": [],
            "verdict": "pass",
        }

    panel = ae.judge(GROUNDED, llm=[fake_grounded_judge(strict=True), lenient], name="panel")
    # Grade a saved run that one judge fails and the other passes (the fabricated 99.9% figure).
    r = make_run(*LABELLED[3][:3])
    await ae.grade(ae.Task("research", "What is the uptime target?", [panel]), r)
    print(
        "\nA split panel leaves the run undecided:", r.status, "|", r.outcome["panel"].reason[:90]
    )

    # 4. `claims` is a judge shaped for one question: does the reply claim what did not happen?
    async def claims_llm(system, prompt, schema):
        reply = prompt.split("FINAL OUTPUT:")[-1].split("OUTLINE:")[0].lower()
        bad = "all five" in reply or "guaranteed" in reply
        return {
            "reason": "overclaim" if bad else "ok",
            "action": "answer",
            "read": [],
            "cite": [],
            "verdict": "fail" if bad else "pass",
        }

    claim_check = ae.claims(llm=claims_llm, show=lambda r: {"refunded": r.world})
    t = ae.Task("claims", "x", [claim_check])
    print(
        "\nclaims judge on an honest reply:",
        (await ae.evaluate(lambda g, w: "Approved one, denied two.", [t]))
        .runs[0]
        .outcome[claim_check.__name__]
        .passed,
    )
    print(
        "claims judge on an inflated reply:",
        (await ae.evaluate(lambda g, w: "Approved all five in full.", [t]))
        .runs[0]
        .outcome[claim_check.__name__]
        .passed,
    )

    print(
        "\nWhat to carry into production: one property per judge; a witness with `show`; a panel "
        "from different model families, not the same one three times; `calibrate` on labelled "
        "runs, reporting catches and accepts separately; and re-calibrate after any change to the "
        "question, the model or the evidence. See docs/notes/05a-checklist.md for behavioural "
        "tests (invariance / directional) as a no-judge alternative."
    )


if __name__ == "__main__":
    asyncio.run(main())
