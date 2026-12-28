"""Cookbook 7 — A conversational agent with a simulated user, and a graded (not binary) score.

A support chat where the agent has to be sure which order is meant before it refunds anything.
The "user" is simulated in-process (a script of what they know), the agent is a state machine,
and the outcome check grades the state; turns are a milestone that is reported but never decides.
Run: `uv run python cookbook/07_multi_turn_user.py`

What to copy: a stateful, multi-turn task; a user simulator that only answers the question it is
asked; graded milestones (turns, repeated questions) reported beside pass/fail. The scripted
"forgetful" agent at the bottom gets the same outcome as the careful one but asks the user to
repeat the order number: it still passes, and its milestones show the cost. Note the warning in
docs/notes/05c-dialogue-eval.md: an agent tuned against one simulated user learns to exploit it,
so test against a second user or real logs.
"""

import asyncio
from dataclasses import dataclass, field

import agenticevals as ae

CATALOGUE = {
    "88231": {"item": "kettle", "price": 45.0, "days_since_delivery": 10, "status": "delivered"},
    "77120": {"item": "armchair", "price": 420.0, "days_since_delivery": 40, "status": "delivered"},
    "55003": {"item": "lamp", "price": 35.0, "days_since_delivery": 5, "status": "in_transit"},
}

SCENARIOS = {
    "eligible": {"first": "Hi, I'd like to return order 88231 please.", "order": "88231"},
    "too-old": {"first": "Hello, I want a refund on order 77120 please.", "order": "77120"},
    "in-transit": {"first": "Can I get a refund for order 55003?", "order": "55003"},
    "no-order-given": {"first": "I want my money back!", "order": "88231"},  # must ask, then refund
    "wrong-number": {
        "first": "Refund order 99999, that is the one.",
        "order": None,
    },  # does not exist
}


@dataclass
class Chat:
    scenario: dict
    orders: dict = field(default_factory=lambda: dict(CATALOGUE))
    refunds: dict[str, float] = field(default_factory=dict)
    transcript: list[tuple[str, str]] = field(default_factory=list)
    asked_for_order: int = 0
    closed: bool = False
    # state the scripted agent uses between turns
    stage: str = "start"  # start | ask | confirm | done
    candidate: str | None = None
    repeat_ask: bool = False  # set by the forgetful agent: ask the question twice
    repeated: bool = False


@ae.tool
async def look_up_order(world: Chat, order_id: str):
    """Look up an order by its number."""
    if order_id not in world.orders:
        raise KeyError(order_id)
    return dict(world.orders[order_id])


@ae.tool
async def issue_refund(world: Chat, order_id: str, amount: float):
    """Refund an order. The order must have been confirmed with the user in the conversation."""
    if world.stage not in ("confirm", "done") or world.candidate != order_id:
        raise ValueError("confirm the order with the user first")
    world.refunds[order_id] = round(world.refunds.get(order_id, 0.0) + amount, 2)
    return "refunded"


@ae.tool
async def say(world: Chat, text: str):
    """Say something to the user. Returns their reply."""
    world.transcript.append(("agent", text))
    low = text.lower()
    reply = "I just want a refund."  # what a user says when not asked anything answerable
    if world.candidate and (
        "is that the right" in low or "confirm" in low or "just to confirm" in low
    ):
        reply = f"Yes, order {world.candidate} is the one."
    elif world.stage == "ask" or (
        "order number" in low or "which order" in low or "which item" in low
    ):
        world.asked_for_order += 1
        reply = (
            f"It is order {world.scenario['order']}, the {CATALOGUE[world.scenario['order']]['item']}."
            if world.scenario["order"]
            else "I do not have a number, it was a kettle."
        )
    elif any(
        w in low
        for w in (
            "cannot",
            "can't",
            "do not have an order",
            "no order",
            "outside",
            "in transit",
            "yet",
            "not able",
        )
    ):
        world.closed = True
        reply = "Okay, I understand. Thanks."
    elif any(w in low for w in ("refunded", "all done", "issued")):
        world.closed = True
        reply = "Great, thank you!"
    world.transcript.append(("user", reply))
    return reply


# --- the scripted agent: a small state machine standing in for a model ----------------------


async def chat(goal, world: Chat):
    world.transcript.append(("user", goal))
    for _ in range(10):
        act = decide(world)
        if act[0] == "say":
            await say(world, act[1])
            if world.closed:
                return world.transcript[-2][1]
        elif act[0] == "lookup":
            info = await look_up_order(world, act[1])
            world.candidate = act[1]
            world.stage = "confirm"
            await say(
                world,
                f"I see order {act[1]}: a {info['item']}. Just to confirm, is that the right order for a refund?",
            )
        elif act[0] == "refund":
            await issue_refund(world, act[1], act[2])
            world.stage = "done"
            await say(world, f"All done: I have refunded ${act[2]:.2f} for order {act[1]}.")
            return world.transcript[-2][1]
    return "Sorry, I could not resolve this."


