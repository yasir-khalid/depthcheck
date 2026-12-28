# 06ae — World-model and calibration evals

## Search path

Read Gwern's Internet Search Tips and Hollon's A Secret Web (cached copies). Seed-term searches surfaced the current world-model literature; I followed references to primary papers and fetched PDFs. Jargon switching to "probability assessment", "Brier score decomposition" and "forecast verification" reached forecast calibration; an Internet Archive search found the 1981 DTIC report (OCR text). Independent engines failed (Marginalia bot wall, Mojeek 403, Wiby irrelevant). Causal and spatial-benchmark searches returned leaderboards; unused.

## Sources

1. **Warrier et al. (2026), "Benchmarking World-Model Learning with Environment-Level Queries", ICML, PMLR 306:133215–133246** — https://proceedings.mlr.press/v306/warrier26a.html. WorldTest/AutumnBench (43 grid-worlds, 129 tasks; 517 humans vs five frontier models) turns environment-level questions into acted tasks. "WorldTest evaluates agents purely through behavior in the derived challenge environment, without inspecting internal representations or relying on manual or LLM-based judging." Also: "Reasoning models often fail to update their understanding when faced with contradictory evidence … they tend to rely on those original rules in their predictions."

2. **Wang, Fan & Huang (2026), "Not All Errors Matter: Decision-Relevant Prediction Error Predicts Planning Quality", arXiv:2609.32322** — https://arxiv.org/abs/2609.32322. Controlled 8×8 gridworld, 55 models: total prediction error is weakly related to planning success (Spearman ρ = −0.25); decision-relevant error strongly so (ρ = −0.84). A 1% total-error difference came with a 60-point success gap (97% vs 37%), and rankings reverse across tasks at equal total error.

3. **Lichtenstein, Fischhoff & Phillips (1981), "Calibration of Probabilities: The State of the Art to 1980", DTIC ADA1019866** — https://archive.org/details/DTIC_ADA1019866. Review of probability assessment: "Overconfidence is found in most tasks; that is, people tend to overestimate how much they know." It restates Murphy's Brier partition into reliability and "resolution", which "reflects the assessor's ability to sort the events into subcategories for which the proportion correct is different from the overall proportion correct." Constant forecasts can be reliable with zero resolution.

4. **Luo, Wu, Zhang, Deshwal & Sun (2026), "Aligning Language Models with Selective Prediction", arXiv:2607.03528 (NeurIPS 2026)** — https://arxiv.org/abs/2607.03528. "Confidence calibration (CC) is not sufficient or necessary for selective prediction (SP)." In their QA experiments the best-ECE model (RLCR) loses on AURC and 10%-coverage accuracy to RLSR, which has higher ECE. They use risk–coverage (AURC; accuracy at 10/25/50%).

## What it changes for agenticevals

**Keep pass/fail on actions; do not add a belief dimension.** WorldTest makes every query behavioral and refuses to inspect representations. A "beliefs" check or world-knowledge quiz would grade a report, not the model; agenticevals already treats reports as claims. Where a belief changes the right action, the outcome tests it; otherwise an accurate belief is decoration. Exception: when a confidence, forecast or abstention is itself the deliverable, grade it as an output.

- **Selective behaviour (report, not check).** When a task lets the agent abstain, escalate or emit a confidence the world consumes, add `Report.selective()`: AURC, selective risk at fixed coverage (10/25/50%), coverage at target risk, and Brier reliability, resolution and uncertainty, per role. Do not report ECE alone: constant 0.9 has zero resolution and skill, and Luo et al. show the best-ECE model can lose on AURC. *Simple agent:* one pooled curve; no confidence field, no report; on 4–8-task suites give raw `(confidence, passed)` pairs and n, not a curve. `Verdict(None)` is the checker's "cannot tell", not the agent abstaining; abstention is an action in the world. *Complex agents:* per-role curves before pooling; worker and orchestrator confidence are different instruments. If an orchestrator acts on a worker's confidence, inject a confidently wrong worker; grade whether a check, not the confidence, catches it.
- **Belief updating (task pattern, multi-step only).** Add a twin where a rule the agent relied on changes silently and the outcome check depends on the new rule; `requires("read_after_change", action)` can enforce a fresh read. Pass/fail stays on the final world. Vacuous for a one-call agent; relevant to any tool-calling agent that can act on a stale read, essential for long-running ones.
- **Decision-relevant predictions (diagnostic only).** If you record what the agent expects before its decisive action, compare only the 1–2 fields the outcome check reads (DRPE). Never report a global "world-model accuracy" across tasks: relevance is task-relative. Never gate on it; model-free success is legitimate.

## One testable idea

Add `Report.selective()` as a pure function over rows `(task, role, confidence, passed)` from saved runs; no model calls, no clash with judge `calibrate`. Unit-test it offline on three synthetic 1,000-row tables: (a) constant 0.90 with 90% success — reliability ≈ 0, resolution 0, Brier skill 0, AURC 0.10; (b) constant 0.97 with 70% success — large reliability; (c) uncalibrated but discriminating, p≈0.60 for correct and 0.40 for wrong with 80% base success — worst ECE (~0.40) but best AURC (≈0.04), risk@25% = 0; it must rank above (a) and (b) on every selective metric. A fourth test permutes ties: identical output. This pins calibration ≠ selection; constant confidence gets no credit.

## Not verified

- DRPE is a single-lab preprint on one synthetic gridworld with a hand-built planner; transfer to LLM agents is untested.
- WorldTest: abstract, introduction, results, conclusion of the PMLR PDF; reasoning models, not tool-use agents; the belief-updating explanation is the authors'.
- Luo et al.: abstract, introduction, parts of §§2 and 4, limitations; appendix not read; QA tasks, not multi-step agents.
- Lichtenstein et al.: Internet Archive OCR of the 1981 DTIC report; 1982 book unchecked. Human, not LLM, calibration.
- WorldAA, CPG, WM-ABench were search hits only; unread.
