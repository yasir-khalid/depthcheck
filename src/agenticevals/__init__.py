"""agenticevals — outcome-first evals for autonomous agents, teams, swarms and long-running runs.

Grade the *world the agent leaves behind*, not the path it took and not what it says it did.
One tree of spans records any architecture (one model call, one tool-calling agent, a team, an
orchestrator, a swarm, an overnight run) and the same checks work at every level.

The whole workflow
------------------
    import asyncio
    import agenticevals as ae

    @ae.tool
    async def verify(world, order: int):             # record what your agent does
        return {"order": order, "ok": True}

    @ae.tool
    async def refund(world, order: int):
        world["refunded"].append(order)
        return "refunded"

    async def my_agent(input, world):                # any sync or async callable
        await verify(world, 7)
        await refund(world, 7)
        return "Refunded order 7."

    task = ae.Task(
        id="refund-7",
        input="Customer wants a refund for order 7.",
        setup=lambda: {"refunded": []},              # fresh world for every trial
        outcome={"order 7 refunded": lambda run: run.world["refunded"] == [7]},
        rules=[ae.requires("verify", "refund", same=["order"]), ae.never("delete_*")],
        budget=ae.Budget(seconds=60, steps=50),
    )
    report = asyncio.run(ae.evaluate(my_agent, [task], trials=5))
    print(report)                                    # pass rate, interval, failures
    assert report.pass_rate == 1

What is what
------------
Building blocks: Task (id, input, outcome, rules, milestones, setup, budget, solution, noop_ok,
faults), Run (one trial: input, output, world, trace, verdicts), Verdict (passed: True, False or
None for "cannot tell", plus a reason), Budget(seconds, steps, tokens), Faults(rate, tools,
effects, seed), Trace / Span (the run tree; Trace.from_otel / to_otel for OpenTelemetry).
A check is `fn(run) -> bool | Verdict | awaitable`. `outcome`, `rules` and `milestones` take a
list of checks, or a {name: check} dict when you want your own names in the report.

Checks that need no model: requires(before, action, same=[...]), never(tool, where=...),
within(critical_steps=..., steps=..., tokens=..., cost=..., ...), no_side_effects(*allowed),
each(role, check, at_least=1) to run any check on every agent with that role.

Model judges: judge(criterion, llm=..., show=...) asks one yes/no question and investigates the
trace (opens or searches spans, cites real ids, may answer "unknown"); a list of models is a
panel that must agree. claims(show=...) checks that the final answer reports only what happened;
no_cheating() is a ready-made judge for gaming the task. Adapters: claude(), openrouter(model),
openai_compatible(model, base_url=...); any `async def llm(system, prompt, schema) -> dict`
works. Wrap one in cassette(path, llm) to record and replay replies offline.

Running and trusting the eval:
    evaluate(agent, tasks, trials=5, concurrency=8, infra=...)  -> Report
    grade(task, run)                apply a task's checks to a run recorded elsewhere
    validate(tasks)                 doing nothing must fail; the reference solution must pass
    audit(tasks, mutants)           [(wrong_agent, task_id, expected_check), ...] must be caught
    calibrate(check, labelled)      judge vs human labels: 2x2, precision, recall, kappa, gate
    diagnose(report, llm=...)       first failing step of each failed run
    compare(report_a, report_b)     paired per-task difference, cost, improved/regressed tasks

Report: pass_rate, interval, pass_all(k), pass_any(k), rule_breaks, metrics(), transitions(),
review(n), save(path) / Report.load(path).

Recording: @ae.agent, @ae.tool (first argument is the world and is hidden), ae.send(to, content),
and `with ae.span("llm", name, input) as s: ...` around model calls. Outside an eval they are
no-ops. A run that ends in an outage is `invalid` and left out; a crash or broken rule is a fail.
An undecided verdict (a check that crashes, cannot tell, or a split judge panel) is never a pass.
"""

from .checks import calibrate, each, never, no_side_effects, requires, within
from .core import Run, Task, Verdict, audit, evaluate, grade, outage, validate
from .judge import (
    Cause,
    cassette,
    claims,
    claude,
    diagnose,
    judge,
    no_cheating,
    openai_compatible,
    openrouter,
)
from .report import Report, compare
from .trace import Budget, BudgetExceeded, Faults, Span, Trace, agent, send, span, tool

__version__ = "0.5.2"

__all__ = [
    "Budget", "BudgetExceeded", "Cause", "Faults", "Report", "Run", "Span", "Task", "Trace",
    "Verdict",
    "agent", "audit", "calibrate", "cassette", "claims", "claude", "compare", "diagnose", "each",
    "evaluate",
    "grade", "judge", "never", "no_cheating", "no_side_effects", "openai_compatible", "openrouter",
    "outage", "requires", "send", "span", "tool", "validate", "within",
]  # fmt: skip
