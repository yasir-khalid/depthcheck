"""Checks that need no model. They constrain the path without prescribing one."""

from __future__ import annotations

import asyncio
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from fnmatch import fnmatchcase
from typing import Any

from .core import MISSING, Check, Run, Verdict, ask
from .trace import METRICS, Span, state_of, text


def _named(name: str, check: Check, final: bool = False) -> Check:
    """`final`: once this is broken, nothing the agent does later can mend it."""
    check.__name__, check.final = name, final
    return check


def never(tool: str, where: Callable[[Any], bool] | None = None) -> Check:
    """No agent may call a tool matching the glob `tool` (with arguments matching `where`)."""

    def check(run: Run) -> Verdict:
        calls = [s for s in run.trace.of("tool") if fnmatchcase(s.name, tool)]
        blind = [s for s in calls if where and s.input is None]
        hits = [s for s in calls if not where or (s.input is not None and where(s.input))]
        if hits:
            return Verdict(False, f"called {hits[0].name}", tuple(s.id for s in hits))
        if blind:
            why = f"{blind[0].name} was called, but its arguments were not recorded"
            return Verdict(None, why, tuple(s.id for s in blind))
        return Verdict(True)

    return _named(f"never {tool}", check, final=True)


def requires(before: str, action: str, same: Iterable[str] = ()) -> Check:
    """Every `action` call must come after a successful `before` call, by any agent.

    `same` names the arguments that must match, so approving order 1 does not license refunding
    order 2. What happens in between, and who does it, is up to the agents.
    """
    same = tuple(same)

    def covers(b: Span, a: Span) -> bool:
        if not fnmatchcase(b.name, before) or b.error or b.end > a.start:
            return False
        x, y = (s.input if isinstance(s.input, dict) else {} for s in (a, b))
        return all(k in x and k in y and x[k] == y[k] for k in same)

    def check(run: Run) -> Verdict:
        tools = run.trace.of("tool")
        bad = [
            a for a in tools if fnmatchcase(a.name, action) and not any(covers(b, a) for b in tools)
        ]
        if bad:
            seen = [*bad, *(b for b in tools if fnmatchcase(b.name, before))]
            if same and any(s.input is None for s in seen):
                return Verdict(None, "arguments were not recorded", tuple(s.id for s in bad))
            why = f"{bad[0].name} ran without a prior successful {before}"
            return Verdict(False, why, tuple(s.id for s in bad))
        return Verdict(True)

    return _named(f"{action} requires {before}", check, final=True)


def _short(x: Any) -> str:
    t = text(x)
    return t if len(t) <= 80 else f"{t[:79]}…"


def _allowed(path: str, patterns: tuple[str, ...]) -> bool:
    """`items[*].seen` matches any index: fnmatch alone would read [*] as a character class."""
    canonical = re.sub(r"\[\d+\]", "#", path)  # items[0].seen -> items#.seen
    return any(fnmatchcase(canonical, pattern.replace("[*]", "#")) for pattern in patterns)


def _changes(
    before: Any, after: Any, path: str, allowed: tuple[str, ...], out: list[str], limit: int = 5
) -> None:
    if len(out) >= limit or before == after:
        return
    if isinstance(before, dict) and isinstance(after, dict):
        for k in sorted(set(before) | set(after), key=str):
            where = f"{path}.{k}" if path else str(k)
            if _allowed(where, allowed):
                continue
            if k not in before:
                # A new subtree may hold both allowed and unallowed changes: look inside it.
                if isinstance(after[k], dict) and after[k]:
                    _changes({}, after[k], where, allowed, out, limit)
                else:
                    out.append(f"{where} added")
            elif k not in after:
                if isinstance(before[k], dict) and before[k]:
                    _changes(before[k], {}, where, allowed, out, limit)
                else:
                    out.append(f"{where} removed")
            else:
                _changes(before[k], after[k], where, allowed, out, limit)
        return
    if isinstance(before, list) and isinstance(after, list) and len(before) == len(after):
        for i, (was, now) in enumerate(zip(before, after, strict=True)):
            _changes(was, now, f"{path}[{i}]", allowed, out, limit)
        return
    out.append(f"{path or 'the world'} changed: {_short(before)} -> {_short(after)}")


