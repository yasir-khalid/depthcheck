# How agenticevals compares with the existing evaluation and tracing libraries

December 2026. Eleven research scouts cloned and read the source of 20 open-source projects (notes
in [notes/07a–07k](notes/)). This page says what each kind of library is for, what we took from
them, what we refuse, and — the honest answer — where agenticevals is better and where it is not.

Repos read at these commits (all December 2026): DeepEval `f8367cc5`, Ragas `8c63f10d`,
LangChain **agentevals** `946ad15b` and **langsmith-sdk** `290f06a6`, **Inspect AI** `a8d5027` and
**Inspect Scout** `f6f1796`, **autoevals** `aee83cb7` and **pydantic_evals** `659d2d62`,
**promptfoo** `15b41af8` and **openai/evals** `8eac7a7`, **Phoenix** `f404faba` and **TruLens**
`498941a5`, **Langfuse** `43c522f8` and **Opik** `0c417a61`, **MLflow** `1f18cfbb` and **Strands
Evals** `c900f700`, **τ²-bench** `9daa383b`, **Harbor** `40e94249`,
**lm-evaluation-harness** `65a25f43`, and the OpenTelemetry **GenAI semantic conventions**
`56cac97`.

## The five kinds of library people compare us with

| Kind | Examples | What it really does |
|---|---|---|
| Metric and judge libraries | DeepEval, Ragas, autoevals, pydantic_evals, MLflow scorers, Strands Evals, phoenix-evals, TruLens | Score a model's output or a trace with ready-made metrics or LLM judges. Built for prompt, RAG and single-agent evaluation |
| Trajectory matchers | LangChain agentevals, promptfoo `trajectory:*`, pydantic_evals `TrajectoryMatch`/`ToolCorrectness`, Ragas `ToolCallAccuracy`, MLflow/Strands exact modes | Compare the agent's tool calls with a reference sequence or set |
| Full harnesses and benchmarks | Inspect AI, Harbor, τ²-bench, lm-evaluation-harness | Run agents in containers or simulated worlds, with tasks, epochs, scorers and logs |
| Observability platforms | LangSmith, Phoenix, Langfuse, Opik, MLflow | Store traces, attach scores, datasets, experiments, online evaluation, human review, dashboards |
| Prompt test tools | promptfoo, openai/evals | A matrix of prompts × providers × assertions, plus red-teaming |

agenticevals is none of these exactly. It is a **small library for grading an agent's run by the
state it leaves behind** — one trace tree for any architecture, outcome checks on the world, path
rules that do not prescribe a path, tests for the checks themselves, honest statistics, and judges
that must investigate a long trace before deciding.

## Head-to-head

Symbols: ● first-class, ○ partial / possible with effort, — absent.

