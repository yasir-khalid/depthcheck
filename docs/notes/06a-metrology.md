## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/) first. Jargon switching did the work: "nomological network", "multitrait-multimethod", "differential item functioning" and "criterion deficiency" reached primary PDFs where "LLM eval validity" reached surveys. Cronbach & Meehl came from a Simon Fraser course page and psychclassics, Campbell & Fiske from a UBC reading list, the 2014 Standards from testingstandards.net. Its references led to Kane (2013) and Cizek (2012); a search surfaced Desai et al. (COLM 2026). Independent engines were blocked; no earlier note covers this.

## Sources

1. **Lee J. Cronbach & Paul E. Meehl (1955), "Construct Validity in Psychological Tests", *Psychological Bulletin* 52(4):281–302.** https://psychclassics.yorku.ca/Cronbach/construct.htm
   "One does not validate a test, but only a principle for making inferences." Construct validity without an adequate criterion: constructs live in a "nomological network"; validation is theory testing, not one coefficient.

2. **Donald T. Campbell & Donald W. Fiske (1959), "Convergent and Discriminant Validation by the Multitrait-Multimethod Matrix", *Psychological Bulletin* 56(2):81–105.** https://www.sfu.ca/~palys/Campbell&Fiske-1959-Convergent&DivergentValidation.pdf
   "In order to examine discriminant validity, and in order to estimate the relative contributions of trait and method variance, more than one trait as well as more than one method must be employed in the validation process." Every test is a "trait-method unit"; same-trait cross-method correlations must exceed different-trait same-method ones.

3. **AERA, APA & NCME (2014), *Standards for Educational and Psychological Testing*.** https://testingstandards.net/uploads/7/6/6/4/76643089/9780935302356.pdf
   "It is the interpretations of test scores for proposed uses that are evaluated, not the test itself" (p. 11). Messick's unified validity, codified here; five sources (content, response processes, internal structure, relations to other variables, consequences); construct underrepresentation/deficiency, construct-irrelevant variance/contamination, differential item functioning (p. 16).

4. **Desai et al. (2026), "What AI Benchmarks Actually Measure: Adapting Convergent and Discriminant Validity to Interrogate Fifty-Six AI Benchmarks", COLM 2026.** https://proceedings.colm.cc/paper_files/paper/2026/file/3b1bfefbed0481b7ff45a3b7a9837903-Paper-Conference.pdf
   "benchmarks that share benchmark design elements (e.g., task structure, score format) correlate more strongly with one another than benchmarks with the same assigned concept." 56 benchmarks, 53 models: same-concept safety benchmarks correlate weakly, capability concepts barely discriminate, design factors dominate.

## What it changes for agenticevals

**One validity argument per claim, not per suite.** `Task` has checks and budgets but no field for the capability claimed, the domain sampled, the unit measured (model-plus-prompt or whole configuration), or the intended use. `validate` / `audit` / `calibrate` read as validation but cover only scoring: `validate` is a floor/ceiling test, `audit` is sensitivity to author-written mutants, `calibrate` is judge–human agreement, `pass_all(k)` is repeatability. Add a `Claim` and print evidence by source — content (sampling frame), response processes (trace reading), internal structure (one capability or several?), relations (MTMM), consequences — with unsupported cells shown as gaps; relabel `validate`.

**Reliability is not validity.** For simple agents (one call, a prompt, one tool-calling agent) repeatability is cheap; threats are the scoring interface and content sampling. A one-call agent changes no world, so `outcome` is a text predicate: the parser is part of the instrument and format becomes construct-irrelevant difficulty. Add a parser-equivalence check (two parsers or humans agree; semantically equal answers in different formats grade alike) and a one-line domain statement. For a tool-calling agent whose world does not change, `no_side_effects` passes without evidence.

**Complex agents: the score belongs to a configuration.** For teams, orchestrators, swarms and long-running agents the unit is model × scaffold × topology × prompts × budget × tools. The README's prompt and environment changes moved pass rates 57%→97% and 63%→100%, so "the swarm's capability" is not a stable attribute; claims must name the configuration. Team performance is a formative composite (Bollen & Lennox, 1991) of outcome, rules, cost, critical steps and latency: report the vector, not one capability number. Outcome checks can pass broken handoffs, and `each(role, check)` grades briefs and answers — a different unit and instrument from the whole-run check; "the same checks work at every level" is a measurement-invariance assumption. Test DIF by architecture before `compare(single, swarm)`; the README's 100%-vs-100% table is at ceiling and supports no comparison.

**Unidentifiable today.** Author-written checks reading one world snapshot make `outcome` and `no_side_effects` agreement one method agreeing with itself. One trait (pass) and one method family leave convergent and discriminant validity unidentifiable; the COLM result predicts house-style suites share more method variance than construct variance. On the causal reading (Borsboom et al., 2004), `audit` tests only that deliberate errors move the score.

## One testable idea

`ae.mtmm(runs)`, an offline multitrait-multimethod table. From saved runs, build a runs × (trait, method) table: traits = outcome pass, all rules satisfied, claim honest; methods = code world-state check, saved `claims` judge verdicts (`evals/claims_test.py`), and deterministic trace fields (duplicate calls, step count, `diagnose` category). Compute correlations with bootstrap intervals, compare monotrait–heteromethod (convergent) with heterotrait–monomethod (discriminant) correlations, and report the method-variance share. Test the script first on synthetic 30×2×2 tables with known trait-driven and method-driven structure, then on the saved suites. Prediction: one stored pass verdict and one dominant world-snapshot method make convergent and discriminant validity unidentifiable, so the report prints "untested", not a number. No API calls.

## Not verified

- Standards: Chapter 1 and selected pages from the open-access PDF (pp. 11, 14, 16).
- Messick (1995), Borsboom et al. (2004), Kane (2013), Cizek (2012), Bollen & Lennox (1991): abstracts or key sections only, cited in passing.
- Desai et al.: abstract, introduction, §4.1–4.3; "assigned concepts" are author labels, not ground truth.
- Did not check whether any agent-eval framework already implements MTMM or DIF.
