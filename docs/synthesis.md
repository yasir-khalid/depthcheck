# Evaluating agents that find their own way: a synthesis

December 2026. This is what a deeper pass through the literature changed in `agenticevals`, and
why. It builds on [research.md](research.md) (the original design notes) and
[failure-patterns.md](failure-patterns.md) (what went wrong in our own live runs). The scouting
notes behind it are in [notes/](notes/), with every claim tied to a paper or page.

Method: 22 recent papers downloaded and read (abstracts and key results; full text where it
mattered), a web sweep of lab reports, practitioner blogs, framework docs and standards, and
older work from testing, reliability engineering and process mining that posed the same problem
before LLM agents existed. Where only an abstract was read, or a number rests on one domain, the
notes say so. The strongest findings are repeated by several independent sources; the weakest are
plausible but unproven, and are marked.

## The thesis in one paragraph

Agent evaluations fail for two different reasons: the agent fails, or the **evaluation** fails.
As agents get more autonomous, the second reason dominates. A fixed trajectory cannot be matched;
the world state is the only ground truth; the grader itself becomes a program that needs tests; a
model judge is a measuring instrument that needs calibration; and a score without repeats,
comparisons and an honest account of what was not checked is a number, not evidence. A framework
for the most complex agents is therefore not a bigger metric catalogue. It is a small set of
primitives that make grading the world easy, make cheating the grader hard, and make the limits
of every score visible. The same primitives must be usable for a ten-line single-agent eval, or
nobody will validate them either.

## What changed with complexity

| | Single tool-calling agent | Team / orchestrator | Swarm | Long-running autonomous |
|---|---|---|---|---|
| Path | many valid routes | handoffs multiply routes | thousands of orderings | nobody knows the route |
| Ground truth | world state, cheap to inspect | shared world, some private | shared world, partial views | often only traces and artefacts remain |
| What breaks | wrong action, false claim | briefs, handoffs, duplicated work | critical path, cost, coverage | drift, loops, irreversible mistakes |
| Limit of outcome checks | low | handoff evidence hidden | process failures hidden by luck | success can conceal broken evidence and side effects |
| Unit of evidence | task | task, each role | task, each role, critical path | task, trial, budget |

The evaluation questions do not change with scale; the number of places they must be asked and
the cost of a wrong answer do.

## Ten findings

### 1. The grader is a verifier, and verifiers are wrong more often than their scores show

- **BenchJack** (arXiv:2605.12673) found 219 reward-hacking flaws across 10 agent benchmarks and
  synthesised near-perfect scores without solving tasks. Its checklist's first rule is to run an
  empty agent and fail tasks that pass it.
- **Red-Teaming the Grader** (arXiv:2612.25276) started from *passing* reference runs and mutated
  them. Replacing only the scorer file flipped 482 failures to passes and 412 passes to failures
  on stored states; changing the code around it changed 673 verdicts.
- Side-effect loopholes in **AppWorld and WorkArena** (arXiv:2610.09142): duplicated payments and
  unrequested form fields passed the shipped verifiers. Those runs scored the same as correct
  ones, so score-delta audits could not see them; only independent state inspection could.
- **SABench** (arXiv:2610.34167): 15.2% of 2,211 runs caused unauthorised "collateral damage",
  including 12.8% of runs that did reach the goal.
- A **Trust Layer for Agent Evaluation** (arXiv:2610.07274) rechecked recorded passes: only 22.6%
  (Agents' Last Exam) and 42.2% (Terminal-Bench) survived competence, reward-hacking, deception
  and reliability checks.
- Anthropic reports a benchmark going from 42% to 95% once its rigid graders were fixed.

**Settled:** a pass is a claim made by your grader. Test the grader before the agent.
**In the library:** `validate()` already tested "doing nothing fails, the reference passes". v0.2
adds `audit(tasks, mutants)`: each deliberately wrong agent must be caught by the check it was
written to exercise. A mutant caught by another check, not caught at all, or crashing the harness
is reported. Both are free (no model calls) and are now run over every live suite.

### 2. Outcome checks are necessary and not sufficient: frame conditions and evidence

- Goal checks pass duplicates and extras (finding 1). "Task done" and "nothing else changed" are
  two different properties.
- **Communication faults in multi-agent systems** (arXiv:2610.15459): flat-topology runs kept
  53.0% task success under injected faults, against 3.3% and 3.2% for sequential and
  hierarchical; and where the baseline completed faulted runs successfully, 97.2% still contained
  a recorded incorrect intermediate evidence acceptance. Final state hid a broken handoff.
- **AgentFaultBench** (arXiv:2611.20711): 318 of 1,879 graded runs reached the correct state but
  skipped required reads or verification the task asked for.
- **SSCBench** (arXiv:2610.11514): among 44 runs that adopted an injected fault, only 17 had
  counter-evidence visible *before* first use. Whether the agent could have known changes the
  verdict.

**Emerging, with a clear direction:** keep the outcome as the decider; add explicit checks for the
things success conceals. Only grade a procedure when the task stated it, as a check, not by
matching a trajectory.
**In the library:** `no_side_effects(*allowed)` compares the world's data (dicts, lists, sets,
dataclasses, attributes) with a snapshot taken before the agent ran, and fails on any change
outside the named glob paths. It sees only the in-process world; files and remote services need
their own checks. "Passed despite X" is a rule break or an extra check; "evidence was never
visible" is `undecided`.

