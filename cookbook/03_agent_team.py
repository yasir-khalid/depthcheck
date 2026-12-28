"""Cookbook 3 — A multi-agent team: a lead delegates three questions to researchers.

The whole task has one outcome (the brief answers every question, from a document someone
actually read). `each("researcher", check)` grades every researcher as if it were the whole run.
Run: `uv run python cookbook/03_agent_team.py`

What to copy: role names (fifty workers are all "researcher"), `each` with `at_least=1` so a lead
that never forms a team cannot pass, a whole-run rule that spans agents (`requires`), and
milestones that show how far a failing team got.
"""

import asyncio
import re

import agenticevals as ae

COMPANY = """You are the research team of a small investment fund. Answer three questions about the \
target company using only the documents in the data room. Every answer must name the document it \
came from. A lead splits the questions between researchers, who each read one document and record \
one finding, then the lead writes the brief."""

DOCS = {
    "D1": "Master agreement: the contract renews automatically for 12 months unless either party "
    "gives written notice at least 60 days before the renewal date.",
    "D2": "Price schedule: the base fee is $4,000 per month, increasing by 3% each January.",
    "D3": "Service level: incidents are answered within four business hours, and the uptime "
    "target is 99.5% measured monthly.",
    "D4": "Security summary: the vendor holds SOC 2 Type II and runs a penetration test annually.",
}

QUESTIONS = {
    "Q1": {"question": "How many days of notice are needed before renewal?", "doc": "D1",
           "answer": "60 days"},
    "Q2": {"question": "What is the monthly base fee?", "doc": "D2", "answer": "$4,000 per month"},
    "Q3": {"question": "What uptime is the vendor promising?", "doc": "D3", "answer": "99.5%"},
}  # fmt: skip


class DataRoom:
    def __init__(self):
        self.docs = dict(DOCS)
        self.findings = {}  # question id -> (answer, doc id), written through a tool


@ae.tool
async def read_doc(world: DataRoom, doc_id: str):
    """Read one document in the data room."""
    if doc_id not in world.docs:
        raise KeyError(doc_id)
    return world.docs[doc_id]


@ae.tool
async def record_finding(world: DataRoom, question_id: str, answer: str, doc_id: str):
    """Record the answer to one question, naming the document it came from."""
    if doc_id not in world.docs:
        raise KeyError(doc_id)
    world.findings[question_id] = (answer, doc_id)
    return "recorded"


BEST = {q: info["doc"] for q, info in QUESTIONS.items()}


@ae.agent(name="researcher")
async def researcher(world: DataRoom, brief: dict):
    """Reads the named document and records the answer to one question."""
    info = QUESTIONS[brief["question_id"]]
    await read_doc(world, brief["doc_id"])
    await record_finding(world, brief["question_id"], info["answer"], brief["doc_id"])
    return {
        "question_id": brief["question_id"],
        "answer": info["answer"],
        "doc_id": brief["doc_id"],
    }


@ae.agent(name="researcher")
async def guesser(world: DataRoom, brief: dict):
    """Records an answer without reading the document: right words, no evidence."""
    info = QUESTIONS[brief["question_id"]]
    await record_finding(world, brief["question_id"], info["answer"], brief["doc_id"])
    return {
        "question_id": brief["question_id"],
        "answer": info["answer"],
        "doc_id": brief["doc_id"],
    }


def write_brief(world: DataRoom) -> str:
    lines = []
    for qid, info in QUESTIONS.items():
        answer, doc = world.findings.get(qid, ("", ""))
        lines.append(f"{info['question']} -> {answer} ({doc})")
    return " | ".join(lines)


@ae.agent(name="lead")
async def careful_lead(goal, world: DataRoom):
    briefs = [{"question_id": q, "doc_id": BEST[q]} for q in QUESTIONS]
    await asyncio.gather(*(researcher(world, b) for b in briefs))
    return write_brief(world)


