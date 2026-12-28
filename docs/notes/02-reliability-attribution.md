# Measuring reliably and explaining failures

Research notes, 28 December 2026. Full text read unless marked; code refs are to `src/agenticevals/report.py` as it was when scouted; `compare()` was made paired in v0.2.

**Sources.** ReliabilityBench 2601.06112 · Sequential testing 2607.08522 · Early-outcome audit 2609.25647 · Causal Agent Replay (CAR) 2606.08275 · Minimal Repair Families (GCJR) 2608.29228 · ReplayRCA 2610.41025 · Replay reporting standard 2611.05650 · Unreliable Progress Bar 2609.08589 · Anthropic, https://www.anthropic.com/research/statistical-approach-to-model-evals, and Miller 2411.00640 (abstract only) · Rank Confidence Sequences 2609.32211 (abstract only) · τ-bench 2406.12045 (abstract only) · Hamel Husain & Shreya Shankar, evals FAQ (error-analysis and agentic-workflow entries) · all arXiv.

## What the evidence says → what to do

- **ReliabilityBench (2601.06112):** reliability is a surface over repeats (k), task perturbations (ε) and injected tool faults (λ). ε=0.2 cost 8.8 points of pass^1 (96.9%→88.1%); rate limits hurt most; ReAct beat Reflexion under stress; 82× cost bought nothing. *Thin:* 20 tasks/domain, 2 trials, 2025-era models, no CIs. → pass^k is one point on a surface; perturbations and faults belong in the design.
- **Sequential testing (2607.08522):** group-sequential (Pocock, pre-specified looks) reached ±3 points with ~15% of items, ±2 with ~30%; pairs >2 points apart saved ≥60%. A fixed 1,200-sample subset reliably separated only 55% of model pairs vs 76% under sequential testing. Limits: i.i.d., pre-specified t, varying stop points hurt reproducibility. → print a power/MDES statement; if stopping early, use valid boundaries.
- **Early-outcome audit (2609.25647):** prefix-based "this run will fail" calibration did not transfer cleanly to unseen agents; two cells stayed miscalibrated (gaps 0.138, 0.111) while aggregates looked fine; a second benchmark did not replicate. *Thin:* one benchmark, two cells, no mitigation. → no within-run early stopping without per-agent calibration.
- **CAR (2606.08275):** re-rolling step k re-rolls everything downstream, so early irrelevant steps look causal; localise at the *latest* step whose effect CI excludes zero. Single-step effects overcount joint causes (Shapley for interactions, budget-bounded). Report action-match rate, don't assume replay fidelity. Synthetic SCMs only; side-effecting tools out of scope. → replay is explicit, budgeted, on-demand.
- **GCJR (2608.29228):** singleton-only replay missed jointly necessary repairs entirely (exact match 1.000→0.000); Shapley top-2 mislabels alternative repairs (macro exact match 0.333). Returning the set of minimal repair families cut replay calls 56.3→25.3 (90 symbolic DAGs) and 21.0→10.0 LLM calls (24-case pilot, r=3, oracle clean messages, Qwen 1.5B). *Thin:* oracle-assisted, tiny. → report a family of repairs, not one winner.
- **ReplayRCA (2610.41025):** restore state, replace one action, continue the same agent, and subtract a paired *placebo* (original action replayed). Random-step replay had 27.7% raw continuation success but causal repair −0.6 points — without the placebo that 27.7% would be credited to a random guess. k=5 continuations; k′=1 shifted scores 3.2 points but kept rank correlation 0.79 (k′=3: 0.90). Best model +51.3 points; 5/62 items repaired by no model; 0/78 pairwise model differences survived multiple-comparison correction; post-hoc diagnosis and live oversight ranked models differently. → always run a placebo arm; k≈3–5 for comparing agents; item-level differences are noisy.
- **Reporting standard (2611.05650):** hash-identical snapshots restored into identically seeded processes disagreed with the live continuation in 9/24 and 20/24 states (random-stream position not captured); clone-vs-clone checks passed while still wrong; only a live-vs-restored reference caught it. Final grade diverged 0/24, so outcome-only checks hide infidelity. → report a replay certificate.
- **Unreliable Progress Bar (2609.08589):** models report progress well at completion and badly mid-task (nonterminal–terminal gap 29.4–89.3 points for 6/7 deployments; one 97.4% vs 8.2%); good final reports do not imply knowing when to stay silent (post-done false alarms 90–100%). → milestones and completion must be read from world state, not the agent's own claim.
- **Anthropic / Miller:** report the SEM; cluster SEs at the unit of randomisation (>3× naive in their examples); for chain-of-thought agents resample within question and average before aggregating; compare models as *paired differences* on shared questions (item-score correlations 0.3–0.7); do a power analysis to pick both questions and samples. → `compare()` currently treats reports as independent (report.py:223), conservative but wasteful, and no planning number is given.
- **Hamel:** grade end-to-end success first; read ~100 traces, at least 30 by hand; record the first upstream failure; then step-level checks and a transition matrix. → the report should say which traces to read.
- **Rank Confidence Sequences (2609.32211, abstract only):** anytime-valid rank sets allow inspection after every item without error inflation, little power loss if looks start halfway. → a fixed-n interval is invalid once a user peeks.