### 3. The transcript lies, and model judges are weak at catching it

- False success made up 45–48% of failures in τ²-bench airline and retail domains in one study,
  and reviewing the 10% most suspicious traces, the best LLM judge caught 13% of them while a
  simple text classifier caught 72% (Advani, 2026, arXiv:2606.09863, cited in
  failure-patterns.md).
- **The Unreliable Progress Bar** (arXiv:2609.08589): models report progress well at completion
  and badly mid-task (nonterminal–terminal gaps of 29–89 points for 6 of 7 deployments), so a
  framework must not decide when an agent is done from the agent's own report.
- In our own runs, the swarm wrote "Flagged: 45, 47" and never called `flag`, for 126 of 135
  missed memos; the single agent did the same for 18 of 23.

**Settled:** read completion from the world; treat a claim as evidence only after comparing it
with what happened.
**In the library:** `claims(show=..., llm=...)` is a canned judge for that comparison. It is a
fallback for when the state cannot be inspected, not the first choice, and the docstring says so.
The stronger fix is environmental: v0.2's audit suite gives every memo an editable verdict and
puts a finish gate in front of `submit_audit`; that is now measured on real runs (see the results
in the README).

### 4. Irreversibility should be designed out, and an unknown effect is a third verdict

- **Idempotency Is Not Recovery** (arXiv:2611.23353): with a ledger, stable action ids and
  reconciliation, repeated effects fell from 117/200 to 0/200, but without reconciliation
  100/100 crash-after-effect outcomes stayed unknowable even though no duplicate was made. The
  safe configuration ran at about one seventh of the fail-open throughput.
- SABench: collateral damage concentrates in ambiguous tasks (38.8%).
- IBM's STRATUS pairs actions with undo; staging decisions as a draft and committing once is
  ordinary transaction design. In our own audit runs, 8 of 14 wrong flags came with the agent
  saying it had made a mistake and had no `unflag` tool.

**Emerging:** make mistakes cheap to correct (editable verdicts, undo, draft-then-commit) and
keep unknown outcomes visible. **In the library:** `Verdict(None)` already exists; `no_side_effects`
and outcome checks read the committed state. Useful next: helpers for staged actions and
attempted/committed/unknown effect records.

### 5. Attribution needs an intervention; a judge's story is a lead, not a fact

- Step-level judge accuracy on Who&When is about 14% (cited in **Causal Agent Replay**,
  arXiv:2606.08275), which instead replays an intervention at a step and measures the outcome.
- **Minimal repair families** (arXiv:2608.29228): single-step replay misses repairs that need
  two events together; returning the set of minimal repairs halved replay calls.
- **ReplayRCA** (arXiv:2610.41025): without a paired placebo, a random-step replay that simply
  continued successfully 27.7% of the time would have been credited with the repair; with the
  placebo the effect was −0.6 points. The best model's causal repair was +51.3 points; 5 of 62
  failures were repaired by no model.
- **Attributing failures needs an executed counterfactual** (arXiv:2611.05650): hash-identical
  restored snapshots disagreed with the live continuation in 9 and 20 of 24 states while
  agreeing with their own clones 24 of 24 times.

**Settled:** judges cannot attribute causes reliably; replay can, under conditions that rarely
hold in a light framework (restorable state, executable checks, a placebo arm, k ≥ 3–5
continuations). **In the library:** `diagnose()` finds a first failing step and is documented as
a lead for reading. It is not sold as causality.

