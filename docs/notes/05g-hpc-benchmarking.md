## Search path

Read Gwern's Internet Search Tips and Hollon's A Secret Web. Earlier notes cover other ground; a repo grep for Hoefler, Kalibera and MLPerf found nothing. The `/tmp/opencode/scout05g/` stash held the primary texts; live URLs returned 200 (MLPerf rules, audit, submission; Kalibera at Kent; Gray chapters 1, 11), except the ACM DOI (curl 403).

## Sources

1. **Hoefler and Belli, "Scientific Benchmarking of Parallel Computing Systems: Twelve Ways to Tell the Masses When Reporting Performance Results", SC'15, 2015.** https://doi.org/10.1145/2807591.2807644. Rule 4: "Avoid summarizing ratios; summarize the costs or rates that the ratios base on instead." Rule 1: report whether the base case is one parallel process or best serial execution, and its absolute performance.

2. **Kalibera and Jones, "Rigorous Benchmarking in Reasonable Time", ISMM 2013.** https://kar.kent.ac.uk/33611/. "We show how to establish the repetition counts necessary for any evaluation to be valid, and sufficient to provide the most precise result for a given experimentation budget." Variance splits by level (builds, executions, iterations): "repetition is most needed where most uncertainty arises" — pilot, estimate variance, allocate the budget, report effect-size CIs.

3. **MLCommons, "MLPerf Inference Rules", "MLPerf-Inference Audit Guidelines", "General MLPerf Submission Rules".** https://github.com/mlcommons/inference_policies/blob/master/inference_rules.adoc ; https://github.com/mlperf/inference_policies/blob/master/MLPerf_Audit_Guidelines.adoc ; https://github.com/mlperf/policies/blob/master/submission_rules.adoc. Closed "does not allow any retraining"; Open permits any model and retraining, labelled "MLPerf Open". "Benchmark implementations must be shared." "The same system and framework must be used for a suite result"; up to two submissions per round are audited, one chosen at random; "the burden is on the submitter"; failures "will be moved to open or removed".

4. **Jim Gray (ed.), *The Benchmark Handbook for Database and Transaction Systems* (2nd ed., 1993), ch. 1 and ch. 11 (Tom Sawyer).** https://jimgray.azurewebsites.net/benchmarkhandbook/chapter1.pdf and .../chapter11.pdf. Must be "Relevant ... Portable ... Scaleable ... Simple"; Sawyer: "a single trial; no excuses, no reruns. This prevents the escalating war of wizards."

## What it changes for agenticevals

**(a) Simple agents (one call, one tool).**
- **Same task, same checks, both scales.** Gray's "Scaleable": one `Task` set and one set of checks must run unchanged on a single call and on a swarm; extra role-specific checks make a comparison not like-for-like. When a swarm wins, print the single agent's absolute result under the same model, prompt, schema and budget (Rule 1).
- **Say when results are deterministic.** A temperature-0 one-call agent with a deterministic judge may not vary; Rule 5 says report this. Add `deterministic: true|false` to `Report`; `trials=1` then means checked determinism, not reliability.
- **Fix the ratio.** "Per-pass cost" is a ratio summary: report Δcost per run and Δpass rate with intervals; suppress per-pass cost at low pass rates. Bind the system-card gate to `compare()`, not bare `evaluate()`.

**(b) Complex agents (teams, orchestrators, swarms, long-running).**
- **Division and system card (MLPerf's answer to the war of wizards).** Each compared system carries a `SystemCard`: model version, decoding, harness commit, prompt and tool hashes, seeds, tuning spend on dev tasks; plus `division: closed | open`. Closed = fixed scaffold, model and prompts; Open = new scaffold, topology or retraining. `compare()` flags cross-division pairs; no card means "unclassified". Prompts edited after seeing suite results are dev; report a held-out set (our 57→97%, then 60→92%).
- **Pilot, then spend runs where the noise is.** Complex runs cost 3–14× more and vary whole-run; fixed `trials=5` wastes runs on stable tasks and under-samples unstable ones. Pilot, estimate variance (task, trial, judge, role), then allocate: more whole-run repeats if trial variance dominates, more tasks if task variance does. Report allocation and CI half-width; refuse smaller claims. One-call agents usually get more trials.
- **Audit the submission, not only the checks.** `ae.audit` tests checks against wrong agents; MLPerf audits submissions and downgrades failures to Open or removes them. Add an `ae.submission` bundle (runs, SystemCard, cost logs, seed) a third party can rerun on random tasks.
- **Report all runs, including unfinished ones.** Hoefler Rule 2 ("Specify the reason for only reporting subsets") bites here: long-running agents hit budgets and outages, and `pass_rate` drops invalid runs. Publish valid / invalid / undecided / budget_exhausted counts, cost per valid run, and an upper bound (Rule 11: `pass_any(k)`) against `validate`'s floor.

## One testable idea

Add `ae.plan_repeats(outcomes, total_runs)`, no API calls: input is a pilot matrix of binary outcomes or costs over tasks × trials from a stub or saved `runs.jsonl`; it fits a random-effects decomposition (task, trial, judge) and returns task count and trials per task under a fixed run budget. Offline test: (1) seeded synthetic tables under task-variance-dominant and trial-variance-dominant regimes; assert it recovers the regime and yields a narrower paired-difference CI than uniform `trials=5` at equal runs; (2) run it on saved expense-audit and SQL-repair runs and compare with the fixed `trials=5` used.

## Not verified

Texts from `/tmp/opencode/scout05g/`. MLPerf files are unpinned `master`; training rules on equal tuning budgets were not fetched. Gray's 1993 edition is from memory (PDFs dated 1998, "First Draft"). No code changed; 3–14× and 57→97% figures are this repo's.

**Best find (4 lines).**
MLPerf's machinery — Closed/Open divisions, shared code, random audits downgrading failures to Open — is the missing process layer.
Gray's "war of wizards" names our risk: tuning prompts on the eval suite turns a leaderboard into an arms race; use a dev/test split.
Kalibera & Jones: fixed `trials=5` misallocates effort; pilot, then spend runs where variance lives.
Hoefler & Belli's Rule 4 condemns "per-pass cost": report costs and pass rates separately, with intervals.
