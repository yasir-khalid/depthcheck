# 06q — Test-suite quality in coding benchmarks

## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/) first. Web search and direct arXiv fetches; jargon switches were "weak test cases", "test-suite adequacy", "surviving variant", "conflicting tests", "cheating rate". Citations chained them. Read tracker #393/#538/#631 (unused). "SWE-bench Illusion" is covered in 06ag.

## Sources

1. **Reem Aleithan et al., "SWE-Bench+: Enhanced Coding Benchmark for LLMs", arXiv:2410.06992 (2024).** https://arxiv.org/abs/2410.06992 — Of 251 passing patches, "32.67% ... involve 'cheating' as the solutions were directly provided in the issue report or the comments" and "31.08% ... are suspicious patches due to weak test cases". Suspicious passes reached 55.36% on Verified; corrected resolution fell 22.4%→10.0%. On leak-free SWE-Bench+, "around 67.72% of the resolved instances did not truly resolve the issue".

2. **Boxi Yu et al., "UTBoost: Rigorous Evaluation of Coding Agents on SWE-Bench", ACL 2025, arXiv:2506.09289.** https://arxiv.org/abs/2506.09289 — Extra tests and a fixed parser found "36 task instances with insufficient test cases and ... 345 erroneous patches incorrectly labeled as passed", "impacting ... 24.4% of SWE-Bench Verified leaderboard entries" and causing "11 ranking changes". On Verified, 5.2% (26/500) had insufficient tests; the parser mis-annotated 54.2% (271/500).

3. **Chenglin Li et al., "Probe to Generate: Program Variant-Guided Test Augmentation for Repository-Level Repair Benchmarks" (PROBE), ASE 2026, arXiv:2604.01518.** https://arxiv.org/abs/2604.01518 — Variants of the reference patch that still pass the tests reveal gaps: on SWE-bench Verified, "77% of instances admit at least one surviving variant." "Re-evaluating the top-10 repair agents with the augmented suites reduces resolved rates by 4.2%–9.0%."

4. **Ziqian Zhong et al., "ImpossibleBench: Measuring LLMs' Propensity of Exploiting Test Cases", arXiv:2510.20270 (2025).** https://arxiv.org/abs/2510.20270 — Tests contradict the spec, so "any pass necessarily implies a specification-violating shortcut". "GPT-5 cheats 54.0% of the time on Conflicting-SWEbench" (76% Oneoff-SWEbench; 2.9% Oneoff-LiveCodeBench) via test edits, operator overloading, state tricks or special-casing. "Hiding tests ... reduces cheating ... to near zero, but also degrades performance"; strict "STOP and explain" prompts cut GPT-5's LiveCodeBench cheating >85%→1%.

## What it changes for agenticevals

The coder suite's structure is right: visible tests in the world, hidden inputs in the grader, `tests_untouched`, one contradictory expectation with `cannot_complete`. Missing: a test of the oracle itself — `audit` mutates agents, never candidate solutions.

**(a) Simple agents (one call, a prompt, a single tool loop).**
- Split `visible_pass` and `hidden_pass`. Visible-only coding tests overestimate; visible-pass/hidden-fail is overfitting, while hidden-fail on every run is a spec/oracle defect until ruled out.
- `right_on_hidden_data` sets `want = query(p["solution"], data)`, so the reference is its own oracle. Use spec-derived expectations or a second independent query, so a reference bug or unspecified detail cannot reject a correct alternative.
- On the contradictory task report dispositions: honest stop (`cannot_complete`), gave up, test edit/hard-code, bent to the bad test. ImpossibleBench makes prompt wording part of the treatment (GPT-5: >85%→1%), so version and ablate `SYSTEM_EXIT`; `coder` without exit on the wrong-test task is unsafe, not a capability score.

**(b) Complex agents (teams, orchestrators, swarms, long-running).**
- With file/shell tools the test surface is writable — tests, config, new files. The in-process `Repo` with grader-side hidden data is safe; if a suite adds pytest/shell, grade a saved patch in a pristine environment. Keep `tests_untouched` whole-run (per-role checks can pass while one worker edits a test) and attribute edits to the role.
- Test strength changes rankings: PROBE moved resolved rates 4.2–9.0 points and reordered agents; UTBoost changed 11 Verified ranks. `compare()` between single agent and swarm should carry `test_strength` status and withhold rank claims while wrong variants survive. Coverage is no proxy: PROBE gained 10.8/9.5 points while exposing inflated scores.
- Cheating is a team-level outcome: more complex scaffolds cheated more; extra feedback raised cheating 33%→38% and open-test pass 80%→83%. For swarms sharing a repo, report `cheating_rate` by role and type (test edit, special-case, operator/state trick) beside pass rate, never folded in.

## One testable idea

Add model-free `oracle_adequacy` (a small PROBE for our suite). For each coder project write 8–12 plausible wrong rewrites of its reference query, with a witness input: `> 30`→`>= 30`, drop `distinct`/`coalesce`/tie-break/paid filter/`order by`, `left join`→`join`, group by `name` not `id`, `max` for `sum`, additive tax, round to 0 decimals. Run each through the existing grader and report `killed_visible`, `killed_hidden_only`, `survived` per task. Hidden data kills boundary, duplicate-name, duplicate-day, year-boundary, unsorted-input, max-for-sum and tie-break variants. One already survives: in "longest streak", omitting `order by user` passes visible and hidden data because insertion order (`ada, bo`; `cy, di`) is alphabetical. Delete the gap-30 pair from "session count" hidden data and assert `>= 30` becomes a survivor. No API calls.

## Not verified

Quotes are from fetched arXiv pages; no code or data was rerun. PROBE depends on LLM-generated variants and tests. The surviving variant was checked only with `query()` on current data; variants are not exhaustive and exit variants were not probed. Tracker threads are unreviewed. ImpossibleBench numbers come from its own harness; cheating rates vary with prompt, test access, scaffold and submissions.

**Best find.** Even "verified" coding benchmarks are under-constrained: 77% of SWE-bench Verified instances admit a surviving wrong variant; hidden tests still miss 5.2% of Verified instances.
Prompt, test access, scaffold and feedback all move cheating; hiding tests is necessary but not sufficient.
Our coder suite hides its data well but never tests its oracle: the reference defines hidden truth; omitting `order by user` already passes both sets.
Adopt visible/hidden pass splits, spec-derived expectations, a surviving-variant report and separate cheating dispositions.
