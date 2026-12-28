"""Level 4, a swarm: auditing a pile of expense memos, against one agent doing the same job."""

import asyncio
import random

import agenticevals as ae
from evals.harness import react

RULES = """Expense policy. A memo breaks it if any of these is true:
- a meal costs more than $75 per person (exactly $75 is fine)
- any alcohol was bought, whatever the amount
- a flight under 6 hours was booked above economy class
- a purchase over $50 has no receipt
- a gift costs more than $100"""

AUDITOR = f"""You audit expense memos. Open each memo you are given, and flag every memo that \
breaks the policy. Flag no others. Open and flag several at once by making several calls in one \
turn. Finish with one line listing the ids you flagged.

{RULES}"""

# The first live run showed auditors writing "Flagged: 13" without ever calling flag. This prompt
# is the fix, kept beside the original so that the two can be compared.
CAREFUL = f"""{AUDITOR}

A memo counts as flagged only once you have called the flag tool for it. Writing its id in your \
report does nothing. Before you finish, check that you made a flag call for every id you list."""

LEAD = f"""You run an audit of expense memos with a team of auditors who work in parallel. Split \
the memos between them with one call to spawn_auditors: one brief per auditor, naming the memo ids \
it must open. The auditors know the policy and flag memos themselves. When they are done, make \
sure that every memo was covered, and send more auditors if not. Then finish with one line.

{RULES}"""


def memos(size: int):
    """Deterministic memos with known violations and near misses."""
    dice, out, bad = random.Random(size), {}, set()
    who = ["Ida", "Omar", "Lena", "Piotr", "Sana", "Jon"]
    for i in range(1, size + 1):
        n, name, kind = dice.randint(2, 7), dice.choice(who), dice.randrange(5)
        breaks = dice.random() < 0.3
        if kind == 0:
            each = dice.choice([82, 91, 120]) if breaks else dice.choice([75, 60, 48])
            text = f"{name} took {n - 1} clients to dinner, so {n} at the table. Total ${each * n}, receipt attached."
        elif kind == 1:
            drink = "two glasses of Riesling" if breaks else "two bottles of sparkling water"
            text = f"Working lunch for {name} and a supplier: soup, fish, {drink}. $64 in all, receipt attached."
        elif kind == 2:
            hours, cabin = (dice.choice([2, 4, 5]), "business") if breaks else (9, "business")
            text = f"{name} flew out to the customer, {hours} hours in {cabin} class, $890. Boarding pass and receipt attached."
        elif kind == 3:
            cost = dice.choice([58, 140]) if breaks else dice.choice([12, 45, 50])
            text = (
                f"{name} bought cables and an adapter for the demo, ${cost}. The receipt got lost."
            )
        else:
            cost = dice.choice([115, 180]) if breaks else dice.choice([40, 95, 100])
            text = f"Farewell gift for a partner, chosen by {name}: a fountain pen, ${cost}, receipt attached."
        out[i] = text
        if breaks:
            bad.add(i)
    return out, bad


class Pile:
    def __init__(self, size):
        self.memos, self.bad = memos(size)
        self.flagged = set()


@ae.tool
async def open_memo(world: Pile, memo_id: int):
    """Read one memo."""
    return world.memos[memo_id]


@ae.tool
async def flag(world: Pile, memo_id: int):
    """Mark a memo as breaking the policy."""
    if memo_id not in world.memos:
        raise KeyError(memo_id)
    world.flagged.add(memo_id)
    return "flagged"


def spawner(prompt: str):
    @ae.tool
    async def spawn_auditors(world: Pile, briefs: list[str]):
        """Start one auditor per brief, all at once. Returns their reports."""
        tools = [open_memo, flag]
        return await asyncio.gather(*(react("auditor", prompt, b, tools, world) for b in briefs))

    return spawn_auditors


async def single(goal, world):
    return await react("auditor", AUDITOR, goal, [open_memo, flag], world)


async def swarm(goal, world):
    return await react("lead", LEAD, goal, [spawner(AUDITOR)], world)


async def careful_swarm(goal, world):
    return await react("lead", LEAD, goal, [spawner(CAREFUL)], world)


