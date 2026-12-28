## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Used primary texts in `/tmp/opencode/05d` (Kuncheva & Whitaker 2003; Brown & Kuncheva 2010; 2026 preprints), verified on arXiv, and fresh Page (2007) and Surowiecki (2004) downloads in `/tmp/opencode/05d_extra`. Jargon switches: `co-failure`, `double fault`, `behavioural entanglement`. Reverse citations surfaced a 2020 systematic review (snippets only). Mojeek 403, Marginalia bot wall; web search worked.

## Sources

1. **Kuncheva & Whitaker (2003), "Measures of Diversity in Classifier Ensembles and Their Relationship with the Ensemble Accuracy", *Machine Learning* 51:181–207** — https://lucykuncheva.co.uk/papers/lkml.pdf. Ten statistics over binary correct/wrong vectors — pairwise Q, correlation, disagreement, double fault; non-pairwise entropy, difficulty, Kohavi–Wolpert variance, κ, generalized diversity, coincident failure diversity. Quote: "our results raise some doubts about the usefulness of diversity measures in building classifier ensembles in real-life pattern recognition problems." DF and CFD cluster apart; "we recommend the use of Qav."

2. **Brown & Kuncheva (2010), "'Good' and 'Bad' Diversity in Majority Vote Ensembles", MCS 2010, LNCS 5997:124–133** — https://profgavinbrown.github.io/files/brown2010goodbad.pdf. Majority-vote error = average individual error − good diversity + bad diversity; good is disagreement on items the ensemble gets right, bad on items it gets wrong. Quote: "A larger value of the good diversity reduces the majority vote error, whereas a larger value of bad diversity increases the error."

3. **Kuai et al. (2026), "A Statistical Framework for Auditing Behavioral Dependence and Induced Bias in LLM Judges", arXiv:2604.07650** — https://arxiv.org/abs/2604.07650. It defines leave-pair-out item difficulty `d_t` (others' failure rate) and `BEI_w = (1/T) Σ (1−d_t)^w (Y_i,t Y_j,t − p_i,t p_j,t)`: easiness-weighted excess co-failure against a difficulty-conditioned independence null. Quote: "under independence, failures should disperse across a large hypothesis space, whereas coincident failures, especially on easy tasks or along identical incorrect options, provide statistically significant evidence of latent dependence." BEI correlates with judge over-endorsement bias (ρ = 0.51).

4. **Page (2007), "Making the Difference: Applying a Logic of Diversity", *Academy of Management Perspectives* 21(4)** — https://www.engineering.pitt.edu/contentassets/0192c0e1473b41a08c125c46e2a5dd51/making-the-difference--applying-a-logic-of-diversity.pdf. Four conditions for diversity trumps ability: hard problem ("Easy problems don't require diverse approaches"), competent solvers, diverse perspectives, and teams "more than a handful" from a large pool; then random diverse teams beat the best individuals.

## What it changes for agenticevals

What is missing is the **item × member correctness matrix**. "A single agent is a swarm of one" is right for tracing, wrong for collective intelligence: one member has neither diversity nor aggregation gain. Our suites (4–6 tasks, 2–4 workers) fail Page's fourth condition; single and swarm both at 100% after the fix fits his first.

**(a) Simple agents (one call, one tool-caller).** Within-run diversity is vacuous: `cross_agent_duplicates` is 0 and `each()` has one subject. The ensemble is trials or variants (L = k runs): build the matrix with runs as members and add **repeat-failure rate** — among a task's failed trials, the share with one canonical failure signature (same world diff or essential tool arguments). A task every trial fails is a universal failure; treat it as a suspect check or brief until read.

**(b) Complex agents.** Record per item (memo, ticket, claim) and member (worker, judge, verifier) whether right. Report: wrongness histogram; universal-failure list U; mean pairwise double-fault DF and Q; CFD; **excess co-failure** over a difficulty-conditioned null (difficulty from the other members' failure rate; permutation null; with 2–3 members, strata or trial baselines). Split disagreement into **good and bad diversity**: on items the run gets right it is cost; on failed items where a minority was right ("lost correct minority") it is the diagnostic to print by role. Roles are not diversity: measure error correlation, not wording; "researcher" and "critic" on one model are duplicate columns. If `compare(one, swarm)` shows no difference, say whether members were indistinguishable. Independence is broken by shared context and same-family panels; `calibrate` on `llm=[a,b]` should report common-mode error (runs every judge passes wrongly) beside split panels and flag judge/agent model identity. **Warning:** never make diversity a rule; it relates weakly to gain and can hurt. Keep it diagnostic only.

## One testable idea

Add offline `ae.collective(runs)` reporting: item × member correctness matrix, U and wrongness histogram, mean pairwise DF/Q and CFD, difficulty-conditioned excess co-failure, good/bad split, universal failures. Test on synthetic matrices: (i) independent given latent difficulty — high raw overlap, excess ≈ 0; (ii) identical workers — excess > 0 and "duplicated members" flag; (iii) shared blind spot on easy items — excess > 0; (iv) anti-correlated — negative. Run on saved `evals/results/*.jsonl` (run-level vectors) and parse `set_verdict` spans for member-level ledger vectors. If (i) is flagged entangled the null is wrong; if (ii) is not, the metric is useless.

## Not verified

- Mojeek 403, Marginalia interstitial; archives not tried.
- All four sources treat classifier or LLM outputs, not agent traces; transfer to graded or undecided verdicts is mine.
- Kuai et al. from arXiv v2; experiments are MMLU-Pro and MATH-500; "COLM 2026" is from the PDF header.
- Page from a Pitt reprint (OCR quirks); Surowiecki (2004) from an unofficial PDF, omitted for the source cap.
- Saved spans may not suffice to rebuild the per-memo matrix; unchecked.

Best find: raw agreement and co-failure are confounded by item difficulty, so overlap alone proves nothing.
Difficulty-conditioned excess co-failure (Kuai et al.'s BEI) is the transferable metric, from the item × member matrix.  
Disagreement on items the team already passes is cost; disagreement on failed items carries the signal.  
Page's conditions show a 4-task, 3-worker suite cannot test "swarm beats one agent."  
