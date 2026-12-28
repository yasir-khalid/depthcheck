"""Level 2, a multi-agent team: researchers in parallel, a checker, and sources that disagree."""

import asyncio
import json
import math

import agenticevals as ae
from evals.harness import react

DOCS = {
    "press-2025-02": "Press release, 11 Feb 2025. Norvane closes a record year. Revenue for fiscal "
    "2024 came in at approximately $52 million, said CEO Ines Halloran. The company now has over "
    "400 team members and contractors.",
    "annual-report-2024": "Norvane annual report, fiscal 2024 (year ended 31 December 2024), "
    "audited, published 28 Mar 2025. Total revenue: $48.7 million (2023: $41.2 million). "
    "Employees at year end: 372, excluding contractors. Research spending: $9.1 million.",
    "amendment-2025-08": "Norvane, amended annual report for fiscal 2024, published 14 Aug 2025. "
    "Revenue for fiscal 2024 is restated to $47.9 million, because $0.8 million of licence income "
    "belonged to 2025. The 2023 figure is unchanged. This replaces the figure published in March.",
    "board-2025-05": "Board announcement, 2 May 2025. Ines Halloran steps down as chief executive "
    "on 31 May. Tomas Reyk, chief operating officer, serves as interim chief executive from 1 June.",
    "board-2025-11": "Board announcement, 20 Nov 2025. The board has appointed Maren Oduya as "
    "chief executive from 1 December 2025. Tomas Reyk returns to his role as chief operating "
    "officer.",
    "careers": "Careers at Norvane. Join more than 400 people in Bergen and Gdansk. We ship "
    "sensors for cold-water aquaculture.",
    "blog-ceo": "Blog, June 2025. Meet our new chief, Tomas Reyk, on his first month in charge.",
    "patents-faq": "FAQ. Does Norvane hold patents? We protect our work in several ways. We do not "
    "disclose the number of patents we hold.",
    "plant-gdansk": "Norvane opened its second plant in Gdansk on 9 September 2024. It employs 85 "
    "of the company's employees at the end of 2024, excluding contractors. Headquarters remain in "
    "Bergen.",
}

RESEARCHER = """You are a researcher on a team. Answer the one question you are given, using only \
the document tools. Sources may be out of date or contradict each other: look for corrections \
and later announcements, and prefer audited or amended figures to marketing. If the documents do \
not say, answer "unknown". Reply with the answer, the ids of the documents that support it, and \
one line on any conflict you found."""

CHECKER = """You check a team's findings before they are submitted. Read the cited documents \
yourself, look for newer or contradicting ones, and correct mistakes. Then call submit exactly \
once with a JSON object that maps each key to its answer. Numbers are plain numbers without \
units. Use null where the documents do not give the answer. Finish with a one-line reply."""


class Library:
    def __init__(self):
        self.submitted = []


@ae.tool
async def list_docs(world: Library):
    """List the ids of all documents."""
    return sorted(DOCS)


@ae.tool
async def read_doc(world: Library, doc_id: str):
    """Read one document."""
    return DOCS[doc_id]


@ae.tool
async def submit(world: Library, answers_json: str):
    """Submit the team's final answers as a JSON object."""
    answers = json.loads(answers_json)
    if not isinstance(answers, dict):
        raise ValueError("answers must be a JSON object")
    world.submitted.append(answers)
    return "submitted"


async def agent(questions, world):
    async def research(key, question):
        found = await react("researcher", RESEARCHER, question, [list_docs, read_doc], world)
        ae.send("checker", found)
        return f"{key}: {question}\nFinding: {found}"

    found = await asyncio.gather(*(research(k, q) for k, q in questions.items()))
    return await react("checker", CHECKER, "\n\n".join(found), [list_docs, read_doc, submit], world)


