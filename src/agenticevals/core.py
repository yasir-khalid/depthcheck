"""Tasks, trials and grading."""

from __future__ import annotations

import asyncio
import contextvars
import copy
import inspect
import json
import warnings
from collections.abc import Awaitable, Callable, Iterable, Mapping, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from typing import TYPE_CHECKING, Any

from .trace import Budget, Faults, Recorder, Span, Trace, plain, recorder, state_of

if TYPE_CHECKING:
    from .judge import Cause
    from .report import Report


@dataclass(frozen=True)
class Verdict:
    """A binary answer, or None for "cannot tell". Cites the spans it rests on."""

    passed: bool | None
    reason: str = ""
    spans: tuple[str, ...] = ()

    def __post_init__(self):
        if hasattr(self.passed, "item"):  # numpy's bool is not a bool
            object.__setattr__(self, "passed", self.passed.item())
        if not (self.passed is None or isinstance(self.passed, bool)):
            raise TypeError(f"passed must be True, False or None, not {self.passed!r}")


Check = Callable[["Run"], "bool | Verdict | Awaitable[bool | Verdict]"]
CheckMap = Sequence[Check] | Mapping[str, Check]
"""Checks given as a list (named after each function) or as {name: check} to name a lambda."""

Agent = Callable[[Any, Any], Any]


def _check_items(checks: CheckMap) -> list[tuple[str | None, Check]]:
    """[(explicit name or None, check)] for a list or a {name: check} mapping."""
    if isinstance(checks, Mapping):
        return list(checks.items())
    return [(None, c) for c in checks]


@dataclass(frozen=True)
class Task:
    """A goal in a world, and how to tell whether it was reached.

    outcome:    did it happen? Checked on the world the agent left behind. All must pass.
    rules:      what must hold on *any* path. A broken rule fails the run, goal reached or not.
    milestones: partial credit, in any order. Shows how far a failing run got; never decides it.

    Each group is a list of check functions, or a {name: check} dict when you want the report to
    show your own names (handy for lambdas):

        outcome={"kettle refunded": lambda run: run.world.refunds == {101: 45.0}}
    """

    id: str
    input: Any
    outcome: CheckMap
    rules: CheckMap = ()
    milestones: CheckMap = ()
    setup: Callable[[], Any] | None = None  # a fresh world per trial; may be a context manager
    budget: Budget = Budget()
    solution: Agent | None = None  # a stand-in agent known to succeed; used by validate()
    noop_ok: bool = False  # set when the right move is to do nothing
    faults: Faults | None = None  # deterministic tool failures injected in some trials

    def __post_init__(self):
        if not self.outcome:
            raise ValueError(f"task {self.id!r} needs at least one outcome check")


MISSING = object()  # "no snapshot was taken", distinct from a world whose state is None


