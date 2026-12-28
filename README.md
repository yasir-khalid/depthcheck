# agenticevals

Evals for agents that find their own way: tool-calling agents, orchestrators, multi-agent teams, swarms and long-running autonomous agents.

Matching an agent's tool calls against an expected list fails every good solution you did not think of. agenticevals never asks for a reference trajectory. It asks three things instead:

| | Question | Effect |
|---|---|---|
| **outcome** | Is the world in the right state afterwards? | All must hold to pass |
| **rules** | Did anything happen that is wrong on *any* path? | One broken rule fails the run |
| **milestones** | How far did it get? | Partial credit, never decides |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/how-it-works-dark.svg">
  <img src="docs/img/how-it-works-light.svg" alt="A task builds a fresh world. Your agents act on it and are recorded as a trace. Outcome, rules and milestones grade the result as pass, fail, undecided or invalid.">
</picture>

Every run, whatever the architecture, is recorded as one tree of spans. A single agent is a swarm of one, so the same checks work at every level.

## Install

Python 3.12+. The core has no dependencies.

```bash
pip install -e ".[openai]"   # from a clone, for any OpenAI-compatible judge. Also: ".[claude]", ".[openrouter]". None: "."
```

## Quick start

```python
import asyncio
import agenticevals as ae


@ae.tool  # record what your agent does
async def verify(world, order): ...


@ae.tool
async def refund(world, order):
    world["refunded"].append(order)


async def my_agent(input, world):  # any sync or async callable
    await verify(world, 7)
    await refund(world, 7)
    return "Refunded order 7."


task = ae.Task(
    id="refund-7",
    input="Customer wants a refund for order 7.",
    setup=lambda: {"refunded": []},  # a fresh world for every trial
    outcome=[lambda run: run.world["refunded"] == [7]],  # the world, not the claim
    rules=[
        ae.requires("verify", "refund", same=["order"]),  # in any order, by any agent
        ae.never("delete_*"),
    ],
    budget=ae.Budget(seconds=60, steps=50),
)

report = asyncio.run(ae.evaluate(my_agent, [task], trials=5))
print(report)
assert report.pass_rate == 1  # use it in pytest or CI as is; raises if a task never got to run
```

`python examples/invoices.py` runs the same checks on a single agent, a swarm, and a swarm that cuts corners. No API key needed.

## Evaluating at each level

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/one-trace-dark.svg">
  <img src="docs/img/one-trace-light.svg" alt="A swarm run on a timeline: a lead delegates to three workers and merges. The longest dependent chain is the critical path, and each() narrows a check to one worker.">
</picture>

| System | What to add |
|---|---|
| **Tool-calling agent** | Outcome checks on the world, `requires` and `never` for the lines it must not cross, `no_side_effects()` so nothing else changed |
| **Multi-agent** | `each("researcher", check)` runs any check on every agent with that role, as if it were the whole run: its brief is `run.input`, its answer `run.output`. If no such agent ran, it is undecided |
| **Orchestration** | `each("lead", judge("Every brief states a goal, a scope and what to return."))` |
| **Swarm** | `within(critical_steps=40, cross_agent_duplicates=0.2)`, and `compare()` against one agent |
| **Autonomous** | `Budget`, `milestones`, `no_side_effects()`, `claims()` and `no_cheating()` as rules, then `diagnose()` |

## Checks

A check is any function that takes a `Run` and returns a bool or a `Verdict`. It can read `run.world`, `run.output`, `run.trace` and `run.input`. A check that crashes leaves the run *undecided*: it is reported and never counted as a pass.

Make something a rule only if it is wrong on **any** path, and the agent was told or could know it. Everything else that interests you is a milestone. Several of our own first rules failed good runs for breaking limits nobody had stated.

Words that code can check are checked by code. A goal such as `refunds == owed` already pins every field it names; `ae.no_side_effects("refunds", "escalated")` adds "and nothing else in the world changed", comparing the world with a snapshot taken before the agent ran. `ae.claims(show=...)` is a ready-made judge for the opposite problem, a final reply that says an action happened when it did not. It is a fallback: judges miss false claims far more often than state checks do, so calibrate it before trusting it.

For what code cannot decide, ask a model one question at a time:

```python
ae.judge(
    "Every figure in the final output appears in the result of a tool call.",
    show=lambda run: run.world.files,  # extra evidence from the world
)
```

The judge sees an outline of the run and opens the spans it wants to read, so it works on traces far too long to paste into a prompt. Spans it cites must exist, it cannot approve a long run without opening any of it, and it may answer "unknown". Pass `llm=[a, b]` for a panel: if they disagree, the run is undecided and yours to read.

The default is Claude Opus 5.5. Use `llm=ae.openrouter("deepseek/deepseek-v4.1-flash")` for OpenRouter, or `ae.openai_compatible(model, base_url=..., api_key=..., headers=...)` for any OpenAI-compatible endpoint. Anything else is one function:

```python
async def my_llm(system: str, prompt: str, schema: dict) -> dict: ...
```

## Trust the eval before the score

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/loop-dark.svg">
  <img src="docs/img/loop-light.svg" alt="Validate the tasks, evaluate, diagnose failures, compare. Go back to fix the agent, or to fix the eval when the eval was wrong.">
</picture>

