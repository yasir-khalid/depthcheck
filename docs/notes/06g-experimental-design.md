## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Jargon-switching ("pseudoreplication", "repeated significance tests", "infrastructure censoring", "preregister AI agents") and citations led to primary PDFs (Mojeek 403, Marginalia bot-walled). Read Hurlbert 1984, Armitage 1969, Chhabra 2026 (AAAI abstract; camera-ready LaTeX from GitHub), Vaccaro 2026 (PMLR); OSC 2015, Fabijan 2019 and newer arXiv leads: background only.

## Sources

1. **Stuart H. Hurlbert, "Pseudoreplication and the Design of Ecological Field Experiments", *Ecological Monographs* 54(2):187–211, 1984.** https://www.sfu.ca/biology/faculty/M%27Gonigle/materials-qm/papers/hurlbert-1984-187.pdf — "Pseudoreplication is defined as the use of inferential statistics to test for treatment effects with data from experiments where either treatments are not replicated (though samples may be) or replicates are not statistically independent." It appeared in 48% of significance-testing studies surveyed; segregated arms and interconnected replicates are invalid.

2. **P. Armitage, C. K. McPherson & B. C. Rowe, "Repeated Significance Tests on Accumulating Data", *JRSS A* 132(2):235–244, 1969.** https://stat1.kursy.bartoszmackiewicz.pl/m/m-9beb279fe6a4497d/armitage1969.pdf — repeated fixed-level tests raise the chance of significance "when the null hypothesis is true … above the nominal significance level": a nominal 5% normal test looked at five times reaches 14.2%; ten times 19.3%; twenty times 24.8%; five planned looks need 1.5% each.

3. **Shilin Chhabra, "Invalid Is Not Failure: Infrastructure Censoring Bias in Long-Horizon Agent Evaluation", *AAAI Symposium Series* 10(1):988–992, 2026.** https://ojs.aaai.org/index.php/AAAI-SS/article/view/43517 (camera-ready LaTeX: github.com/chhabrashilin/invalid-is-not-failure) — "Scoring invalid runs as failures multiplies the success probability by the survival of successes, so it never overstates reliability yet can reverse model comparisons. Dropping them multiplies the success odds by the survival ratio." Reliability is identified only within [S/N, (S+M)/N]; a 0.32% per-step hazard reverses a τ-bench pair; 3,176 container-failure SWE-agent runs scored as failures pin it to [16.7%, 20.7%].

4. **Michelle Vaccaro, "Position: Preregister Experiments with AI Agents", ICML 2026, PMLR 306.** https://raw.githubusercontent.com/mlresearch/v306/main/assets/vaccaro26a/vaccaro26a.pdf — "running an additional experimental configuration only requires seconds and pennies, but the space of defensible specifications remains quite vast." Catalogues agent degrees of freedom from model version to multi-agent topology, concurrency and exclusions; proposes a preregistration template: exact prompts, versions, exclusions, decision rules, disclosed pilot history ("fifteen prompt variants … this history is epistemically relevant"), reporting every specification tried.

## What it changes for agenticevals

`interval` and paired `compare()` already use the task as unit in fresh worlds; four gaps remain.

**Both: report validity.** Per arm print initiated N, valid, invalid by reason, passed S; `[S/N, (S+M)/N]` beside `pass_rate`; invalid policy; steps at end; version hashes. `compare()` should print the paired-difference identification interval `[S_b/N_b − (S_a+M_a)/N_a, (S_b+M_b)/N_b − S_a/N_a]` beside its t-interval. Today `by_task` drops invalid runs, `compare()` silently discards tasks with no valid trial in either arm, and `__str__` calls them "left out: the harness failed, not the agent" — complete-case analysis that biases comparisons when longer runs are censored more.

**(a) Simple agents.** Run both arms in one seeded, interleaved schedule (per task AB or BA), not two batches, and log it. With 4–8 tasks interspersion beats randomisation; a slowdown in one batch becomes a treatment effect. Pre-declare one primary contrast and the `infra` rule; log every `compare()` look: five unplanned 95% looks give ~14% false positives (0.015 per look if planned). Freeze prompt, model version/date, checks and judge; disclose pilot iterations. Cheap tweaks fit a 2² factorial blocked on tasks.

**(b) Complex agents.** `each(role, check)` over 5 trials × 4 workers is 20 verdicts from 5 units, not n=20; template tasks are clusters: report family-level n; messaging peers or shared world/quota/judge are interconnected replicates. Censoring rises with horizon: swarms call more, run longer and lose more runs; dropping them tilts odds by the survival ratio. `compare(single, swarm)` is one-factor-at-a-time: prompt fixes moved arms differently here (57→97% swarm, 63→100% single, fresh 60→92%), so name held-fixed factors or run a 2^k factorial over topology × prompt × model and report the interaction. Only a fresh task family tests external validity; 4–6 curated tasks do not.

## One testable idea

`ae.identified(a, b)` plus a look ledger and `Plan`: pure Python, no API calls. Per arm/task compute N, M invalid, S passes; report `[S/N, (S+M)/N]`; if runs record steps-at-end, add the optional Kaplan–Meier–Hájek rate weighting valid runs by 1/Ĝ(H). `compare()` logs (task ids, arm fingerprints, trials); an overlapping look prints look number and Armitage's family-wise error (5/10/20 looks: 14.2/19.3/24.8%). `Plan(...)` warns if hashes change after the first look.

Offline tests: (i) synthetic p=.1673, π̄1=.864, π̄0=.777 reproduces Chhabra's +1.54/−2.27-point biases and bounds; (ii) marking 4/30 swarm and 1/30 single `oc-audit-*` runs invalid on the longest traces widens bounds without losing tasks; (iii) 10,000 null simulations of identical stubs (20 tasks × 5 trials, five added-trial looks) should reject ~14%, not 5%. Falsified if (iii) stays near 5%.

## Not verified

- Armitage assumes normal observations, equally spaced looks and two-sided tests; clustered binary data will differ, hence (iii).
- Chhabra: camera-ready LaTeX read, OJS PDF bot-walled; censoring is semi-synthetic; infrastructure independence assumed; `early_exit` attribution uncertain.
- Vaccaro studies agents as participants, not benchmarks; the transfer is mine.

Best find: invalid runs are censoring, not nothing — dropping them tilts odds by the survival ratio and a 0.32% hazard reverses a τ-bench pair; print `[S/N, (S+M)/N]` bounds beside every CI.
Hurlbert names the rest: batch-separated arms, 4 workers and 5 trials on one task are pseudoreplication; interleave arms within tasks, cluster at task/family.
Armitage prices peeking: five unplanned 95% looks give ~14% false positives; log looks and pre-declare one contrast.
Vaccaro supplies the pre-run form: prompts, versions, exclusions, budgets, pilot history, all cells reported.