| | agenticevals | DeepEval | Ragas | agentevals | promptfoo | Inspect AI | pydantic_evals | Phoenix / Langfuse / LangSmith |
|---|---|---|---|---|---|---|---|---|
| Grade the world the agent changed (outcome) | ● | ○ via custom metrics on reported state | — | — | — | ● sandbox state | ○ via Python evaluator | — |
| Side-effect frame check (`no_side_effects`) | ● | — | — | — | — | ○ custom scorer | — | — |
| Path rules that allow any route (`requires`, `never`) | ● | — | — | — | ○ `tool-sequence` is the opposite | ○ custom scorer | ○ custom evaluator | — |
| Per-role checks on every agent in a tree (`each`) | ● | — | — | — | — | ○ via metadata | — | — |
| Swarm metrics: critical path, duplicates, parallelism | ● | — | — | — | — | — | — | — |
| No reference trajectory needed by design | ● | ○ most metrics are output-only | ○ | — (its purpose) | ○ most assertions | ○ | ○ | — |
| Reference-trajectory matching shipped | — | ● ToolCorrectness | ● ToolCallAccuracy | ● strict/unordered/subset/superset | ● trajectory assertions | ○ | ● TrajectoryMatch | — |
| Trials, reliability (`pass_all`) and capability (`pass_any`) | ● | ○ `@repeat` without aggregations | — | — | — | ● epochs | — | — |
| Interval that accounts for tasks, paired `compare` | ● | — | — | — | — | ○ stderr reducers | — | — |
| Undecided verdicts (never counted as pass) | ● | — | — numeric only | — | — | ○ `unscored` | ○ | — |
| Test the tasks: `validate` (no-op fails, reference passes) | ● | — | — | — | — | ○ expected answer | — | — |
| Test the checks: `audit(mutants)` | ● | — | — | — | — | — | — | — |
| Judge reads a trace outline and opens spans; cites real ids | ● | ○ G-Eval sees text | — | ○ sees full text | ○ truncated 24-step summary | ● model graders | ○ | ○ MLflow/Opik judge tools |
| Judge may abstain; panel must agree | ● | ○ `unable_to_evaluate` | — | — | — | ○ | ○ | — |
| Judge calibration gate (2×2, precision/recall/κ/AC1/PPV) | ● | — | ○ `validate_alignment` | — | — | — | — | — |
| Fault injection scored as the agent's failure | ● `Faults` | — | — | — | — | — | — | — |
| Budgets per run (seconds, steps, tokens) | ● | — | — | — | — | ● limits | — | — |
| OTel GenAI import (with OpenInference/Langfuse fallbacks) | ● | ○ `@observe` own spans | — | — | — | — | ○ span query | ● native |
| OTel export for any viewer | ● `to_otel()` | — | — | — | — | ○ log files | ● | ● native |
| Built-in UI, datasets, experiments, human review | — | ○ platform | ○ platform | ○ LangSmith | ● web UI | ● log viewer | ○ | ● full platform |
| Synthetic dataset generation | — | ● synthesizer | ● knowledge graph | — | ○ | — | — | — |
| Sandboxes and containers | — | — | — | — | — | ● | — | — |
| Required dependencies | none | ~30 | several | ~10 | Node + browser | several | pydantic | server stack |
| Approximate Python size read | ~2,340 lines | ~29k in metrics | ~41k | ~1.8k | 133 providers, ~60 assertions | ~333k | ~12k | platform |

## The case: why comparing exact tool calls is the wrong grader for modern agents

A bash-using agent given "rename every `.jpeg` to `.jpg`" may use `find -exec`, a Python loop,
`for f in *.jpeg`, `git mv`, `mmv`, or a heredoc script. Two correct runs share almost no command
strings, flag order, temp paths, retry pattern or choice of `cat` versus `head`. Reference matching
fails such runs; worse, giving the agent a fixed reference teaches it that only one route is
"expected".

LangChain's **agentevals** makes trajectory matching its whole purpose: four modes over tool-name
sequences and exact JSON arguments (`trajectory/match.py`), plus a single-prompt LLM judge that sees
the flattened transcript. Reference-exactness is the default: its README says the match evaluators
"require that all tool call arguments are the exact same by default". **Ragas**
`ToolCallAccuracy` demands ordered exact-match argument strings, and `ToolCallF1` treats
`(name, args)` sets as the truth. **pydantic_evals** ships `TrajectoryMatch`, `ToolCorrectness` and
`ArgumentCorrectness`; **DeepEval**'s `ToolCorrectnessMetric` compares `tools_called` with
`expected_tools` in code first; **promptfoo** grades `tool-used`, `tool-args-match`,
`tool-sequence` and a truncated 24-step summary for its LLM judge; **MLflow**'s
`ToolCallCorrectness` has an exact-match mode. Even the systems that grade state — **τ²-bench**,
**Harbor**, **Inspect** — put their weight on the final world, not the path.

agenticevals grades three different things instead:

- **Outcome on the world.** Did the invoice get flagged, the refund paid, the file written, the
  record deleted? Any route that gets there passes. Single agent, team, swarm or long-running run,
  the check reads `run.world`.
- **Rules that hold on any path.** `never("delete_*")`, `requires("verify", "refund", same=["order"])`,
  `within(critical_steps=..., cross_agent_duplicates=...)`, `no_side_effects(...)`. These are
  properties of the trace, not a reference path. We found no other library that offers
  "a check on every agent with this role" (`each("worker", check)`) or a side-effect snapshot.
- **Judges for what code cannot decide.** One question; the judge sees an outline of the whole
  run, opens spans (or now searches them) before deciding, must cite ids that exist, is blocked
  from approving *or* failing a truncated run without opening anything, may answer "unknown", and
  a panel must agree. DeepEval, Ragas, autoevals, pydantic_evals, Strands and promptfoo all build
  a prompt from the whole text and trust one reply; for a swarm's trace that text does not fit,
  and promptfoo's judge sees only the first and last 12 steps.

## Where agenticevals is conclusively better