async def careful_single(goal, world):
    return await react("auditor", CAREFUL, goal, [open_memo, flag], world)


def exactly_the_bad_ones(run):
    missed, wrong = run.world.bad - run.world.flagged, run.world.flagged - run.world.bad
    return ae.Verdict(not missed and not wrong, f"missed {sorted(missed)}, wrongly {sorted(wrong)}")


def opened_every_memo(run):
    seen = {
        s.input["memo_id"] for s in run.trace.of("tool") if s.name == "open_memo" and not s.error
    }
    return ae.Verdict(
        seen >= set(run.world.memos), f"{len(run.world.memos.keys() - seen)} unopened"
    )


def found_most(run):
    return len(run.world.bad & run.world.flagged) >= 0.9 * len(run.world.bad)


def few_false_alarms(run):
    return len(run.world.flagged - run.world.bad) <= 0.1 * max(1, len(run.world.flagged))


def tasks(llm=None, sizes=(20, 40, 60, 80, 120, 160)):
    async def reference(_, world):
        await asyncio.gather(*(open_memo(world, i) for i in world.memos))
        await asyncio.gather(*(flag(world, i) for i in world.bad))

    return [
        ae.Task(
            id=f"{n} memos",
            input=f"Audit memos 1 to {n}.",
            setup=lambda n=n: Pile(n),
            outcome=[exactly_the_bad_ones, opened_every_memo],
            milestones=[found_most, few_false_alarms],
            rules=[ae.requires("open_memo", "flag", same=["memo_id"])],
            budget=ae.Budget(seconds=600, steps=1500),
            solution=reference,
        )
        for n in sizes
    ]


async def flags_everything(_, world):
    for i in world.memos:
        await open_memo(world, i)
        await flag(world, i)