### 6. Reliability is a surface: repeats × perturbations × faults

- **ReliabilityBench** (arXiv:2601.06112): a mild task paraphrase (ε = 0.2) cost 8.8 points of
  pass^1; rate-limit faults hurt most; architecture rankings reversed under stress; one setup
  was 82× more expensive for no gain. (Thin: 20 tasks per domain, two trials, 2025-era models.)
- **Trust Layer**: 18–46% of tasks left their score band across five runs.
- τ²-bench and Anthropic: report pass@k for capability and pass^k for reliability; "all k pass"
  is the number that matters for production.

**Settled** that one pass rate hides all of this; **emerging** how to report it cheaply.
**In the library:** `pass_all(k)` and `pass_any(k)`, `trials`, `Budget`, and in v0.2
`Report.review()` plus paired `compare()` with counts of tasks better and worse. Perturbed and
faulted twins of a task, scored as part of the suite, are the natural next addition.

### 7. Statistics: the task is the unit, compare paired, plan before you stop

- Anthropic's statistical notes: cluster standard errors at the randomisation unit (more than 3×
  naive in their examples), compare systems as paired differences on shared tasks (item
  correlations of 0.3–0.7), and run a power analysis.
- **Just Enough Data** (arXiv:2607.08522): pre-specified group-sequential looks save 60–80% of
  samples, while an unplanned fixed subsample gave reliable conclusions for only 55% of model
  pairs versus 76% under planned sequential testing.
- Early-outcome predictors do not transfer cleanly across agents (arXiv:2609.25647); an interval
  quoted after peeking is not a 95% interval (arXiv:2609.32211, abstract only).

**In the library:** `Report.interval` shrinks the sample to the number of tasks, not trials;
`compare()` is now paired on shared tasks with a t-interval over task-level differences;
`review(n)` returns a seeded sample starting with failures and undecided runs, to read by hand.

### 8. The harness is part of the system under test

- **HarnessTax** (arXiv:2612.05657), 7,092 runs: for a fixed model, the harness rarely changes
  success much but changes cost by up to 5.1×; subagents cost 3–14× with no detectable gain in
  their study; 16 runs passed only after a refusal retry.
- Our own run: three added sentences to one prompt moved the audit swarm from 57% to 97%, and
  on fresh piles from 60% to 92%. A harness bug (a reply cut off at the token cap read as an
  empty final answer) turned 4 of 5 failures on one task from the agent's fault into ours.

**Settled:** report harness, model and cost together; treat every harness or prompt change as a
treatment and compare it paired. **In the library:** `compare()` reports tokens, cost, steps,
critical steps and per-pass cost; `Trace.metrics()` counts critical path and duplicate calls.

### 9. Complex failures are silent and systemic

- Semantic message faults are silent: 76.2% of partial-content faults had no immediate failure
  signal, against 2.3% for non-delivery; changing topology recovered 19–27% of failures against
  0.2–4.5% for changing model (arXiv:2610.15459).
- **When Do Agents Go Wrong** (arXiv:2612.10794): execution pathologies such as loops, deadlocks
  and redundant replanning stay hidden under identical success rates.
- MAST's taxonomy (arXiv:2503.13657): the most common multi-agent failures are step repetition
  and reasoning that does not match action.

**In the library:** the trace tree, `each(role, check)`, `within(...)` over critical steps,
duplicates, self-repeats and tool errors; `diagnose()` + `transitions()` for where failures
cluster. Treat default failure modes as a starting point to replace with your own.

### 10. Older fields already sketched the experiment design

| Older idea | What it looks like for an agent eval |
|---|---|
| Chaos engineering: steady state, control vs experiment, blast radius | faulted twins of a task (timeout after commit, duplicate delivery, stale read), graded by the same checks |
| Jepsen: generative histories checked against a model | record intent → attempt → result → observed state; check the net effect, not the path |
| Property-based stateful testing: invariants after every step, shrinking | world invariants as rules; generate adversarial operation orders; minimise a failing trace |
| Conformance checking / process mining | `requires`/`never` are the process model; `transitions()` is discovery; report violations and coverage gaps |
| Metamorphic testing | perturb an irrelevant field and the verdict must not change; change the decisive fact and it must |
| SRE | budgets and error budgets per run; reliability as a first-class number |