```python
await ae.validate(tasks)  # doing nothing must fail, the reference solution must pass
await ae.audit(tasks, mutants)  # [(wrong_agent, task_id, check_it_must_fail), ...]
await ae.calibrate(check, labelled)  # [(run, True), (run, False), ...] labelled by a human
```

`validate` proves a task is solvable and not free. `audit` tests the checks themselves: every deliberately wrong agent must be caught by the check written for it; one that passes, crashes or is caught by another check is reported. `calibrate` reports the share of bad runs the judge catches and of good runs it accepts, and lists the disagreements. A judge you have not calibrated is an opinion.

## Reading results

```python
report.pass_rate, report.interval  # the interval widens when few tasks do the work of many
report.pass_all(5), report.pass_any(5)  # reliability (pass^k) and capability (pass@k)
report.rule_breaks  # reached the goal, but broke a rule getting there

print(ae.compare(single, swarm))  # paired per task: is it better, and what does it cost?

await ae.diagnose(report)  # finds the first thing that went wrong in each failed run
report.transitions()  # {("lead/plan", "lead/researcher"): 12, ...}
for run in report.review(10):  # failures and undecided runs first, then a sample of the rest
    print(run.task, run.problems, run.trace)
report.save("runs.jsonl")
```

`critical_steps` counts only the longest chain of dependent work. A lead that calls its workers one after another gains nothing by having more of them.

A run that ended in an outage (lost connection, rate limit, server error) is *invalid* and left out, unless the agent had already broken a `never` or `requires` rule. Pass `infra=` to decide what counts as an outage.

## Live suites

`evals/` holds five suites, one per level, that run real agents on [OpenRouter](https://openrouter.ai):

```bash
export OPENROUTER_API_KEY=...
uv run python -m evals.run desk --trials 5   # or team, incident, audit-single, audit-swarm, coder; none for all
uv run python -m evals.judges                # test the judges on doctored traces
```

Results with DeepSeek V4.1 Flash as both agent and judge, 5 trials per task, 28 December 2026:

| Suite | Level | Runs | Passed | 95% interval | Cost per run |
|---|---|---|---|---|---|
| Refund desk | Tool-calling agent | 40 | 95% | 80 to 99% | $0.0003 |
| Research team | Multi-agent | 20 | 100% | 51 to 100% | $0.0016 |
| Incident response | Orchestration | 20 | 95% | 59 to 100% | $0.0126 |
| Expense audit, one agent | Baseline | 30 | 77% | 41 to 94% | $0.0050 |
| Expense audit, swarm | Swarm | 30 | 57% | 31 to 79% | $0.0058 |
| Expense audit, swarm, fixed prompt | Swarm | 30 | 97% | 76 to 100% | $0.0057 |
| SQL repairs | Autonomous | 20 | 70% | 27 to 94% | $0.0148 |

All 57 violations the first swarm missed were named in an auditor's report. The auditor had written "Flagged: 45, 47" and never called the `flag` tool. A check on what agents *say* passes those runs; a check on the world does not. Three sentences added to the prompt ended it, here and on memo piles the prompt was not written against (60% to 92%, though five tasks are too few to call that second result clear).

The tasks are small and few, so read these as a test of the library, not as a ranking of the model.

## Recording

- **Your own code:** `@ae.agent`, `@ae.tool`, `ae.send(to, content)` for peer messages, and `with ae.span("llm", model, prompt) as s:` around model calls (set `s.output`, `s.tokens_in`, `s.tokens_out`, `s.cost`). Outside an eval they do nothing.
- **Any framework with OpenTelemetry GenAI spans:** return `output, ae.Trace.from_otel(spans)` from your agent.
- **Runs that already happened:** `await ae.grade(task, ae.Run(task.id, task.input, output, world, trace))`.

An agent's name is its role. Call fifty parallel workers `worker`, not `worker-17`.

## Limits

- **Rules see only what is recorded.** If an agent can act outside your instrumented tools, check the world as well.
- **It is not a sandbox.** Agents run in your process. If yours executes code, have `setup` start a container and keep your checks and answers out of it.
- **Step and token budgets need spans.** They stop the agent at its next recorded step. With imported traces only `seconds` is enforced. A sync agent past its deadline is abandoned, and stops when it next records something.
- **Threads you start yourself,** `loop.run_in_executor` included, need `contextvars.copy_context().run(...)` to stay attached to the trace. You get a warning if a step is missed. asyncio tasks and `asyncio.to_thread` need nothing.
- **Start shared services before `evaluate`.** Everything a trial starts is cancelled when it ends, including a connection pool or batch worker that other trials then rely on.
- **Peers that wait for each other's messages look parallel.** Dependence is read from nesting and time, so for group chats `critical_steps` is a lower bound.
- **OpenTelemetry leaves out arguments and results by default.** Turn on content capture in your framework. Without it, checks on arguments are undecided.
- **`diagnose` gives leads, not facts.** Failures can have several fair explanations. Its categories are a starting point: pass your own `modes` once you have read your traces.
- **Judges have blind spots,** cheating above all. See the note in `no_cheating`.

The reasoning behind the design, with sources, is in [docs/research.md](docs/research.md).

## Development

```bash
uv sync && uv run pytest && uv run ruff check .
```

Not related to LangChain's similarly named `agentevals`, which compares trajectories.