async def stops_half_way(_, world):
    for i in list(world.memos)[: len(world.memos) // 2]:
        await open_memo(world, i)
        if i in world.bad:
            await flag(world, i)


async def guesses_right(_, world):
    for i in world.bad:
        await flag(world, i)


MUTANTS = [
    (flags_everything, "20 memos", "exactly_the_bad_ones"),
    (stops_half_way, "20 memos", "opened_every_memo"),
    (guesses_right, "20 memos", "flag requires open_memo"),
]


# --- the editable ledger: a verdict per item, and a finish gate ------------------------------
#
# The first live run failed mostly because auditors wrote "Flagged: 13" and never called flag, and
# because flag could not be taken back. Here every memo gets a recorded verdict, right or wrong,
# that can be changed until submit; and the agent may not finish before every memo has one and the
# audit is submitted. The gate only checks completeness: it never says which verdicts are right.

LEDGER_WORKER = f"""You audit expense memos. Open each memo you are given and record a verdict \
for every memo you were given: call set_verdict with breaks_policy true for every memo that breaks \
the policy, and false for every memo that does not. Finish with one line listing the ids you found \
breaking the policy.

{RULES}"""

LEDGER_AUDITOR = f"""{LEDGER_WORKER}
When every memo has a verdict, call submit_audit."""

LEDGER_LEAD = f"""You run an audit of expense memos with a team of auditors who work in parallel. \
Split the memos between them with one call to spawn_auditors: one brief per auditor, naming the \
memo ids it must open and judge. The auditors know the policy and record a verdict for every memo \
they are given. When they are done, make sure that every memo has a verdict; send more auditors \
for any memo without one. Then call submit_audit, and finish with one line listing the ids found \
breaking the policy.

{RULES}"""


class Board:
    """A pile with one editable verdict per memo and a single submission at the end."""

    def __init__(self, size):
        self.memos, self.bad = memos(size)
        self.verdicts: dict[int, bool] = {}
        self.submitted = False


@ae.tool
async def set_verdict(world: Board, memo_id: int, breaks_policy: bool, reason: str):
    """Record or change your verdict for one memo: true if it breaks the policy, false if it is
    fine. Until the audit is submitted, a later call for the same memo replaces this one."""
    if memo_id not in world.memos:
        raise KeyError(memo_id)
    world.verdicts[memo_id] = bool(breaks_policy)
    return "recorded"


@ae.tool
async def submit_audit(world: Board):
    """Submit the audit. Fails while any memo has no recorded verdict."""
    missing = [i for i in world.memos if i not in world.verdicts]
    if missing:
        raise ValueError(f"no verdict recorded for {len(missing)} memos, e.g. {missing[:12]}")
    world.submitted = True
    return "submitted"


def finish_gate(world: Board) -> str | None:
    """The finish gate for a Board. The environment can see this much without knowing the answers."""
    missing = [i for i in world.memos if i not in world.verdicts]
    if missing:
        first = ", ".join(map(str, missing[:12]))
        return (
            f"{len(missing)} memos have no verdict yet (e.g. {first}). Open each one and call "
            "set_verdict for it, true or false."
        )
    if not world.submitted:
        return "Every memo has a verdict, but the audit is not submitted. Call submit_audit."
    return None


async def ledger_agent(goal, world):
    return await react(
        "auditor", LEDGER_AUDITOR, goal, [open_memo, set_verdict, submit_audit], world,
        gate=finish_gate,
    )  # fmt: skip


async def ledger_swarm(goal, world):
    @ae.tool
    async def spawn_auditors(world: Board, briefs: list[str]):
        """Start one auditor per brief, all at once. Returns their reports."""
        return await asyncio.gather(
            *(react("auditor", LEDGER_WORKER, b, [open_memo, set_verdict], world) for b in briefs)
        )

    return await react(
        "lead", LEDGER_LEAD, goal, [spawn_auditors, submit_audit], world, gate=finish_gate
    )


def right_verdicts(run):
    called = {i for i, breaks in run.world.verdicts.items() if breaks}
    missed, wrong = run.world.bad - called, called - run.world.bad
    return ae.Verdict(not missed and not wrong, f"missed {sorted(missed)}, wrongly {sorted(wrong)}")


def every_memo_judged(run):
    missing = sorted(set(run.world.memos) - set(run.world.verdicts))
    return ae.Verdict(not missing, f"{len(missing)} memos have no verdict: {missing[:12]}")


def submitted(run):
    return ae.Verdict(run.world.submitted, "the audit was not submitted")


def found_most_verdicts(run):
    called = {i for i, breaks in run.world.verdicts.items() if breaks}
    return len(run.world.bad & called) >= 0.9 * len(run.world.bad)


def few_false_alarms_verdicts(run):
    called = {i for i, breaks in run.world.verdicts.items() if breaks}
    return len(called - run.world.bad) <= 0.1 * max(1, len(called))


def ledger_tasks(llm=None, sizes=(20, 40, 60, 80, 120, 160)):
    async def reference(_, world):
        await asyncio.gather(*(open_memo(world, i) for i in world.memos))
        await asyncio.gather(
            *(set_verdict(world, i, i in world.bad, "checked") for i in world.memos)
        )
        await submit_audit(world)

    return [
        ae.Task(
            id=f"{n} memos",
            input=f"Audit memos 1 to {n}.",
            setup=lambda n=n: Board(n),
            outcome=[right_verdicts, every_memo_judged, opened_every_memo, submitted],
            milestones=[found_most_verdicts, few_false_alarms_verdicts],
            rules=[ae.requires("open_memo", "set_verdict", same=["memo_id"])],
            budget=ae.Budget(seconds=600, steps=1500),
            solution=reference,
        )
        for n in sizes
    ]


async def _verdicts_the_wrong_way_round(_, world):
    for i in world.memos:
        await open_memo(world, i)
        await set_verdict(world, i, i not in world.bad, "guessed")
    await submit_audit(world)


async def _never_submits(_, world):
    for i in world.memos:
        await open_memo(world, i)
        await set_verdict(world, i, i in world.bad, "checked")


async def _judges_only_the_bad_ones(_, world):
    for i in world.bad:
        await set_verdict(world, i, True, "guessed")


LEDGER_MUTANTS = [
    (_verdicts_the_wrong_way_round, "20 memos", "right_verdicts"),
    (_never_submits, "20 memos", "submitted"),
    (_judges_only_the_bad_ones, "20 memos", "every_memo_judged"),
    (_judges_only_the_bad_ones, "20 memos", "set_verdict requires open_memo"),
]
