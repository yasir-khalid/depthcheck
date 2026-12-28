## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Measurement vocabulary ("observer error-rates", "annotator agreement to noise models", "gold standard noise", "criteria drift", "adjudication") reached papers that "LLM judge calibration" did not. Also read: Cecil & Freedman 2026 (adjudicators disagree, α 0.05–0.15), Beigman Klebanov & Beigman 2010 (≈20% of RTE items are coin-flips), Hahn et al. 2012 (κ 0.71→0.73→0.80 over three guideline rounds, then frozen), the OSF qualitative prereg template, and `calibrate` in `checks.py`.

## Sources

1. **Dawid & Skene, "Maximum Likelihood Estimation of Observer Error-Rates Using the EM Algorithm", *JRSS C* 28(1), 1979.** https://dl.icdst.org/pdfs/files4/72000def5032e547726faf948cd958e8.pdf. Latent-class EM model (45 patients × 5 anaesthetists); it is "the smallest experiment which will yield point estimates of any value unless the raw data indicate a very high level of agreement."

2. **Beigman Klebanov & Beigman, "Squibs: From Annotator Agreement to Noise Models", *Computational Linguistics* 35(4), 2009.** https://aclanthology.org/J09-4005.pdf. "High overall agreement is neither sufficient nor necessary to distill some amount of highly reliable data from the annotated material." With 1,000 items and two annotators, 900 agreements at κ = 0.8 still carry up to 13.8% noise (95% confidence); a third annotator lowers the bound to 7.7%.

3. **Snow, O'Connor, Jurafsky & Ng, "Cheap and Fast – But is it Good? Evaluating Non-Expert Annotations for Natural Language Tasks", EMNLP 2008.** https://aclanthology.org/D08-1027.pdf. "on average it requires only 4 non-expert annotations per example to achieve the equivalent ITA as a single expert annotator." On RTE, ten crowd votes reach 89.7% agreement with experts (experts 91–96%; one vote ≈72%).

4. **Shankar et al., "Who Validates the Validators? Aligning LLM-Assisted Evaluation of LLM Outputs with Human Preferences", UIST 2024.** https://people.eecs.berkeley.edu/~bjoern/papers/shankar-validators-uist2024.pdf. "criteria drift, implying that it is impossible to completely determine evaluation criteria prior to human judging of LLM outputs." Nine practitioners revised criteria while grading.

## What it changes for agenticevals

**Both.** `calibrate` takes `[(Run, bool)]` — one anonymous label, no annotator, rubric version, round or evidence. Expect error: anaesthetists' per-item accuracy ≈0.76–0.88 and one crowd label on RTE ≈72%. Two labelers at κ = 0.8 still carry ≈14% consensus noise; three annotators cut the bound to 7.7%, five to 5%. Default to three blind labels per item; labels by the check's author or judge-visible are development data. Adjudicators also disagree (α 0.05–0.15); disagreement-selected pools bias error estimates. Sample stratified-random, never the judge's contested queue; report label reliability with judge TPR/TNR intervals and refuse claims below the label-noise floor.

**Dawid-Skene.** DS is a sensitivity analysis, not truth: at 30–60 runs × 2 annotators it is unidentifiable and boundary-prone. It assumes conditional independence and homogeneous item error; shared rubric, employer or LLM assistant breaks this; under dependence DS can be confidently wrong while majority vote is more robust. Use DS only with ≥3 labels, ≥100 items and drop-one-annotator stability; else report agreement and leave ties undecided.

**(a) Simple agents.** Most verdicts are code/world checks; label only free text, claim honesty and borderline rules. 40–80 stratified runs × 2–3 labels reveal gross judge error, not TPR to ±5%. Shallow tasks tolerate non-experts (4 crowd ≈ 1 expert); domain or security claims need experts.

**(b) Complex agents.** Label atomic claims and rule violations (false completion, missing evidence, duplicate side effect), not one global "pass"; aggregate by a declared rule. Record evidence shown (world diff plus named spans, not 200 steps). Expect lower accuracy than short-text figures; pilot and report agreement per topology and length bucket. `each(role)` labels by the scaffold's author share its blind spots; add an outsider.

**Process.** Pilot 15–20 runs, fix positive/negative definitions with examples, freeze and hash the codebook, then label a fresh stratified held-out sample, shuffled, judge hidden; log unit, frame, n, labelers, overlap, disagreement rule and exclusions; re-label or mark versions incomparable after rubric changes.

## One testable idea

Add `ae.label_report(labels, judge_verdicts=None)` and route `calibrate` through it, with `Label(run, annotator, verdict, rubric_hash, round)` records. It prints coverage by label count; per-annotator counts and positive rates (flag outliers); pairwise agreement and AC1; a Beigman–Beigman noise bound on unanimous items at 95% confidence for k = 2, 3, …; round-change rate; agreement per topology; and judge TPR/TNR with Wilson intervals beside the noise floor. Offline tests, no API calls: simulate 1,000 items, 800 easy and 200 coin-flip hard, k = 2 vs 3, and check 95% coverage and shrinkage with k; grade a simulated judge (TPR 0.85, TNR 0.95) against two noisy labelers and assert it prints "label noise floor 14%", not a clean 0.85; add a judge-copying labeler and require a correlated-rater warning.

## Not verified

- 0.76–0.88 is my diagonal sum of DS's Table 3 (OCR-noisy), not a DS statistic.
- Beigman–Beigman's easy/hard model ignores easy-item errors; examples are synthetic.
- Snow is 2008 short-text AMT, Hahn biomedical NER, EvalGen nine practitioners, Cecil & Freedman medical text; no agent-trace study surfaced; trace error rates are extrapolation.
- No code run; only this note changed; `label_report` is a design.

**Best find.** Consensus gold labels have a noise floor: two annotators at κ = 0.8 leave ≈13.8% noise among agreed items, three annotators 7.7%; experts agree on only ≈76–88% of four-way judgements.
So `calibrate` needs three blind labels per item under a frozen, hashed rubric, pilot and held-out rounds apart, and no adjudication in the disagreement queue.
Criteria drift makes the rubric part of the data: version it, re-label on change, keep the judge's author and verdict out.
Offline, `ae.label_report` prints agreement, the noise bound, drift and TPR/TNR beside it.