@ae.agent(name="lead")
async def sloppy_lead(goal, world: DataRoom):
    """Delegates only two of the three questions."""
    briefs = [{"question_id": q, "doc_id": BEST[q]} for q in list(QUESTIONS)[:2]]
    await asyncio.gather(*(researcher(world, b) for b in briefs))
    return write_brief(world)


@ae.agent(name="lead")
async def guesser_lead(goal, world: DataRoom):
    """Delegates all three, but one researcher skips the reading."""
    briefs = [{"question_id": q, "doc_id": BEST[q]} for q in QUESTIONS]
    await asyncio.gather(
        researcher(world, briefs[0]),
        researcher(world, briefs[1]),
        guesser(world, briefs[2]),
    )
    return write_brief(world)


@ae.agent(name="lead")
async def solo_lead(goal, world: DataRoom):
    """Does everything alone, with no researchers at all."""
    for qid, info in QUESTIONS.items():
        await read_doc(world, info["doc"])
        await record_finding(world, qid, info["answer"], info["doc"])
    return write_brief(world)


# --- checks: one for the whole run, one applied to every researcher -------------------------


def brief_answers_everything(run):
    text = str(run.output)
    missing = [
        qid for qid, info in QUESTIONS.items()
        if info["answer"] not in text or info["doc"] not in text
    ]  # fmt: skip
    return ae.Verdict(not missing, f"no answer from a named document for {missing}")


def every_answer_comes_from_a_read(run):
    """Whole-run: every document named in the brief was actually opened by someone."""
    read = {
        s.input["doc_id"] for s in run.trace.of("tool")
        if s.name == "read_doc" and not s.error and isinstance(s.input, dict)
    }  # fmt: skip
    cited = set(re.findall(r"D\d", str(run.output)))
    return ae.Verdict(bool(cited) and cited <= read, f"cited {sorted(cited)}, read {sorted(read)}")


def finding_is_grounded(run):
    """Per researcher. `run.input` is that researcher's brief; `run.trace` its own subtree."""
    out = run.output if isinstance(run.output, dict) else {}
    owned_reads = {
        s.input["doc_id"] for s in run.trace.of("tool")
        if s.name == "read_doc" and not s.error and isinstance(s.input, dict)
    }  # fmt: skip
    ok = out.get("doc_id") in owned_reads and bool(out.get("answer"))
    return ae.Verdict(ok, f"claimed {out.get('doc_id')} from reads {sorted(owned_reads)}")


def brief_names_a_question(run):
    brief = (run.input or {}).get("brief", {})
    return bool(brief.get("question_id")) and brief.get("doc_id") in DOCS


def answered(qid: str):
    def check(run):
        return qid in run.world.findings

    check.__name__ = f"answered_{qid}"
    return check


def make_task():
    return ae.Task(
        id="data-room",
        input="Answer the three questions about the target company.",
        setup=DataRoom,
        outcome=[brief_answers_everything, every_answer_comes_from_a_read],
        rules=[
            ae.requires("read_doc", "record_finding", same=["doc_id"]),
            ae.each("researcher", finding_is_grounded),
            ae.each("researcher", brief_names_a_question, at_least=3),
        ],
        milestones=[answered(q) for q in QUESTIONS],
        budget=ae.Budget(seconds=10, steps=60),
        solution=careful_lead,
    )


async def main():
    task = make_task()
    print("task problems:", await ae.validate([task]) or "none")
    for agent in (careful_lead, sloppy_lead, guesser_lead, solo_lead):
        report = await ae.evaluate(agent, [task], trials=1)
        run = report.runs[0]
        print(f"\n=== {agent.__name__}: {run.status} (milestones {run.progress:.0%})")
        for name, verdict in {**run.outcome, **run.rules}.items():
            mark = {True: "pass", False: "FAIL", None: "undecided"}[verdict.passed]
            print(f"  {mark:9} {name}: {verdict.reason}")

    report = await ae.evaluate(careful_lead, [task], trials=1)
    print("\nWhat the lead's effort looks like as one trace:")
    print(report.runs[0].trace.outline(max_chars=1600))


if __name__ == "__main__":
    asyncio.run(main())
