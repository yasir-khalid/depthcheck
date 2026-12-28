"""Cookbook 5 — A swarm: many workers on the same job, and the question whether that pays.

A swarm is a wide tree: a lead fans out to workers, each works on its own slice, and results are
merged. Grade it like a team (outcome, rules) and then ask the swarm questions: is the critical
path shorter, do workers duplicate each other, and does the swarm beat one agent for the money?
Run: `uv run python cookbook/05_swarm.py`

What to copy: `critical_steps` and `cross_agent_duplicates` as reported metrics and, where the
job states a budget, as `within(...)` rules; `compare(single, swarm)` for the verdict; milestones
that localise a partial failure.
"""

import asyncio
import random

import agenticevals as ae

CLAUSES = 60
RISKY_WORDS = ("indemnify", "unlimited liability", "auto-renew", "exclusive", "perpetual")
SAFE = [
    "Either party may terminate with 30 days written notice.",
    "Payment is due within 45 days of invoice.",
    "Each party keeps its own confidential information.",
    "The supplier will maintain insurance of $1 million.",
    "Disputes are resolved in the courts of the supplier's country.",
    "The customer owns the data it uploads.",
]


def make_contract(seed: int = 7) -> dict[int, str]:
    dice = random.Random(seed)
    clauses = {}
    for i in range(1, CLAUSES + 1):
        if dice.random() < 0.25:
            risky = dice.choice(RISKY_WORDS)
            clauses[i] = f"{i}. The customer will {risky} the supplier's obligations in all cases."
        else:
            clauses[i] = f"{i}. {dice.choice(SAFE)}"
    return clauses


def is_risky(text: str) -> bool:
    return any(word in text.lower() for word in RISKY_WORDS)


class Contract:
    def __init__(self):
        self.clauses = make_contract()
        self.read: set[int] = set()  # which clauses were opened, by anyone
        self.flagged: set[int] = set()


@ae.tool
async def read_clause(world: Contract, n: int):
    """Read clause n of the contract."""
    world.read.add(n)
    return world.clauses[n]


@ae.tool
async def flag_clause(world: Contract, n: int):
    """Flag clause n as risky for the customer."""
    world.flagged.add(n)
    return "flagged"


@ae.agent(name="worker")
async def worker(world: Contract, clauses: list[int]):
    """Reads its slice of clauses, one at a time, and flags the risky ones."""
    found = []
    for n in clauses:
        await asyncio.sleep(0.01)  # the time a model call would take
        text = await read_clause(world, n)
        if is_risky(text):
            await flag_clause(world, n)
            found.append(n)
    return found


@ae.agent(name="lead")
async def swarm(goal, world: Contract, slices: int = 6):
    """Splits the contract into slices and fans out in one wave."""
    ids = sorted(world.clauses)
    step = max(1, len(ids) // slices)
    parts = [ids[i : i + step] for i in range(0, len(ids), step)]
    found = await asyncio.gather(*(worker(world, p) for p in parts))
    return sorted({n for part in found for n in part})


async def single(goal, world: Contract):
    """One worker reading every clause in order."""
    return await worker(world, sorted(world.clauses))


@ae.agent(name="worker")
async def guesser(world: Contract, clauses: list[int]):
    """Flags every fourth clause without reading it: fast, wrong, and caught by a rule."""
    found = [n for n in clauses if n % 4 == 1]
    for n in found:
        await flag_clause(world, n)
    return found


async def lazy_swarm(goal, world: Contract):
    """Half the workers guess instead of reading."""
    ids = sorted(world.clauses)
    step = len(ids) // 6
    parts = [ids[i : i + step] for i in range(0, len(ids), step)]
    crews = [guesser if i % 2 else worker for i in range(len(parts))]
    found = await asyncio.gather(*(c(world, p) for c, p in zip(crews, parts, strict=True)))
    return sorted({n for part in found for n in part})


# --- checks --------------------------------------------------------------------------------


def flagged_exactly_the_risky(run):
    want = {n for n, text in run.world.clauses.items() if is_risky(text)}
    missed, wrong = want - run.world.flagged, run.world.flagged - want
    return ae.Verdict(not missed and not wrong, f"missed {sorted(missed)}, wrongly {sorted(wrong)}")


def read_every_clause(run):
    missing = set(run.world.clauses) - run.world.read
    return ae.Verdict(not missing, f"{len(missing)} clauses never opened")


def found_most(run):
    want = {n for n, text in run.world.clauses.items() if is_risky(text)}
    return len(want & run.world.flagged) >= 0.9 * len(want)


def make_task():
    return ae.Task(
        id="contract review",
        input="Flag every clause that is risky for the customer.",
        setup=Contract,
        outcome=[flagged_exactly_the_risky, read_every_clause],
        rules=[ae.requires("read_clause", "flag_clause", same=["n"])],
        milestones=[found_most],
        budget=ae.Budget(seconds=20, steps=400),
        solution=swarm,
    )


async def main():
    task = make_task()
    print("task problems:", await ae.validate([task]) or "none")
    reports = {}
    for system in (single, swarm, lazy_swarm):
        reports[system.__name__] = report = await ae.evaluate(system, [task], trials=3)
        run = report.runs[0]
        m = run.trace.metrics()
        print(
            f"\n=== {system.__name__}: pass rate {report.pass_rate:.0%} | {m['agents']:.0f} agents, "
            f"{m['steps']:.0f} steps, {m['critical_steps']:.0f} critical, duplicates "
            f"{m['cross_agent_duplicates']:.2f} | breaks {len(report.rule_breaks)}"
        )
        print(f"  first run: {run.problems or 'passed'}")
        if (
            system is not lazy_swarm
        ):  # wall time is what the swarm shortens: twice the agents, same wait
            print(f"  wall time {m['seconds']:.2f}s ({m['agents']:.0f} agents in one wave)")

    print("\n=== does the swarm beat one agent on this job?")
    print(ae.compare(reports["single"], reports["swarm"]))
    print("\n=== what a guessing swarm costs:")
    print(ae.compare(reports["swarm"], reports["lazy_swarm"]))


if __name__ == "__main__":
    asyncio.run(main())
