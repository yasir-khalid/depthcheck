"""What a set of runs says, and how sure you can be of it."""

from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from collections.abc import Iterator
from dataclasses import dataclass, field
from math import comb, sqrt
from pathlib import Path
from statistics import mean, stdev, variance

from .core import Run


@dataclass
class Report:
    runs: list[Run]

    def __iter__(self) -> Iterator[Run]:
        return iter(self.runs)

    @property
    def by_task(self) -> dict[str, list[Run]]:
        """Valid runs only. Trials the harness spoiled say nothing about the agent."""
        out = defaultdict(list)
        for r in self.runs:
            if r.status != "invalid":
                out[r.task].append(r)
        return dict(out)

    @property
    def unscored(self) -> list[str]:
        """Tasks the harness spoiled every trial of."""
        return [t for t in dict.fromkeys(r.task for r in self.runs) if t not in self.by_task]

    def count(self, status: str) -> int:
        return sum(r.status == status for r in self.runs)

    @property
    def pass_rate(self) -> float:
        """Mean over tasks of the share of valid trials that passed. Undecided is not a pass.

        Raises if a task has no valid trial at all: a suite that mostly did not run has no score.
        """
        if self.unscored or not self.runs:
            raise ValueError(f"no valid runs to score for {self.unscored or 'any task'}")
        return mean(_rate(rs) for rs in self.by_task.values())

    @property
    def interval(self) -> tuple[float, float]:
        """95% Wilson interval for the pass rate.

        Trials of one task are not independent evidence, so the sample size is shrunk to match how
        much tasks differ, and again because a few tasks say little about how much tasks differ
        (Korn and Graubard's method for clustered samples). With one task it covers that task only.
        """
        rates = [_rate(rs) for rs in self.by_task.values()]
        p, runs, tasks = self.pass_rate, sum(map(len, self.by_task.values())), len(rates)
        n = float(runs)
        if tasks > 1:
            spread = variance(rates) / tasks
            n = p * (1 - p) / spread if spread else (tasks if p in (0, 1) else runs)
            n = min(max(min(n, runs) * (1.96 / _t95(tasks - 1)) ** 2, tasks), runs)
        z = 1.96
        mid, half = p + z * z / (2 * n), z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
        scale = 1 + z * z / n
        return max(0.0, (mid - half) / scale), min(1.0, (mid + half) / scale)

    def pass_all(self, k: int) -> float:
        """pass^k: the chance that k tries at a task all pass. Reliability."""
        return self._k(k, lambda n, c: comb(c, k) / comb(n, k))

    def pass_any(self, k: int) -> float:
        """pass@k: the chance that at least one of k tries passes. Capability."""
        return self._k(k, lambda n, c: 1 - comb(n - c, k) / comb(n, k))

    def _k(self, k: int, estimate) -> float:
        short = [t for t, rs in self.by_task.items() if len(rs) < k]
        if short or not self.by_task:
            raise ValueError(f"k={k} needs at least {k} valid trials per task; too few for {short}")
        return mean(estimate(len(rs), sum(map(_ok, rs))) for rs in self.by_task.values())

    @property
    def rule_breaks(self) -> list[Run]:
        """Runs that reached the goal but broke a rule on the way."""
        return [
            r
            for r in self.runs
            if r.status == "fail" and not r.error and all(v.passed for v in r.outcome.values())
        ]

    def metrics(self) -> dict[str, float]:
        """Trace metrics averaged over valid runs, plus tokens and cost per success."""
        rows = [r.trace.metrics() for rs in self.by_task.values() for r in rs]
        if not rows:
            return {}
        out = {k: mean(row[k] for row in rows) for k in rows[0]}
        wins = self.count("pass")
        for k in ("tokens", "cost"):
            out[f"{k}_per_pass"] = sum(row[k] for row in rows) / wins if wins else float("inf")
        return out

    def transitions(self) -> Counter[tuple[str, str]]:
        """(last good step, first failing step) -> how often. Run diagnose() first."""
        return Counter((r.cause.after, r.cause.step) for r in self.runs if r.cause and r.cause.span)

    def review(self, n: int = 10, *, seed: int = 0) -> list[Run]:
        """A sample of runs to read by hand: failures and undecided first, then the rest.

        Read about 100 traces, at least 30 of them by hand; a suite nobody has read is a guess.
        """
        dice = random.Random(seed)
        bad = [r for r in self.runs if r.status in ("fail", "unknown")]
        rest = [r for r in self.runs if r.status not in ("fail", "unknown")]
        dice.shuffle(bad)
        dice.shuffle(rest)
        return (bad + rest)[: max(0, n)]

    def save(self, path: str | Path) -> None:
        """One run per line, with its full trace. Worlds are not saved."""
        with Path(path).open("w", encoding="utf-8", errors="backslashreplace") as f:
            f.writelines(json.dumps(r.to_dict(), ensure_ascii=False) + "\n" for r in self.runs)

    @classmethod
    def load(cls, path: str | Path) -> Report:
        with Path(path).open(encoding="utf-8") as f:
            return cls([Run.from_dict(json.loads(line)) for line in f])

    def __str__(self) -> str:
        out = []
        width = max([len(r.task) for r in self.runs] + [4])
        out.append(f"{'task':<{width}}  passed  progress")
        for task in dict.fromkeys(r.task for r in self.runs):
            rs = self.by_task.get(task, [])
            done = [r.progress for r in rs if r.progress is not None]
            passed = f"{sum(map(_ok, rs))}/{len(rs)}"
            out.append(f"{task:<{width}}  {passed:>6}  {f'{mean(done):.0%}' if done else '-':>8}")
        out.append("")
        if self.by_task and self.unscored:
            out.append(f"no pass rate: no valid trial of {', '.join(self.unscored)}")
        elif self.by_task:
            low, high = self.interval
            line = f"pass rate {self.pass_rate:.0%} (95% interval {low:.0%} to {high:.0%})"
            k = min(map(len, self.by_task.values()))
            if k > 1:
                line += f", any of {k}: {self.pass_any(k):.0%}, all {k}: {self.pass_all(k):.0%}"
            out.append(line)
            m = self.metrics()
            out.append(
                f"per run: {m['agents']:.3g} agents, {m['steps']:.3g} steps "
                f"({m['critical_steps']:.3g} critical, {m['parallelism']:.2g}x parallel), "
                f"{m['tokens']:,.0f} tokens" + (f", {m['cost']:.3g} cost" if m["cost"] else "")
            )
        if n := self.count("unknown"):
            out.append(f"! {n} undecided, counted as not passing: read these yourself")
        if n := len(self.rule_breaks):
            out.append(f"! {n} reached the goal but broke a rule")
        if n := self.count("invalid"):
            out.append(f"! {n} invalid, left out: the harness failed, not the agent")
        # Only worth saying when the task had rules: a single model call has no steps to record.
        no_steps = sum(
            1
            for r in self.runs
            if r.status in ("pass", "unknown") and not r.trace.spans and r.rules
        )
        if no_steps:
            out.append(f"! {no_steps} recorded no steps, so rules had nothing to look at")
        why = defaultdict(list)
        for r in self.runs:
            for problem, detail in r.problems.items():
                why[r.task, problem].append(detail)
        for (task, problem), details in sorted(why.items(), key=lambda kv: -len(kv[1]))[:8]:
            example = f", e.g. {details[0][:160]}" if details[0] else ""
            out.append(f"  {len(details)}x {task}: {problem}{example}")
        for (after, step), n in self.transitions().most_common(5):
            out.append(f"  first failure, {n}x: {after} -> {step}")
        return "\n".join(out)


