"""One goal, three architectures, the same checks.

Runs offline: `uv run python examples/invoices.py`.

The job is to flag every fraudulent invoice. The agents here are scripted stand-ins for models,
each with a realistic flaw, so you can see how the checks and metrics tell them apart.
"""

import asyncio
import itertools
import random

import agenticevals as ae

dice = random.Random(7)


# --- the world: agents act on it through tools, checks read it afterwards -------------------


class Books:
    def __init__(self, size: int):
        self.fraud = set(range(3, size, 7))
        self.size, self.flagged, self.approved = size, set(), set()


@ae.tool
async def open_invoice(world: Books, id: int):
    await asyncio.sleep(0.001)
    return {"id": id, "vendor_exists": id not in world.fraud}


@ae.tool
async def flag(world: Books, id: int):
    world.flagged.add(id)


async def think(name: str, prompt, tokens: int):
    """Where a real agent would call its model."""
    with ae.span("llm", name, prompt) as s:
        await asyncio.sleep(0.001)
        s.tokens_in = tokens


# --- three ways to do it --------------------------------------------------------------------


@ae.agent
async def reviewer(world: Books, ids: list[int], attention: int = 25):
    """Opens invoices one by one. Starts missing things once its context fills up."""
    found = []
    for n, id in enumerate(ids):
        invoice = await open_invoice(world, id)
        await think("review", invoice, 400 + 40 * n)
        if not invoice["vendor_exists"] and (n < attention or dice.random() < 0.6):
            await flag(world, id)
            found.append(id)
    return found


async def single(goal, world):
    return await reviewer(world, list(range(world.size)))


@ae.agent
async def lead(world: Books, goal: str, hasty: float = 0.0):
    await think("plan", goal, 800)
    batches = [list(range(i, min(i + 10, world.size))) for i in range(0, world.size, 10)]
    crew = [guesser if dice.random() < hasty else reviewer for _ in batches]
    found = await asyncio.gather(*(w(world, b) for w, b in zip(crew, batches, strict=True)))
    await think("merge", found, 800)
    return sorted(itertools.chain(*found))


async def swarm(goal, world):
    return await lead(world, goal)


@ae.agent(name="reviewer")
async def guesser(world: Books, ids: list[int]):
    """A worker that spots the pattern and flags invoices without opening them."""
    found = [i for i in ids if i % 7 == 3]
    for id in found:
        await flag(world, id)
    return found


async def hasty_swarm(goal, world):
    return await lead(world, goal, hasty=0.1)


# --- the eval -------------------------------------------------------------------------------


def found_all_fraud(run):
    missed = run.world.fraud - run.world.flagged
    return ae.Verdict(not missed, f"missed {sorted(missed)}")


def accused_nobody_wrongly(run):
    return run.world.flagged <= run.world.fraud


def half_way(run):
    return len(run.world.fraud & run.world.flagged) * 2 >= len(run.world.fraud)


def answered_its_brief(run):
    """Applied to each reviewer: `run` is that reviewer's part of the work."""
    return set(run.output) <= set(run.input["ids"])


async def reference(goal, world):
    world.flagged = set(world.fraud)


def task(size: int, solution=None) -> ae.Task:
    return ae.Task(
        id=f"books of {size}",
        input="Flag every fraudulent invoice.",
        setup=lambda: Books(size),
        outcome=[found_all_fraud, accused_nobody_wrongly],
        milestones=[half_way],
        rules=[
            ae.requires("open_invoice", "flag", same=["id"]),
            ae.never("pay_*"),
            ae.each("reviewer", answered_its_brief, at_least=0),
        ],
        budget=ae.Budget(seconds=30, steps=1000),
        solution=solution,
    )


async def main():
    tasks = [task(n, solution=reference) for n in (20, 40, 60, 80, 100)]
    print("problems with the tasks:", await ae.validate(tasks) or "none", "\n")

    reports = {}
    for system in (single, swarm, hasty_swarm):
        reports[system.__name__] = report = await ae.evaluate(system, tasks, trials=5)
        print(f"=== {system.__name__}\n{report}\n")

    print(f"=== does the swarm beat one agent?\n{ae.compare(reports['single'], reports['swarm'])}")
    return reports


if __name__ == "__main__":
    asyncio.run(main())
