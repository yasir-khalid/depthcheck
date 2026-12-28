## Search path

Re-read Gwern's [Internet Search Tips](https://gwern.net/search) and Hollon's [A Secret Web](https://blog.clew.se/posts/secret-web/). Older psychometrics vocabulary ("consensual assessment technique", "comparative judgement", "inter-rater reliability", "playtest") and two-way citation chaining (Amabile → Cseh & Jeffries → 2025–26 NLP; CAT → EMNLP → AACL 2026) found the material. Leads only: Bramley (2015), DAT FAQ, Chakrabarty et al. (CHI 2024), ACL 2026 automated creativity evaluation.

## Sources

1. **Amabile (2018), "Creativity and the Labor of Love", in *The Nature of Human Creativity*** — [excerpt PDF](https://assets.cambridge.org/97811071/99811/excerpt/9781107199811_excerpt.pdf). CAT retrospective: three to eight domain-familiar people "give their own independent assessments", each viewing products "in a different random order", using "their own subjective definition of creativity" so ratings "would not simply reflect the experimenter's view". Creativity is "not only novel ... but also appropriate".
2. **Cseh & Jeffries (2019), "A scattered CAT: A critical evaluation of the consensual assessment technique for creativity research", *Psychology of Aesthetics, Creativity, and the Arts* 13(2), 159–166** — [accepted manuscript PDF](https://knowledge.lancashire.ac.uk/id/eprint/28402/1/28402%20CsehJeffries_A%20scattered%20CAT%20A%20critical%20evaluation%20of%20the%20Consensual%20Assessment%20Technique%20for%20creativity%20research.pdf). CAT protocol: judges rate "independently and subjectively, i.e., without new training, discussion, or specific guidance"; 5–10 judges is adequate, and "increasing the number of judges above 10 ... likely raises the risk of a Type I error".
3. **Sawicki, Grześ, Brown & Góes (2025), "Can Large Language Models Outperform Non-Experts in Poetry Evaluation? A Comparative Study Using the Consensual Assessment Technique", EMNLP 2025** — [PDF](https://aclanthology.org/2025.emnlp-main.1625.pdf). LLMs as "surrogate judges", ranking random 15-poem batches (temperature 1 pseudo-panel): Claude-3-Opus reaches Spearman 0.87 against publication-venue tiers (best non-expert: 0.38). "Reducing the batch size from 90 to 15 poems is not a trade-off but a direct mechanism for enhancing accuracy." Consensus may reflect shared training bias.
4. **Sathya, Huang & Cheng (2026), "A Framework for Evaluating AI-Generated Creativity: Human–LLM Agreement in Evaluating AI-Generated Stories", AACL/IJCNLP 2026** — [PDF](https://aclanthology.org/2026.aacl-long.203.pdf). Three-step rating (impression → sub-components → reflection); 9–10 humans per story. Humans disagree on the same story (SD 1.45 on 1–7; Krippendorff ᾱ=.07) and decomposition does not narrow it; LLMs "agree closely with each other, not just with themselves" (ᾱ=.55) and track human consensus only ρ=+.31. "No LLM reproduces all three human patterns."

## What it changes for agenticevals

**(a) Simple agents.**
- **Split the construct.** Usefulness ("resolution") is an outcome check (does the plan run, code pass, spec hold); novelty is the no-right-answer half — a panel-scored milestone, never the pass rule.
- **`judge()` is not a panel.** One call is one rater; require ≥5 independent judges (Amabile 3–8; Cseh 5–10), blind to system and condition, each in a different seeded order, rating relative to the task's output set. Withhold a creativity rubric: CAT does. Report ICC(2,k)/Krippendorff α; below .70 the run is `undecided`. Rate technical execution separately; equalise length, or "creativity" is verbosity.
- **A same-model panel is pseudo-replication.** AACL 2026: repetition and decoding did not create human-like spread; LLM judges agreed more with each other than humans (human-consensus ρ≈.31). Mix families; report validity beside reliability.
- **No DAT or TTCT count as a pass rule.** Semantic distance is gameable by rare/rhyming words and omits appropriateness; TTCT fluency/elaboration inflate with length. Milestone only.

**(b) Complex agents.**
- **Blind, pooled comparison.** `compare(single, swarm)` on open-ended work needs labels stripped and both systems' outputs in one randomized pool; else polish and length favour the swarm.
- **Product ≠ process.** `critical_steps`, duplicates and cost never enter a creativity score; judging process is a separate panel.
- **Playtest usefulness.** A fresh worker or script — not the judge — executes the plan or code; reaching the world state is the outcome check. `no_side_effects`/`never` still apply.
- **Pairwise at scale.** Random, non-adaptive pairs, ≥10 comparisons per item, forced choice in small batches. Adaptive pairing inflates: Bramley (2015) got SSR 0.89 from random judgments with adaptivity on. Report split-half reliability, not SSR alone.

## One testable idea

**Simulated-panel bake-off (`tests/creative_panel_sim.py`), no API calls.** Simulate 40 outputs with quality q_i and three equal-quality systems differing only in style/length (+1 for "swarm"). Judges: human-like (within-item σ≈1.45, between-item σ≈0.63 on 1–7; AACL 2026), LLM-like (σ≈0.2, shared style bias), mixed (5 LLM + 2 human). Score as absolute Likert mean, random-pair, or adaptive-pair Bradley–Terry; compute ICC(2,k), split-half reliability, SSR, Spearman vs q_i, and false-winner rate between equal-quality systems. Prediction: LLM-only panels pick the polished system at ICC≈.9 (reliability without validity); random pairs plus the ".70 else undecided" gate cut false winners; adaptive SSR exceeds split-half; human-like panels at k=10 sit near ICC≈.65, so real suites often return `undecided`. Falsified if style bias yields no false confidence.

## Not verified

- PDF text, not print; AACL/ACL 2026 papers unreplicated. AACL: 12 shared stories (9–10 raters), 80 × 25 LLM conditions; weights exploratory.
- ICC≈.65 is my arithmetic from AACL's SDs, not reported.
- Amabile 1982 was Cloudflare-blocked; I quote her 2018 retrospective. Cseh & Jeffries: accepted manuscript.
- DAT FAQ/ACL 2026 read at snippet level; no script run.

Best find, four lines:
1. Grade open-ended work with a consensual panel: independent, blinded judges, different random orders, relative ratings — not one judge with our rubric.
2. AACL 2026: humans disagree on creative stories (ᾱ=.07) even after decomposition; LLM judges collapse it (ᾱ=.55) and track human consensus only ρ≈.31.
3. So: usefulness is a world check; novelty is a gated relative-panel milestone (`undecided` below ICC .70); never one LLM judge or unbounded DAT counts.
4. Next test: a no-API panel bake-off (human-like vs LLM-like judges; random vs adaptive pairs) to decide whether `ae.panel` ships.
