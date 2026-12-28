## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Jargon switches ("integrated shrinking", "metamorphic relation", "query partitioning", "mutation score") surfaced primary PDFs. Also surfaced: MacIver's Hypothesis posts on shrinking and stateful testing (2016), Rigger & Su (OOPSLA 2020), VibeCheck (arXiv:2609.05978), TestGen-LLM (arXiv:2402.09171).

## Sources

**1. Koen Claessen & John Hughes, "QuickCheck: A Lightweight Tool for Random Testing of Haskell Programs", ICFP 2000.** https://www.cs.tufts.edu/~nr/cs257/archive/john-hughes/quick.pdf
> "It is meaningless to talk about random testing without discussing the distribution of test data."

Executable properties, programmable generators, `classify`/`collect` distributions. In their case study 100 passes still hid that empty lists were 49% of `insert` tests; no shrinking here.

**2. Donald R. Slutz, "Massive Stochastic Testing of SQL", VLDB 1998.** https://www.vldb.org/conf/1998/p618.pdf
> "If a SQL Select executes without errors, there is no easy method to validate the returned values by observing only the values, the query, and the database state."

RAGS generated SQL stochastically, compared outputs across DBMSs, and simplified failing statements while "preserving the raising of the original error message" (not "equivalent to the original statement").

**3. T. Y. Chen, S. C. Cheung & S. M. Yiu, "Metamorphic Testing: A New Approach for Generating Next Test Cases", HKUST-CS98-01, 1998.** http://home.cse.ust.hk/faculty/scc/publ/CS98-01-metamorphictesting.pdf
> "We always assume that there are errors inside the software in spite of the apparently correct output produced from the current input."

Follow-up cases derive from successful input–output pairs; relations among outputs replace ground truth.

**4. Davide Molinelli et al., "Do LLMs Generate Useful Test Oracles? An Empirical Study with an Unbiased Dataset", ASE 2025.** https://homes.cs.washington.edu/~mernst/pubs/neurosymbolic-oracles-ase2025.pdf
> "LLMs generated oracles with average mutation score of 43% — similar to the 45% score of human-designed test oracles."

13,866 Java oracles from 135 projects created after 2024-09-01 (earlier Defects4J studies risk training leakage). Mutation analysis used four projects; about 40% of oracles failed to compile or pass, so 43% is conditional and most mutants survive.

## What it changes for agenticevals

`coder.py` grades only by `right_on_hidden_data`: exact equality with a hidden reference query on two or three fixed datasets — strong but unmeasured. The hidden sets hit ties, zero-order groups, a month boundary and an exact 30-minute gap; nothing reports that, and some clauses are missed.

**Missed clause:** in `"a test that is wrong"`, `round(..., 1)` passes visible and hidden: a generated invoice (`net=10, discount=33, tax=7`) gives 7.169, so the solution returns 7.17 and the mutant 7.2. And `query()` needs `rows[0]`, so an empty `orders` table raises IndexError.

**Metamorphic relations add a reference-free oracle.** Split customers/users into disjoint parts, run the SQL per part, merge, and compare with the whole-input result as a bag (ties unordered); this held for the reference on 200 random instances each. Adding a pending or refunded order must leave `missing customers` unchanged; shifting a user's times or duplicating an event leaves `session count` unchanged; duplicating a login day leaves `longest streak` unchanged. They miss uniform spec misreadings ("paid" vs all statuses).

**(a) Simple agents** (one call writes SQL or a test). Generate instances per labelled edge class, print class counts, and shrink only inside schema invariants: deleting a customer but keeping its orders yields an invalid, different case. Grade agent-written tests by mutation score against task mutants (broken report, hard-coded rows, round-to-1, tie-order swap, `>= 30`), not pass count or coverage.

**(b) Complex agents** (tool-calling or teams). Stateful testing belongs on the tool-call sequence: `tests_untouched` compares final files only, so an agent can edit `expected.json`, pass, and restore it. Generate `read_file`/`write_file`/`run_tests`/`cannot_complete` sequences; assert invariants after every step. If one role writes tests and another code, mutation-score the tests against independent mutants.

## One testable idea

Add offline `ae.sql_probe(tasks, n=200, seed=0)` (sqlite3 only):

1. Per project, a schema-first generator with labelled classes: empty, no qualifying order, tied totals, duplicate keys, minute/month boundary, duplicate day, fractional-cent output.
2. Run reference, broken and candidate SQL on all instances; report per-class counts, pass/fail by class, and distinct outputs so vacuous classes show.
3. Add two to four MRs per project (bag partition merge; invariances above) and a shrinker deleting rows/values while rechecking FK/domain invariants.
4. Acceptance: the `round(..., 1)` variant passes today's checks; `sql_probe` catches it on a fractional-cent instance; solution passes, broken query fails, an empty table reaches the reference; a uniform generator reports zero fractional-cent coverage; a fake sequence editing then restoring `expected.json` passes `tests_untouched` but fails the per-step invariant. An MR violated by the reference is a task defect.

## Not verified

- Shrinking and stateful testing rest on MacIver's posts and Hypothesis docs (read, not counted); no Hypothesis code ran; when QuickCheck gained shrinking was not traced.
- Chen et al. 1998 was read from an OCR'd scan; the MR review (Chen et al. 2018) was not read.
- Molinelli et al. cover Java unit tests and open-source LLMs; 43% is conditional on compiling and passing.
- The `round(..., 1)` gap ran locally through `evals.coder.query`; MR checks were spot checks, not proofs. No code changed.

**Best find:** the coder suite never exercises its rounding clause: a `round(..., 1)` solution passes every existing check; a generated 10/33/7 invoice exposes it (7.17 vs 7.2).
**Second:** QuickCheck's lesson is distribution, not volume: report which edge classes instances hit.
**Third:** metamorphic relations (partition merge; invariance to non-qualifying rows, time shifts, duplicate days) add a reference-free oracle, blind only to uniform spec misreadings.
**Fourth:** filtered LLM-written oracles rival human ones (43% vs 45%), so grade agent tests by mutants and check tool-call invariants per step.
