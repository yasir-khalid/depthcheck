# 06ab — Generalisation of benchmark scores: shift, underspecification, transport

## Search path

Read [Gwern](https://gwern.net/search) and [Hollon's A Secret Web](https://blog.clew.se/posts/secret-web/) (2025-05-04). "Benchmark-to-deployment gap" returned vendor blogs; jargon switches — `distribution shift`, `underspecification`, `domain generalization`, `criterion validity`, `distance ladder` — and reverse citations led to the four sources below. Marginalia, Mojeek and the SIOP PDF failed. Set aside: Patel et al. (arXiv:2606.19704; "Empirical validation is future work") and VRS-Eval (EvalEval 2026).

## Sources

1. **Tran et al., "Same Tasks, Different Apps: Why Mobile GUI Agents Fail to Generalize?" (KAIST AI Lab, 2026).** https://ailab.kaist.ac.kr/papers/pdfs/emnlp_2026_1.pdf — AnyAppBench holds goal and success condition fixed, swapping the app: "the 11 instruction-only agents succeed on 38.7% of tasks on the original AndroidWorld apps and on 27.3% on new apps ... −11.4 percentage points (cell-level bootstrap CI [−14.1, −9.1])". Single-app evaluation "overstates same-category generalization by about 13 points."

2. **Gu et al., "How Far Does Online RL Generalize in Mobile GUI Agents? ... AndroidWorld-Generalization" (arXiv:2603.07432v2, 2026).** https://arxiv.org/abs/2603.07432 — difficulty-matched ladder Unseen Instance → Template → Application: RL "gains fall monotonically up the ladder (+17.5/+11.1/+4.2 and +10.3/+7.4/+0), with training performance rising throughout while evaluation performance saturates."

3. **Shibaev et al., "Don't Claim Benchmark-Oriented Optimization Improves General Coding Capability — Diverse Evaluation Is Required" (arXiv:2608.13566, 2026; DL4Code @ ICLR 2026).** https://arxiv.org/abs/2608.13566 — SWE-bench-post-trained checkpoints: "Across the 28 out-of-domain checkpoint–benchmark comparisons (7 checkpoints × 4 benchmarks), we observe 18 degradations versus ten improvements"; "benchmark rankings frequently fail to generalize."

4. **D'Amour et al., "Underspecification Presents Challenges for Credibility in Modern Machine Learning", JMLR 23 (2022).** https://www.jmlr.org/papers/v23/20-1335/20-1335.pdf — "Predictors returned by underspecified pipelines are often treated as equivalent based on their training domain performance, but ... such predictors can behave very differently in deployment domains." And "there is often low correlation between performance on distinct stress tests when iid performance is held constant."

## What it changes for agenticevals

The framework has no deployment-domain concept: `pass_rate`, `compare`, `pass_all(k)` and intervals are in-distribution estimates on a fixed suite; that estimate can be optimistic, rank-reversing, or emptied by benchmark-directed tuning.

**(a) Simple agents.** Shift is mostly surface: prompt wording, tool names and schemas, argument formats, API version, language. Each report should name its domain (tasks, tools, API/version, language, budget) and list unsupported claims: "robust", "generalises", "deployment-ready" need a held-out domain, not more tasks in the same one (regression suites excepted). A tie is not equivalence: prompts whose intervals overlap in-suite can diverge on renamed tools or a changed schema, so `compare()`'s "no significant difference" should say "equivalent on this domain only".

**(b) Complex agents.** The sampled thing is the environment and scaffold, not only the task text.

- **One environment is one domain.** AnyAppBench swaps only the app and loses 11+ points across 13 agents; difficulty-matched RL gains shrink to 0–4 points at the app step. A team, swarm or long-running suite bound to one tool set, repo or app measured one environment; more tasks are still one domain, and `each(role, check)` cannot establish a cross-environment claim.
- **Scaffold and tuning are iid-equivalent choices.** Tied topologies and prompt variants can reverse out of domain. Benchmark-targeted optimisation gained +30–33 on target yet was worse in 18/28 elsewhere; our audit-prompt tuning (57% → 97%) is the same selection pressure — "fresh piles" are same-domain, not a holdout. Record any selection on the suite; refuse general-capability language if so.
- **Ranks are domain-relative; gaps compound.** A `compare()` win licenses "better on this suite", not "better". For long-running agents, stratify the gap by step/horizon bucket.

Add a **transport block** beside every score: in-domain rate, held-out rate, paired drop with task-level interval, cross-domain rank flips, and OOD spread among in-domain ties. Without shifted twins, print "transport not tested".

## One testable idea

**`ae.transport(paired_in, paired_out)`.** Add optional `domain` and `shift_of` to `Task`; the shifted suite repeats the goal and checks in another environment. Per system, report the paired drop `p_in − p_out` with a task-level bootstrap, pairwise rank flips between domains, and OOD spread among in-domain ties (CI covers 0). Offline test, no API calls: synthetic paired suites — no shift (drop ≈ 0, no flags), a −12-point shift, one rank flip, two systems tied in-domain but 40 points apart out-of-domain; assert each is printed and only true flips flagged at α. Replay stored `evals/results/*.jsonl` with two existing task groups as pseudo-domains to check the pipeline on real traces; this validates the instrument, not transport, which needs different environments.

## Not verified

- No source evaluates a suite like ours: the first two are mobile GUI agents, the coding study's comparison is single-shot, and D'Amour predates LLM agents. Applying them is my inference.
- AnyAppBench: venue from the file path; proprietary training exposure unknown; live apps version-sensitive; one annotator per episode; tests cover five categories.
- AndroidWorld-Generalization: n = 234/54/48 held-out; overlapping Template/App intervals; two priors; "unseen" only relative to disclosed training.
- Shibaev et al.: workshop paper, one greedy run, one repository; 18/28 mixes format and real failures.
- D'Amour: perturbs training seeds and architectures, not prompts; a prompt as iid-equivalent pipeline choice is analogy.
- Patel et al. and VRS-Eval are position/simulator work.

**Best find (4 lines)**
- Fix goal, swap app: 13/13 agents drop, 43.6% → 31.4%.
- RL gains decay instance → template → app as training success rises.
- SWE-bench-targeted training: 18/28 out-of-domain comparisons worse.
- Scores are domain-relative: report transport, or say it was not tested.
