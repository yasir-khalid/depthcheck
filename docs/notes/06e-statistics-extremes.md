## Search path

Read [Gwern's Internet Search Tips](https://gwern.net/search) and [Hollon's A Secret Web](https://blog.clew.se/posts/secret-web/). Jargon switches: "excesses over high thresholds", "maximum domain of attraction", "catastrophic failure conditions per hour", "single big jump", "elicitation probability", "flaw of averages". Web search and PDF fetches found the four sources; Crossref confirmed both journal records; Marginalia (`old-search`) gave no evaluation work. LLM tail-risk and RL catastrophe papers surfaced but are not used.

## Sources

**Bev Littlewood & Lorenzo Strigini, "Validation of Ultra-High Dependability for Software-Based Systems", *Communications of the ACM* 36(11):69–80, 1993** — https://openaccess.city.ac.uk/id/eprint/1251/1/CACMnov93.pdf
For 10^-9-per-hour aircraft targets: "if we want the posterior median time to failure to be, e.g., 10^9 hours, and we do not bring any prior belief to the problem, we would need to see 10^9 hours of failure-free working!" Testing cannot validate this; only strong prior belief and design can.

**Alexander J. McNeil, "Estimating the Tails of Loss Severity Distributions Using Extreme Value Theory", *ASTIN Bulletin* 27(1):117–137, 1997** — https://doi.org/10.2143/AST.27.1.563210
Applies Fisher–Tippett–Gnedenko and Pickands–Balkema–de Haan to 2,156 Danish fire losses via the generalized Pareto distribution. "The principal practical difficulty involves choosing an appropriate threshold. The theory gives no guidance on this matter"; "it is never possible to have enough data in an extreme value analysis." Deleting the largest loss moved his .999 quantile from 95 to 77.

**Sam L. Savage, *The Flaw of Averages* (Wiley, 2009/2012), ch. 1** — https://md.pbookshop.com/media/filetype/2/22/22c/20120512155451.pdf
"Plans based on average assumptions are wrong on average." In Red River, a dike at the average 50-foot crest sees no damage, but with a half chance of 55 feet "the average damage ... is $1 billion".

**Erik Jones et al., "Forecasting Rare Language Model Behaviors", arXiv:2502.16797, 2025** — https://arxiv.org/abs/2502.16797
Uses extreme-value theory to forecast one-in-a-million behaviours from small evaluations: "the largest observed elicitation probabilities predictably scale with the number of queries." Warning: "Since our forecast only uses the largest ten elicitation probabilities, the forecasts are sensitive to stochasticity in the specific evaluation set."

## What it changes for agenticevals

**Never average a catastrophe into a pass rate.** `pass_rate` weights a run that destroys data like one that missed a step. Add task-declared harm classes and amounts. Report: catastrophic runs/n with a one-sided upper bound, counts by class, S(x)=P(harm≥x), and the largest run's share of total harm. Keep catastrophes out of capability composites. "0 catastrophic" prints its bound (0/50: 5.8% at 95%), never 0%.

**No means through nonlinearities (Savage).** Mission risk is 1−(1−p)^T; resample whole runs, never report `pass_rate`^T as safety. E[p·L] exceeds E[p]·E[L] when severe runs fail more often, so products of averages understate.

**EVT fits severity, not unseen mechanisms (McNeil).** Fit peaks-over-threshold only to continuous harm with ≥25 exceedances; print the threshold scan, fit quality, and the refit without the largest run. If the .999 quantile moves >25%, print "tail not estimated". Zero events give no tail: report the bound plus written stress scenarios. Never-exercised mechanisms are audit/HAZOP work (05j).

**Label claims measured, extrapolated, argued, untested (Littlewood & Strigini).** Below roughly 1/n, targets cannot be measured; argue them from architecture (staged actions, caps, sandboxes, approvals) and hazard analysis. Prompt, harness or judge changes reset the argument.

**(a) Simple agents.** Harm is local to one call, capped at the tool's worst outcome. The tail is across prompts: each has its own failure probability; at scale 1−Π(1−p_i) the worst tasks dominate while the suite mean hides them. Print a worst-tasks table. Jones-style extrapolation needs many prompts, a held-out check and an "extrapolated" label. `pass_all(k)` is task reliability, not risk.

**(b) Complex agents.** Add survival by exposure (share rule-clean at every step, hazard per 100 steps, steps per run) and compare at matched exposure; per-run rate conflates safety with horizon. Workers share model, prompt, context and provider, so trials and roles are not independent; binomial and i.i.d. EVT bounds understate uncertainty, and `each(role)` misses catastrophic interactions. Read severity from the whole-run world diff; pair mean harm with max, top-1 share and S(x), because one cascade can dominate.

## One testable idea

Add offline `ae.harm_profile(runs, harm)`. Harm comes from task-declared weights on `never` rules (optional money/records from the world diff); missing task input is undecided, not zero. It returns catastrophic n/N with 95% bound, counts by class, empirical S(x), `top1_share`, and `tail_fit` only with ≥25 exceedances: GPD by method of moments, three-threshold scan, drop-max refit, "not estimated" if the .999 quantile moves >25%. Offline pytest, no model calls: seeded Pareto(α=2.5) and lognormal harm, n=100–5,000; assert refusal below 25 exceedances, ξ̂=0.4±0.15 for Pareto at n=5,000, and a warning after dropping the max. A 49-clean plus one harm-10^4 stub must print "1/50 catastrophic, 95% upper bound 9.1%; pass 98%; top-1 share 100%", changing no verdict.

## Not verified

- Littlewood–Strigini from the City repository PDF (superscripts restored); Savage from a 15-page Wiley excerpt; McNeil's data are fire losses and the 25-exceedance/25% gates are mine; Jones et al. is LLM elicitation, not agents; nothing was run.

**Best find:** EVT warns against itself: threshold choice, one extreme loss and dependent runs make tail fits on a few agent runs worthless; report bounded catastrophe counts, harm curves and exposure-matched survival.
**Second:** 10^9-hour safety claims come from architecture and hazard analysis, not testing.
**Third:** add a harm profile (catastrophe count and bound, S(x), top-1 share, gated POT fit), keeping catastrophes out of pass-rate composites.
**Fourth:** the offline `harm_profile` test (seeded Pareto; 49 clean + 1 catastrophe) checks this with no API calls.