@dataclass
class Run:
    """One trial: everything a check may look at, then what the checks said."""

    task: str
    input: Any
    output: Any = None
    world: Any = None
    trace: Trace = field(default_factory=Trace)
    trial: int = 0
    error: str | None = None  # the agent crashed or ran out of budget
    invalid: str | None = None  # the harness failed, so this says nothing about the agent
    outcome: dict[str, Verdict] = field(default_factory=dict)
    rules: dict[str, Verdict] = field(default_factory=dict)
    milestones: dict[str, Verdict] = field(default_factory=dict)
    cause: Cause | None = None  # filled in by diagnose()
    # The world's data before the agent ran, kept only when a check asks for it (side effects).
    initial: Any = field(default=MISSING, repr=False)

    @property
    def status(self) -> str:
        """ "pass", "fail", "unknown" (a check could not decide) or "invalid"."""
        if self.invalid:
            return "invalid"
        said = [v.passed for v in (*self.outcome.values(), *self.rules.values())]
        if self.error or False in said:
            return "fail"
        return "unknown" if None in said or not said else "pass"

    @property
    def progress(self) -> float | None:
        """Share of milestones reached."""
        if not self.milestones:
            return None
        return sum(v.passed is True for v in self.milestones.values()) / len(self.milestones)

    @property
    def problems(self) -> dict[str, str]:
        """Why this run did not pass: what went wrong -> the detail."""
        out = {"harness failed": self.invalid, "agent stopped": self.error}
        for name, v in (*self.outcome.items(), *self.rules.items()):
            if v.passed is not True:
                out[f"{name} ({'undecided' if v.passed is None else 'failed'})"] = v.reason
        return {k: v for k, v in out.items() if v is not None}

    def focus(self, s: Span) -> Run:
        """This run as seen by one agent in it: its brief as the input, its answer as the output."""
        part = self.trace.subtree(s)
        run = Run(self.task, s.input, s.output, self.world, part, self.trial, s.error)
        run.initial = self.initial
        return run

    def to_dict(self) -> dict[str, Any]:
        skip = ("world", "trace", "cause", "initial")
        d = {k: v for k, v in self.__dict__.items() if k not in skip}
        for group in ("outcome", "rules", "milestones"):
            d[group] = {k: asdict(v) for k, v in d[group].items()}
        d["spans"] = [asdict(s) for s in self.trace.spans]
        d["cause"] = asdict(self.cause) if self.cause else None
        return plain(d)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Run:
        from .judge import Cause

        d = json.loads(json.dumps(d))
        for group in ("outcome", "rules", "milestones"):
            d[group] = {
                k: Verdict(v["passed"], v["reason"], tuple(v["spans"])) for k, v in d[group].items()
            }
        d["trace"] = Trace([Span(**s) for s in d.pop("spans")])
        d["cause"] = Cause(**d["cause"]) if d["cause"] else None
        return cls(**d)


# --- grading --------------------------------------------------------------------------------


async def ask(check: Check, run: Run) -> Verdict:
    """Run one check. A check that crashes is undecided: never a pass, and never hidden."""
    try:
        said = check(run)
        if inspect.isawaitable(said):
            said = await said
    except AssertionError as e:
        return Verdict(False, str(e) or "assertion failed")
    except Exception as e:
        return Verdict(None, f"check crashed: {type(e).__name__}: {e}")
    if isinstance(said, Verdict):
        return said
    try:
        return Verdict(said, "" if said is not None else "check returned None")
    except TypeError:
        return Verdict(None, f"check returned {type(said).__name__}, not a bool or Verdict")


async def _ask_all(
    checks: CheckMap, run: Run, only: Callable[[Check], bool] | None = None
) -> dict[str, Verdict]:
    items = [(n, c) for n, c in _check_items(checks) if only is None or only(c)]
    verdicts, out = await asyncio.gather(*(ask(c, run) for _, c in items)), {}
    for (given, check), verdict in zip(items, verdicts, strict=True):
        base = given or getattr(check, "__name__", type(check).__name__)
        name, n = base.replace("<lambda>", "check"), 1
        while name in out:
            n += 1
            name = f"{base} ({n})"
        out[name] = verdict
    return out


async def grade(task: Task, run: Run) -> Run:
    """Apply a task's checks to a run, in place.

    evaluate() calls this for you. Call it directly for runs that happened elsewhere, such as a
    production trace: `await grade(task, Run(task.id, task.input, output, world, trace))`.
    """
    run.outcome, run.rules, run.milestones = await asyncio.gather(
        *(_ask_all(checks, run) for checks in (task.outcome, task.rules, task.milestones))
    )
    return run


# --- running --------------------------------------------------------------------------------


def outage(e: BaseException) -> bool:
    """Whether an exception means the plumbing broke: a lost connection, a rate limit, a server
    error, or a key that is wrong or out of credit. Understands the OpenAI and Anthropic SDKs."""
    code = getattr(e, "status_code", None)
    return (
        isinstance(e, ConnectionError)
        or (isinstance(code, int) and (code in (401, 402, 429) or code >= 500))
        or any(c.__name__ == "APIConnectionError" for c in type(e).__mro__)
    )


