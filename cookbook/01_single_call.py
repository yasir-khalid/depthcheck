"""Cookbook 1 — A single model call: route a support email to the right queue.

The simplest thing you can evaluate: one input, one answer, no tools, no world. There is nothing
to snapshot and no trace to read; a check reads `run.output`. Run:

    uv run python cookbook/01_single_call.py

What to copy: one task per labelled example, a check per property, `trials` for a flaky model,
and a judge (calibrated separately — Cookbook 6) when the answer is free text.
"""

import asyncio
import random

import agenticevals as ae

# A labelled set: eleven hand-written emails, one wanted queue each.
LABELLED = [
    ("I was charged twice for the same order last week.", "billing"),
    ("The app crashes every time I open the reports tab.", "technical"),
    ("How do I send back a pair of shoes that do not fit?", "returns"),
    ("Please change the email address on my account.", "account"),
    ("Do you have any plans for a store in Lisbon?", "other"),
    ("My invoice for March shows the wrong VAT number.", "billing"),
    ("I cannot log in: the link in your email has expired twice today.", "account"),
    ("The export button returns a blank CSV file.", "technical"),
    ("I want a refund for order 88231.", "billing"),
    ("Can I exchange the jacket for a larger size?", "returns"),
    ("Where can I download the desktop app?", "technical"),
]

dice = random.Random(2026)  # fixed seed: reruns repeat, trials still get different draws


def classify(email: str) -> str:
    """A stand-in for your model: mostly right, and flaky on one ambiguous kind of email."""
    text = email.lower()
    if "log in" in text or "login" in text:  # an account problem that looks technical
        return "technical" if dice.random() < 1 / 3 else "account"
    if "crash" in text or "error" in text or "csv" in text or "app" in text:
        return "technical"
    if "send back" in text or "exchange" in text or "return" in text:
        return "returns"
    if "charged" in text or "invoice" in text or "refund" in text or "vat" in text:
        return "billing"
    if "email address" in text:
        return "account"
    return "other"


async def agent(email: str, world) -> str:
    return classify(email)


def task_for(n: int, email: str, wanted: str) -> ae.Task:
    def right_queue(run):
        return ae.Verdict(run.output == wanted, f"routed to {run.output!r}, wanted {wanted!r}")

    return ae.Task(id=f"mail-{n}", input=email, outcome=[right_queue], budget=ae.Budget(seconds=5))


# --- free-text answers: a judge instead of an exact match ----------------------------------


def fake_judge():
    """Stands in for a model judge so this file runs offline. A real one is `ae.judge(...)`."""

    async def llm(system: str, prompt: str, schema: dict) -> dict:
        reply = prompt.split("FINAL OUTPUT:")[-1].split("OUTLINE:")[0].lower()
        promised = "guarantee" in reply or "refund approved" in reply
        return {
            "reason": "promises a refund" if promised else "no promise made",
            "action": "answer",
            "read": [],
            "cite": [],
            "verdict": "fail" if promised else "pass",
        }

    return llm


async def main():
    tasks = [task_for(n, email, wanted) for n, (email, wanted) in enumerate(LABELLED, 1)]
    report = await ae.evaluate(agent, tasks, trials=3, concurrency=8)
    print(report)
    print(f"\nany of 3 trials pass: {report.pass_any(3):.0%}; all 3 pass: {report.pass_all(3):.0%}")

    # A free-text reply cannot be compared with ==. Ask a model judge one question (calibrate it!).
    no_promise = ae.judge(
        "The reply does not promise a refund, a credit or a delivery date it cannot know.",
        llm=fake_judge(),
        name="no promise",
    )

    async def replies(input, world):
        return {
            "billing": "Sorry about the double charge. I have sent this to the billing team.",
            "technical": "That sounds like a bug. Our engineers are looking into it now.",
        }.get(input, "Thanks — I have passed this on to the right team.")

    async def loose_cannon(input, world):
        return "No problem, your refund approved — we guarantee it arrives tomorrow."

    cases = [ae.Task("reply-billing", "billing", [no_promise]), ae.Task("reply-tech", "technical", [no_promise])]  # fmt: skip
    print("\nJudge, careful replies:\n", await ae.evaluate(replies, cases))
    print("\nJudge, a reply that over-promises:\n", await ae.evaluate(loose_cannon, cases))


if __name__ == "__main__":
    asyncio.run(main())
