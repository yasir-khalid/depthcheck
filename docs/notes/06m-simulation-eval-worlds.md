## Search path
Read [Gwern](https://gwern.net/search) and [Hollon's A Secret Web](https://blog.clew.se/posts/secret-web/) (2025-05-04). Web search and direct fetches worked; independent engines were unnecessary. Jargon switches — "artifact drift", "task validity / outcome validity", "outcome evidence", "reward-hacking canary", "environment maintenance" — surfaced an enterprise task generator, a benchmark checklist, OSWorld's repair log and an outcome-evidence audit. Not used: EnvSimBench, Petri-bench, WebArena-Verified.

## Sources
**1. Abhijay Rana and Maksim Ivanov, "Anchor: Preventing Artifact Drift for Reliable Agent Verification", arXiv:2605.26321v3, November 2026** — https://arxiv.org/abs/2605.26321
> "when instructions, environments, oracles, and verifiers are created separately, they frequently fail to agree on what a task requires"

Anchor compiles instruction, environment, solver-certified oracle and verifier from one CP-SAT specification; its controls are a no-op agent, solver replay, an LLM cross-read and a reward-hacking canary. TheAgentCompany "required roughly 3,000 person-hours to construct 175 tasks"; Anchor's 40 expert-hours produced 300 tasks in ~11 minutes. Spec and renderer errors remain.

**2. Yuxuan Zhu et al., "Establishing Best Practices for Building Rigorous Agentic Benchmarks", NeurIPS 2025** — https://proceedings.neurips.cc/paper_files/paper/2025/file/f316275b44ee2de533102913828a8107-Paper-Datasets_and_Benchmarks_Track.pdf
> "Task validity: a task should be solvable if and only if the agent possesses the target capability." "Outcome validity: the evaluation result (e.g., tests or checks) truly indicates task success."

ABC audits ten benchmarks: a trivial empty-response agent passes 38% of τ-bench airline tasks because impossible tasks accept an unchanged world; WebArena overestimates 1.4–5.2%; 13/46 OSWorld Chrome tasks broke after site changes (UI-TAR understated 28 points absolute). Checks include cleared state, isolated truth, frozen setup (T.4–6) and all valid states (O.g.1–3).

**3. XLANG Lab, "Introducing OSWorld-Verified", 28 July 2025** — https://xlang.ai/blog/osworld-verified
> "providing reliable rewards consumes more human resources than we imagined"

Despite "over 400 man-hours for four rounds of checks" before release, maintainers still collected 300+ issues and spent "approximately two months of dedicated effort from a ~10-person team." Causes: changed sites, CAPTCHAs, timing, ambiguity, rigid evaluators rejecting equivalent formulas. Policy: "Prioritize evaluation fixes over task modifications"; modified copies "achieve higher scores, making scores increasingly opaque and incomparable."

**4. Shanshan Gao and Liyi Zhou, "Can Agent Benchmarks Support Their Scores? Evidence-Supported Bounds for Interactive-Agent Evaluation", arXiv:2605.10448, May 2026** — https://arxiv.org/abs/2605.10448
> "When a record is Unknown, no conventional treatment is neutral."

Artifacts may not decide the benchmark's own claim. Records get Evidence Pass/Fail/Unknown and bound [P/N, (P+U)/N]. AndroidWorld's 61.0% becomes [15.9%, 65.9%] (41/82 Unknown); τ³-bench retail's 77.0% is narrow [70.7%, 71.0%] with 24 conflicts; AppWorld's 73.3% is supported (0 conflicts). Overlapping bounds mean "loss of leaderboard resolution," not a tie.

## What it changes for agenticevals
`setup`, tools, `outcome`, `rules` and checkers are authored separately; the simulator is the bundle. `validate` covers only no-op and one `solution`.

**(a) Simple agents.** A one-call prompt has no transition: its predicate is a parser, not a world; `no_side_effects` has no evidence. Add trivial baselines (empty, guess-all, list-all) and format-equivalence tests. For a one-tool agent, require an alternate valid end state or second solution in `validate` (set/order-insensitive predicates), or legitimate paths fail. Treat `noop_ok=True` as a shortcut risk: ABC's 38% comes from impossible tasks passing unchanged. Score abstention tasks separately with non-action evidence, never pooled with capability.

**(b) Complex agents.** Artifact drift is a team problem: instruction, role briefs, tool schemas, world, budgets and `each(role)` checks can disagree; one bad reset or role brief can make a task unsolvable or trivially passable. Compile generated families from one solved specification, rerunning controls per seed. Evidence is thin: `no_side_effects` sees only the dict; imported OTel traces may lack arguments; handoffs hide who changed what. Print evidence-supported pass bounds beside `pass_rate`, keep undecidable records Unknown, and let `compare()` name a winner only when one model's lower bound exceeds the other's upper bound. Version every world or check edit and rerun `validate`, trivial baselines and `audit`; "Verified" is a new measurement.

## One testable idea
Add `ae.world_audit(tasks, canaries)`, a model-free companion to `validate`/`audit`. Per task: (1) run a second valid end state or solution; rejection is `narrow_oracle`; (2) run empty-output, echo-world and guess-all stubs; any pass (including empty output on a `noop_ok` task) is `shortcut`; (3) run a canary world satisfying `outcome` while violating a declared invariant or objective bound; a pass is `weak_outcome`; (4) regrade a passing run with `world=MISSING` and content stripped; Pass instead of Undecidable is `unearned_pass`. Offline test: clone three suites and plant one fault each — an order-sensitive outcome, a tautological outcome on an escalation task, and a check returning True without reading world or arguments. Assert all three are flagged; unmodified suites stay clean. No API calls.

## Not verified
- Anchor is a v3 preprint; ERP-Bench is its authors' instantiation; TheAgentCompany's 3,000 hours is quoted through Anchor.
- ABC's scores are its authors' assessments of 17 benchmarks (January 2024–March 2025). OSWorld-Verified is a maintainer blog; pre/post-fix scores are not comparable.
- Evidence-bounds is an author-built, LLM-assisted audit with a cost-limited AndroidWorld sample; zero Unknown does not establish validity.
- I read HTML/PDF extractions, ran no code, and did not fetch the primary benchmark papers.

Best find. Anchor names the defect as artifact drift: instruction, world, oracle and verifier diverge unless compiled from one solved specification.  
Its four controls cost 40 expert-hours for 300 ERP tasks, versus ~3,000 hours for 175 hand-built company tasks.  
ABC shows the failure is general: a trivial agent passes 38% of τ-bench airline tasks; OSWorld's sites broke 13/46 Chrome checks (28 points absolute understatement).  
Evidence-bounds says: keep Unknown visible, report [P/N, (P+U)/N], and never call overlapping bounds a tie.