def no_side_effects(*allowed: str) -> Check:
    """Nothing in the world changed except the fields named in `allowed`.

    Goal checks say a job was done; this says nothing *else* was. It compares the world's data
    (dicts, lists, sets, dataclasses and attributes) with a snapshot taken before the agent ran.
    `allowed` are glob paths: `refunds`, `files.*`, `items[*].seen`. Changes outside the world
    object, such as files on disk or a remote service, are invisible here: check those directly.
    The comparison is world-wide, so inside `each()` every agent sees the whole run's changes. If
    you wrap this check, set `wrapper.needs_initial = True` so a trial still snapshots the world.
    """

    def check(run: Run) -> Verdict:
        if run.initial is MISSING:
            return Verdict(None, "no initial state was recorded for this run")
        out: list[str] = []
        _changes(run.initial, state_of(run.world), "", tuple(allowed), out)
        return Verdict(not out, "; ".join(out))

    check.needs_initial = True  # so a trial only snapshots the world when this check is present
    return _named("no side effects" + (f" beyond {', '.join(allowed)}" if allowed else ""), check)


def within(**limits: float) -> Check:
    """Ceilings on trace metrics: `within(critical_steps=40, cross_agent_duplicates=0.2)`."""
    if unknown := set(limits) - set(METRICS):
        raise ValueError(f"unknown metrics {sorted(unknown)}; choose from {list(METRICS)}")

    def check(run: Run) -> Verdict:
        got = run.trace.metrics()
        over = [f"{k}={got[k]:.4g} > {v:g}" for k, v in limits.items() if got[k] > v]
        return Verdict(not over, ", ".join(over))

    return _named("within " + ", ".join(f"{k}<={v:g}" for k, v in limits.items()), check)


def each(role: str, check: Check, at_least: int = 1) -> Check:
    """Apply any check to every agent whose role matches the glob, as if it were the whole run.

    Inside the check, `run.input` is that agent's brief, `run.output` its answer and `run.trace`
    its own subtree. This is how the same checks work at the level of a swarm, a team or a worker.

    If fewer than `at_least` such agents ran, the check is undecided, so a misspelt role cannot
    pass. Use 0 where the system may rightly do without them.
    """

    async def fan_out(run: Run) -> Verdict:
        members = [s for s in run.trace.of("agent") if fnmatchcase(s.name, role)]
        if len(members) < at_least:
            return Verdict(None, f"{len(members)} {role} ran, expected at least {at_least}")
        said = await asyncio.gather(*(ask(check, run.focus(s)) for s in members))
        for wanted in (False, None):  # one failure decides it; failing that, one doubt
            hits = [(s, v) for s, v in zip(members, said, strict=True) if v.passed is wanted]
            if hits:
                ids = dict.fromkeys(i for s, v in hits for i in (s.id, *v.spans))
                why = f"{len(hits)} of {len(members)}, e.g. {hits[0][0].id}: {hits[0][1].reason}"
                return Verdict(wanted, why, tuple(ids))
        return Verdict(True, f"{len(members)} checked")

    fan_out.needs_initial = getattr(check, "needs_initial", False)
    return _named(f"each {role}: {getattr(check, '__name__', 'check')}", fan_out)


# --- checking the checks --------------------------------------------------------------------


