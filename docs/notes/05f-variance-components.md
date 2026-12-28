## Search path

Read gwern.net/search and blog.clew.se/posts/secret-web. Used jargon switching ("generalizability theory", "variance components", "facet", "D study") and reverse citation from Cronbach/Brennan and Bouthillier to agent-eval applications. The interrupted scout left `/tmp/opencode/05f` with Bouthillier et al., Cronbach front matter/TOC, Huebner & Lucht, and `borowiecki.*` — actually Hardy et al. (verified by `pdfinfo` and arXiv:2610.00651). Blogrolls were irrelevant here. Live lookup only verified titles and URLs.

## Sources

**1. Michael Hardy, Ruhana Azam, Anka Reuel, Mykel Kochenderfer, Sanmi Koyejo (2026), "Agent Evaluation Reliability: More Tasks Won't (Always) Fix An Agent Leaderboard."** arXiv:2610.00651, <https://arxiv.org/abs/2610.00651>. "Fixed model–scaffold systems are ranked reliably (Eρ2 = 0.935–0.994), while underlying-model reliability is substantially lower (0.148–0.841)." A Bayesian G-theory decomposition of 29,923 Holistic Agent Leaderboard rollouts (9 benchmarks, 54 models, 13 scaffolds) plus Harbor; separates model, benchmark, scaffold and interaction variance and projects D-studies. It admits (§E.5) that without repeated runs of the same cell, execution stochasticity and grading instability are confounded with the terminal interaction: separating them "would require repeated runs under the same recorded cell and, ideally, explicit grading replicates."

**2. Xavier Bouthillier et al. (2021), "Accounting for Variance in Machine Learning Benchmarks."** MLSys 2021, <https://arxiv.org/abs/2103.03098>. "Benchmarking a pipeline given a specific instance of these choices will not give an evaluation that generalise to new data, even drawn from the same data distribution." Data-split, initialization and hyperparameter variation dominate; randomizing more sources beat fixed-HPO repeated seeds at a 51× compute reduction. It also says its framework does not apply when models are fixed APIs and only test data varies — a limit for fixed-scaffold agent comparisons.

**3. Alan Huebner and Marisa Lucht (2019), "Generalizability Theory in R."** *Practical Assessment, Research & Evaluation* 24(5), <https://files.eric.ed.gov/fulltext/EJ1222666.pdf>. "G-theory also takes into account the design of a given study by specifying whether the facets are crossed or nested"; "The D study is used to identify the optimal number of conditions of each facet in order to maximize reliability." A tutorial: a G study estimates variance components; a D study projects reliability under a new allocation, covering crossed and nested item × occasion designs.

## What it changes for agenticevals

**Shared warning.** Reliability is claim-dependent, not a suite property. `Report.interval` and `compare()` assume one fixed system and one object of measurement; they shrink trials into per-task rates but never say which facet dominates. `pass_all(k)` is a reliability curve, not a generalizability coefficient: it estimates k future trials on the same fixed tasks and harness, not new tasks, judges, scaffolds or roles. State the object (fixed system vs model), claim (absolute vs ranking) and universe (tasks/scaffolds/roles). For a fixed system, scaffold differences are signal; for a model, scaffold×model is error. Bouthillier's lesson: randomize the arbitrary choices you want to generalise over (tasks, prompts, judges, scaffolds), not only seeds.

**(a) Simple agents (one call, single tool-caller).**

- Split task from trial (occasion), and judge if grading repeats. Saved reports are 4–8 tasks × 5 trials; three of 16 `evals/results/*.jsonl` are 100% everywhere, so between-task variance is unidentified, not zero. At ceilings/floors moment estimates collapse: report "unidentified" or regularize.
- `trials=5` and `pass_all(5)` give a stability check, not a variance estimate; five binary trials make coarse per-task rates. Report effective task and trial n.
- Re-grade saved traces with a second judge or rewrite the prompt on a frozen suite; report disagreement as rater variance. A same-model judge panel shares error: judges are raters, not ground truth.

**(b) Complex agents (teams, orchestrators, swarms, long-running).**

- `each(role, check)` is not role-variance analysis. It checks each member on its slice, missing roles become undecided, and a team can pass while one role is unreliable. Treat role, scaffold/harness and judge as facets; estimate role×task and scaffold×task components. In Hardy et al. inter-scaffold reliability is 0.151–0.852: changing only scaffold can change the winner with tasks fixed, and more tasks cannot remove that.
- A swarm multiplies execution and handoff variation. `compare(single, swarm)` answers "does this fixed swarm beat this fixed single agent on these tasks?", not "is orchestration better for the model?" Repeat across ≥2 scaffolds/topologies or make the narrower claim. Worker spans and `each` checks are not extra independent task evidence.
- Print a facet/identifiability table beside every score: levels, crossed or nested, repeated cells, confounded components. Trials identify execution noise for a fixed system; judge noise and role×trial need explicit replication or they sit in residual.

## One testable idea

Implement `Report.variance()` over saved runs (no API calls): pass=1, fail/undecided=0, drop invalid; fit beta-binomial or logistic-normal models for task and trial (plus role/scaffold/judge when exposed); return components, ICC-like reliability, and a D-study table for n_tasks × n_trials (and n_scaffolds for complex suites). Test offline: seeded simulator, 200 suites with known components across low/medium/high task variance and 0/1 rates; require median recovery error <0.05 and ≥90% coverage. All-pass 4×5 fixtures must return task variance "unidentified", not zero. Run on the 16 saved reports and assert projected intervals are never narrower than `Report.interval`. Pure pytest, fixed seeds, zero network.

## Not verified

Read Hardy et al.'s main text, abstract and §E.5/G.3, not all appendices; HAL/Harbor numbers are unreplicated here. `/tmp/opencode/05f/borowiecki.*` is their paper. Bouthillier's 51× result covers five deep-learning case studies; transfer to agents is analogy. Read Huebner & Lucht's overview/formulas, not R examples; Cronbach et al. (1972) only front matter/TOC, so no quote. The simulator and `Report.variance()` are unbuilt; no repo code changed.
