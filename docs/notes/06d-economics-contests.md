## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/) first. Direct fetches did the work. Jargon switches that paid: "winner's curse leaderboard", "benchmark-specific training shift bribery", "sabotage in contests", "tune-before-test"; reverse citations led back to Lazear & Rosen 1981 and Lazear 1989. Also read: Allouah, Duchi & Koyejo 2026, *Fast but False Progress* (false-benchmark-progress.com; arXiv:2609.32109); Singh et al. 2025, *The Leaderboard Illusion*; Gordienko, Schollmeyer & Kreuter 2026, *How Hard Is It to Rig a Benchmark?* (arXiv:2605.23628); Bong & Rinaldo 2022; Avenhaus, von Stengel & Zamir 2002, *Inspection Games*; Ben-Porath, Dekel & Lipman 2014. Literal "Jensen's alpha" appears on the SynthFin trading-agent leaderboard ("Alpha is annualized Jensen's alpha", public repo), not in general LLM-leaderboard research.

## Sources

1. **Sikun Xu, Raphael Thomadsen, Dennis J. Zhang, Heng Zhang (2026), "SOTA or Luck? The Winner's Curse in LLM Leaderboards."** arXiv:2611.22227, <https://arxiv.org/abs/2611.22227>. "Ranking noisy benchmark scores rewards sampling luck alongside genuine ability… a phenomenon we call the rank-induced bias." RULER, an m-out-of-N bootstrap, corrects position-wise inflation and reports tiers; on Tau2 Airline the leader falls 69.00→65.93 and 5 of 7 systems share the top tier.

2. **Yatong Chen, Guanhua Zhang, Moritz Hardt (2026), "Leaderboard Incentives: Model Rankings under Strategic Post-Training."** ICML 2026, <https://proceedings.mlr.press/v306/chen26gf.html>. Current benchmarks "induce games for which no Nash equilibrium between model developers exists"; equal small task-specific tuning before evaluation ("tune-before-test") yields "a unique Nash equilibrium that ranks models by latent quality."

3. **Jackson Wang (2026), "LLM Trading Agents Earn Beta, Not Alpha."** arXiv:2611.19530, <https://arxiv.org/abs/2611.19530>. "Market and style exposure accounted for a median 78% of the return, and the decisions did no better than random stocks of the same sector." In 91 runs, the return measured beta, not skill.

4. **Subhasish M. Chowdhury, Oliver Gürtler (2015), "Sabotage in contests: a survey."** *Public Choice* 164:135–155, <https://link.springer.com/article/10.1007/s11127-015-0264-9>. Sabotage is "a deliberate and costly act of damaging a rival's likelihood of winning the contest." "Sabotage levels increase in the prize spread"; narrowing the spread (Lazear 1989) and separating contestants spatially reduce it.

## What it changes for agenticevals

`compare()` already pairs on shared tasks with a t-interval; `validate()` rejects do-nothing. Missing: selection, feedback, rivals.

**(a) Simple agents.**

- **Best-of-k is another estimator.** `Report.interval` covers a system fixed in advance, not the best of k variants tried on the same 4–8 tasks. Record variants tried; if the suite picked the winner, report a selection-adjusted score or fresh-task replication, and tiers, not a #1. Raw pass rate is beta; alpha is lift over the reference and a same-cost baseline.
- **Ties dominate.** Report win/tie/loss; never count both-pass or both-fail as half a win. BT/Elo need a connected comparison graph and transitive skills (Bong & Rinaldo 2022); pairwise `compare()` avoids both.
- **Seed noise can exceed the gap.** Print trial spread beside every system difference; overlap means no rank (Wang: 5.2-point seed spread vs 8.7-point best–worst gap).

**(b) Complex agents.**

- **The rich report is the attack surface.** Outcome, rules, milestones, `each`, `within`, tokens, cost, traces are many feedback coordinates. Allouah et al.: 18 scores instead of 1 raise 8-submission selection loss from 1.43 to 4.29 pp, a false SWE-bench Verified leader appears in 2 submissions, and adaptive sample size grows exponentially with criteria. Separate debug mode (rich, dev tasks) from ranking mode (fresh tasks, scalar); mark `compare(single, swarm)` on a tuned suite post-selection. Scalar reuse stays cheap under Ladder rules; high-dimensional feedback does not.
- **Mean win rate, not mean score.** Guaranteeing top rank on BBH took 13 of 24 tasks under arithmetic mean, 22 of 24 under mean win rate (Gordienko et al.). Keep `compare()` pairwise; don't composite outcome, cost and critical path; print tiers so gaps carry no winner-take-all prize. Add a `sabotage` mutant (worker alters a rival's file, misleads a peer) to `audit()`. Compare only under equal preparation—same scaffold, tools, budget, retries, finish gate. Audits are an inspection game: verify top claims first and report false alarms (Avenhaus et al.; Ben-Porath et al.).

## One testable idea

Add offline `ae.rank_tiers(reports, mass=0.80, B=5000, seed=0)`: build the task × system matrix, draw B resamples of m = ⌊N^0.9⌋ tasks, re-rank, and return the RULER position adjustment b̂(k) = √(m/N)·mean(resampled score at rank k − full-sample score of that system), the rank probability matrix, 80% rank intervals and common-intersection tiers. Tests: a seeded two-tier simulator must cut rank-1 error from >0.5 pp to <0.3 pp; identical systems must yield one tier; every paired suite in `evals/results` (4–8 tasks) must return one tier or "too close to call" — 13 of 173 share the top tier even on 500-task SWE-bench Verified.

## Not verified

- No scholarly source uses "Jensen's alpha" for general LLM leaderboards; SynthFin (not peer-reviewed) and Wang's trading agents are the literal uses. Transfer is my analogy.
- Xu et al. is a preprint (RULER assumes i.i.d. tasks, fixed pool); Chen et al. is theory plus a Winogrande case study; Allouah et al. is a v0.1 artifact with deliberate attacks; Singh et al.'s magnitudes are disputed by Arena's reply; contest sources concern human contests.

Best find: ranking noisy scores selects luck — rank-induced bias inflates leaders and ties close systems (Tau2 Airline: 69.00→65.93, 5 of 7 tied on top).
Our 4–8-task suites cannot resolve a close leaderboard: any "best agent" table from them is mostly noise.
Worse for complex agents: rich per-role/milestone feedback plus repeated submissions makes multi-criteria benchmarks non-reusable.
Fix: add offline `rank_tiers()` (RULER-style bootstrap) and label `compare()` claims on reused suites as post-selection.
