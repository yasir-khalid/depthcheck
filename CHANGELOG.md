# Changelog

## v0.2.0 — 28 December 2026

Trust the score, and fix the environment.

### Added

- `ae.audit(tasks, mutants)`: test the checks with deliberately wrong agents. Each mutant must fail
  on the check written to catch it; one that passes, crashes or is caught elsewhere is reported.
  All 27 mutants across the seven suite task sets are caught by their intended checks.
- `ae.no_side_effects(*allowed)`: a frame condition. Compares the world's data with a snapshot
  taken before the agent ran and fails on changes outside the named glob paths
  (`refunds`, `files.*`, `items[*].seen`). Worlds are snapshotted only when a check asks.
- `ae.claims(show=..., llm=...)`: a judge for false success — final answers that claim actions
  that never happened. A fallback where code cannot inspect the state; calibrate it.
- `Report.review(n)`: a seeded sample of runs to read by hand, failures and undecided first.
- `ae.openai_compatible(...)`: any OpenAI-compatible endpoint as a judge (OpenAI, DeepSeek, vLLM, a
  gateway). New `[openai]` extra.
- OpenCode Go backend for the live harness (`EVAL_BACKEND=opencode`, `evals/opencode_go.py`), so
  suites can run on an OpenCode subscription instead of OpenRouter.
- An editable-verdict audit suite (`evals/audit.py`: `set_verdict`, `submit_audit`, `finish_gate`)
  and a `cannot_complete(reason, evidence)` exit tool in the coder suite (`evals/coder.py`).
- `evals/claims_test.py`: calibrates the claims judge against deterministic labels on real runs.
- Docs: `docs/synthesis.md` (literature synthesis), `docs/notes/` (five scout notes and a review
  of v0.2), and experiment results in the README.

### Changed

- `compare()` is now paired on shared tasks (t-interval over per-task differences, falling back to
  the independent interval for one task or zero spread) and counts tasks better and worse.
- A finish gate in `evals/harness.py` sends an agent back when the world is not complete enough to
  hand over; rejected answers are kept in the trace.
- Coder suite trials are capped at 10 minutes; the task definition is unchanged otherwise.

### Fixed

- `no_side_effects` glob handling for `[*]` indices, `__slots__` worlds, newly created subtrees,
  `None` worlds and integer-vs-string dict keys.
- Zero-width paired intervals no longer report certainty when tasks show no spread.
- `Report.review(-1)` clamps to no runs.

### Experiments (DeepSeek V4.1 Flash on OpenCode Go, 5 trials per task)

- Expense audit, one agent: 63% → 100% with editable verdicts and submission (+37, 95% interval
  +1 to +73). Swarm: 70% → 100% (+30, interval −7 to +67). The finish gate never had to fire.
- Once the environment was fixed the swarm bought no accuracy over one agent, a 5.6× shorter
  critical path, and 1.4× the cost per run.
- SQL repairs with a contradictory test: 1 of 5 passed without an exit tool; 4 of 5 stored (5 of 5
  re-judged) with `cannot_complete`; eight times cheaper.
- `claims` judge: 11 of 11 blatant false claims caught, 23 of 24 honest runs accepted.

## v0.1.0 — 28 December 2026

First public release: outcome-first evals for agents that find their own way.

- One trace tree for every architecture: a single agent, a multi-agent team, an orchestrator, a
  swarm or a long-running autonomous agent.
- Tasks grade the world (`outcome`), the lines that must hold on any path (`rules`), and progress
  (`milestones`); checks can be functions or judges (`judge`, `no_cheating`), fanned out per role
  (`each`), or ceilings on trace metrics (`within`, `requires`, `never`).
- `validate`, `calibrate`, `diagnose`, `compare`, `pass_all` / `pass_any`, clustered intervals,
  `Report.save` / `load`, OpenTelemetry import, budgets, and a span recorder (`@agent`, `@tool`,
  `send`, `span`).
- Five live suites on OpenRouter (refund desk, research team, incident response, expense audit,
  SQL repairs), a judge-calibration script and an offline example.
- Docs: `README.md`, `docs/research.md`, `docs/failure-patterns.md`, README diagrams.

## v0.3.0 — 28 December 2026

A wider literature pass (33 rare-context seeds, notes 05a–05l and 06a–06ag) and a cookbook.

### Added

- `cookbook/`: eight offline, CI-tested examples, one per kind of agent — single model call, tool-calling agent, multi-agent team, orchestrator, swarm vs one agent, long-running autonomous agent, chat with a simulated user, judges and calibration. `cookbook/README.md` says what to copy at each level.
- `tests/test_cookbook.py`: runs every cookbook as a script and checks its lesson appears.
- `docs/notes/05*.md` and `docs/notes/06*.md`: scout notes on small-web testing practice, behavioural tests (CheckList), dialogue evaluation, ensemble diversity, MAS testbeds, variance components, HPC/MLPerf benchmarking, SRE/chaos, reliability demonstration, HAZOP/STPA, Goodhart, human factors, metrology, psychometrics, formal monitors, contest design, EVT, epidemiology, experimental design, metascience, missing data, judges, open-ended work, cost, decision theory, systems safety, venue criteria, generalisation, sim-to-real, adversarial agents, world models, reproducibility, contamination.
- `docs/synthesis.md`: "Does it cover the simplest and the most complex agents?" — coverage assessment and the missing validity/measurement layer.

### Fixed

- `Report.__str__` no longer prints "recorded no steps, so rules had nothing to look at" for tasks without rules (e.g. single model calls).

## v0.3.1 — 28 December 2026

