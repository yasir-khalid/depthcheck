# Cookbook

One runnable file per kind of agent, from the simplest to the most complex. Each runs offline in
a few seconds (`uv run python cookbook/01_single_call.py`), with scripted stand-ins for the model, and
each is tested in CI, so the numbers printed are the numbers you get.

The point of every file is the *checking*, not the agent. Each one ends with the sound tasks, the
deliberately wrong agents that must be caught, and the report.

| # | File | Kind of agent | What it shows | The lesson |
|---|---|---|---|---|
| 1 | [01_single_call.py](01_single_call.py) | One model call, no tools | `outcome` on `run.output`, `trials`, `pass_any`/`pass_all`, a `judge` for free text | A flaky case shows up as any-of-3 = 100% but all-of-3 = 91% |
| 2 | [02_tool_agent.py](02_tool_agent.py) | One tool-calling agent | `requires`, `never`, `no_side_effects`, `noop_ok`, a scripted "truthful reply" check, mutants | The goal can be reached and the run still fail: wrong order of steps, an extra write, a false "Done" |
| 3 | [03_agent_team.py](03_agent_team.py) | Lead + researchers | `each("researcher", check)`, `at_least=3`, a whole-run `requires` across agents, milestones | A lead that guesses without reading passes the brief text and fails the evidence check; a solo lead is *undecided*, not passed |
| 4 | [04_orchestration.py](04_orchestration.py) | Triage lead + specialist desks + risk | Checks on the orchestrator itself (`each("lead", ...)`), handoff order across agents, `within` duplicate limits | The work can be done by the right desks and still be wrong because the lead bypassed risk or wrote a vague brief |
| 5 | [05_swarm.py](05_swarm.py) | Six workers in one wave vs one agent | `critical_steps`, `compare(single, swarm)`, a guessing swarm | Same pass rate, 5× shorter critical path, same steps: the swarm bought time, not accuracy. The guessing swarm fails the rule *and* the world |
| 6 | [06_long_running.py](06_long_running.py) | Overnight autonomous casework | `Budget` (seconds, steps), `no_side_effects`, `never`, a `claims`-style reply check, `diagnose` + `transitions` | A runaway loop is stopped by the budget, not the agent; a rule break on a passing run is reported separately; the summary that overstates is caught |
| 7 | [07_multi_turn_user.py](07_multi_turn_user.py) | Chat agent + simulated user | A user simulator in-process, state across turns, turn-count and repeated-question milestones | The same outcome in 1 turn, 3 turns, or 4 with a repeated question: a "forgetful" agent still passes, and its milestones show the cost |
| 8 | [08_judges.py](08_judges.py) | Judged output, no world to read | `judge` with `show`, `calibrate` on labelled runs, a two-judge panel, `claims` | A judge that looks fine catches 3 of 4 bad runs; `calibrate` names the one it misses; a split panel is *undecided*, never a pass |

Every cookbook follows the same order: build the world and tasks, show `validate` passes (doing
nothing fails, the reference passes), show `audit` passes where there are mutants, then evaluate a
careful agent and the realistic wrong ones and read the report.

## What each level changes

- **More complex is more agents, not a different API.** A team, an orchestrator, a swarm and a
  long-running agent are all one tree of spans; the checks never ask which architecture it is.
- **What you add per level:** `each(role, check)` for teams; checks on the lead's briefs and
  handoffs for orchestrators; `compare` against one agent and critical-path metrics for swarms;
  budgets, side-effect snapshots and claim checks for long-running agents.
- **What stays the same:** grade the world, state rules up front, read traces by hand, and test
  the checks with deliberately wrong agents.

## Using a real model instead of the stand-ins

Each cookbook keeps the agent code obvious (a scripted policy) so the checks are the focus. To
try the same shape with a live model, replace the scripted loop with your model call inside a
`with ae.span("llm", ...)` block; `evals/harness.py` (`react`) is a short example of one with tool
calls. Judges take any OpenAI-compatible endpoint (`ae.openai_compatible`), OpenRouter
(`ae.openrouter`) or Claude (`ae.claude`).
