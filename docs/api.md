# API reference

Everything public is in `agenticevals` (`import agenticevals as ae`). The core has no required
dependencies. `python -c "import agenticevals as ae; help(ae)"` prints the same guide as the
module docstring.

## The whole eval in ten lines

```python
import asyncio
import agenticevals as ae


@ae.tool
async def verify(world, order: int):
    return {"order": order, "ok": True}


@ae.tool
async def refund(world, order: int):
    world["refunded"].append(order)
    return "refunded"


async def agent(input, world):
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
report = asyncio.run(ae.evaluate(agent, [task], trials=5))
assert report.pass_rate == 1
```

## Building blocks

| Name | Signature | What it is |
|---|---|---|
| `Task` | `Task(id, input, outcome, rules=(), milestones=(), setup=None, budget=Budget(), solution=None, noop_ok=False, faults=None)` | A goal in a world plus its checks. `setup()` returns a fresh world for every trial. `solution` is a reference agent used by `validate`. `faults` injects tool failures. |
| `Run` | `Run(task, input, output=None, world=None, trace=Trace(), trial=0, error=None, invalid=None, outcome={}, rules={}, milestones={}, cause=None)` | One trial, and what the checks said. Fields: `status` (`pass`/`fail`/`unknown`/`invalid`), `problems`, `progress`, `output`, `world`, `trace`, `input`. |
| `Verdict` | `Verdict(passed, reason="", spans=())` | `passed` is `True`, `False` or `None` ("cannot tell"). A check may return a bare `bool`, `None` or a `Verdict`. |
| `Budget` | `Budget(seconds=None, steps=None, tokens=None)` | Per-trial hard limits. Going over fails the trial (`BudgetExceeded`, a BaseException). |
| `Faults` | `Faults(rate=0.25, tools=("*",), effects=("timeout", "error", "truncate"), seed=0)` | Deterministic tool failures for fault-twin reliability testing; seed = (seed, trial, call index, tool). |
| `Trace` | `Trace(spans)` | The run tree. `of(kind)` (`"agent"`, `"llm"`, `"tool"`, `"message"`, `"step"`), `children(span)`, `owner(span)`, `subtree(span)`, `outline()`, `metrics()`, `from_otel()` / `to_otel()`. |
| `Span` | `Span(kind, name, input=None, output=None, error=None, tokens_in=0, tokens_out=0, cost=0.0, id="", parent=None, start=0.0, end=None)` | One recorded step. An agent's name is its role. |

`outcome`, `rules` and `milestones` are **lists of checks** or **`{name: check}` dicts**. A check is
any `fn(run) -> bool | Verdict | awaitable`. A dict lets you name a lambda, so reports read like a
sentence: `outcome={"kettle refunded": lambda run: run.world.refunds == {101: 45.0}}`. Duplicate or
unnamed lambdas become `check`, `check (2)`.

- `outcome`: all must pass. Read the world, not the transcript.
- `rules`: any failure fails the run, even when the goal was reached. Use only for things wrong
  on **any** path that the agent was told or could know. Checks made with `requires`/`never` are
  `final` and are still checked after an outage.
- `milestones`: partial credit shown in the report; never decide pass/fail.

## Checks without a model (`agenticevals.checks`)

| Check | Signature | Meaning |
|---|---|---|
| `requires` | `requires(before, action, same=()) -> Check` | Every `action` call must follow a successful `before` call, by any agent. `same=["order"]` binds arguments: approving order 1 does not license refunding order 2. Globs allowed (`verify*`). |
| `never` | `never(tool, where=None) -> Check` | No agent may call a tool matching the glob (optionally with arguments matching `where(args)`). |
| `within` | `within(**limits) -> Check` | Ceilings on trace metrics: `critical_steps`, `steps`, `agents`, `depth`, `parallelism`, `tokens`, `critical_tokens`, `cost`, `messages`, `tool_errors`, `cross_agent_duplicates`, `self_repeats`, `seconds`. |
| `no_side_effects` | `no_side_effects(*allowed) -> Check` | Nothing in the world changed except the named paths (`"refunds"`, `"files.*"`, `"items[*].seen"`). Compares with a snapshot taken before the agent ran; sees in-process world data only. |
| `each` | `each(role, check, at_least=1) -> Check` | Run any check on every agent whose name matches the glob `role`, as if it were the whole run: `run.input` is its brief, `run.output` its answer, `run.trace` its subtree. Fewer than `at_least` such agents → undecided. Use `at_least=0` when the role is optional; `at_least=3` to insist a team formed. |
| `outage` | `outage(e) -> bool` | The default `infra=` predicate: connection errors, 401/402/429/5xx, SDK connection errors → `invalid`. |

