## Search path

Read Gwern's [Internet Search Tips](https://gwern.net/search) and Hollon's [A Secret Web](https://blog.clew.se/posts/secret-web/). Mojeek returned 403; Marginalia its bot-wait page; generic queries returned LLM-judge surveys. Diagnostic-accuracy vocabulary worked: "index test", "reference standard", "target condition", "spectrum bias", "certainty of evidence". QUADAS-2's Bristol page linked to the 2026 QUADAS-3; tool v1.2 downloaded as DOCX. BMJ, Annals and CMAJ returned 403, so I read Europe PMC XML (STARD 2015) and PMC (GRADE, Rutjes).

## Sources

**1. Bossuyt et al. (2015), "STARD 2015: an updated list of essential items for reporting diagnostic accuracy studies", BMJ 351:h5527** — https://pmc.ncbi.nlm.nih.gov/articles/PMC4623764/. Thirty items: 3, "the intended use and clinical role of the index test"; 15, "How indeterminate index test or reference standard results were handled"; 23, "Cross tabulation of the index test results (or their distribution) by the results of the reference standard"; 24, "Estimates of diagnostic accuracy and their precision (such as 95% confidence intervals)"; flow diagram (19); pre-specified cut-offs (12a).

**2. Whiting et al. (2026), "QUADAS-3: A Revised Tool for the Quality Assessment of Diagnostic Test Accuracy Studies", Ann Intern Med, doi:10.7326/annals-25-02104; tool v1.2, https://www.bristol.ac.uk/population-health-sciences/projects/quadas/quadas-3.** Four bias domains, judged per estimate. "Defining the ideal test accuracy trial serves as a benchmark for identifying how real-world deviations observed in a particular study may introduce risk of bias or raise concerns regarding applicability." Signalling questions include "Did the reference standard avoid incorporating the index test?"

**3. Schünemann et al. (2008), "GRADE: Grading quality of evidence and strength of recommendations for diagnostic tests and strategies", BMJ 336:1106–1110** — https://pmc.ncbi.nlm.nih.gov/articles/PMC2386626/. "test accuracy is a surrogate for patient-important outcomes, so such studies often provide low quality evidence for recommendations about diagnostic tests"; "if a test fails to improve important outcomes, no reason exists for its use, whatever its accuracy." Questions are patients, strategy, comparison, outcomes; downgrades cover risk of bias, indirectness, inconsistency, imprecision, reporting bias; pre-test probability matters.

**4. Rutjes et al. (2006), "Evidence of bias and variation in diagnostic accuracy studies", CMAJ 174(4):469–476** — https://pmc.ncbi.nlm.nih.gov/articles/PMC1373751/. In 487 studies, "Only 1 study had no design deficiencies." Accuracy rose with nonconsecutive inclusion (RDOR 1.5), retrospective collection (1.6) and "severe cases and healthy controls (RDOR 4.9, 95% CI 0.6–37.3)": "Severe cases are easier to detect with the use of the index test".

## What it changes for agenticevals

Every check or judge is an **index test**; the human label or oracle is the **reference standard**; the target condition is a genuinely bad run (false success, rule break, wrong world); prevalence is the suite's failure rate. `validate`/`audit` test the task; this audits the claim.

**Simple agents.** `calibrate` gives two percentages with no n, table, interval, or undecided count. For the README's 11/11 and 23/24: 11/11's Wilson 95% lower bound is 74%; at a 5% failure rate a "fail" flag's PPV is 56% (44% false alarms) versus 92% at the sample's 31% base rate. Print the 2×2 with an undecided row, intervals, LR+/LR−, PPV of fail and NPV of pass at the deployment base rate; state intended use (gate, triage queue, fallback) and a pre-specified threshold. Deterministic one-call checks need none of it. Do not headline kappa: at 2% failures and 95% agreement it is about 0.43; report raw agreement and predictive values.

**Complex agents.** QUADAS-3 is estimate-level: whole-run outcome, `each(role, check)`, rules and `claims` are different index tests with separate tables; do not pool them, or transfer a single-agent calibration to a swarm. Across suites, sensitivity and specificity are correlated; pool with a bivariate/HSROC model, not two independent averages. Record blinding and information: did the labeller see the check's verdict, were labels drawn from flagged runs (case-control-like), did the judge get `show=run.world.files`? That is STARD 13a and QUADAS-3's "same information as would be available when the test is used in practice". Final-state-only labels leave intermediate evidence acceptance unverified. Blatant mutants versus clean runs are the severe-cases/healthy-controls design: add borderline mutants and consecutive runs. Report flow (sampled → labelled → undecided → included); abstentions rise with long traces. Grade each claim GRADE-style: "pass 95% — Low: imprecision (4 tasks), indirectness (one model/harness), risk of bias (single-slip mutants)". If the pass rate already clears the deployment threshold, more runs cannot change the decision.

## One testable idea

Make `ae.calibrate` return a **DiagnosticCard** (pure function): 3×2 table; Wilson intervals; LR+/LR−; PPV/NPV at a caller-supplied prevalence; five risk flags (consecutive sampling, blinded labels, independent reference, pre-specified threshold, all sampled runs included); rule-based GRADE certainty. Offline seeded tests: a consecutive 1,000-run cohort (5% bad, sens 0.8, spec 0.9) must give PPV 0.296; a balanced blatant-mutant fixture must be flagged high risk; a 2%-bad, 95%-agreement fixture must print raw agreement and PPV, not kappa alone; labels copied from the check must trigger "reference incorporates index test"; the repo's 11/24 claims labels must yield PPV ≈ 0.56 at 5%.

## Not verified

QUADAS-3 was read from the official v1.2 DOCX (Annals article and Explanation & Elaboration returned 403; metadata via Crossref); STARD as Europe PMC XML. Rutjes's RDOR 4.9 rests on 5 studies (CI 0.6–37.3); its authors warn DOR can hide opposing sensitivity/specificity shifts. No code; figures are hand calculations.

Best find: a check is a diagnostic test, not an oracle.  
Report its 2×2 table, intervals, LR+/LR−, and PPV/NPV at the deployment failure rate.  
Calibrate on consecutive, blinded, borderline runs; flag case-control sampling and final-state `show=` as risk of bias.  
Grade every eval claim's certainty and name what would lower it.