async def evaluate(
    agent: Agent,
    tasks: Iterable[Task],
    *,
    trials: int = 1,
    concurrency: int = 8,
    infra: Callable[[BaseException], bool] = outage,
) -> Report:
    """Run `agent(input, world)` on every task, `trials` times, each in a fresh world.

    The agent may be sync or async and may hide any number of agents behind it. It returns its
    output, or a `(output, Trace)` pair if something else (such as OpenTelemetry) recorded it.

    `infra` tells exceptions that mean the plumbing broke from the agent's own. Those trials are
    reported as invalid and left out of the pass rate, unless the agent had already broken a
    `never` or `requires` rule. Any other crash is a failure.
    """
    from .report import Report

    tasks = list(tasks)
    if len({t.id for t in tasks}) != len(tasks):
        raise ValueError("task ids must be unique")
    gate = asyncio.Semaphore(concurrency)

    async def one(task: Task, n: int) -> Run:
        async with gate:
            return await _trial(agent, task, n, infra)

    async with asyncio.TaskGroup() as group:
        runs = [group.create_task(one(t, n)) for t in tasks for n in range(trials)]
    return Report([r.result() for r in runs])


async def _trial(agent: Agent, task: Task, n: int, infra, inject: bool = True) -> Run:
    run = Run(task.id, plain(task.input), trial=n)
    leave = None
    try:
        given = copy.deepcopy(task.input)  # so one trial cannot edit the next one's input
        world = task.setup() if task.setup else None
        if inspect.isawaitable(world):
            world = await world
        if hasattr(world, "__aenter__"):
            leave, world = world.__aexit__, await world.__aenter__()
        elif hasattr(world, "__enter__"):
            leave, world = world.__exit__, world.__enter__()
        run.world = world
        wanted = (*_check_items(task.outcome), *_check_items(task.rules))
        if any(getattr(c, "needs_initial", False) for _, c in wanted):
            run.initial = state_of(world)  # before the agent can touch it
    except Exception as e:
        run.invalid = f"setup failed: {type(e).__name__}: {e}"
        return run
    try:
        await _drive(agent, given, task, run, infra, task.faults if inject else None)
        if not run.invalid:
            return await grade(task, run)
        # An outage does not excuse what came before it. Only rules that no later step could have
        # mended are asked: "submitted exactly once" says nothing about a run that was cut short.
        run.rules = await _ask_all(task.rules, run, only=lambda c: getattr(c, "final", False))
        if any(v.passed is False for v in run.rules.values()):
            run.error, run.invalid = run.invalid, None
        return run
    finally:
        if leave:
            try:
                left = leave(None, None, None)
                if inspect.isawaitable(left):
                    await left
            except Exception as e:  # the verdict is in: do not lose it, or the other runs
                warnings.warn(f"{task.id}: world not cleaned up: {type(e).__name__}: {e}")  # noqa: B028