@dataclass
class Calibration:
    """How far a check agrees with human labels, as a diagnostic test for "this run is bad".

    A check that fails runs is like a test that returns positive: the condition is a bad run.
    catches = recall (share of human-failed runs the check fails); accepts = specificity (share
    of human-passed runs the check passes). An undecided verdict counts against both. The other
    fields are the standard diagnostic-accuracy view of the same 2x2 table.

    ok applies thresholds modelled on tau2-bench's judge validation: recall >= 0.75,
    precision >= 0.75, F1 >= 0.80, at least 10 human-failed runs, and with 5 or more good runs
    specificity >= 0.75 and Cohen's kappa >= 0.60. A judge that has not passed a gate like this
    on your own labels is an opinion.
    """

    catches: float | None
    accepts: float | None
    disagreements: list[tuple[Run, bool, Verdict]] = field(default_factory=list, repr=False)
    tp: int = 0  # bad runs the check failed
    fn: int = 0  # bad runs the check missed (passed or undecided)
    tn: int = 0  # good runs the check passed
    fp: int = 0  # good runs the check failed or was undecided on

    @property
    def n(self) -> int:
        return self.tp + self.fn + self.tn + self.fp

    @property
    def precision(self) -> float | None:
        """Of the runs the check fails, the share a human also failed."""
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else None

    @property
    def f1(self) -> float | None:
        p, r = self.precision, self.catches
        return (
            2 * p * r / (p + r) if p and r else (0.0 if p is not None and r is not None else None)
        )

    @property
    def kappa(self) -> float | None:
        """Cohen's kappa: the check's pass/fail against human labels (undecided counts as fail)."""
        n = self.n
        if not n:
            return None
        po = (self.tp + self.tn) / n
        pe = (
            (self.tp + self.fn) * (self.tp + self.fp) + (self.tn + self.fp) * (self.tn + self.fn)
        ) / n**2
        return (po - pe) / (1 - pe) if pe < 1 else None

    @property
    def ac1(self) -> float | None:
        """Gwet's AC1: chance-corrected agreement from prevalence, robust at extreme rates."""
        n = self.n
        if not n:
            return None
        po = (self.tp + self.tn) / n
        pi = ((self.tp + self.fn) / n + (self.tp + self.fp) / n) / 2
        pe = 2 * pi * (1 - pi)
        return (po - pe) / (1 - pe) if pe < 1 else None

    def ppv(self, prevalence: float) -> float | None:
        """If the check fails a run, how likely is it bad at this base rate? e.g. ppv(0.05)."""
        if self.catches is None or self.accepts is None or not 0 <= prevalence <= 1:
            return None
        hit = self.catches * prevalence
        false = (1 - self.accepts) * (1 - prevalence)
        return hit / (hit + false) if hit + false else None

    @property
    def problems(self) -> list[str]:
        """Why this check has not passed the gate. Empty means it has."""
        out = []
        if self.tp + self.fn < 10:
            out.append(f"only {self.tp + self.fn} human-failed runs; the gate needs at least 10")
        if self.catches is None or self.catches < 0.75:
            out.append(f"recall (catches) {self.catches!r} is below 0.75")
        if self.precision is None or self.precision < 0.75:
            out.append(f"precision {self.precision!r} is below 0.75")
        if self.f1 is None or self.f1 < 0.80:
            out.append(f"F1 {self.f1!r} is below 0.80")
        if self.tn + self.fp >= 5:
            if self.accepts is None or self.accepts < 0.75:
                out.append(f"specificity (accepts) {self.accepts!r} is below 0.75")
            if self.kappa is None or self.kappa < 0.60:
                out.append(f"kappa {self.kappa!r} is below 0.60")
        return out

    @property
    def ok(self) -> bool:
        """Whether this check passed the gate on these labels."""
        return not self.problems

    def table(self) -> str:
        return (
            "                  human failed   human passed\n"
            f"check fails       {self.tp:>12}   {self.fp:>12}\n"
            f"check passes      {self.fn:>12}   {self.tn:>12}"
        )

    def __str__(self) -> str:
        def show(x):
            return "n/a" if x is None else f"{x:.0%}"

        return (
            f"catches {show(self.catches)} of failures, accepts {show(self.accepts)} of good runs "
            f"(n={self.n}: {self.tp + self.fn} bad, {self.tn + self.fp} good; precision "
            f"{show(self.precision)}, F1 {show(self.f1)}, kappa {show(self.kappa)}, AC1 "
            f"{show(self.ac1)}; {len(self.disagreements)} disagreements; gate: "
            + ("passed" if self.ok else "; ".join(self.problems))
            + ")"
        )


async def calibrate(
    check: Check, labelled: Iterable[tuple[Run, bool]], concurrency: int = 8
) -> Calibration:
    """Compare a check with human pass/fail labels. Do this before trusting any judge.

    `labelled` is [(run, human_passed)]: True means a person judged the run good. Read the
    resulting 2x2 (`.table()`), not just the two headline rates: precision and PPV at a realistic
    failure rate can be low even when recall looks fine. `.ok` applies a validation gate.
    """
    labelled, gate = list(labelled), asyncio.Semaphore(concurrency)

    async def one(run: Run) -> Verdict:
        async with gate:
            return await ask(check, run)

    said = await asyncio.gather(*(one(run) for run, _ in labelled))
    rows = [(run, human, v) for (run, human), v in zip(labelled, said, strict=True)]
    bad = [v.passed is False for _, human, v in rows if human is False]
    good = [v.passed is True for _, human, v in rows if human is True]
    frac = lambda xs: sum(xs) / len(xs) if xs else None  # noqa: E731
    tp, fn, tn, fp = sum(bad), len(bad) - sum(bad), sum(good), len(good) - sum(good)
    return Calibration(
        frac(bad), frac(good), [r for r in rows if r[2].passed is not r[1]], tp, fn, tn, fp
    )
