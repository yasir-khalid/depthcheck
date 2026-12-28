## Search path

Read [Gwern](https://gwern.net/search) and [Hollon's A Secret Web](https://blog.clew.se/posts/secret-web/). Engines were unreachable; jargon-switching and citation-chasing worked: "credibility assessment levels", "risk-informed credibility", "sim2real predictivity", "predictive reality gap" and "scenario validity criteria" reached primary texts; "LLM eval" vocabulary did not.

Chains: NASA-STD-7009B → Donà et al. 2026 → ASME V&V 40 (model risk = influence × consequence), ISO 34502 (J-STAGE review), ASAM OpenSCENARIO V2.0; and Kadian et al. 2020 → Paull & Courchesne 2020 (predictor vs teacher) → Muratore et al. 2022 (no benchmark for sim-to-real methods "based on the policy's target domain performance"). No NASA "simulation crediting handbook" exists; nearest are SWE-070 ("accredit ... for a specific use") and HDBK-7009 (iso.org: 403).

## Sources

**NASA, *NASA-STD-7009B, Standard for Models and Simulations* (2024-03-05)** — https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf. Splits credibility into a capability assessment at release and a results assessment per use, where proposed use is checked against documented "permissible uses". It "levies no requirements with respect to what levels to achieve ... merely that the levels be determined and reported." Levels are 0–4, "a discrete step function, with no intentions for partial credit"; combining factors "is not intended and should be avoided". Results must warn on violated criteria, assumptions or limits.

**Donà, Rusciano & Ciuffo, "Virtual Testing of Automated Driving Systems through Credible Simulations" (RSS 2026, arXiv:2609.03760)** — https://arxiv.org/abs/2609.03760. JRC framework adapting NASA-STD-7009. "Validation-only practices ... scale poorly when applied to complex, multi-tool simulation environments." Credibility is "not a binary property, but a context-dependent attribute linked to the intended use ... and the criticality of the decisions"; influence × consequence gives red/yellow/green criticality and sets the evidence bar. Extrapolation beyond its "validation domain" must be documented.

**Kadian et al., "Sim2Real Predictivity: Does Evaluation in Simulation Predict Real-World Performance?" (IEEE RA-L 5(4), 2020; arXiv:1912.06321)** — https://arxiv.org/abs/1912.06321. Nine navigation models run in Habitat and on a real robot. "We should primarily judge simulators not by their visual or physical realism, but by their sim2real predictivity." Their Sim2Real Correlation Coefficient (Pearson correlation of paired scores) was 0.18 for success; agents were "abusing collision dynamics to 'slide' along walls". Disabling sliding and noise raised it to 0.844. Real anchor: "40.5 hours"; simulation: "under 1 minute".

**ASAM, "ASAM OpenSCENARIO V2.0 – Development Update" (undated working-group page, c. 2020; accessed 28 Dec 2026)** — https://www.asam.net/active-projects/development-update-openscenario-v20. Draft ("subject to change"): test-case success criteria are distinct from "Optional scenario validity criteria, that allow one to check whether the scenario was executed according to expectations" — e.g. "changing lane ... may lead to scenario not generating the 'dangerous' or 'interesting' situation intended".

## What it changes for agenticevals

Our worlds are simulated: a dict, tool stubs, scripted peers, a checker. Credibility belongs to a **use** of a suite; the test is **predictivity**, not realism or internal validation.

**(a) Simple agents.** Keep the bar proportional (Donà's green class): a manifest declaring permissible use and `not_for` ("model X on 12 tasks under harness Y; not production failure rates, other models, multi-agent claims"); a per-task `valid_when` predicate (did the named difficulty occur — stale read returned, contradiction delivered); the existing `validate()`/`audit()` result. Without it a task passes having never posed the difficulty it names (ASAM's scenario that never generates the dangerous situation). Report the evidence profile, never an averaged "trust score". An anchor is cheap here: 20 human-graded real cases test whether prompt variants rank alike in suite and reality.

**(b) Complex agents.** A team or swarm eval is itself a multi-tool simulation — shared world, role prompts, handoffs, budgets, judge. Validating the outcome check does not validate the interaction model (is a peer's write immediately visible? are duplicates seen?), and there the simulator is exploited: our unflagged memos and uncalled claims were sliding along walls. Three additions: (i) "swarm beats single" or "flat topology survives faults" is a separate proposed use, checked against permissible uses, not implied by task passes; (ii) high-criticality comparative claims need a paired reality anchor of 5–9 configurations (e.g. single vs swarm, two models), scored by SRCC and ordering reversals — 100% simulated passes with SRCC 0.18 credit nothing; (iii) declare the validated domain (models, harnesses, task families, step ceiling) and flag extrapolation — a suite tuned as a teacher (our 57%→97% prompt fix) is no longer a clean predictor; keep a held-out anchor.

## One testable idea

Add `ae.credits(suite, use=...)`, a model-free profile per report: six rows at levels 0–4 with evidence pointers — verification (`validate` + `audit` kill rate), validation (second-checker agreement; `valid_when` coverage: share of runs where the decisive condition fired), robustness (`pass_all(k)`, twin variance), inputs (seeds, model/harness versions), review (`review(n)` done), use (claim inside permissible use and validated domain?). No average; gaps to author-declared thresholds printed. Test offline on the saved v0.2 reports and 27 mutants: remove one artefact at a time (audit, review, seeds, domain) and require exactly that row to drop; mark a mutant whose injected fault is swallowed and require validation to fall and a comparative claim to print "not credited". No API calls.

## Not verified

- ASAM page is an undated draft, not the standard. ISO 34502 via a J-STAGE review; ASME V&V 40 via PMC; other papers were excerpts, not numbered sources.
- No NASA "simulation crediting handbook" located; 7009B (in sections), HDBK-7009B snippets, SWE-070 used.
- Kadian: nine models, one room, one robot; 0.844 was tuned in-sample on those nine.
- Donà et al.: conference paper, "not yet systematically benchmarked across a large set of independent simulation toolchains".