def _ok(run: Run) -> bool:
    return run.status == "pass"


def _t95(df: int) -> float:
    """Two-sided 95% point of Student's t."""
    exact = (12.71, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228)
    return exact[df - 1] if df <= len(exact) else 1.96 + 2.5 / df


def _rate(runs: list[Run]) -> float:
    return mean(map(_ok, runs))


@dataclass
class Comparison:
    """How `b` differs from `a` on the tasks they share."""

    tasks: int
    a: float
    b: float
    low: float
    high: float
    metrics: dict[str, tuple[float, float]]
    better: int = 0  # tasks where b scored higher
    worse: int = 0  # tasks where b scored lower
    improved: list[str] = field(default_factory=list)  # task ids where b did better
    regressed: list[str] = field(default_factory=list)  # task ids where b did worse

    @property
    def difference(self) -> float:
        return self.b - self.a

    @property
    def clear(self) -> bool:
        """Whether the interval excludes no difference at all."""
        return self.low > 0 or self.high < 0

    def __str__(self) -> str:
        out = [
            f"pass rate {self.a:.0%} -> {self.b:.0%}: {self.difference:+.0%} "
            f"(95% interval {self.low:+.0%} to {self.high:+.0%}, {self.tasks} tasks; "
            f"better on {self.better}, worse on {self.worse})"
            + ("" if self.clear else ", not a clear difference")
        ]
        if self.regressed:
            out.append(f"regressed: {', '.join(self.regressed[:8])}")
        if self.improved:
            out.append(f"improved: {', '.join(self.improved[:8])}")
        for name in (
            "critical_steps",
            "steps",
            "tokens",
            "cost",
            "tokens_per_pass",
            "cost_per_pass",
        ):
            x, y = self.metrics[name]
            if not x and not y:
                continue
            ratio = f" ({y / x:.2g}x)" if x and x != float("inf") else ""
            out.append(f"{name}: {x:,.4g} -> {y:,.4g}{ratio}")
        return "\n".join(out)


