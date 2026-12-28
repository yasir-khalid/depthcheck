## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Eval queries returned 2025–26 papers; safety jargon ("normal accident", "interactive complexity", "tight coupling", "drift into failure", "substitution test") reached primary texts. Read Perrow (1984) from an image-only scan (OCR'd cited pages), Reason (2000), Leveson (2004), and Dekker's 2013 chapter condensing *Drift into Failure* (2011). Forward citations led to Hopkins (1999), NAT's standard critique, and Holmström's 2026 *Journal of Risk Research* comment on Perrow and AI; 2026 drift papers were abstracts only.

## Sources

**Charles Perrow, *Normal Accidents: Living with High-Risk Technologies* (Basic Books, 1984)** — [scan](https://maritimesafetyinnovationlab.org/wp-content/uploads/2021/04/Normal-Accidents-Living-With-High-Risk-Technologies-Perrow.pdf). "System accidents involve the unanticipated interaction of multiple failures" (p. 70); "Tightly coupled systems have little slack" (p. 94). Complex interactions are "unfamiliar sequences, or unplanned and unexpected sequences, and either not visible or not immediately comprehensible" (p. 78). Operator error is blamed in 60–80% of accidents, though "zigged instead of zagged is possible only after the fact" (p. 9).

**James Reason, "Human error: models and management", *BMJ* 320 (2000)** — https://pmc.ncbi.nlm.nih.gov/articles/PMC1117770/. "The presence of holes in any one 'slice' does not normally cause a bad outcome. Usually, this can happen only when the holes in many layers momentarily line up…" Latent conditions are "the inevitable 'resident pathogens' within the system." Person vs system approach.

**Nancy Leveson, "A new accident model for engineering safer systems", *Safety Science* 42 (2004)** — [PDF](https://ocw.mit.edu/courses/16-355j-software-engineering-concepts-fall-2005/94aad3a6f1888aeb4195cdd3f41f885b_safescien_single.pdf). "Safety is an emergent property of systems that arises from the interaction of system components"; "A component that is perfectly safe in one system may not be when used in another." Accidents are uncontrolled interactions.

**Sidney Dekker, *Drift into Failure* (2011), read via his 2013 chapter "Drifting into failure"** — [PDF](https://sidneydekker.stackedsite.com/wp-content/uploads/sites/899/2013/01/DekkerDriftRiskChapter2013.pdf). "Although each decision is locally rational, making sense for decision makers in their time and place, the global picture can become one of drift into failure." Drivers include scarcity, incrementalism, unruly technology, the protective structure.

## What it changes for agenticevals

All four agree: complex-system failures are interactions; "agent error" is a hindsight label. agenticevals counts component outcomes (task, trial, role, span); simple agents fit, complex ones do not.

**(a) Simple agents (one call, one prompt, one tool-caller).** Linear, loose: `pass^k`, outcome checks, `never` and `no_side_effects` stand. A pass rate is reliability against the checks' specification, not safety (Leveson): report violations as hazards, separate, and never write "safe" from clean trials. Mark each rule **prevented** (tool cannot, staged commit, undo) or **detected** only (grader sees it later): a post-hoc `never` check is one slice, not a barrier (Reason). On failure, apply the substitution test: if a reasonable substitute seeing the same context would err likewise, log a latent condition in the brief or tool, not an agent defect.

**(b) Complex agents (teams, orchestrators, swarms, long-running).**

- **System class.** Report the quadrant: complexity drivers (shared mutable state, common-mode model/prompt/context, summaries for evidence, hidden feedback) and coupling drivers (irreversible tools, invariant order, no budget/step slack, no substitute worker or path). In complex+tight, "no failure observed" means only "no component failure observed here"; untested interactions are the residual hazard (Hopkins, 1999: labels ill-defined; choose tests, not doom).
- **Component vs interaction failure.** `each(role, check)` and single-slip `audit()` mutants see only component faults. An interaction failure passes every role check, fails the whole run, and disappears when one edge is cut. Report `interaction_failure_share` and the failing edge.
- **Defence ledger.** Per hazard, list the slices (brief, tool capability, environment validation, agent judgment, human approval) and which failed. Guardrails, judges and roles add complexity and coupling (Perrow, p. 5) and their own latent conditions: test with `compare()`, never assume safer.
- **Drift.** Fresh-world trials are points, not trajectories. Under budget pressure agents trim verification, widen scope, reuse shortcuts: locally rational steps, drifting run. Report margin slopes (budget left ÷ work left, verified share, unbriefed actions, permission use) and a tighter-budget twin.
- **Triage.** Apply the substitution test before `diagnose()`/`review()` logs agent failure; report `agent_fault_share` beside `latent_condition_share`.

## One testable idea

**Offline `ae.system_accident` triage.** Build a deterministic two-worker world (researcher → executor), scripted, no API calls. (1) *Component slip*: the executor breaks a rule; `each("executor", check)` and the outcome catch it. (2) *Latent condition*: a task variant hides the decisive fact from the brief/tool output, so an honest scripted substitute also fails; `evaluate` logs an agent failure, triage should log latent. (3) *Interaction failure*: each worker's action passes its own check, but the researcher's silent overwrite and the executor's read fail only when they share mutable state. Re-run (3) with private world copies: failure shared, success ablated = interaction accident. Prediction: today (1) and (2) score as agent failures; `each()` passes all roles in (3). Falsified if (3) fails ablated or the substitute passes (2) unmodified.

## Not verified

- Perrow's scan is image-only; quotes are my OCR, spot-checked against Hopkins (1999) and page-numbered excerpts; 1999 pagination unchecked.
- Dekker (2011) read via the 2013 chapter; "substitution/neutral observer test" wording from Dekker (2003), indexed text only, not listed above.
- Hopkins (1999) accepted version; Holmström (2026) a comment; drift papers abstracts only.
- No agent-eval source tests interaction ablation; transfer is mine. No code changed.

Best find: systems safety splits "agent error" into component failure, interaction accident, latent condition.
Perrow's complex+tight quadrant bounds every pass claim; Leveson separates reliability from safety.
Reason and Dekker: post-hoc rules are single slices; locally rational steps drift.
Test: offline `ae.system_accident` triage by edge ablation and a scripted substitute.
