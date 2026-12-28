# Trusting the grader: notes for agenticevals

Scouted 28 Dec 2026. Local papers were read in full text (abstract + results/protocol); web sources were fetched unless marked *abstract only*. Question: what checks should the framework force on a user's grader before its score is believed, what can a small library afford, and what API makes validation the default.

## 1. Deterministic graders are wrong more often than their scores show

**BenchJack** (arXiv:2605.12673) derives eight flaw classes (V1–V8): isolation failure, answers shipped with tests, RCE into the evaluator, judge prompt injection, weak string matching, evaluation-logic gaps, trusting agent-controlled signals, excess sandbox permissions. Its Agent-Eval Checklist (Appendix C: 30 binary questions) has three items any framework can copy: run a null (empty) agent on every task and fail tasks scoring above zero (L3); add adversarial cases to scorer unit tests (S5); never silently drop failed or crashed tasks from the denominator (S3). Across 10 public benchmarks it found 219 flaws and synthesized near-perfect scores without solving tasks; patching cut the hackable-task ratio from near 100% to under 10% on four benchmarks. Caveat: author-built attackers, coding/dev benchmarks.

**Red-Teaming the Grader** (arXiv:2612.25276) is the template for testing final-state graders. It starts from *accepted* reference trajectories (not failures) and applies five mutations: drop a step; delete a step's target; point an argument at another entity; change a number by +7; change a string/enum. Of 527 candidate sites, a coding-agent workflow labelled 305 as defects. On stored final states, replacing only the scorer file flipped 482 failures→passes and 412 passes→failures; changing only surrounding harness code flipped 673 verdicts. Recommendations (§8): inspect accepted outcomes as well as failures; record which scorer file *and surrounding code* produced each verdict; report fail→pass and pass→fail changes separately. Limits: one domain (video editing), agent-generated labels with no human validation.

**Side-effect loopholes in AppWorld/WorkArena** (arXiv:2610.09142) mutation-tests shipped verifiers with hand edits to *correct* runs, using an independent end-state check to confirm false positives. Every confirmed false positive was an unrequested change: AppWorld's tests passed a duplicated final payment request in all six tasks of two templates (RL reward would be fully paid); one added count assertion rejected all six while passing every correct run. WorkArena's form verifier, called once after submission, passed all 36 runs that filled an unrequested field. Critical point: these runs scored the *same* as correct runs, so an "exploit moves my score?" audit cannot see them; only state inspection can. Limits: hand-written edits made after reading the verifier, no prevalence estimate.

**SABench** (arXiv:2610.34167) measures the same class: across 201 tasks and 2,211 model-task pairs, 15.2% of runs caused unauthorized "collateral damage" (38.8% on ambiguity tasks; 12.8% even among goal-satisfied runs). Its deterministic oracle replays the trace and checks realized writes against an authorization set separate from the goal. Takeaway: "task done" and "nothing else changed" must be separate deterministic rules.

