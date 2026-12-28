# 04d — What docking and interoperability testing teach agent evaluation

Scouted 28 Dec 2026. All four sources below were fetched as PDFs or HTML and read directly (methods and results). They are from agent-based simulation, ecology/social simulation and distributed simulation, not LLM evaluation.

## 1. Search path

Generic searches for `"evaludation"`, `"docking" validation agent-based models` and `level 1/2/3 validation` returned a recent JASSS review, an economics working paper with the Level 0–3 scheme, and Arifin et al.'s abstract: a map, mostly consensus.

Following citations and authors led further:

- Arifin et al.'s references led to Axtell et al.'s 1996 docking PDF and JASSS's 2003 ["Model-to-Model Analysis"](https://jasss.soc.surrey.ac.uk/6/4/5.html) report; a [2024 JASSS review](https://www.jasss.org/27/1/11.html)'s references led to Will (2009).
- Marginalia (after retrying its bot-wait page with the returned token) surfaced [Wilensky & Rand (2007)](https://www.jasss.org/10/4/2.html) and [Galán et al. (2009)](https://www.jasss.org/12/1/1.html), which generic search had not ranked.
- An interoperability search led to Tolk & Muguira's 2003 workshop PDF. A wargaming branch led to [Youngblood et al. (2000)](https://secwww.jhuapl.edu/techdigest/content/techdigest/pdf/V21-N03/21-03-Youngblood.pdf) on VV&A for Wargame 2000, which separates verification, validation and *accreditation* and notes that separately acceptable models can fail in combination.
- Blocked: Mojeek (403), Clew (Anubis), Stract (404), Wiby (nothing useful), Lieu (connection refused), Internet Archive Scholar (session verification).

## 2. Sources

### A. Axtell, Axelrod, Epstein & Cohen (1996), *Aligning Simulation Models: A Case Study and Results*
[PDF (1995 preprint of the 1996 CMOT article)](https://www-personal.umich.edu/~axe/research/Aligning_Sim.pdf)

They modified Sugarscape to reproduce Axelrod's cultural-transmission model. Eleven of twelve comparisons were statistically indistinguishable; one 20×20 lattice failed (K-S 0.5 > 0.304; ACM mean 16.25, Sugarscape 9.23). The failure was informative: Sugarscape's activation rule differed from the original's sampling with replacement, and after conversion the discrepancy disappeared. They name three standards — **numerical identity, distributional equivalence, relational equivalence** — and warn that a null of distributional identity rewards small samples: "the smaller the sample, the higher the threshold for rejecting the null hypothesis, and therefore the greater the chance of establishing equivalence."

**For agent evals:** "equivalent" must be declared before comparison: exact verdicts, same outcome distribution, or same ordering/relations. A failed docking is a lead about a hidden implementation difference, not noise; non-rejection with few trials is not equivalence.

### B. Arifin, Davis, Zhou & Madey (2010), *Verification & Validation by Docking: A Case Study of Agent-Based Models of Anopheles gambiae*
[PDF](https://artefacts-discovery.researcher.life/full_text_files/DA-2/16/166b447c0e5631d3890c3f43185e1633/full_text/C2HjPpHxcol4qdQDS3bFYfrYWcxr8YY2G4YD3DXg5gg%3D.pdf)

Two independent implementations (Java and C++) were built from one fixed core model. Phase 1 found large output differences. Phase 2 built J2, "a simple clone of the C++ implementation", to rule out language, RNG and floating-point differences. Phase 3 iteratively docked J3. Docking exposed semantic bugs: J1 never reset an agent's age on becoming an adult, C++ computed `Ne` (the one-day-old-equivalent larval population) once per day while J1 recomputed it at every oviposition event, and C++ made eggs take two days instead of one. Verification (implementations agree with the spec) and validation (the concept is right for the mosquito biology) proceeded in parallel, iteratively. Even J3 and C++ were "not completely 'docked', especially in terms of the aquatic populations."

**For agent evals:** a second implementation is a bug-finder for the *evaluation*. A "clone arm" separates plumbing faults from task faults, and the valuable output is the list of ambiguities and their minimal reproductions, not a single pass/fail.

### C. Will (2009), *Resolving a Replication That Failed: News on the Macy & Sato Model*
[JASSS 12(4) 11](https://www.jasss.org/12/4/11.html)

After Will and Hegselmann failed to replicate Macy & Sato's PNAS model, the original authors released source code. Will found the central published result depended on an unstated accident: newcomers' market-entry propensity was overwritten from a second, unchanged variable and so never learned. The published paper never mentions this, yet it reproduced the original plots; correcting it made trust in strangers stay "below or near 0.2 for all levels of mobility" instead of rising roughly linearly from 0.1 to 0.7. His conclusion: "Computer programs may imply assumptions we did not want to implement."

**For agent evals:** a reference solution that passes proves solvability *with its author's code and world*, not that the written task specifies what the checks reward. A task whose reference only passes because of an undocumented implementation detail is not spec-complete; a second implementation from the brief is the test.

### D. Tolk & Muguira (2003), *The Levels of Conceptual Interoperability Model*
[PDF, 2003 Fall Simulation Interoperability Workshop](https://www.mscoe.org/content/uploads/2017/12/Tolk-Muguira-The-Levels-of-Conceptual-Interoperability-Models.pdf)

This workshop paper defines five levels: system-specific data (0), documented data (1), aligned static data (2), aligned dynamic data (3) and harmonized data/conceptual model (4). Level 2 means "everybody has the same thing in mind"; Level 3 must document dynamic state change, because protocol-compliant systems can still produce "fair fight" problems; Level 4 must document the conceptual model and what it leaves out. Crucially, "Not all simulation application domains require the same degree of alignment": data-only sequential use needs at most Level 2, training/testbeds normally Level 3, and parametric experimentation or analysis Level 4.

**For agent evals:** interoperability is not binary, and neither is grading evidence. Imported OTel spans may be technically readable (Level 1) and carry the same field names (Level 2) yet not preserve causal order, arguments or state effects (Level 3). Tools such as `requires`, `each` or `no_side_effects` should grade an imported trace only at the level its evidence supports, and return `undecided` above it.

## 3. One concrete, testable idea: `ae.dock`

Add an optional **spec-only docking** check for a suite, with a `DockReport` gating which claims it may support:

1. **Blind re-grade (cheapest).** A second checker, written from the public brief and initial world schema only — no access to `outcome`, `rules`, reference solution or old verdicts — grades 20–50 saved runs. Verdicts are discrete, so require numerical identity: 100% agreement, attaching each disagreeing run and both verdicts.
2. **Blind reference (stronger).** A fresh implementer writes a reference solution from the brief alone. It must pass the original checks; the original reference must pass the blind checker. For stochastic tasks, state in advance whether distributional or relational equivalence is required (Axtell).
3. **Claim gate (LCIM).** Saved-run verdict agreement supports claims about *these tasks* (Level 3). Cross-architecture claims ("swarm beats single", "this harness is cheaper") require Level-4 agreement on what agent, role, delegation and cost mean. An undocked suite keeps its task scores but withholds comparative claims.

The smallest eval needs a paragraph-long second checker; only serious suites need a blind reference. Test it on the current five suites: run step 1, count disagreements; also plant a known ambiguity ("does a partial refund satisfy `refund`?") and require `dock` to flag it. If neither finds anything, the probe had no power.

## 4. Limits

- Axtell's PDF is the 1995 preprint; I did not read the 1996 journal typesetting. Tolk & Muguira's 2003 paper has five levels (0–4); later LCIM versions add levels, which I did not use.
- Arifin et al.'s PDF is a discovery-site copy because the ACM page returned 403; the text matches the abstract, but final proceedings pagination is unverified.
- Evidence is from simulation and defense, not LLM evals. I did not test blind LLM checkers; a shared model writing both checks may share the misreading. Docking generates arguable ambiguities for a human; it is not an oracle.
