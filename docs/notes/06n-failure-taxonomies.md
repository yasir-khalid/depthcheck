## Search path

Read [Gwern](https://gwern.net/search) and Hollon's [A Secret Web](https://blog.clew.se/posts/secret-web/). Jargon switches ("incident reporting", "self-reporting bias", "lower-bound estimates", "soft data") reached aviation and incident-database primary sources; "trace taxonomy" surfaced TRAIL and "risk taxonomy" the AI Risk Repository (fetched, unused). Web search plus fetches; Marginalia worked; Mojeek 403, DuckDuckGo bot-check. Reverse citations led from the AIID paper to GMF, from ASRS to *Directline* 8 and the coding form, from Google Research to the ML Test Score.

## Sources

1. **Nikiforos Pittaras & Sean McGregor, "A Taxonomic System for Failure Cause Analysis of Open Source AI Incidents", SafeAI 2023 (CEUR-WS Vol-3381)** — https://ceur-ws.org/Vol-3381/17.pdf. GMF links goals, methods and technical failure causes, with passages, rationale, open labels and a confidence modifier: "Pair each classification with a confidence modifier, i.e., 'known' or 'potential', conveying near-certain or above-average degrees of certainty that C is relevant to the incident."

2. **Kevin Paeth et al., "Lessons for Editors of AI Incidents from the AI Incident Database", arXiv:2409.16425, 2024** — https://arxiv.org/abs/2409.16425. Reviewing 750+ incidents exposed temporal ambiguity, multiplicity, aggregate harms and epistemic uncertainty. "Inter-annotator variation can be reduced but not removed through iterative development of definitions, examples, and annotation processes." Some incidents involve no technical failure.

3. **NASA Aviation Safety Reporting System, "ASRS Database Statistics (1994)", *Directline* 8 (1996); "Report Processing"** — https://asrs.arc.nasa.gov/publications/directline/dl8_stat.htm; https://asrs.arc.nasa.gov/overview/report.html. Voluntary reports are "not obtained through a statistically valid sampling process"; counts are "definitive lower-bound estimates", not rates; intake is ~96% pilots, ~3% controllers, and one incident can fill several categories. "Each report received by the ASRS is read by a minimum of two analysts."

4. **Eric Breck et al., "The ML Test Score: A Rubric for ML Production Readiness and Technical Debt Reduction", IEEE Big Data 2017** — https://storage.googleapis.com/gweb-research2023-media/pubtools/4156.pdf. 28 tests in four sections: "half a point is awarded for executing the test manually ... A full point is awarded if there is a system in place to run that test automatically on a repeated basis." 

## What it changes for agenticevals

**`diagnose()` produces a lead, not an incident record.** One LLM reads only failed runs, storing one mode, one span, a reason. `unknown` and `invalid` runs are never seen; no confidence, evidence, second coder or disagreement; and the prompt demands the earliest step that would have prevented failure even when a task, check or harness is at fault. Add a `Finding` beside the verdict: `locus` (agent / task / check / harness / environment / judge / unknown), multi-label `modes`, `confidence` (observed / inferred / potential / unknown), evidence (span, check, output or world-diff path), rationale, coder, `variant` and `action`.

**(a) Simple agents.** One call has no hidden steps: evidence is the output and failed check, not a span; quote the output and skip the LLM reader. Coding is cheap: double-code every failure and print agreement. A hand-written prompt set is a lower bound, not a usage sample; no mode is "the most common LLM failure". Expect `locus=check` often.

**(b) Complex agents.** A failed run has several findings; keep `cause` as one lead, allow multi-label, cluster by `variant` before ranking. Spans make a finding `observed`; a judge's story is `inferred`; missing logs make it `unknown`. `invalid`, undecided checks and task/check contradictions are evaluation incidents. Near misses count: unkilled `audit` mutants, `validate` no-op passes, rule breaks with outcome pass. Double-code a sample and report disagreement.

**Use.** Print mode counts with denominator, unclassified share and "analyst-coded, lower bound". Every finding ends in an action or is marked open. Reporting must be non-punitive and independent enough that authors report task and harness defects; strip secrets and identities. Copy the ML Test Score: score collection, evidence, double-coding and feedback 0 / 0.5 / 1 (manual vs automated and repeated), taking the minimum. Today `diagnose()` merits at most 0.5 on classification, 0 on double-coding.

## One testable idea

Add offline `ae.ledger(runs, findings=(), audit=(), validate=())`. **Collect:** slots for every `fail`, `unknown` and `invalid` run, pre-filled with facts (checks, `error`, `invalid`, verdict spans); a slot per `audit` problem (uncaught/wrongly caught mutant → `locus="check"`, near miss) and per `validate` problem; a slot per task with no rules or side-effect check. **Validate:** reject a finding citing an absent span or check, `observed` without evidence, `inferred`/`potential` without rationale, an agent mode on a non-agent locus, empty `modes` without `unknown`, or a run with no `unclassified` entry. **Report:** runs, findings, unclassified share, by locus, by mode, confidence, variants, double-coded share, agreement, open actions. Pytest, no model calls: stub runs (pass, simple fail, `unknown`, `invalid`, team fail) plus `audit`/`validate` messages; assert mode totals exceed runs, `invalid` lands under harness, and bad findings (missing span, bare `observed`, `invalid` coded agent) fail; two coders over five runs print agreement only on the double-coded subset.

## Not verified

- GMF read; workflow is a proposal; live annotations uninspected.
- AIID facts are the September 2024 snapshot; ASRS read from web pages, not the database; 96/3 split is 1996.
- ML Test Score is Google teams, untested on evals. No code changed.

**Best find.** Failure classification is incident reporting under uncertainty, not a label on a failed run.
Each finding needs a locus, evidence, a known/potential confidence and a coder.
Suite counts are lower bounds and analyst leads, not prevalence; teams need multiple findings, variants and double coding.
Cheap fix: an offline ledger for unknown/invalid runs, eval defects and near misses.
