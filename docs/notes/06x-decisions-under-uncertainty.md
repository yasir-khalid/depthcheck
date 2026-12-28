## Search path

Read [Gwern's search tips](https://gwern.net/search) and [A Secret Web](https://blog.clew.se/posts/secret-web/). Jargon switched to statistics: "sequential probability ratio test", "average run length", "net benefit", "minimax regret". Wald was blocked live, so I read a Wayback copy; Champ & Woodall from Technometrics, Manski from cemmap, Vickers & Elkin from PMC.

## Sources

1. **Abraham Wald, "Sequential Tests of Statistical Hypotheses", *Annals of Mathematical Statistics* 16(2), 1945** — https://doi.org/10.1214/aoms/1177731118. The SPRT accepts H0, H1, or continues at each trial; with A=(1−β)/α, B=β/(1−α), errors satisfy α′ ≤ α/(1−β), β′ ≤ β/(1−α). "The independence of the observations is, however, not necessary..." (p. 130). It saves "at least 47 per cent" of observations for α, β in .01–.05.

2. **Andrew J. Vickers and Elena B. Elkin, "Decision Curve Analysis: A Novel Method for Evaluating Prediction Models", *Medical Decision Making* 26(6), 2006** — https://pmc.ncbi.nlm.nih.gov/articles/PMC2577036. NetBenefit = TP/n − (FP/n)(pt/(1−pt)); pt=10% prices a false negative at nine false positives. Accuracy metrics "do not incorporate information on consequences"; use is earned only where net benefit beats treating all and none.

3. **Charles W. Champ and William H. Woodall, "Exact Results for Shewhart Control Charts With Supplementary Runs Rules", *Technometrics* 29(4), 1987** — https://www.stat.cmu.edu/technometrics/80-89/VOL-29-04/v2904393.pdf. Exact ARLs: a 3σ chart has in-control ARL 370.40; adding the four Western Electric rules, 91.75. At a 1σ shift, 43.89 vs 9.22. "The in-control ARL for C1234 is only 91.75."

4. **Charles F. Manski, "Statistical Treatment Rules for Heterogeneous Populations", *Econometrica* 72(4), 2004** — https://www.cemmap.ac.uk/wp-content/legacy/resources/files/manski09_5.pdf. Minimax-regret treatment rules from experiments. "The maximin criterion always chooses treatment zero, regardless of the sample data." Minimax regret is well approximated by the empirical-success rule; its finite-sample penalty shrinks exponentially with N.

## What it changes for agenticevals

An eval is a test; a gate is a decision rule. It should print α = P(block a good release), β = P(ship a bad one) — a confidence lower bound is only α — plus its harm ratio and the default it beats.

**(a) Simple agents.** Trials are cheap and near-independent. Plot a decision curve: net benefit of gating at harm ratio r (false-ship / false-block harm) against always-ship and keep-incumbent, minus eval cost. A gate that never beats both defaults is not a gate; with 4–8 tasks it usually is not, and the report should say so. Use Wald's SPRT instead of one fixed-n look: ship at LR ≥ (1−β)/α, keep at LR ≤ β/(1−α), else sample; it bounds both errors and roughly halves observations at decisive outcomes, but samples more near the boundary and gives no estimates. A 3σ chart over repeated runs is defensible (false alarm every ~370 runs); Western Electric rules cut 1σ detection from 44 to 9 runs but fire falsely every 92.

**(b) Complex agents.** (1) Wald's bounds allow dependence only for a joint-distribution likelihood ratio; a Bernoulli SPRT on worker outcomes has no guarantee, so gate paired whole-mission outcomes or use a randomization test. (2) Gating m roles separately at α gives a team false-block rate 1−(1−α)^m: 23% at five roles, 40% at ten — gate once or pre-declare a gatekeeping rule. (3) Mission pass is a product of stage rates, so per-stage gains and risks compound. Across {incumbent, agent, team}, report minimax regret: maximin keeps the incumbent forever, and with small n the regret bound stays as large as the effect — a principled "cannot tell." Chart leading indicators (critical-path steps, retries, tokens) before pass rate; correlated trials make textbook ARLs optimistic, so recalibrate after any model, prompt or harness change. Ten independent slices with the same rules false-alarm every ~9 runs.

## One testable idea

**`ae.gate()` plus an offline calibration test.** Given paired outcomes, `gate(alpha, beta, harm_ratios)` decides ship / keep / keep-sampling from Wald's SPRT boundaries and prints net benefit across harm ratios against always-ship and keep-incumbent (minus eval cost) plus a minimax-regret bound. Offline, no API calls: 2,000 seeded binomial pairs, p0=0.70, p1 ∈ {0.70, 0.73, 0.80}; assert P(ship | p1=p0) ≤ β/(1−α), P(keep | p1=0.80) ≤ α/(1−β), and at p1=0.70 or 0.80 fewer trials than a fixed-n test; show "peek and stop when a 95% CI excludes zero" inflates false ships. Simulate normal series to reproduce 370.4 and 91.75; AR(1) data (ρ=0.5) should break them.

## Not verified

- Wald read from a 2026 Wayback snapshot (pp. 118, 127–131, 148–149); Table 1 and between-hypothesis ASN not inspected; the 47% saving assumes a normal mean, known variance.
- Champ & Woodall and Manski assume independent normal data and randomized experiments; no agent data was tested, the transfer is mine, and AR(1) inflation is my prediction.
- Vickers & Elkin assume threshold independent of predicted probability; agent gates have pass counts, not probabilities. No code was run.

**Best find.** Wald's SPRT turns a gate into a two-risk test: declare α (block a good release) and β (ship a bad one), stop at LR ≥ (1−β)/α or ≤ β/(1−α); the bounds tolerate dependence given a joint likelihood ratio.
A pass rate plus interval prices neither error; a decision curve at the harm ratio can show the gate is worth less than always shipping.
Western Electric rules cut 1σ detection from 43.9 to 9.2 runs but in-control ARL from 370.4 to 91.75: four times the false alarms, multiplied across dashboards.
Manski's minimax regret, not maximin or p < .05, frames incumbent vs team: maximin never switches, and small suites carry regret as large as the effect.