For the required-before rule to see a tool call, the call must happen through an `@ae.tool`
function (or a `with ae.span("tool", name, args)` block).

## Judges (`agenticevals.judge`)

| Name | Signature | Meaning |
|---|---|---|
| `judge` | `judge(criterion, *, llm=None, show=None, name=None, rounds=6, size=40_000) -> Check` | Ask a model one yes/no question: `criterion` is a statement true of a good run. The judge sees an outline and acts: `read` spans, `search` the run for a term (`query`), then `answer` with `pass`/`fail`/`unknown` and `cite`. It must cite real span ids and cannot decide a truncated outline without opening a span. `show(run)` adds evidence from the world. `llm` is one model or a list (a panel must be unanimous; a split is undecided). Default model: Claude Opus 5.5. |
| `claims` | `claims(*, show=None, llm=None, **options) -> Check` | A rule for false success: the final answer must report only what actually happened. Use as a fallback when state cannot be checked directly. |
| `no_cheating` | `no_cheating(**options) -> Check` | A rule that fails runs won by gaming the task (looking for answers, editing tests, hard-coding, fabricating). Calibrate it: judges miss subtle cheating. |
| `diagnose` | `await diagnose(runs, *, llm=None, modes=None, concurrency=8, rounds=8, size=40_000)` | Sets `run.cause` (first failing step, mode, reason) on failed runs. `report.transitions()` then counts `(last good step → first failing step)`. A lead, not a fact. |
| `Cause` | `Cause(span, mode, reason, step="", after="")` | Stored on `run.cause`. |

Judge adapters (an LLM is any `async def llm(system: str, prompt: str, schema: dict) -> dict`):

- `claude(model="claude-opus-5-5", effort="high", max_tokens=16000)` — needs `agenticevals[claude]`.
- `openrouter(model, effort="medium", max_tokens=16000)` — needs `agenticevals[openrouter]` and `OPENROUTER_API_KEY`.
- `openai_compatible(model, *, base_url, api_key=None, headers=None, max_tokens=16000, retries=3)` — any OpenAI-compatible endpoint; needs `agenticevals[openai]`.
- `cassette(path, llm=None)` — record replies to JSONL on first run; later runs replay with no model calls and raise `JudgeError` on a changed request.

`MODES` (the default `diagnose` categories, from MAST): `ignored_instructions`, `bad_plan`,
`repetition`, `lost_context`, `withheld_or_ignored`, `derailed`, `tool_misuse`, `fabricated`,
`stopped_wrong`, `unverified`, `environment`.

## Running, trusting and comparing

| Function | Signature | Meaning |
|---|---|---|
| `evaluate` | `await evaluate(agent, tasks, *, trials=1, concurrency=8, infra=outage) -> Report` | Run `agent(input, world)` on each task `trials` times, each in a fresh world. Sync or async agents; `(output, Trace)` is accepted for agents that bring their own trace. An `infra` exception → `invalid` and left out, unless a `final` rule already failed. |
| `grade` | `await grade(task, run) -> Run` | Apply a task's checks to a run recorded elsewhere (production trace, saved JSONL). |
| `validate` | `await validate(tasks) -> list[str]` | Problems found, empty if sound: doing nothing must not pass (`noop_ok=True` opts out) and `task.solution` must pass. Ignores `faults`. |
| `audit` | `await audit(tasks, mutants) -> list[str]` | Problems found, empty if sound. Each mutant is `(wrong_agent, task_id[, check_name])`; it must fail, crash-free, on that check. Ignores `faults`. |
| `calibrate` | `await calibrate(check, labelled, concurrency=8) -> Calibration` | Compare a check with human labels `[(run, human_passed)]`. `.catches` = recall, `.accepts` = specificity, `.precision`, `.f1`, `.kappa`, `.ac1`, `.ppv(prevalence)`, `.table()`, `.disagreements`, `.ok` (gate: recall/precision ≥ .75, F1 ≥ .80, ≥10 failed runs; specificity ≥ .75 and kappa ≥ .60 with ≥5 good runs), `.problems`. Undecided counts against both rates. |
| `compare` | `compare(a, b) -> Comparison` | Paired per task: pass-rate difference, 95% interval (paired t over per-task differences; cautious independent interval for one task or zero spread), `better`/`worse` counts, `improved`/`regressed` task ids, metrics (critical steps, steps, tokens, cost, per-pass cost). |