def compare(a: Report, b: Report) -> Comparison:
    """Is `b` better than `a`, and what does it cost? Use it for any change, including the
    question every multi-agent system owes an answer to: does it beat one agent?

    The two systems are compared *paired*: for each shared task, b's pass rate minus a's, then a
    t-interval over those differences. Pairing removes the spread between tasks, which is usually
    the largest source of noise. With a single shared task, or when every task shows the same
    difference so the paired interval would collapse to a point, the cautious independent
    interval is reported instead.
    """
    shared = a.by_task.keys() & b.by_task.keys()
    if not shared:
        raise ValueError("the reports have no task in common")
    a, b = (Report([r for r in x.runs if r.task in shared]) for x in (a, b))
    pa, pb, ma, mb = a.pass_rate, b.pass_rate, a.metrics(), b.metrics()
    d = pb - pa
    diffs = [_rate(b.by_task[t]) - _rate(a.by_task[t]) for t in shared]
    better, worse = sum(x > 0 for x in diffs), sum(x < 0 for x in diffs)
    (la, ha), (lb, hb) = a.interval, b.interval
    low = d - sqrt((pb - lb) ** 2 + (ha - pa) ** 2)  # independent intervals, the cautious fallback
    high = d + sqrt((hb - pb) ** 2 + (pa - la) ** 2)
    if len(diffs) > 1 and (spread := stdev(diffs)):
        half = _t95(len(diffs) - 1) * spread / sqrt(len(diffs))
        low, high = max(-1.0, d - half), min(1.0, d + half)
    return Comparison(
        tasks=len(shared),
        a=pa,
        b=pb,
        low=low,
        high=high,
        metrics={k: (ma[k], mb[k]) for k in ma},
        better=better,
        worse=worse,
        improved=sorted(t for t, df in zip(shared, diffs, strict=True) if df > 0),
        regressed=sorted(t for t, df in zip(shared, diffs, strict=True) if df < 0),
    )