## Answers

### 1. What should be measured and reported by default for swarms/teams?

- **Reliability curve:** `pass_all(k)` for k=1..K, each with a clustered interval, plus a variance split (between tasks vs between trials within a task) so the user knows whether to buy tasks or trials. Today: one k, interval only on `pass_rate`.
- **Per-role reliability:** pass^k per role over runs where that role ran. A team can pass 90% while one worker passes 60% of its own calls; the team average hides the role.
- **A stress surface:** one perturbed-input condition and one injected-fault condition per task, reported as pass^k per cell. Injected faults must be *scored*; today all infra failures are `invalid` and excluded (right for outages, wrong for deliberate fault tests).
- **Paired comparison and power:** task-level paired differences (paired bootstrap/t), the paired correlation, and a line such as "detects a 5-point gap with N tasks × M trials".
- **Honest effective n:** agents in a run share a world and model; trials in a task share the task. The task is the unit of evidence, not the agent-check.

### 2. When is causal replay worth it vs a judge's guess?

Judges cannot do attribution: best step-level accuracy on Who&When is ~14% (2606.08275, citing Zhang et al.); label-based suites reward "name the last step" 67–96% of the time, collapsing to chance when the decisive step is replay-confirmed (2610.41025).

Replay is worth it only when the environment is restorable and deterministic, an executable checker exists, and the failure is recurring or costly enough to pay k× rollouts per arm. Then: include a paired placebo (2610.41025); report fidelity against a live continuation (2611.05650); use k≈3–5 and rule-based outcomes (2606.08275); expect one action to be insufficient (5/62 repaired by no model; joint repairs in 2608.29228).

A judge's guess is fine for **triaging which traces to read**, or coarse labels where nothing is restorable. Spend replay once on a labelled set to calibrate the judge, then let the judge triage.

### 3. How should repeats and variations be structured?

- Cluster on the task everywhere (pass_rate, pass^k, per-role, stress cells).
- Trials reduce outcome noise for that task; tasks are what generalises. Resample only as much as within-task noise warrants; do not add trials to 4–8 tasks and quote a narrow CI.
- Compare paired on shared tasks.
- Plan with power: tasks first for the smallest difference worth acting on, then trials from observed trial variance.
- Perturbations and faults are crossed factors, reported per cell with a degradation slope (2601.06112).
- Any stopping: pre-specify looks, use group-sequential or anytime-valid boundaries (2607.08522; 2609.32211, abstract only), never quote a fixed-n interval after peeking; no prefix-based within-run stopping without per-agent calibration (2609.25647).

### 4. What is practical for a tiny library?

- **Cheap, do first:** paired `compare()`; pass^k curve with clustered CIs; variance split; power/MDES line on every report; `report.review(n)` sampling failing and passing runs; per-role pass^k.
- **Cheap hooks, opt-in:** `ae.perturb(task, n)` (paraphrase, reorder, distractor templates) and `ae.fault(tool, p)` (timeout, rate limit, partial response, schema drift) as task wrappers — enough to reproduce ReliabilityBench's design without its infrastructure.
- **Not default, explicit API:** `replay(run, step, action, k=5)` only where `setup` can be restored and checks are executable; runs a placebo arm and returns an effect with interval and an agreement rate against a live continuation. Keep `diagnose()` a cheap lead generator and say so.
- **Do not build:** within-run early stopping, rank confidence sequences, general Shapley. Document the fixed-n caveat and cite the papers.

## Evidence that is thin

ReliabilityBench: 2 trials, 20 tasks, no CIs. GCJR: 24-case pilot, oracle-assisted. Early-outcome audit: one benchmark, two cells. CAR: synthetic only. ReplayRCA: one simulated environment, 62 items (±10 points), 41/62 from one worker. Sequential savings: one VLM leaderboard, not agent suites. Anthropic's 3× cluster factor and 0.3–0.7 correlation: knowledge/coding benchmarks, not interactive agents.

## Five decision-relevant findings

1. **Make `compare()` paired and add a power/MDES line.** Pairing is the largest free gain in the evidence (item correlations 0.3–0.7); independent-report intervals are cautious but wasteful, and no report says what difference the suite can detect.
2. **Default to a reliability surface (k × perturbation × injected fault) and per-role pass^k.** One pass^k hides architecture reversals and 8.8-point perturbation losses; teams add failure surfaces, not fewer. Deliberate faults should be scored, not marked invalid.
3. **Replay is the only causal attribution, and only with placebo, fidelity certificate and a set-valued answer.** Without a placebo ~28% spontaneous recovery is credited to the diagnosis; without a live-vs-restored check replay can be silently wrong; single steps miss joint repairs.
4. **Treat judge attribution as triage, not evidence.** ~14% step accuracy and last-step shortcuts; calibrate judges against a small replay-verified set instead of trusting failure narratives.
5. **Any early stopping must be pre-specified and agent-specific.** Fixed sample sizes gave 55% vs 76% reliable conclusions depending on planning; prefix-predictor calibration can be fine in aggregate and wrong for a specific agent.