1. **Modern-agent grading model.** It is the only library read that makes *world state*,
   per-role subtree checks, path rules, side-effect frame conditions and swarm metrics (critical
   path, cross-agent duplicates, parallelism) one coherent, dependency-free system. Metric
   libraries grade outputs; trajectory libraries grade a reference path; harnesses grade tasks
   they ship; platforms store scores. None combines these.
2. **Judges built for long, complex traces.** Outline → open (or search) → cite, real-id
   validation, refusal to decide a truncated trace unread, abstention, unanimous panels, 2×2
   calibration with a pass/fail gate, and a record/replay cassette. Others either paste the whole
   transcript into one prompt or rely on ready-made metric templates; MLflow, Strands and Opik
   have trace tools too, but not the abstain/panel/calibration discipline together.
3. **It tests the evaluation itself.** `validate` (nothing fails; the reference passes),
   `audit(mutants)` (each deliberately wrong agent must fail the check written for it — 27 of 27
   across the suites, run in CI), `calibrate` (gate on precision/recall/F1/κ with minimum support),
   and fault twins (`Faults`: seeded timeouts, errors and truncated tool results, scored as the
   agent's failure, never excused as infrastructure). No other library read has a mutant audit of
   its checks or a calibration gate — τ²-bench specifies a gate for its own judges, Harbor ships
   oracle runs; neither is a general `audit`.
4. **Honest statistics.** Pass rate with an interval that shrinks to the number of *tasks*, not
   trials (Korn–Graubard style), `pass_all(k)` / `pass_any(k)`, paired `compare()` with a cautious
   fallback and per-task improved/regressed lists, invalid runs kept apart from agent failures,
   `review(n)` to read traces. Most libraries report a mean per metric and nothing else; Inspect
   has reducers and stderr, lm-eval bootstrap stderr, Opik flakiness — none has the task-clustered
   interval plus paired comparison.
5. **Zero dependencies, MIT, auditable size.** ~2,340 lines Python (1,400 core + judge, export and
   calibration additions), no API key needed to grade a saved run or test the checks. DeepEval
   brings ~30 dependencies, promptfoo a Node/browser stack, Langfuse/MLflow/Phoenix a server.
6. **Standards at the boundary.** It understands OTel GenAI spans (plus OpenInference and
   Langfuse fallbacks), unwraps semconv tool results, counts usage on model spans only, and
   exports the same conventions with `Trace.to_otel()` — so a run graded here can be inspected in
   Phoenix, Langfuse, LangSmith or any OTLP viewer, and a run recorded there can be graded here.

## Where others are better (and we do not pretend otherwise)

- **Dashboards, datasets, experiments, human review.** LangSmith, Phoenix, Langfuse, Opik and
  MLflow are complete platforms: trace storage, UI, annotation queues, dataset versions,
  experiments across prompt versions, online evaluation on production traffic. agenticevals has
  JSONL files and a CLI. Use `to_otel()` and one of them if you need that layer.
- **Ready-made metric catalogues and synthetic data.** DeepEval and Ragas ship 40–50 named
  metrics (RAG faithfulness, relevance, bias, toxicity, summarization), synthetic test generators
  (Ragas' knowledge-graph testset, DeepEval's synthesizer) and pytest decorators. We deliberately
  have no catalogue: one `judge(criterion)` and code checks cover it without 30 dependencies.
- **Containers and sandboxed execution at scale.** Inspect AI and Harbor run agents in containers,
  with sandboxes, retries, approvals and full logs; Inspect has a mature viewer. We are not a
  sandbox (documented in Limits); use them when code runs must be isolated.
- **Provider/prompt matrix and red-teaming.** promptfoo's 133 providers, ~60 assertions, plugin ×
  strategy red-teaming and web UI are unmatched for prompt-shaped testing.
- **Failure diagnosis and trace tooling.** Inspect Scout, Strands (failure taxonomy, pruned
  root-cause analysis, cascade judges, hook-driven chaos) and Opik (per-task flakiness, paired
  sign-flip tests, judge search) have richer post-hoc tooling than our single `diagnose()` lead.
- **Production tracing & online sampling.** The platforms capture live traces, sample online
  evaluators and alert; we grade batches in CI or post-hoc.
- **Statistics of generalisation.** Pydantic Evals has OTel span-query evaluators and
  confusion-matrix analyses; none of the libraries — including us — yet reports variance
  decomposition across tasks, roles and scaffolds (see synthesis 05f).

So the precise claim is: **for deciding whether a run of a modern, autonomous agent was actually
good — and for trusting that verdict — agenticevals is the strongest small open-source choice
available, and no other library combines those properties.** It is not "better than every library
at everything": observability platforms own tracing UI and datasets, Inspect and Harbor own
sandboxed execution, Ragas and DeepEval own ready-made output metrics and synthetic data. They
compose with agenticevals: export via `to_otel()` for viewing, keep agenticevals as the grader in
CI.

## What v0.4 took from this reading

| Borrowed from | Idea | What shipped |
|---|---|---|
| Strands `ChaosCase`/`ChaosPlugin`, ReliabilityBench | Fault twins as ordinary cases, deterministic hooks | `Task(faults=ae.Faults(rate=..., tools=..., effects=("timeout","error","truncate"), seed=...))`; faults hit `@tool` calls only, are chosen by hash of (seed, trial, call), are recorded as tool errors, and `validate`/`audit` ignore them |
| τ²-bench judge validation, epidemiology notes (06f, 06b) | Judges are diagnostic tests with a gate | `Calibration` now carries tp/fn/tn/fp, precision, F1, kappa, AC1, `ppv(prevalence)`, `table()` and an `ok` gate (recall ≥ .75, precision ≥ .75, F1 ≥ .80, ≥10 failures, specificity ≥ .75 and κ ≥ .60 with ≥5 good runs) |
| OTel GenAI semconv, OpenInference/Phoenix, Langfuse, Pydantic-AI | Normalise by ordered fallbacks; count usage on model spans; unwrap tool results; events | `Trace.from_otel` handles `openinference.span.kind`, `tool.name`/`llm.model_name`, langfuse observation types, `{"value": …}`/`{"parts": …}` tool results, `error.type` and exception events; usage counted on `llm` spans only |
| Any OTLP viewer | Export what we grade | `Trace.to_otel()` returns OTLP-JSON with GenAI conventions (`invoke_agent`, `execute_tool`, `chat`), round-tripping through `from_otel` |
| Opik, Strands, MLflow trace judges | Let a judge search a large trace; never decide unread | Judge action `search` (`query`), and pass *and* fail verdicts are blocked on a truncated outline until a span is opened |
| LangSmith VCR cache, DeepEval verdict cache | Replay judges offline; never reuse a stale verdict | `ae.cassette(path, llm)` records replies keyed by SHA-256 of system, request and schema (random evidence tags canonicalised); replay raises on a changed criterion |
| TruLens, MLflow | Show which tasks moved | `Comparison.improved` / `.regressed` lists on paired `compare()` |

## What v0.4 refused, and why

- **Reference-trajectory matching and expected-tool lists** (agentevals, Ragas `ToolCallAccuracy`,
  pydantic_evals `TrajectoryMatch`, DeepEval `ToolCorrectness`, promptfoo `trajectory:*`). Wrong
  unit for bash-level and multi-agent work.
- **A metric catalogue** (DeepEval, Ragas, autoevals, phoenix-evals, MLflow scorers). One
  mechanism (`judge`) plus task-specific code checks is enough; catalogues bring opinionated
  judges, dependencies and an illusion of coverage.
- **Single-call judges over flattened transcripts.** Fine for a one-turn chat; useless for a
  swarm.
- **Hosted-platform lock-in**, login defaults and telemetry (DeepEval, LangSmith, Langfuse,
  MLflow, Opik, promptfoo remote grading). A score must not need an account.
- **Tracking servers, review queues, experiment dashboards, sandboxes, 133 providers, prompt
  optimization, weight optimizers.** Out of scope for a grader; compose instead.
- **Numeric-only scores without abstention**, and **scalar composites** that mix cost, speed and
  quality into one number (PARADISE's lesson).

## What every reader should take away

- Use **agenticevals** when you want to know whether an agent did the right thing in the world,
  on any level: a prompt, a tool-calling agent, a team, a swarm, or a long-running run — and when
  you want that score in CI with intervals, calibration and checks of the checks themselves.
- Pair it with a **tracing platform** (Phoenix, Langfuse, LangSmith) through `to_otel()` / OTel
  ingestion when you need dashboards, datasets or human review.
- Use **Inspect** or **Harbor** when you need container sandboxes or public-benchmark logistics.
- Never grade modern agents by comparing their tool calls with a reference list. Grade the world,
  write the rules that must hold on every path, and judge only what code cannot decide.
