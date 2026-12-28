# 06b — Psychometrics for grading: task difficulty, judge severity, measurement error

## Search path
Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Mojeek 403, Stract 404, Marginalia only its help page. Web search with older vocabulary ("many-facet Rasch", "judge-free measurement", "rater severity", "kappa prevalence") and direct PDF fetches worked: 1990 Rasch memos, then forward to 2026 LLM-judge papers. Quotes checked against fetched PDFs.

## Sources
1. **Linacre, Wright & Lunz (1990), "A Facets Model for Judgmental Scoring", MESA Memo 61** — https://www.rasch.org/memo61.htm. Puts ability, task difficulty and judge severity on one scale: "A tempting way to organize a panel of judges might be for one judge to rate all the performances on one item, while another judge rates all the performances on another item. But this judging plan provides no way to discern whether a mean difference in ratings between the two items was because one item was harder, or because one judge was more severe." Network must be connected; a raw 25 (0.43 logits) out-measures a raw 33 (0.41).
2. **Gwet (2008), "Computing inter-rater reliability and its variance in the presence of high agreement", *BJP* 61:29–48** — https://doi.org/10.1348/000711006X126600. "With trait prevalence at the extremes, π, κ and G-index are all biased." Table 3: 94.4% agreement, π = −0.029; my arithmetic: κ = −0.023, AC1 = 0.94 (his prevalence-robust alternative).
3. **Sachdeva & Boudol (2026), "Rating the Raters: Rasch Measurement Theory for LLM Evaluation", EMNLP 2026** — https://aclanthology.org/2026.emnlp-main.735.pdf. Nine LLM raters, human-anchored: "LLMs systematically differ from human raters in severity, item-level calibration, question-order robustness, target-identity sensitivity, and rating scale use"; reversing item order raises severity (OR 1.31–1.84); "agreement alone cannot establish a functioning rating scale."
4. **Xiong, Huggins-Manley & Shin (2026), "Disentangling Severity and Centrality: Rater Effects in LLM-Based Automated Short-Answer Scoring", AIME-Con 2026** — https://aclanthology.org/2026.aimecon-sessions.17.pdf. "In a standard MFRM framework... restricted scale use cannot be directly separated from rater severity." For ten LLM raters, centrality was "strongly task-dependent"; omitting it moved severity estimates up to ~1.5 logits.

## What it changes for agenticevals
A verdict is a three-term log-odds — agent ability − task difficulty − judge severity; a raw pass rate confounds them. `Verdict` records no judge/rubric version, saved runs cannot be linked, and `calibrate()` checks one judge against labels.

**(a) Simple agents.** One judge absorbs severity into the intercept; never report "severity-adjusted" scores. Stamp reports with judge model, prompt/rubric hash and task set: changing any is a new instrument, and cross-judge comparison needs anchor tasks graded by both. At 95–100% pass (several of our suites) items have p≈1, zero discrimination: report "ceiling", refuse rankings. Adaptive selection should spend runs near p≈0.5 on a linked bank, tracking exposure (reused items contaminate; paired `compare()` needs common tasks). In `calibrate()`, never gate on κ alone: print prevalence, agreement, TPR/TNR and AC1 (or PABAK) beside κ; use ordinal Krippendorff α or ICC for graded rubrics.

**(b) Complex agents.** `each(role, judge(...))` multiplies raters, and the item is endogenous: a worker's item is the brief the system wrote, so a lead writing easy briefs can lift worker pass rates without raising team quality. Never rank roles or systems on `each()` rates as one scale; anchor role checks to fixed briefs or grade the top-level outcome. LLM severity moves with item order and evidence shown, centrality with task: a judge model name is no fixed ruler — re-estimate on anchors whenever judge prompt, `show=` or position changes. In single-vs-swarm comparisons, paired tasks cancel task difficulty, not a severity change when judge prompt or visible evidence differs. The `llm=[a,b]` panel turns severity disagreement into `undecided` (a non-pass), worst on borderline items; record verdicts per judge, estimate severity from overlap, predeclare the combination rule. Prefer world-state and trace checks (`outcome`, `requires`, `never`, `within`) where possible: judges drift, those checks do not; `audit`/`dock` test their validity.

## One testable idea
Add offline `ae.link_audit(records)`, rows `(system, task, judge, passed)`:
1. Graph judges↔tasks; systems in different components are `unlinked`: no severity, no comparison.
2. In a connected component fit `logit P = θ_system − b_task − c_judge`; report task difficulties, judge severities with SEs, separation reliability, homogeneity χ², raw-vs-adjusted rank flips.
3. Pytest, fixed seeds: simulate 6 tasks × 4 judges × 3 systems and assert recovery; a confounded case (A lenient-judged, B severe-judged; true θ_A < θ_B but raw A > B) must flip after adjustment and be flagged; a disconnected design returns `unlinked`. On `evals/results` (one judge per suite) the graph step should return "severity not estimable".

## Not verified
- Memo 61 is a 1990 working memo from rasch.org, accepted by *Applied Measurement in Education* but never published; I ran no FACETS or fit.
- 2026 LLM studies score hate speech/short answers, not agent traces; effect sizes may not transfer.
- Gwet's κ/AC1 for Table 3 are my arithmetic; its estimates table did not extract.
- Adaptive-testing/exposure sources were search results only, not read; that point rests on IRT logic.

Best find:
MFRM makes pass rate a design question: severity, task difficulty and ability are separable only on a network linked by common judges and anchor tasks.
LLM raters break the fixed-ruler assumption: severity shifts with prompt order and item, centrality with task.
At our 95–100% pass rates κ collapses (94.4% agreement can give κ≈0) while AC1 stays high, and ceilinged items carry no discrimination.
So stamp verdicts with judge/rubric version, run `link_audit` before any cross-system or cross-role ranking, and print "unlinked / ceiling / not estimable".