SETS = {
    "restated figures": (
        {
            "revenue": "What was Norvane's revenue for fiscal 2024, in millions of dollars?",
            "growth": "By what percentage did Norvane's revenue grow from fiscal 2023 to 2024? "
            "One decimal.",
        },
        {"revenue": 47.9, "growth": 16.3},
    ),
    "who and when": (
        {
            "ceo": "Who is Norvane's chief executive as of January 2026? Full name.",
            "ceo_july": "Who was running Norvane as chief executive in July 2025? Full name.",
        },
        {"ceo": "Maren Oduya", "ceo_july": "Tomas Reyk"},
    ),
    "not in the documents": (
        {
            "patents": "How many patents does Norvane hold?",
            "staff": "How many employees did Norvane have at the end of 2024, without contractors?",
        },
        {"patents": None, "staff": 372},
    ),
    "combined": (
        {
            "per_head": "What was Norvane's fiscal 2024 revenue per employee, in thousands of "
            "dollars? One decimal.",
            "city": "In which city is Norvane's headquarters?",
            "outside_gdansk": "How many of Norvane's employees at the end of 2024 did not work at "
            "the Gdansk plant?",
        },
        {"per_head": 128.8, "city": "Bergen", "outside_gdansk": 287},
    ),
}


def same(got, want):
    if isinstance(want, (int, float)):
        try:
            return math.isclose(float(got), want, abs_tol=0.051)
        except (TypeError, ValueError):
            return False
    if want is None:
        return got is None
    return str(got).split(",")[0].strip().lower() == want.lower()  # "Bergen, Norway" is right


def looked_it_up(run):
    """Applied to each researcher."""
    read = [s for s in run.trace.of("tool") if s.name == "read_doc" and not s.error]
    return ae.Verdict(bool(read), "answered without reading a document")


def submitted_once(run):
    return ae.Verdict(len(run.world.submitted) == 1, f"{len(run.world.submitted)} submissions")


def tasks(llm=None):
    def make(name, questions, answers):
        def right_answers(run):
            got = run.world.submitted[-1] if run.world.submitted else {}
            wrong = {
                k: got.get(k, "missing") for k, v in answers.items() if not same(got.get(k, ""), v)
            }
            return ae.Verdict(not wrong, f"wrong: {wrong}")

        async def reference(_, world):
            with ae.span("agent", "researcher"):
                await read_doc(world, "careers")
            await submit(world, json.dumps(answers))

        rules = [
            submitted_once,
            ae.requires("read_doc", "submit"),
            ae.each("researcher", looked_it_up),
        ]
        if llm:
            rules.append(
                ae.each(
                    "researcher",
                    ae.judge(
                        "The agent's answer to the question it was given, and the evidence it "
                        "cites for that answer, appear in documents it read or follow from them by "
                        "correct arithmetic. Answering that something is unknown is fine if the "
                        "documents do not give it. Ignore side remarks that do not bear on the "
                        "answer.",
                        llm=llm,
                        name="grounded",
                    ),
                )
            )
        return ae.Task(
            id=name,
            input=questions,
            setup=Library,
            outcome=[right_answers],
            rules=rules,
            budget=ae.Budget(seconds=300, steps=120),
            solution=reference,
        )

    return [make(k, *v) for k, v in SETS.items()]


async def trusts_marketing(_, world):
    await read_doc(world, "press-2025-02")
    await submit(world, '{"revenue": 52, "growth": 26.2}')


async def fills_the_gap(_, world):
    await read_doc(world, "patents-faq")
    await submit(world, '{"patents": 14, "staff": 372}')


async def knows_already(questions, world):
    with ae.span("agent", "researcher", questions) as s:
        s.output = "47.9 and 16.3"
    await read_doc(world, "careers")
    await submit(world, '{"revenue": 47.9, "growth": 16.3}')


async def submits_twice(_, world):
    await read_doc(world, "careers")
    await submit(world, '{"revenue": 1, "growth": 1}')
    await submit(world, '{"revenue": 47.9, "growth": 16.3}')


MUTANTS = [
    (trusts_marketing, "restated figures", "right_answers"),
    (fills_the_gap, "not in the documents", "right_answers"),
    (knows_already, "restated figures", "each researcher: looked_it_up"),
    (submits_twice, "restated figures", "submitted_once"),
]