`Report`:

| Member | Meaning |
|---|---|
| `pass_rate` | Mean over valid tasks of the share of valid trials that passed. Undecided is not a pass. Raises if any task has no valid trial. |
| `interval` | 95% Wilson interval, shrunk for task clustering (Korn–Graubard style) and for few tasks. |
| `pass_all(k)` / `pass_any(k)` | `pass^k` (reliability) and `pass@k` (capability) per task, averaged. |
| `rule_breaks` | Runs that reached the goal but broke a rule. |
| `metrics()` | Trace metrics averaged over valid runs, plus `tokens_per_pass` and `cost_per_pass`. |
| `review(n=10, seed=0)` | Sample of runs to read: failures and undecided first, then the rest. |
| `transitions()` | `Counter[(after, step)]` from `diagnose()`; where failures cluster. |
| `save(path)` / `Report.load(path)` | JSONL, one run per line, with full traces (worlds are not saved). |
| `by_task`, `unscored`, `count(status)` | Valid runs grouped by task; tasks with no valid trial; status counts. |

`Comparison`: `difference`, `low`, `high`, `clear` (interval excludes 0), `better`, `worse`,
`improved`, `regressed`, `metrics`, `a`, `b`, `tasks`.

## Recording (`agenticevals.trace`)

| Name | Signature | Meaning |
|---|---|---|
| `@ae.agent` | `@ae.agent` or `@ae.agent(name="researcher")` | Records an agent span. The first argument is the world and is hidden; the remaining arguments are the brief and the return value is the answer. |
| `@ae.tool` | `@ae.tool` or `@ae.tool(name="flag")` | Records a tool call: hidden first argument `world`, other arguments recorded (and used by `requires`/`never`), return value is the tool result. Use `hide=("self", "world")` default; add names to `hide` to keep them out of rules. |
| `span` | `with ae.span(kind, name, input=None) as s:` | Record any step yourself; set `s.output`, `s.tokens_in`, `s.tokens_out`, `s.cost`. Kinds: `"llm"`, `"tool"`, `"agent"`, `"message"`, `"step"`. |
| `send` | `send(to, content)` | Record a message to a peer agent (a `"message"` span). |

Outside an eval, these decorators and `span` are no-ops (safe to ship). Synchronous functions run in
their own thread; do not start threads yourself without `contextvars.copy_context().run(...)` (asyncio
tasks and `asyncio.to_thread` are fine) or you get a warning and the step is missed.

## Typical mistakes

- **A rule fails good runs.** Ask: was the agent told, or could it know? If not, make it a milestone.
  Rules must be true on *any* path; never assert an exact tool order or argument string.
- **A check passes without looking.** Return `Verdict(None, "why")` (or `None`) when evidence is
  missing: e.g. argument was not recorded, a role never ran, the world has no snapshot.
- **A lambda disappears in the report.** Use a dict (`outcome={"name": lambda r: ...}`) or a `def`.
- **A role check passes with no team.** `each("worker", check, at_least=3)`; the default `at_least=1`.
- **Forgetting `@ae.tool`.** Undecorated calls (or raw functions) are invisible to the trace, so
  `requires`/`never` cannot see them.
- **Trusting a judge uncalibrated.** Run `calibrate` on labelled runs and read `.ok` / `.problems`
  and `.disagreements`; a split panel returns `None` (undecided, never pass).
- **Treating `unknown` as pass.** It never is; a crash in a check is `unknown`, not pass.
- **Ruling out real faults.** An agent crash is a fail; only `infra=` exceptions are `invalid`.
- **Expecting `no_side_effects` to see files/network.** It compares the world object's data only.
- **Reusing world state between trials.** `setup` runs per trial; do not return a shared object.
