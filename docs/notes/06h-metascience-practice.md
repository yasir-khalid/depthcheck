## Search path

Read [gwern.net/search](https://gwern.net/search) and [blog.clew.se/posts/secret-web](https://blog.clew.se/posts/secret-web/) first. Primary sources: searches for "benchmark quality criteria", "preregistration predictive modeling", "independently reproducible machine learning", "leakage reproducibility crisis"; arXiv/NeurIPS/Stanford fetches; Crossref confirmed the DOI. Checked prior notes to avoid 02, 04d, 05b, 05f. Seen, not used: "Are We Done with MMLU?", BenchmarkCards.

## Sources

1. **Anka Reuel et al., "BetterBench: Assessing AI Benchmarks, Uncovering Issues, and Establishing Best Practices", NeurIPS 2024 Spotlight, arXiv:2411.12990** — https://arxiv.org/abs/2411.12990; criteria at betterbench.stanford.edu/methodology.html. 46 lifecycle criteria; 24 benchmarks scored 0–15. "17 out of 24 benchmarks do not provide easy-to-run scripts to replicate the results reported in the initial paper"; 14 of 24 report no significance testing or uncertainty. MMLU 5.5, GPQA 11.0. Criteria cover floors/ceilings and retirement, canary GUIDs/encryption and `training_on_test_set` against contamination, validated automatic evaluation.

2. **Jake M. Hofman et al., "Pre-registration for Predictive Modeling", arXiv:2311.18807, 2023** — https://arxiv.org/abs/2311.18807. Two-phase template: phase A before training declares question, variables, split, transformations, metrics, baselines; phase B before testing declares method, seeds, budget, exploratory analyses and "Have you in any way previously accessed the test data?". Six ML PhD students tried it; half would re-access test data after poor results. Deviations are allowed if "researchers … clearly state those deviations"; preregistration "does not directly address" a poor-proxy metric or unrepresentative data.

3. **Sayash Kapoor and Arvind Narayanan, "Leakage and the reproducibility crisis in machine-learning-based science", Patterns 4(9), 2023, DOI 10.1016/j.patter.2023.100804; arXiv:2207.07048** — https://arxiv.org/abs/2207.07048. Eight leakage types; "17 fields where errors have been found, collectively affecting 329 papers" (arXiv). Reproducible means code and data exist and "the data are correctly analyzed". Model info sheets demand arguments for clean train-test separation, legitimate features, and a test set from the claimed distribution. Four civil-war papers claiming complex ML beat logistic regression failed to reproduce.

4. **Edward Raff, "A Step Toward Quantifying Independently Reproducible Machine Learning Research", NeurIPS 2019** — https://proceedings.neurips.cc/paper_files/paper/2019/file/c429429bf1f2af051f2021dc92a8ebea-Paper.pdf. Reimplemented 255 papers (1984–2017) without authors' code: 162 (63.5%) reproduced. Code release "is important, but is not sufficient for determining reproducibility"; code availability was not significant (p = 0.213), author replies were (p = 6.01 × 10⁻⁸): 1 of 24 without a reply, 22 of 26 with one.

## What it changes for agenticevals

**(a) Simple agents (one model call, a prompt, one tool-calling agent).**
- **A report is a benchmark report.** State construct, mapping, floor and ceiling. `validate()` gives a do-nothing floor and reference ceiling, not a random baseline: add a random legal action (or answer) as a separate floor.
- **Check the answer is not readable.** The coder suite leaves `tests/expected.json` in `read_file`'s reach; hard-coding is caught only by the `no_cheating` judge. An assertion is not verification: move expected values out of view.
- **Pre-register metric, trials, stopping rule**; declare test data untouched (preregistration does not fix a weak construct). **Provenance:** model route/version/date, prompt/task/judge hashes, calibration. A second checker rebuilt from the brief is the test (04d).

**(b) Complex agents (teams, orchestrators, swarms, long-running).**
- **Leakage is structural.** Tools receive the whole world; any worker can read fields another must discover. Declare each role's visibility (what it may see, when) and a rule that nothing else was read. "Every feature is legitimate" becomes "every readable field was legitimately available then".
- **One confirmatory contrast; the rest exploratory.** Pre-register the primary claim (e.g. `compare(swarm, single)` on `pass_all(k)`); report `each()` role checks, critical path, duplicates and cost as exploratory. A prompt patch on the same tasks is test-set reuse: count exposures. Our 57→97% prompt fix is exploratory; the fresh-pile rerun was confirmatory.
- **Pre-register the retiring metric.** Pass rate can saturate while critical path (30 vs 167 steps) or cost (1.4×) still differs. Print floors and ceilings for every metric, including the reference solution's steps and tokens; switching to cost after a null result is a forking path.
- **Reproducibility and maintenance are evidence.** Keep seeds, per-trial world hashes, prompts, harness version, judge models, traces, a contact, versioned reports. Public `evals/` tasks need canary GUIDs and a no-training rule; a patched task is no longer held out.

## One testable idea

**`ae.plan()`: two-phase pre-registration and exposure ledger, offline.** `Plan` declares phase A (task hashes, primary metric, contrast, trials, judge, stopping rule, `invalid` policy) and phase B (scaffold, model, prompt hash, seeds, prior test access). `evaluate(..., plan=plan)` refuses changed task hashes and appends one row per call to a ledger. `report.confirmatory(plan)` is true only if outcomes match the plan and each task is on its first evaluation; else the report is exploratory and prints exposures and unregistered looks. Offline test, stub agents, two dummy tasks: first run confirmatory; rerun after a prompt edit exploratory (exposure 2); fresh-task plan confirmatory; `pass_any(2)` after declaring `pass_all(2)` flagged; five checks over three roles counted as unregistered looks. Replay `evals/results/` to count reused tasks.

## Not verified

Patterns full text blocked; 329 papers is from arXiv v1, the published abstract says 294 (unresolved). BetterBench covers no agent benchmarks and is self-scored. Hofman et al.: six participants, one task, no journal reference. Raff: one reproducer, pre-2018 papers, observational reply effect. MMLU/BenchmarkCards numbers from search abstracts.

**Best find.** A score is a research claim before it is a number.
BetterBench: 17 of 24 popular benchmarks lack a replication script; 14 report no uncertainty.
Raff: 63.5% independently reproduced; code release did not predict it (p = 0.213), author replies did (p = 6 × 10⁻⁸).
For agenticevals: add `ae.plan()` and per-role visibility audits; `validate`/`audit` test the checker, not the study.