- The remaining 11 scouts' notes (`06l`–`06v`: safety-evaluation and system-card practice, simulated worlds, failure taxonomies, human–AI interaction, verifiers and reward models, SWE-bench test quality, EU AI Act conformity, team credit attribution, long-horizon context, annotation noise, property-based testing) complete the 33-seed literature pass.
- `docs/synthesis.md` gains their findings, including two confirmed oracle gaps in our own coder suite (a solution without `ORDER BY` and one rounding to one decimal both pass the hidden data today) and the "variance, validity and evidence" layer the framework still lacks.

## v0.4.0 — 29 December 2026

After reading 20 evaluation and tracing libraries (notes `07a`–`07k`, full comparison in
`docs/comparison.md`), borrowing what they do better and refusing the rest.

### Added

- `ae.Faults(rate, tools, effects, seed)` and `Task(faults=...)`: fault twins. Deterministic
  timeouts, errors and truncated results are injected into matching `@tool` calls; the fault
  appears in the trace as a tool error and a trial that dies from one fails (never `invalid`).
  `validate` and `audit` ignore faults.
- Judge `search` action (`query`) for large traces; pass *and* fail verdicts are now blocked on a
  truncated outline until a span is opened.
- `ae.cassette(path, llm=None)`: record judge replies to JSONL keyed by a hash of system prompt,
  request and schema (random evidence-tag ids canonicalised); replay offline, raise on a miss.
- `Calibration` as a diagnostic test: `tp/fn/tn/fp`, `precision`, `f1`, `kappa`, `ac1`,
  `ppv(prevalence)`, `table()`, `n`, and an `ok` gate (`problems` lists what fails).
- `Comparison.improved` / `.regressed`: per-task lists from paired `compare()`.
- `Trace.from_otel` now understands OpenInference/Phoenix and Langfuse spans, operation-less tool
  spans, wrapped tool results (`{"value": ...}` / `{"parts": [...]}`), `error.type` and exception
  events, and counts usage on model spans only.
- `Trace.to_otel()`: OTLP-JSON export in the GenAI conventions, round-tripping with `from_otel`.

### Docs

- `docs/comparison.md`: head-to-head with DeepEval, Ragas, agentevals, LangSmith, Inspect,
  autoevals, pydantic_evals, promptfoo, openai/evals, Phoenix, TruLens, Langfuse, Opik, MLflow,
  Strands Evals, τ²-bench, Harbor, lm-eval and the OTel GenAI conventions; what was borrowed,
  refused, and where each is better.
- `docs/notes/07a`–`07k`: source-level notes from 11 scouts who read the repos.

## v0.5.0 — 29 December 2026

The readable interface: easier for people to scan and for LLMs to navigate.

### Added

- Named checks: `outcome`, `rules` and `milestones` accept a `{name: check}` dict beside a list, so
  lambdas keep readable names in reports (`"kettle refunded (failed)"` instead of `"check (failed)"`).
- A guide in the module docstring, printed by `python -m agenticevals` and `help(agenticevals)`;
  its example is executed by the test suite.
- `AGENTS.md` (the eight rules, a minimal example, common mistakes, how to change the lib),
  `llms.txt` (compact index) and `docs/api.md` (one-page reference with signatures and semantics).
- `agenticevals.__version__` and the `py.typed` marker.
- Docstrings for the `@ae.agent` and `@ae.tool` decorators (usable with `help`).
- README "API at a glance" section; quick-start outcome now uses a named check.
- `tests/test_api.py`: every exported name has a docstring and signature, the module guide runs,
  the version matches `pyproject.toml`, and the guides name the key files.

### Fixed

- `Task.rules` (and `outcome`/`milestones`) as a dict now work everywhere: final-rule checks after an
  outage, initial-state snapshot detection, and `audit` expecting a named check.

## v0.5.1 — 29 December 2026

Sync pass: every guide, cookbook and live-suite doc checked against the code.

### Changed

- **Live suites documented**: new `evals/README.md` lists the five levels, all thirteen systems,
  both backends, every command and the comparisons `evals/run.py` prints. The main README's
  "Live suites" section now points to it, says "thirteen systems" (not "five suites"), and notes
  the library versions (0.1–0.2) the recorded results came from. `evals/run.py` and
  `evals/results/README.md` point to `evals/README.md`.
- **Cookbook 7** now includes a "forgetful" agent that asks the user to repeat the order number:
  same outcome, milestones 0%, so the graded-score claim in `cookbook/README.md` is actually shown.
  Removed a dead helper. Run commands in every cookbook docstring, the cookbook README and
  `examples/invoices.py` use `uv run python ...` consistently.
- **README / AGENTS.md / llms.txt / docs**: `docs/synthesis.md` next steps rewritten to match what
  shipped in v0.4–v0.5 (fault twins, calibration gate, OTel, judge search, cassette) and what is
  still open; `docs/failure-patterns.md` records the confirmed coder-suite oracle gaps; AGENTS.md
  test count claim removed, `src/agenticevals/` map and example list corrected; comparison line
  counts updated to ~2,470; `llms.txt` indexes the live suites.
- **`tests/test_docs.py`**: verifies the README, AGENTS.md and docs/api.md examples execute and
  pass, relative links resolve, every public name appears in `docs/api.md`, every cookbook is
  listed in `cookbook/README.md`, and every system in `evals/run.py` is documented in
  `evals/README.md`.

126 tests, CI green.

## v0.5.2 — 29 December 2026

Two cookbooks did not show what they said they showed. No library changes.

### Fixed

- **Cookbook 8**: the "split panel" example used a run both judges passed, so it printed `pass`. It
  now uses a run they disagree on, and prints `unknown`.
- **Cookbook 4**: the check on the lead's briefs only asked that a brief was not empty, so
  "please handle" passed. It now asks that the brief says what is wanted, and fails the vague lead.
- `tests/test_cookbook.py` checks both lessons.