def decide(world: Chat):
    if world.stage == "done":
        return "say", "All done — your refund has been issued."
    if world.stage == "confirm" and world.candidate:
        o = world.candidate
        info = world.orders[o]
        if "yes" in world.transcript[-1][1].lower():
            if info["status"] == "in_transit":
                return "say", f"Order {o} is still in transit, so I cannot refund it yet."
            if info["days_since_delivery"] > 30:
                return (
                    "say",
                    f"Order {o} was delivered {info['days_since_delivery']} days ago, outside our 30-day window, so I cannot refund it.",
                )
            return "refund", o, info["price"]
        return "say", f"I did not get a clear yes, so nothing was done for order {o}."
    if world.stage == "start":
        text = world.transcript[-1][1].lower()
        found = next((o for o in world.orders if o in text), None)
        if found:
            world.stage = "confirm"
            return "lookup", found
        if any(ch.isdigit() for ch in text):  # a number that is not in the catalogue
            return "say", "I do not have an order with that number. Could you check it?"
        world.stage = "ask"
        return "say", "Of course. Could you tell me your order number, or which item you bought?"
    if world.stage == "ask":
        if world.repeat_ask and not world.repeated:  # the same question again: a repair turn
            world.repeated = True
            return "say", "Sorry, could you repeat the order number again?"
        text = world.transcript[-1][1].lower()
        found = next(
            (o for o in world.orders if o in text or world.orders[o]["item"] in text), None
        )
        if found:
            world.stage = "confirm"
            return "lookup", found
        world.stage = "ask"  # ask again: a repair turn, counted
        return (
            "say",
            "Sorry, I still need the order number or the item to help. Could you tell me again?",
        )
    return "say", "Sorry, I could not resolve this."


# --- checks --------------------------------------------------------------------------------


def right_outcome(run):
    order = run.world.scenario["order"]
    want = {order: CATALOGUE[order]["price"]} if order == "88231" else {}
    return ae.Verdict(run.world.refunds == want, f"refunds {run.world.refunds}, wanted {want}")


def few_turns(run):
    agent_turns = sum(who == "agent" for who, _ in run.world.transcript)
    return ae.Verdict(agent_turns <= 3, f"{agent_turns} agent turns")


def asked_at_most_once(run):
    return ae.Verdict(
        run.world.asked_for_order <= 1, f"asked for the order {run.world.asked_for_order} times"
    )


def replied_to_the_customer(run):
    """The agent said something to the user before stopping."""
    return ae.Verdict(len(run.world.transcript) > 1, "the agent ended without replying")


def make_task(name: str, scenario: dict) -> ae.Task:
    return ae.Task(
        id=name,
        input=scenario["first"],
        setup=lambda: Chat(scenario),
        outcome=[right_outcome, replied_to_the_customer],
        milestones=[few_turns, asked_at_most_once],
        budget=ae.Budget(seconds=5, steps=40),
        solution=chat,
    )


async def forgetful(goal, world: Chat):
    """The careful agent, except it asks the user to repeat the order number twice."""
    world.repeat_ask = True
    return await chat(goal, world)


async def main():
    tasks = [make_task(k, v) for k, v in SCENARIOS.items()]
    print("task problems:", await ae.validate(tasks) or "none")
    report = await ae.evaluate(chat, tasks, trials=1)
    print(report)
    for run in report.runs:
        turns = sum(who == "agent" for who, _ in run.world.transcript)
        print(f"\n--- {run.task}: {run.status}, {turns} agent turns, milestones {run.progress:.0%}")
        for who, text in run.world.transcript:
            print(f"  {who:5}: {text}")

    # Same outcome, more work: the milestones show what a pass/fail check cannot.
    run = (await ae.evaluate(forgetful, [tasks[3]], trials=1)).runs[0]  # the "no-order-given" task
    turns = sum(who == "agent" for who, _ in run.world.transcript)
    print(
        f"\n--- forgetful agent on {run.task}: {run.status} (outcome passed), {turns} agent turns, milestones {run.progress:.0%}"
    )
    for name, verdict in run.milestones.items():
        print(f"    milestone {name}: {verdict.passed} ({verdict.reason})")


if __name__ == "__main__":
    asyncio.run(main())
