## Search path

Read [Gwern's *Internet Search Tips*](https://gwern.net/search) and [Hollon's *A Secret Web*](https://blog.clew.se/posts/secret-web/). Marginalia gave generic hits; Mojeek 403; Stract 404; Clew and scholar.archive.org served shells. Jargon switches worked: "not-reached / omitted item responses / plausible values" → PISA; "missing labels + model evaluation" → Dervovic & Cashmore; "selective evaluation + human agreement" → Trust or Escalate; "missing outcomes + bounds" → Manski. Abstract-only, dropped: Snorkel (needs independent checks), positive-unlabelled learning (its "selected completely at random" is the MCAR bet), conformal prediction with missing values (imputation keeps marginal, not pattern-conditional, coverage).

## Sources

1. **Donald B. Rubin, "Inference and Missing Data", *Biometrika* 63(3):581–592, 1976** — https://doi.org/10.1093/biomet/63.3.581. "It is appropriate to ignore the process that causes missing data if the missing data are 'missing at random' …" Origin of the missingness-mechanism framework (MCAR/MAR/MNAR); complete-case analysis needs the stronger MCAR assumption.

2. **Danial Dervovic and Michael Cashmore, "Model Evaluation in the Dark: Robust Classifier Metrics with Missing Labels", AISTATS 2025, PMLR 258** — https://proceedings.mlr.press/v258/dervovic25a.html. "Ignoring samples with missing values, a common solution, can introduce bias, especially when data is Missing Not At Random (MNAR)." PEMI draws missing labels from Bernoulli(p_i), usually a calibrated model's probability, and reports the metric's spread across draws; its MNAR tests assume the missing-positive rate.

3. **OECD, *PISA 2022 Technical Report*, 2025** — https://www.oecd.org/content/dam/oecd/en/publications/reports/2024/03/pisa-2022-technical-report_599753f0/01820d6d-en.pdf. "…the not-reached responses were excluded (i.e., treated as missing/not-administered), but the omitted and off-task responses were treated as incorrect." Skipped items count wrong; post-break-off items count missing. Ten "plausible values (also referred to as multiple imputations)" stand in for latent proficiency: "Plausible values are used to make accurate group-level inferences, but they should not be used to make any inferences about individuals."

4. **Jaehun Jung, Faeze Brahman and Yejin Choi, "Trust or Escalate: LLM Judges with Provable Guarantees for Human Agreement", ICLR 2025** — https://arxiv.org/abs/2407.18370. "Given a user-defined risk level α, … P(LLM preference on x agrees with human | LLM evaluates x) ≥ 1 − α." The judge abstains below a human-calibrated threshold; the reportable quantity is agreement at a coverage (>80% at ~80% on one Chatbot Arena subset).

## What it changes for agenticevals

The code separates `unknown` from `invalid`, then gives them opposite rules: `by_task` drops `invalid` as complete cases (unbiased only if MCAR), while `unknown` counts as a failed trial. Both are failures of measurement; "the harness failed, not the agent" applies equally to a crashed check, split panel or OTel import missing arguments. An all-invalid task makes `pass_rate` raise (`unscored`); an all-unknown task silently contributes 0%.

`pass_rate` is a worst-case lower bound printed as a point estimate, and `interval` has no missingness term: with 10% undecided that would all pass, the true rate can fall outside the Wilson interval. `compare()` reads differential undecidability as a capability difference — unknown counts 0 in each arm, and a task all-invalid in one arm is dropped. A swarm whose traces are harder to judge loses for being less legible.

Print `pass_rate` with coverage (decided share, by trial and task) and assumption-free bounds `[passes/N, (passes+undecided)/N]` (valid trials; or all attempted). A difference is bounded by `[b_low − a_high, b_high − a_low]`; if it straddles zero, `compare` says undecided. Impute only as a labelled MAR sensitivity analysis, from evidence the abstaining judge did not produce, never as an individual run's verdict in `review()`.

**(a) Simple agents** (one call, prompt, one tool-calling agent): coverage is near 100%, invalid rare and plausibly MCAR; counting a rare undecided as not passing is a defensible conservative default — provided it says "coverage 98%, bound [0.72, 0.76]", not a 95% interval that ignores the gap. A judge unable to parse a one-line answer is a judge bug.

**(b) Complex agents**: missing evidence concentrates here and is likely MAR/MNAR. Long runs hit outages, so invalid correlates with length and cost; dropping them removes the most fragile, most expensive trials. Judges must open longer traces, `each()` is undecided when a role did not run, panel splits grow. Missingness is task-clustered and differs by architecture: compare on common support (tasks decided in both arms), print coverage per arm and a missingness diagnostic.

`calibrate` counts abstention as an error in both `catches` and `accepts` and hides coverage. Report agreement at accepted coverage, set thresholds for a stated disagreement α on human labels (Trust or Escalate), and treat the rest as deferral with a visible human cost.

## One testable idea

Add `Report.missing()` (no model calls) returning coverage by trial and task, both bounds, and all-unknown tasks beside `unscored`; make `compare` bounds-based. Test offline on the saved `evals/results/*.jsonl` matrices: erase verdicts at 10/20/30% under MCAR, MAR (longest runs) and MNAR (failing runs), and compare current `pass_rate`/interval, bounds, and PEMI-style imputation against the known truth. Check interval coverage and how often `compare` flips a sign when true rates are equal but unknown is 2% vs 15% across arms. Prediction: the current interval under-covers under MAR/MNAR; bounds cover by construction; imputation wins only when its p_i model is right.

## Not verified

Rubin's quote is OCR of a scanned JSTOR copy. PISA's convention was read in its item-analysis and scaling paragraphs, not audited against its data. Trust or Escalate is binary pairwise and needs human labels; I read §1–2 and parts of §3, not proofs. Dervovic & Cashmore's MNAR results hold under their simulated p_i. Manski's originals were not fetched; the bound is arithmetic. Snorkel, PU and conformal papers: abstracts only.
