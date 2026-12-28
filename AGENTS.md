# AGENTS.md — guide for coding agents (and humans) working in this repo

`agenticevals` is a small, dependency-free Python library for **outcome-first evals of agents**:
one model call, a tool-calling agent, a team, an orchestrator, a swarm or a long-running run.
Grade the **world the agent leaves behind**, not a reference path. One tree of spans records any
architecture and the same checks work at every level. Read this file, then `docs/api.md`, then
the cookbook file closest to the agent you are evaluating.

## Where things are

| Path | What |
|---|---|
| `README.md` | Overview, quick start, results, limits |
| `docs/api.md` | One-page API reference with signatures, semantics and common mistakes |
| `docs/comparison.md` | Head-to-head with 20 evaluation/tracing libraries: what we took, what we refuse |
| `docs/synthesis.md`, `docs/notes/` | Research evidence behind the design |
| `examples/invoices.py` | Offline demo: one agent, a swarm, a corner-cutting swarm |
| `cookbook/README.md` | Eight runnable examples, from a single model call to an overnight agent |
| `src/agenticevals/` | The library: `core.py` (Task/Run/Verdict/evaluate/grade/validate/audit), `checks.py` (requires/never/within/no_side_effects/each/calibrate), `judge.py` (judge/claims/no_cheating/diagnose/adapters), `report.py` (Report/compare), `trace.py` (Span/Trace/Budget/Faults/agent/tool/span), `__main__.py` (`python -m agenticevals` prints the guide) |
| `tests/` | Offline tests, no API calls (`tests/test_cookbook.py` runs every cookbook as a script; `tests/test_evals.py` validates the live suites) |
| `evals/` | Live suites / labs with real models: see `evals/README.md` (optional, needs an API key) |

## How to build an eval (the 8 rules)

1. **Make the world.** `setup()` returns a fresh world object per trial (a dict, dataclass, or
   context manager). Tools are `@ae.tool` functions whose first argument is the world; agent
   functions are `@ae.agent` (or sync/async callables; the whole agent may be any callable).
2. **Name the outcome in world state.** `outcome` checks read `run.world` (or `run.output` for a
   single model call) and return `True`/`False`/`Verdict(passed, reason)`/`None` (undecided).
   Use a `{name: check}` dict so reports show your names, e.g.
   `outcome={"kettle refunded": lambda run: run.world.refunds == {101: 45.0}}`.
3. **Write rules only for "wrong on any path".** `ae.requires("verify", "refund", same=["order"])`,
   `ae.never("delete_*")`, `ae.within(critical_steps=40)`, `ae.no_side_effects("refunds")`. Never
   assert exact tool order, exact argument strings or a reference trajectory: bash-level agents
   solve the same task many ways. If the agent was not told and could not know, use a milestone.
4. **Use `each(role, check)` for multi-agent systems.** It runs any check on every agent whose
   name matches the glob, with its brief as `run.input`, its answer as `run.output` and its run as
   `run.subtree`. `at_least=3` insists the team formed; `at_least=0` makes a role optional.
   `requires`/`never` already apply across all agents in the run.
5. **Judges only for what code cannot decide.** `ae.judge("one property, stated as true of a good
   run", show=lambda run: run.world.x)`. One property per judge. The judge browses the trace
   (read spans, search, cite real ids) and may answer "unknown". `llm=[a, b]` is a unanimous
   panel (split → undecided). `ae.claims(show=...)` checks that the final reply reports only what
   happened. Calibrate judges before trusting them.
6. **Prove the eval with `validate` and `audit`.** Give every task a `solution` (a reference
   agent) and set `noop_ok=True` only for "do nothing" tasks. Write `(wrong_agent, task_id, check)`
   mutants for your checks. Both are offline, fast, and part of the test suite.
7. **Run `evaluate(agent, tasks, trials=5)`.** Read the report: pass rate with 95% interval,
   `pass_all(k)`/`pass_any(k)`, rule breaks. Every trial gets a fresh world and a `Budget`.
8. **Compare changes with `compare(a, b)`** (paired per task, plus cost and improved/regressed
   task lists). For reliability under tool failure attach `faults=ae.Faults(rate=..., tools=...)`.
   Use `diagnose(report)` + `report.transitions()` and `report.review(n)` to read failures.

For anything uncertain, run one of the cookbooks:
`01_single_call.py`, `02_tool_agent.py`, `03_agent_team.py`, `04_orchestration.py`,
`05_swarm.py`, `06_long_running.py`, `07_multi_turn_user.py`, `08_judges.py`.

## Minimal example

```python
import asyncio
import agenticevals as ae


@ae.tool
async def verify(world, order: int):
    return {"ok": True}


@ae.tool
async def refund(world, order: int):
    world["refunded"].append(order)
    return "refunded"


async def my_agent(input, world):
    await verify(world, 7)
    await refund(world, 7)
    return "Refunded order 7."


task = ae.Task(
    id="refund-7",
    input="Refund order 7.",
    setup=lambda: {"refunded": []},
    outcome={"order 7 refunded": lambda run: run.world["refunded"] == [7]},
    rules=[ae.requires("verify", "refund", same=["order"]), ae.never("delete_*")],
    budget=ae.Budget(seconds=60, steps=50),
)
report = asyncio.run(ae.evaluate(my_agent, [task], trials=5))
print(report)
```

## Common mistakes (do not make these)

- A check that reads `run.output` when the world state is available. The transcript lies; grade
  the world. Use `claims` only when nothing else can prove an action.
- A rule that fails good runs because the agent was never told (check your README limits; add
  the rule to the agent's instructions or make it a milestone).
- Undecorated tools: if it is not `@ae.tool` (or an explicit `with ae.span("tool", name, args)`
  block), `requires`/`never` cannot see it.
- Unnamed lambdas: they appear as `check`, `check (2)` in reports; use a dict.
- `each("worker", check)` passing with no workers (default `at_least=1` prevents, but pass 0 only
  on purpose). `each` on a role that never ran is undecided, never a pass.
- Assuming `no_side_effects()` sees files, databases or network state: it only compares the world
  object's data. Check files/remote state explicitly in an outcome check.
- Treating a judge as truth without `calibrate(check, [(run, human_passed), ...])` and reading
  `.ok` / `.problems` / `.disagreements`. Use `ae.cassette(path, llm)` to record/replay judges.
- Editing a task after seeing results and rerunning the same "test" set without saying so.

## Working on the library itself

- Core has **zero required dependencies** (`src/agenticevals/` imports only the standard library).
  Optional extras: `openai`, `claude`, `openrouter` (see `pyproject.toml`).
- Keep the public API small and readable: flat names in `agenticevals/__init__.py`, docstrings on
  every public symbol, no catalogue of metrics. Update `docs/api.md` when the API changes.
- Every behaviour needs an offline test (`tests/`), and every test must pass without API keys.
  Run: `uv run pytest -q`, `uv run ruff check .`, `uv run ruff format --check .`.
- Examples in cookbook are executed by `tests/test_cookbook.py`; keep expected output in sync.
- Version in `pyproject.toml` and `agenticevals.__version__` must match; add a `CHANGELOG.md`
  entry, commit, tag `vX.Y.Z`, push, and create a GitHub release with notes.
- Never commit API keys. Live evals read `OPENROUTER_API_KEY` or the local OpenCode credential.
