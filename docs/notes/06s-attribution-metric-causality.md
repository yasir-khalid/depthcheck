# 06s — Credit assignment: Shapley, counterfactuals and Steiner's process loss

## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/) first. Jargon switches did the work: "process loss", "disjunctive task" and "assembly bonus effect" reached group-productivity sources; "counterfactual baseline marginalises out" found COMA; "leave-one-out bottleneck agent attribution" found *Agents that Matter*, whose references led to Shapley/Owen/Myerson. Steiner's book on Archive.org is lending-only (search-inside 403); I used two restatements. RAND P-295 is image-only; I OCR'd pp. 4–9.

## Sources

**1. L. S. Shapley, "A Value for N-Person Games", RAND P-295, 1952** — https://www.rand.org/pubs/papers/P295.html
Axioms of "symmetry", "efficiency" ("a distribution of the full yield of the game") and "law of aggregation" determine uniquely φ_i[v] = Σ_{S⊆N\{i}} [|S|!(n−|S|−1)!/n!]·[v(S∪{i}) − v(S)]. Corollary: φ_i[v] ≥ v({i}), with equality "if and only if i is a dummy".

**2. Ivan D. Steiner, *Group Process and Productivity* (1972), via two fetched restatements.** B. W. Jorgensen, "Group Size: Its Effects on Group Performance and on Individual Acquisition of Knowledge" (1973), https://files.eric.ed.gov/fulltext/ED076915.pdf: "Actual Productivity Is Potential Productivity−Losses Due to Faulty Process (Steiner, 1966, p. 274)." M. E. Shaw & N. Ashton, "Do assembly bonus effects occur on disjunctive tasks?" (1976), https://doi.org/10.3758/BF03335201: additive depends on "the average competence", conjunctive on "the least competent group member", disjunctive on "the most competent person"; groups beat best-member prediction on 1 of 4 tasks: actual = potential − process loss "plus assembly bonus effects".

**3. Jakob Foerster et al., "Counterfactual Multi-Agent Policy Gradients" (COMA), AAAI 2018** — https://arxiv.org/abs/1705.08926
Joint actions "generate only global rewards, making it difficult for each agent to deduce its own contribution to the team's success." COMA's "counterfactual baseline ... marginalises out a single agent's action, while keeping the other agents' actions fixed".

**4. Lu, Huang, Lin & Lee, "Agents that Matter: How Subtle Choices Shape Agent Attribution in Multi-Agent Systems", arXiv:2605.27621v2, 2026** — https://arxiv.org/abs/2605.27621
Attribution is an "intervention-conditioned cooperative game": "Attribution scores are therefore defined relative to an evaluation query, rather than as a universal importance score." "Agent importance is intervention-dependent rather than intrinsic"; introspective LLM removal disagrees with actual ablation "on 30–52% of PlanCraft cases".

## What it changes for agenticevals

**Simple agents.** One player collapses Shapley to φ = v({1}) − v(∅) and process loss to zero: `task_type` and credit fields must default to "n/a", never 0. Step credit is COMA's move with a declared default action; `diagnose` localises but does not price it, and the default (no-op, retry, original) must be named.

**Complex agents.**
- **Wrong baseline for disjunctive work.** `compare(single, swarm)` sets n workers against one solo agent; the null on a disjunctive task is **best-of-n solo** at matched tokens and steps, since the max of n noisy samples beats one without collaboration. Add `task_type` (disjunctive/conjunctive/additive/discretionary) and a solo arm per role; report `potential` (best solo, worst solo, sum or mean), `process_loss = potential − actual`, `synergy = actual − potential`.
- **`each(role, check)` is compliance, not credit.** A worker can pass locally and be a dummy (φ = 0) or harmful (φ < 0); LLM teams are not superadditive, so report signs and never clip. Report local compliance, causal credit under a named protocol, and structural dependence (removal makes the run non-executable, e.g. a lead) as three columns.
- **Name the protocol; one game per check.** Report "under ablation" or "under prompt optimisation", not "importance": introspective removal is not ablation (30–52% disagreement); LOO is the cheap default, exact Shapley for ≤4 roles. Credit `outcome`, each rule and `claims` separately — a role can earn positive outcome credit while causing a `never` break — and long runs can mix disjunctive and conjunctive stages, so report by stage. Shapley should satisfy efficiency (credits + v(∅) = team value), symmetry and dummy.

## One testable idea

Add offline `ae.team_credit(roles, task, value)` and `tests/test_team_credit.py`. For n ≤ 4 roles enumerate 2^n coalitions from deterministic stubs (role r runs if r ∈ S, else `absent`); `value(S)` is pass 1, fail 0, non-executable undecided. Return exact Shapley, LOO, `potential` (by `task_type`), `process_loss`, `synergy` and `structural_bottleneck`; assert efficiency, symmetry and dummy, plus five stubs: `no_comms_best` (one of three independent workers solves: team 1, best solo 1, synergy 0 — a one-agent `compare` shows +1, `team_credit` zero gain); `synergy` (complementary facts: φ = (0.5, 0.5), +1); `interference` (best solo passes, a bad handoff fails the team: process loss 1, negative credit unclipped); `dummy` (report nobody reads: passes `each`, φ = 0); `orchestrator` (no lead, no handoff: undecided, flagged structural, not 0). No API calls.

## Not verified

- Steiner's book was not fetched; formula and typology come from Jorgensen (1973) and Shaw & Ashton (1976), read via a search-result preview (direct fetch 403). "Assembly bonus" is 1976 three-person crossword experiments, not LLM teams.
- Shapley quotes are my OCR of the 1952 RAND scan; stochastic LLM runs violate his defined-v(S) and transferable-utility assumptions.
- *Agents that Matter* is a 2026 preprint (v2); its figures are the authors', not reproduced. COMA is 2018 StarCraft II RL; the transfer to message ablation is mine.

**Best find:** Team credit is defined only relative to task type, intervention protocol and value function — never intrinsic.
Steiner: disjunctive potential is the best solo worker's, conjunctive the worst's; judge swarms against best-of-n solo, not one agent.
Shapley gives the fair allocation (efficiency, symmetry, dummy); LOO/COMA is the cheap counterfactual; LLM judges cannot stand in for ablation.
`team_credit` tests all of this offline with five deterministic stubs.