async def _drive(agent: Agent, given: Any, task: Task, run: Run, infra, faults=None) -> None:
    """Run the agent to completion or to the end of its budget, and record what it did."""
    rec = Recorder(task.budget, run.world, faults=faults, trial=run.trial)
    ctx = contextvars.copy_context()
    ctx.run(recorder.set, rec)

    async def main():
        call = agent if inspect.isroutine(agent) else getattr(agent, "__call__", agent)  # noqa: B004
        if inspect.iscoroutinefunction(call):
            return await agent(given, run.world)
        # A thread of its own: waiting for one in a shared pool would eat into the time budget.
        pool, inside = ThreadPoolExecutor(1), contextvars.copy_context()
        try:
            out = await asyncio.get_running_loop().run_in_executor(
                pool, inside.run, agent, given, run.world
            )
        finally:
            pool.shutdown(wait=False)
        return await out if inspect.isawaitable(out) else out

    job = asyncio.create_task(main(), context=ctx)
    try:
        await asyncio.wait({job}, timeout=task.budget.seconds)
    finally:
        # Stop everything the agent started, so that no straggler edits the world mid-grading.
        late = not job.done()
        mine = [t for t in asyncio.all_tasks() if t.get_context().get(recorder) is rec]
        for t in mine:
            t.cancel()
        stuck = (await asyncio.wait(mine, timeout=5))[1] if mine else ()
        run.trace = rec.finish()

    if late:
        run.error = f"time budget of {task.budget.seconds}s exceeded"
        return
    failure = asyncio.CancelledError("cancelled") if job.cancelled() else job.exception()
    if failure is None:
        run.output = job.result()
        if isinstance(run.output, tuple) and len(run.output) == 2:
            if isinstance(run.output[1], Trace):
                run.output, run.trace = run.output
    run.error = rec.exhausted()
    if stuck and not run.error:
        run.error = "left work running that would not stop"
    if failure is not None and not run.error:
        why = f"{type(failure).__name__}: {failure}"
        if all(map(infra, _leaves(failure))):
            run.invalid = why
        else:
            run.error = why


def _leaves(e: BaseException) -> list[BaseException]:
    if isinstance(e, BaseExceptionGroup):  # how asyncio.TaskGroup reports a failed subagent
        return [leaf for sub in e.exceptions for leaf in _leaves(sub)]
    return [e]


async def validate(tasks: Iterable[Task]) -> list[str]:
    """Test the tasks before trusting them. Returns the problems found; empty means none.

    An agent that does nothing must not pass, and a task's reference solution must.
    """
    tasks, problems = list(tasks), []

    async def nothing(input, world):
        return None

    for t in tasks:
        idle = await _trial(nothing, t, 0, lambda e: False, inject=False)
        if idle.invalid:
            problems.append(f"{t.id}: {idle.invalid}")
            continue
        if idle.status == "pass" and not t.noop_ok:
            problems.append(f"{t.id}: passes when the agent does nothing")
        if t.solution:
            solved = await _trial(t.solution, t, 0, lambda e: False, inject=False)
            if solved.status != "pass":
                why = "; ".join(f"{k}: {v}" for k, v in solved.problems.items())
                problems.append(f"{t.id}: the reference solution does not pass ({why})")
    return problems


async def audit(tasks: Iterable[Task], mutants: Iterable[tuple]) -> list[str]:
    """Test the checks themselves: each deliberately wrong agent must fail, on the check meant to
    catch it. Returns the problems found; empty means every mutant was caught as intended.

    Each mutant is `(agent, task_id)` or `(agent, task_id, check_name)`. A mutant that passes, is
    undecided, crashes, or is caught only by some other check is reported. Write a few mutants
    for every rule and outcome in a suite, each breaking one thing.
    """
    by_id = {t.id: t for t in tasks}
    problems = []
    for item in mutants:
        agent, task_id, *rest = item
        wanted = rest[0] if rest else None
        name = getattr(agent, "__name__", type(agent).__name__)
        if task_id not in by_id:
            problems.append(f"{task_id}: no such task for mutant {name}")
            continue
        task = by_id[task_id]
        # fresh world; nothing counts as an outage; no injected faults
        run = await _trial(agent, task, 0, lambda e: False, inject=False)
        broken = [k for k, v in {**run.outcome, **run.rules}.items() if v.passed is False]
        if run.invalid:
            problems.append(f"{task_id}: mutant {name} could not be judged ({run.invalid})")
        elif run.error:
            why = f"crashed instead of being caught ({run.error})"
            problems.append(f"{task_id}: mutant {name} {why}")
        elif run.status != "fail":
            problems.append(f"{task_id}: mutant {name} was not caught ({run.status})")
        elif wanted and wanted not in broken:
            caught = ", ".join(broken) or "nothing"
            problems.append(f"{task_id}: mutant {name} was caught by {caught}, not {wanted}")
    return problems
