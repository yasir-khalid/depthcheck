## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/); search and direct fetches did the rest. Jargon ("quality economics", "testware ROI", "value of information", "expected net gain of sampling") found Wagner, CeBASE, Wilson, Madigan & Almond, Pfeiffer et al. and Nikolik; "evaluation under budget constraints" found EvalEval and HAL papers. Extracts in `/tmp/opencode/06w`.

## Sources

1. **Stefan Wagner, "A literature survey of the quality economics of defect-detection techniques", ISESE 2006** — https://arxiv.org/abs/1612.04590. Costs = setup + execution + removal + escaped defects × field cost; ROI = (r_X − d_X − o_X)/(d_X + o_X); later techniques see only what earlier ones missed. Removal rises from ~1 staff-hour (requirements review) to 3.5 (unit test), 8 (system test), 27 in the field: "unit-testing is very cost-efficient."
2. **Shull, Basili, Boehm et al., "What We Have Learned About Fighting Defects", IEEE Metrics 2002, 249–258** — https://www.cs.umd.edu/~basili/publications/proceedings/P95.pdf. CeBASE's qualification of the 100:1 rule: "Finding and fixing a severe software problem after delivery is often 100 times more expensive..." but "non-severe software defects after delivery is about twice as expensive as finding these defects pre-delivery." Early prevention had "a 5:1 or 10:1 payoff."
3. **Tuffaha et al., "A Review of Web-Based Tools for Value-of-Information Analysis", Appl Health Econ Health Policy 19:645–651, 2021** — https://pmc.ncbi.nlm.nih.gov/articles/PMC7613968/. EVPI is the value of resolving all uncertainty; EVSI values "a specific research study design". "When the EVPI appears to be small compared with research costs, additional research would not be worthwhile." Wilson 2015: ENGS = EVSI − cost.
4. **Ghosh et al., "AI evals are becoming the new compute bottleneck", EvalEval Coalition, 29 April 2026** — https://evalevalai.com/research/2026/04/29/eval-costs-bottleneck. HAL "spent about $40,000 to run 21,730 agent rollouts"; "k = 8 reruns per cell takes the $40K aggregate to roughly $320K"; rank-preserving compression is 100–200× for static benchmarks, 2–3.5× for agentic; "Cost-blind leaderboards now mislead by design."

## What it changes for agenticevals

**Both.**

- **Price checks by avoided loss.** Weight `audit()` mutant classes by share × loss if escaped; a check is worth the loss it uniquely prevents minus run and diagnosis cost. Zero-unique-kill checks are deletable; overlapping checks are substitutes; value depreciates (Nikolik 2012).
- **Put the decision and its EVPI on the report.** Declare the decision (ship, pick A vs B, block) and each wrong choice's loss. EVPI = expected loss now − loss with perfect information, the ceiling on any evaluation's worth; ENGS = EVSI − cost asks if an n × k × check design earns its price. An interval that cannot flip the choice is worth nothing: report "not worth evaluating".
- **Report cost per unit of evidence** as `spend × h²` (lower is better: 4× spend should buy 2× precision). `compare()` counts new spend over cached baselines and marks a pair `unresolved` when its half-width exceeds the decision margin; not deployment cost-per-pass.

**(a) Simple agents.** Non-severe, repairable defects (≈2:1) and cent-cheap runs make over-testing the likely error: five judge trials over 30 tasks can cost more than the wrong wording they prevent. Default to deterministic checks and one trial on a few tasks, escalating only when EVSI exceeds cost; buy clear briefs and early checks, where removal is cheapest.

**(b) Complex agents.** Escalation is steep and asymmetric (duplicate payments, collateral damage: the 100× class), while eval cost is rollout-dominated and multiplied by repeats. Weight rules and tasks by severity; fund prevention that designs out irreversibility (staged commits, undo, `no_side_effects`) before more trials; use a cheap deterministic stage to drop dominated configurations, then trials only on unresolved pairs; reuse stored rollouts. Middling-task subsets keep ranks but understated full-benchmark cost 20.4% (Srinivasan & Menzies 2026, abstract). Greedy evidence-per-dollar is myopic; one costly "biopsy" can beat many cheap tests (Madigan & Almond 1994).

## One testable idea

`ae.econ.plan(pilot, decision, costs)`: a pure-Python planner over saved per-task, per-trial results. Bootstrap candidate pass rates from the pilot matrix; for each design (n tasks, k trials, check set, fixed + per-run cost), simulate outcomes, apply the decision rule and compute expected loss. EVSI = expected loss now − mean post-eval loss; ENGS = EVSI − cost; return EVPI and the best design. Test offline in `tests/test_econ.py`: EVPI ≈ 0 and n* = 0 when candidates share a threshold side; optimal k rises as the gap shrinks; a cheaper deterministic check replaces an equal-detection judge; the planner repeats only unresolved pairs and matches fixed-k decisions for less. No model calls.

## Not verified

- Wagner/CeBASE data are 1980s–2002 industrial studies, equal-weighted, no agents; transfer is analogy.
- Boehm & Basili 2001 PDF failed extraction; figures via Shull et al. 2002. The per-phase "1:10:100" IBM chart is absent here and unverified.
- Tuffaha reviews VOI tools, not the method; Wilson's PDF was blocked, so its ENGS equation is from search-indexed text.
- EvalEval numbers are blog estimates, not invoices; $320K is a projection. Srinivasan & Menzies, Pilditch: abstracts; Nikolik: abstract/snippets; Pfeiffer: slide deck.

**Best find.** Severe post-release failures cost ~100× to fix, non-severe ~2×; budget by severity-weighted avoided loss, not check counts.  
EVPI caps an eval's worth; ENGS = EVSI − cost gates each design, so an interval that cannot flip the decision is not worth buying.  
Report cost per unit of evidence as spend × half-width² over cached baselines; complex rollouts dominate and k = 8 repeats roughly 8× the bill.  
Simple agents lose by over-testing; complex ones by under-pricing irreversible failures and repeating instead of staging and reusing.
