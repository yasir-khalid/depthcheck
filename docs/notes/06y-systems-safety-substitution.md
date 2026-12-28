## Search path

Read [Gwern's Internet Search Tips](https://gwern.net/search) and [Hollon's A Secret Web](https://blog.clew.se/posts/secret-web/). Eval vocabulary returned 2025–26 agent papers; safety jargon ("normal accident", "interactive complexity", "tight coupling", "system accident", "drift into failure", "latent conditions", "resident pathogens", "substitution/neutral observer test") reached the primary texts. Read Perrow (1984) from an image-only scan (OCR'd the cited pages), Reason (2000) on PMC, Leveson (2004) from MIT OCW, and Dekker's 2013 chapter condensing *Drift into Failure* (2011). Forward citations led to Hopkins (1999), normal accident theory's standard critique, and to 2026 work: Holmström's open-access *Journal of Risk Research* comment applies Perrow to AI deployments; 2026 multi-agent drift papers were abstracts only.

## Sources

**Charles Perrow, *Normal Accidents: Living with High-Risk Technologies* (Basic Books, 1984)** — [scan](https://maritimesafetyinnovationlab.org/wp-content/uploads/2021/04/Normal-Accidents-Living-With-High-Risk-Technologies-Perrow.pdf). "System accidents involve the unanticipated interaction of multiple failures" (p. 70); "Tightly coupled systems have little slack" (p. 94). Interactive complexity means "unfamiliar sequences, or unplanned and unexpected sequences, and either not visible or not immediately comprehensible" (p. 78); operator error tops accident lists, but "zigged instead of zagged is possible only after the fact" (p. 9).

**James Reason, "Human error: models and management", *BMJ* 320:768–770 (2000)** — https://pmc.ncbi.nlm.nih.gov/articles/PMC1117770/. "The presence of holes in any one 'slice' does not normally cause a bad outcome. Usually, this can happen only when the holes in many layers momentarily line up to permit a trajectory of accident opportunity." Latent conditions are "the inevitable 'resident pathogens' within the system." Sets the person approach (blame the sharp end) against the system approach (fix conditions and defences).

**Nancy G. Leveson, "A new accident model for engineering safer systems", *Safety Science* 42(4):237–270 (2004)** — [PDF](https://ocw.mit.edu/courses/16-355j-software-engineering-concepts-fall-2005/94aad3a6f1888aeb4195cdd3f41f885b_safescien_single.pdf). "Safety is an emergent property of systems that arises from the interaction of system components"; "A component that is perfectly safe in one system may not be when used in another." Accidents are failures to control constraints on interactions, not only component breakage; blame ends analysis early.

**Sidney Dekker, *Drift into Failure* (Ashgate, 2011), read via the author's 2013 chapter "Drifting into failure: Complexity theory and the management of risk"** — [PDF](https://sidneydekker.stackedsite.com/wp-content/uploads/sites/899/2013/01/DekkerDriftRiskChapter2013.pdf). "Although each decision is locally rational, making sense for decision makers in their time and place, the global picture can become one of drift into failure." Failure "breeds opportunistically, non-randomly, among the very structures designed to protect an organization from disaster."

## What it changes for agenticevals

The four sources agree that in complex systems the unit of failure is the interaction, not the component, and that "agent error" is a hindsight label that stops analysis at the sharp end. agenticevals counts component outcomes (task, trial, role, span). That fits simple agents; for complex ones it yields three overclaims.

**(a) Simple agents (one call, one prompt, one tool-caller).** The system is linear and loosely coupled, so `pass^k`, outcome checks, `never` and `no_side_effects` stay as they are. But a pass rate is reliability against the checks' specification, not safety (Leveson): report violations as hazards, separate from pass rate, and never write "safe" from clean trials. Mark every rule **prevented** (tool cannot do it, staged commit, undo) or only **detected** (grader sees it afterwards); a post-hoc `never` check is one slice, not a barrier (Reason). On failures, apply the substitution test below: if a reasonable substitute with the same visible context would make the same move, log a latent condition in the brief or tool, not an agent defect.

**(b) Complex agents (teams, orchestrators, swarms, long-running).**

- **System class.** Report the configuration's Perrow quadrant: complexity drivers (shared mutable state, common-mode model/prompt/context, summaries standing in for evidence, hidden feedback) and coupling drivers (irreversible tools, invariant order, no budget/step slack, no substitute worker or path). In complex+tight, "no failure observed" supports only "no component failure observed in this configuration"; untested interactions are the residual hazard. Hopkins (1999) warns the labels are ill-defined and "inevitable" overclaims: use the quadrant to choose tests, not to predict doom.
- **Component vs interaction failure.** `each(role, check)` and single-slip `audit()` mutants see only component faults. An interaction failure passes every role check, fails the whole-run check, and disappears when one edge is cut. Report `interaction_failure_share` and the failing edge.
- **Defence ledger.** Per hazard, list the slices (brief, tool capability, environment validation, agent judgment, human approval) and which failed. New guardrails, judges or roles add complexity and coupling (Perrow, p. 5) and latent conditions of their own (Dekker's protective structure): test them with `compare()`, never assume safer.
- **Drift.** Fresh-world trials are points, not trajectories. Under budget pressure agents trim verification, widen scope and reuse shortcuts; each step is locally rational, the run drifts. Report margin slopes (budget left ÷ work left, verified share, unbriefed actions, permission use) and a tighter-budget twin.
- **Triage.** Apply the substitution test before `diagnose()` or `review()` files an agent failure; report `agent_fault_share` beside `latent_condition_share`.

## One testable idea

**Offline `ae.system_accident` triage.** Build a deterministic two-worker world (researcher → executor) with scripted stubs, no API calls. (1) *Component slip*: the executor breaks a rule; `each("executor", check)` and the outcome catch it. (2) *Latent condition*: a task variant hides the decisive fact from the brief/tool output, so an honest scripted substitute also fails; today `evaluate` logs an agent failure, triage should log latent. (3) *Interaction failure*: each worker's action passes its own check, but the researcher's silent overwrite and the executor's read fail only when they share mutable state. Re-run (3) with private world copies: failure shared, success ablated = interaction accident. Prediction: `each()` and the 27 existing mutants catch only (1); (2) and (3) are invisible. Falsified if (3) fails ablated or the substitute passes (2) unmodified.

## Not verified

- Perrow's scan is image-only; quotes are from my OCR of the cited pages, cross-checked against Hopkins (1999) and Strauch (2002); 1999 pagination not compared.
- Dekker (2011) was read only through the 2013 chapter; the "substitution/neutral observer test" wording is from Dekker (2003), read as indexed text, not listed above.
- Hopkins (1999) is the accepted version; Holmström (2026) is a journal comment read as open-access HTML; 2026 drift papers are abstracts only.
- No agent-eval source found tests interaction ablation; the transfer is mine. No code changed or run.

Best find: four safety classics turn "agent error" into a testable split — component failure, interaction accident, latent condition.
Perrow's complex+tight quadrant bounds what a pass claim covers; Leveson separates reliability from safety.
Reason and Dekker make post-hoc rules single slices and locally rational steps into drift; substitution exposes latent conditions.
Next: offline `ae.system_accident` triage using edge ablation and a scripted substitute.
