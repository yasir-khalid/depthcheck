## Search path

Skimmed README, synthesis, notes 05a/05b and `report.py`. I started from `/tmp/opencode/reliab`, PDFs left by a cut-off scout (ASTM E3291-21, MIL-HDBK-781A, Mills & Poore 1988, Musa §9.0, CRGRAPH), recomputed their examples in Python and confirmed URLs by search.

## Sources

1. **ASTM International, *Standard Guide for Reliability Demonstration Testing*, E3291-21 (2021)** — https://www.astm.org/e3291-21.html. Zero-failure plans: "Suppose n = 22 units have been run ... and 0 failures were observed. Then at C=90% confidence the minimum reliability demonstrated is ... 0.90 ... an 'R90C90' value."
2. **Harlan D. Mills and J. H. Poore, "Bringing Software Under Statistical Quality Control", *Quality Progress* 21(11):52–55 (1988)** — https://trace.tennessee.edu/cgi/viewcontent.cgi?article=1034&context=utk_harlan. Cleanroom certification needs "a characterization of the intended use of the software, and the ability to sample test cases randomly from this usage environment", an oracle and a model. "With no debugging, clean room teams expect their codes to pass the statistical tests."
3. **U.S. DoD, MIL-HDBK-781A, *Reliability Test Methods, Plans, and Environments* (1 April 1996)** — https://everyspec.com/MIL-HDBK/MIL-HDBK-0700-0799/MIL_HDBK_781A_1933/. "A fixed-duration test plan must be selected when it is necessary to obtain an estimate ... or when total test time must be known in advance." Sequential (PRST) plans decide θ0/θ1 "with predetermined risks of error (α,β)", saving time only far from the boundary, at variable duration.
4. **John D. Musa, "Operational Profiles in Software-Reliability Engineering", *IEEE Software* 10(2):14–32 (1993)** — https://doi.org/10.1109/52.199724; §9.0 reprint at https://www.cs.colostate.edu/~cs530/rh/section9.pdf. "The operational profile is the set of independent operations that a software system performs and their associated probabilities"; "Making a good reliability estimate depends on testing the product as if it were in the field."

## What it changes for agenticevals

**Both.** n independent profile-sampled runs with zero failures demonstrate only R = (1−C)^(1/n); with r failures use the binomial/Beta bound. Five clean trials bound a run at 54.9% (95% confidence), 30 at 90.5%; R95C95 needs 59, R99C95 299. `pass_all(5)=1.0` from 5/5 hides a five-try session reliability as low as 5.0% (0.549^5), since session reliability is p^5. `pass_all` is an estimate, not a demonstration: add `demonstrated(confidence)` and `runs_needed(R, C, r=0)`, printing "30/30 zero failures = R ≥ 90.5% at 95% confidence; R95C95 needs 59". Tasks need an operation class and usage weight; success-run bounds hold only for probability samples from that profile; curated suites give weighted estimates. Certification is separate from debugging: freeze the suite, never patch the agent on it; any prompt, harness, model or judge change needs re-certification. A judge with calibrated false-pass rate e cannot certify above 1−e; `calibrate` first. MIL-HDBK-781 adds two-risk gates: declare target and unacceptable reliability, α, β and truncation; sequential results are accept/reject, never estimates.

**(a) Simple agents.** One call still has an input distribution: profile routine prompts, templates and languages, not five curated prompts; small suites should claim coverage, not reliability. Certification is cheap: 22–59 fresh profile-sampled runs, calibrated judge, untouched by tuning.

**(b) Complex agents.** The certified unit is the mission run, not a step or worker: m sequential stages at 0.99 cap mission reliability at 0.99^m (0.82 at 20, 0.61 at 50); profile classes need mission length and reports must show it. Workers share model, prompt and context, so 5 workers × 5 trials are not 25 independent units; `each(role, check)` does not multiply into a team claim. State accumulation and silent provider updates expire certificates; pin model version and date. Mills & Poore's MTTF = M·R^c per change is the analogue. Tier operations by criticality: routine R90C90 (22 runs), irreversible rule breaks R99C95 (299) or R99.9C95 (2995). Zero failures do not prove the hazard was exercised; hazard-weight the profile and inject faults.

## One testable idea

Add `ae.reliability(n, failures, confidence)` and `runs_needed(R, C, r=0)` (pure Python, bisection on the binomial CDF), surface them as `Report.demonstrated(confidence)` over task-level counts, and add `test_reliability_demo.py` with no model calls. Fixtures assert ASTM's examples: (22, 0, 0.90) → 0.9006; (22, 0) at R = 0.95 → C = 0.676; runs_needed(0.95, 0.95, r=3) = 153; (450, 16, 0.90) → at least 0.95, r=17 fails. Then: five passes in one task give 0.549, not 1.0; 30 passes over 6 tasks give 0.607, and extra trials on those tasks must not raise it; `pass_all(5)=1.0` from 5/5 gives a session bound of 0.050.

## Not verified

- Sources came from `/tmp/opencode/reliab`, fetched earlier; URLs found by search, not re-fetched. astm.org returned 403 to curl; the CS530 parent handbook is unconfirmed. CRGRAPH was read but unused.
- No source read addresses LLM agents; transfer and arithmetic are mine. Success-run bounds assume independent identically distributed runs sampled from the profile; shared models, same-task trials and curated lists break that.
- MIL-HDBK-781A assumes exponential failure times for hardware; I transfer only plan-selection logic. Cleanroom evidence is industrial, not controlled.

**Best find.** Zero failures in n independent runs demonstrates only R = (1−C)^(1/n): 5 clean trials claim 54.9% at 95% confidence, 30 claim 90.5%, and `pass_all(5)=1.0` can hide 5.0% session reliability.  
A certificate needs a weighted operational profile and a frozen, no-debugging run; tuning on it or changing prompt, model or judge makes it development testing.  
Sequential gates need two reliabilities, two risks and a truncation, and yield accept/reject, not estimates.  
Certify the whole mission for teams and long-running agents: stages multiply, workers share failure modes, and certificates drift with models and profiles.
