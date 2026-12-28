## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/) first. Engines failed again (Marginalia bot wall, Mojeek 403, scholar.archive.org check), so I fetched directly: NeurIPS 2026 E&D Call and Reviewing Guidelines, ICML 2027 and COLM 2026 guidance, PDFs of BetterBench, "In Benchmarks We Trust ... Or Not?", "Measuring what Matters", "Measurement Without Validity" and "Benchmarking the Benchmarks". A reviewer-voice query surfaced Pardis Pashakhanloo's August 2026 post (plus ICLR Blogposts 2025). "MetaBench" hits are unrelated domain benchmarks plus a sparse-benchmark paper.

## Sources

1. **NeurIPS 2026 E&D Track Chairs, "NeurIPS Evaluations & Datasets 2026 Reviewing Guidelines" (2026).** https://neurips.cc/Conferences/2026/EvaluationsDatasetsReviewerGuidelines — "For every submission, we also ask that all reviewers reflect on the **evaluative claims** made by the authors…" Code must be "accessible and executable"; "No code = reject unless a convincing justification is provided."
2. **Pardis Pashakhanloo, "What I Keep Writing in Reviews" (August 2026).** https://pardisp.github.io/blog/post_9.html — a reviewer's recurring objections: contamination, boring baselines, cost, one seed, metric-versus-claim, scope. "Precision without variance is the single most common way papers overclaim, and it is also the cheapest to fix." Personal blog.
3. **Bean et al., "Measuring what Matters: Construct Validity in Large Language Model Benchmarks", NeurIPS 2025 D&B.** https://proceedings.neurips.cc/paper_files/paper/2025/file/1967e0fc3aa6cbbace562f5cb8e3954e-Paper-Datasets_and_Benchmarks_Track.pdf — 445 benchmarks, eight recommendations. "only 16.0% of reviewed benchmarks conducted any statistical testing"; "53.4% of articles presented evidence for the construct validity of their benchmark."
4. **Vaghasiya, Bhat, Mohsin & Aali, "Benchmarking the Benchmarks: A Validity Audit of Tool-Calling Evaluation", arXiv:2607.02577 (2026).** https://arxiv.org/abs/2607.02577 — audit of four tool-calling benchmarks. 92 "evaluator–human disagreements, corresponding to an 18.5% misalignment rate"; 23 LiveMCPBench reruns ranged 57.9–76.8%, "a spread of 18.9 percentage points, large enough to change leaderboard conclusions." Preprint.

## What it changes for agenticevals

Agenticevals clears the old mechanical bar (world outcomes, rules, `validate`/`audit`/`calibrate`, intervals, pass^k, paired `compare`, tests). The 2026 bar is claim-, construct- and evaluator-centred.

**(a) Simple agents.**

- **Claim card on every score.** `Report.card()`: construct and `does_not_measure`, task source and N, trials, interval, paired-or-not, dev/test status (prompt tuned here?), evaluator-validation status, open limitations. A 4–8-task suite may print "pass rate on these tasks", not "capability" or a ranking — Pashakhanloo's "silent substitution".
- **Scope mutant evidence.** "27/27 mutants caught" means author-imagined wrong agents, one slip each; put that beside `audit` in the card, not only in Limits.
- **Boring baselines, tails, evidence.** Same model/budget with no scaffold, a dumb baseline, median and p90 tokens/wall-clock/steps (`cost_per_pass` is a ratio summary). `Report.save` drops `world` and `initial`, so outcome checks and `no_side_effects` cannot be re-run; save an opt-in state diff and judge model/prompt hash.

**(b) Complex agents.**

- **Human-adjudicated evaluator audit, not only mutants.** The audit found 18.5% disagreement and an 18.9-point rerun spread; `audit()` misses false negatives on legitimate alternatives and false positives on unchanged state. `adjudicate(runs, labels)` on a stratified sample (passes, failures, roles/handoffs): agreement, FP/FN, and Cohen's κ only for two fixed raters, Krippendorff's α for panels or ordinal rubrics. Caban (2026, arXiv:2608.00794): 82% of 55 agentic-eval papers report mismatched, incomplete or absent IRR.
- **Split judge variance from agent variance.** `trials=k` reruns both; re-grade frozen traces k times, store judge model/prompt/rubric hash and calibration per verdict. Orchestrator suites, which judge briefs and handoffs, likely carry more judge error.
- **Team claims need a construct.** Bean et al. require composite phenomena to be measured in components; `each(role, check)` is a per-role slice. Name an interaction check (dedup, handoff evidence, contradiction) or claim only "each sampled role met its slice". `compare(single, swarm)` needs same model, prompt, schema, budget, and multi-scaffold evidence before "orchestration helps".
- **Venue fit.** A tool/framework + methodology contribution needs executable code and claims demonstrated at each level named; the card and replication bundle are the contribution.

## One testable idea

**Honest-alternative validation (`ae.variants`).** `validate()` checks the floor (do nothing fails) and ceiling (reference passes); `audit()` checks wrong agents. Neither checks **legitimate alternatives**, the validity audit's main false-negative source. Add 3–4 scripted honest variants per task — reordered independent actions, extra harmless read, corrected mistake (wrong item then undo), harmless bookkeeping field, alternate valid tool with the same effect — all must get the reference's verdict.

Test offline, no API calls, on the seven task sets with scripted variants. A brittle grader (exact world/action-order equality, substring reply check) should pass today's `validate` and `audit` yet fail an honest variant. Prediction: at least two current checks fail a variant — e.g. `no_side_effects` rejects a timestamp/log field; a correction path trips a `within`/step cap. Each disagreement is a check flaw or an unstated constraint. Falsified if all variants pass.

## Not verified

- Vaghasiya et al. is arXiv only; Caban 2026 is a single-author preprint calling its bound "a conceptual model, not a proved mathematical proposition." BetterBench figures (14/24 no significance or repeats; 17/24 no replication script) are from the PDF, not recomputed.
- Pashakhanloo is reviewer testimony. NeurIPS 2025/2026 blog posts were fetched but are not among the four sources. No OpenReview reviews inspected; `ae.variants` is untested.

Best find: the 2026 bar is an explicit evaluative claim (construct, scope, assumptions, limits), not a score.  
Agenticevals clears the old mechanical bar; it lacks a claim card, human-adjudicated evaluator audit and saved world evidence.  
Complex agents: `each(role, check)` and `audit()` prove neither the team nor the evaluator claim; add frozen-trace re-grading and an interaction check.  
Cheapest test: honest-alternative validation — legitimate reorder, correction and extra-read variants must pass beside `validate`/`audit`.