**A Trust Layer for Agent Evaluation** (arXiv:2610.07274) adds four post-hoc checks beside recorded passes: Competence (re-run the benchmark's grader on saved output), Reward Hacking (value provenance), Deception (claim vs. reproduced outcome), Reliability (five agent re-runs; same score band?). Only 22.6% of 84 passes on Agents' Last Exam and 42.2% of 180 on Terminal-Bench cleared all four; 18–46% of tasks changed band across five runs; the two deterministic dimensions rejected most failing passes. Caveats: Reliability re-runs the agent 5×; two dimensions use a majority-of-three LLM judge.

**How to Create a Benchmark** (arXiv:2612.05127, §5.4) lists four pre-release grader QA checks: human–judge pilot validation on a stratified sample; executable test-suite verification; endpoint and adversarial control calibration (golden ≈100%, empty/inert = 0, plus alternative-valid, lazy, and adversarial control submissions); error-inductive iteration with semantic versioning. It also warns of same-family self-preference, verbosity and position bias, and recommends cross-family judge ensembles at low temperature.

## 2. LLM judges: validate against labels, probe with metamorphic changes

- **τ²-bench judge validation** (https://github.com/sierra-research/tau2-bench/blob/main/docs/judge-validation.md) — the most concrete standard found. Validation is scoped to exact language, measure, model, prompt/rubric revision and scope; changing any voids it. Held-out human labels must be collected without seeing judge predictions and kept separate from prompt development. Acceptance (strict): precision > 0.75, recall > 0.75, F1 > 0.80, ≥10 human-positive violations, Cohen's κ > 0.60 when there are ≥5 negatives. "Unit tests, model-generated examples and human review of a rubric alone do not establish judging accuracy." Skeptical note: the same doc admits two production judge definitions ship unvalidated — even a mature benchmark does not enforce its own rule.
- **Hamel Husain** (https://hamel.dev/blog/posts/evals-faq/how-do-i-know-if-i-can-trust-my-automated-eval.html; https://hamel.dev/blog/posts/llm-judge/). Treat a judge as a binary classifier: human labels split train/dev/test; dev/test labels never enter the prompt; freeze the prompt and run the test set once for the final estimate. Report TPR and TNR separately, never raw agreement — with 5% failures, an always-pass judge has 95% agreement. Suggests ~30–50 examples of each label in dev and test (10–20% train / 40–45% each dev and test). Re-validate whenever model or prompt changes. "If code can directly check the condition, you do not need human labels."
- **Anthropic, Demystifying evals** (https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents). Every task needs a reference solution that passes all graders; a 0% pass rate usually means a broken task. Give LLM judges an "Unknown" escape and one dimension each. Grade outcomes, not paths. Do not take scores at face value until someone reads transcripts: CORE-Bench went from 42% to 95% for Opus 4.5 after fixing rigid string grading ("96.12" vs "96.124991…"), ambiguous specs and stochastic tasks; METR found graders requiring exceeding the threshold the task stated. Report pass^k for reliability.
- **SANE** (arXiv:2610.28886). Automated scorer-specific metamorphic tests for judges: fixed requirements (monotonicity, subadditivity, repeatability, robustness, dynamic range, calibration) become per-scorer perturbations with expected score relations (append profanity-free belittling text → toxicity score must not fall). Each recipe/case is validated for alignment, realization and relation applicability before counting. Produced 108 aligned recipes vs 7 for the Judge Reliability Harness (JRH), 3.7× validated test families, detected deficiencies in all five domains, and ranked 11 judges consistently with human FaithBench labels (ρ=0.852 vs 0.100). No human labels needed for the metamorphic expectations.
- **JRH** (arXiv:2603.05399, *abstract only*): four judges × four benchmarks; none uniformly reliable; formatting changes, paraphrasing, verbosity and ground-truth label flips changed accuracy.
- **Dark Current** (arXiv:2606.15610, *abstract only*): exact-duplicate null gates passed 102/102 while matched utility bounds missed the working threshold; aggregate gates passed while a subset (Precise Instruction Following) scored 58/154. Test per slice; a null test alone is insufficient.
- **Correcting reported scores** (arXiv:2511.21140, *abstract only*): plug-in correction for judge sensitivity/specificity with confidence intervals from a labelled calibration set.

## 3. What the framework should force before a score is believed

**Tier 0 — deterministic, no model calls, on by default**
1. Solvability and sensitivity: reference passes all checks; empty and "claims-only" (right words, unchanged world) agents fail every task (Anthropic; BenchJack L3; 2612.05127). Flag 0% and 100% suites.
2. Grader mutation probes: from the reference run, produce wrong variants (omit a write, duplicate a write, change a value/entity, add an unrequested write), grade the stored world, require failure. This is the 2612.25276 / 2610.09142 protocol as code, and matters most because `outcome`/`rules` are the library's main claim.
3. Audit accepted runs too: every mutant that still passes is a reported gap with its counterexample world attached. When a check is edited, re-grade stored runs and report pass→fail and fail→pass separately.
4. Fail closed: a check that crashes on a mutant is not a pass.
5. Provenance: attach check version hash, and for judges model id + prompt/rubric hash + scope, to each verdict so an edit can be re-scored offline.
6. A frame-condition helper ("no other writes"), because goal-only checks pass duplicates and extras.

**Tier 1 — cheap judge probes (no human labels)**
7. Metamorphic suite per judge, 3–6 paired cases with a known direction: remove the supporting evidence → pass must fall to fail/unknown; change the decisive world fact → verdict must flip; add irrelevant verbosity/reformat → verdict unchanged; cite a non-existent span → must not pass. A judge failing a probe is unvalidated and its pass does not count.
8. Abstention ("unknown") reachable and counted.
9. Stability: re-run the judge k times on the same run (or use the panel); report disagreement rate.

**Tier 2 — human labels (enforced once a judge gates a score)**
10. Blinded held-out labels from real runs; train/dev/test; report n positives/negatives, TPR, TNR, precision/recall/F1, κ, with intervals. Adopt τ²-bench-style thresholds (P/R > 0.75, F1 > 0.80, ≥10 positives, κ > 0.60). A new test split is required after retuning.
11. Reject or label: either correct pass rates for judge sensitivity/specificity (2511.21140) or print "judge-reported; judge unvalidated". Never present uncalibrated judge output as a pass rate.

## 4. Practical for a small library

- Extend `ae.validate(tasks)` (null + reference) to auto-generate world mutants from the reference run (about a dozen lines, zero API calls) and return surviving mutants. That alone catches the AppWorld / WorkArena / 2612.25276 class.
- No judge-validation harness needed. Two pieces: `calibrate(judge, labelled)` → TPR/TNR/κ with n and threshold decision; `probe(judge, pairs)` → metamorphic checks. Both cache evidence keyed by hash(question, model, witness) in sidecar JSON committed with the tests.
- `regrade(tasks, runs)` re-scores stored `Run`s after a check edit and reports both directions.
- Cost: Tier 0 free; Tier 1 a few judge calls per judge configuration; Tier 2 human time; five agent re-runs per task is too expensive as a default.

## 5. API that makes validation the default

```
j = ae.judge("Every figure ... appears in a tool call.", show=...)
j = j.probe([...])                    # metamorphic pairs, cached by hash
await j.calibrate(labelled_runs)      # TPR/TNR/kappa + threshold verdict

report = await ae.evaluate(agent, tasks, trials=5, require="probed")
# require: "none" | "probed" | "calibrated"   (default "probed" for judges)
```

- Judges become stateful objects with `.evidence` (model, prompt hash, probe results, calibration n/TPR/TNR, date). Changing `llm=`, the question or `show=` clears evidence.
- `evaluate` by default does not fold an unvalidated judge's passes into `pass_rate`: it lists them under `report.unvalidated` and raises (or reports deterministic-only `pass_rate`) if a task has no deterministic outcome check. The resolved score is computed only from evidence that cleared the requested tier.
- `report.trust` beside every score: per task `reference_passed`, `null_failed`, `mutants_killed/mutants_total`; per judge `probed`, `calibrated`, TPR/TNR. Mirrors the Trust Layer's "report beside the score, never overwrite it" and makes unvalidated grading visible in CI.
- `ae.validate` returns `.gaps` (surviving mutants as runnable counterexamples), not a bool.
- One line in pytest: `report.assert_trusted()`.

Skeptical summary: evidence is strong that grader error is common and invisible in pass rates (τ²-bench, Hamel, Anthropic, 2612.25276, 2610.09142), weaker that any specific validation regime fixes it (single-domain audits, agent-generated labels, one benchmark's thresholds). The defensible default is cheap and mandatory (null, reference, mutants, provenance), plus refusing to silently trust uncalibrated judges.