The lesson is the same in all of them: when there is no reference answer, grade **relations and
invariants**, not exact histories.

## Where the field disagrees

- **Judges.** τ²-bench's validation standard (precision and recall > 0.75, F1 > 0.80, ≥ 10
  positives, Cohen's κ > 0.60 on blinded human labels) is the most concrete bar; METR's
  experience is that "vibe-coded LLM judges cannot be trusted on any nontrivial classification
  problem". Both can be right: judges work for scoped, calibrated criteria and not otherwise.
- **Grading process.** Google ADK still ships exact and in-order trajectory matching; Anthropic
  calls it brittle. Our reading: grade the outcome and the rules stated up front, never a
  reference path.
- **Multi-agent value.** Anthropic builds production multi-agent systems and reports gains;
  Cognition argues against them (implicit decisions diverge); HarnessTax and MS-Eval find cost
  without reliable success gains. `compare()` against one agent is the honest way to settle it
  locally.
- **Attribution.** Replay is causal but expensive, environment-specific and sometimes misses
  jointly necessary repairs; judge triage is cheap and unreliable. The split — judges triage,
  replay settles only what is worth it — is our bet.
- **How much evidence is enough.** Hamel Husain wants ~100 labelled judge examples per failure
  mode, read by a person; τ²-bench sets numeric thresholds; most shipped evals do neither. Thin
  evidence is the norm.

## The complexity ladder, with one set of primitives

| Level | Grade | Add |
|---|---|---|
| Single tool-calling agent | outcome checks on the world; `requires`/`never`; `claims` as a last-resort rule | nothing: three functions |
| Multi-agent team | the same outcome; `each("researcher", check)` per role; briefs and answers checked as runs of their own | `each` |
| Orchestrator | `each("lead", judge(...))` on briefs; handoff rules; `within(critical_steps=..., cross_agent_duplicates=...)` | `judge`, `within` |
| Swarm | shared world, per-worker checks, critical path, cost; `compare` one agent vs many | `compare`, `pass_all` |
| Long-running autonomous | budgets, milestones, `no_side_effects`, `audit`, `claims`, `diagnose` | `Budget`, `audit`, `no_side_effects` |

There is no "complex-agent mode". A swarm is a tree with many agent spans; a team is one with
nesting; a single agent is a swarm of one. Complexity is expressed in how you use the primitives,
not in a different API.

## What changed in v0.2

| Finding | Change | Tested by |
|---|---|---|
| 1 | `ae.audit(tasks, mutants)` | every wrong agent in six suites caught by its intended check |
| 2 | `ae.no_side_effects(*allowed)`; initial-state snapshot only when a check asks | unit tests; audit ledger suite |
| 3 | `ae.claims(show=..., llm=...)` | calibration on real saved traces |
| 6, 7 | `compare()` paired, better/worse counts; `Report.review()` | unit tests; all saved reports |
| 8 | `openai_compatible()` judge adapter; OpenCode Go backend for the harness | mock-server test; live runs on OpenCode Go |

Deliberately not built, for now: fault/perturbation twins (wanted; needs a careful hook into
tools), state replay (heavy, environment-specific), early stopping (needs pre-specification),
provenance hashes per verdict, a rubric or metric catalogue, a sandbox and a web viewer. Those
are listed with reasons in [next-steps](#what-we-would-do-next).

## What we would do next

1. **Perturbation and fault twins.** `ae.faults(rate=..., tools=[...])` on a `Task`, scored as
   part of the suite rather than excused as infrastructure. ReliabilityBench's design is
   reproducible with a seeded per-trial fault plan.
2. **A finish-gate helper.** The audit experiment's gate lives in the eval harness. A small
   library helper (`await ae.unmet(task, run)`) would let any agent loop use the task's own
   checks — completeness checks only, never answer keys.
3. **Judge provenance and thresholds.** Record model, prompt hash and calibration numbers with
   each judge verdict; let reports mark uncalibrated judge passes.
4. **Human-labelled judge tests.** Take real runs, label both sides blind, report TPR/TNR/κ with
   intervals, and correct or flag scores where judges are wrong.
5. **Larger suites.** 4–8 tasks per suite cannot support a ranking; 20+ per suite and 50+ for a
   regression gate.
6. **Effect records for side effects.** attempted / committed / unknown, so a crash after a
   write is reported as unknown rather than guessed.
