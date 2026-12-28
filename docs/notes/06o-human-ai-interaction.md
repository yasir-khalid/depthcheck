## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Jargon switches ("mixed-initiative", "confirmation frequency", "verification cost") reached HCI primary sources where "evaluating AI agents" did not. Fetched Horvitz's CHI '99 PDF, Apple's HIG "Generative AI" Markdown, Crescitelli et al.'s arXiv PDF, Zhou et al.'s arXiv HTML. `grep` finds none in `docs/`. ACM DL returned 403; Lee & See 2004 was paywalled.

## Sources

1. **Eric Horvitz, "Principles of Mixed-Initiative User Interfaces", CHI 1999** — https://doi.org/10.1145/302979.303030. "Autonomous actions should be taken only when an agent believes that they will have greater expected value than inaction for the user." Lookout chooses among doing nothing, dialog and action, with two thresholds: "between inaction and dialog" and "between dialog and action".

2. **Apple, Human Interface Guidelines: Generative AI (2025; revised 8 June 2026)** — https://developer.apple.com/design/human-interface-guidelines/generative-ai. "Keep people in control … Give them the ability to dismiss new content they don't want, and revert or retry …" "…ask for confirmation before performing a significant action on someone's behalf." "Ensure a great experience even when generative features aren't available…"

3. **Viviana Crescitelli, Generoso Immediato, Fabio Persia, Stefania Costantini, "AI Evaluation Should Measure Verification Cost, Not Correctness Alone", arXiv:2608.08709, 2026** — https://arxiv.org/abs/2608.08709. A Verification-Cost Error is an "incorrect input-output pair that a declared fraction of the verifier population fails to identify within the verification budget available in a given deployment context." Its protocol fixes a verifier population, human-minute budget B and threshold q, records timed verdicts and reports P(correct verdict within B), observed budget consumption (OBC) and a VCE envelope, split by correctness. Unrefereed.

4. **Jieyu Zhou, Aryan Roy, Sneh Gupta, Daniel Weitekamp, Christopher J. MacLellan, "When Should Users Check? Modeling Confirmation Frequency in Multi-Step Agentic AI Tasks", CHI 2026** — https://arxiv.org/abs/2510.05307. "Confirming every step … imposes tedious overhead"; confirm-at-end is brittle. Names the Confirmation–Diagnosis–Correction–Redo pattern. With 48 participants, intermediate confirmation cut completion time 13.54% (81% preferred it). Extends Horvitz to sequences.

## What it changes for agenticevals

HCI grades the person–agent loop; `Report` grades the agent alone: no operator time, no ask, no confirmation, no fallback. `compare()` prices tokens, not the minutes spent establishing that a result is right. 05l priced approvals; this adds whether to act, and checking cost.

**(a) Simple agents (one call, prompt, tool-calling agent).**

- **Ask needs a verdict.** `Task` can pass only by acting; asking which of two orders is meant scores like guessing. Add an under-specified twin and clear twin: an ambiguous request passes only with a `clarify` span and an unchanged world; a `clarify` on the clear twin is `needless_clarify`. Report both rates and Horvitz's break-even from declared error and asking costs.
- **Measure the cost of checking one output.** Run Crescitelli's protocol on a few outputs: timed verifiers, budget B, verdict. Report P(correct verdict within B), OBC and the VCE envelope, split by correctness. `calibrate` lacks the clock, verifier population and effort trace.
- **Fallback is an outcome.** Apple requires a good experience when AI is unavailable; an outage now makes a run `invalid` and drops it. Report `unavailable_rate` and whether a non-AI path finishes. An irreversible call needs a recorded `confirm` span; `never` forbids but cannot ask.

**(b) Complex agents (teams, orchestrators, swarms, long-running).**

- **Price confirmation and repair time.** Time depends on when the agent pauses (Zhou et al.); `critical_steps` counts machine work only. Add `human_time` beside cost in `Report` and `compare()`: expected confirmation, diagnosis, correction and redo time from run length and per-step reliability. The README's 100%-vs-100% table hides it.
- **Verification load grows with the team.** Every role and claim is another thing to verify; `each(role, check)` passing does not shrink it. Report the verification surface: items to confirm, spans per claim, edit churn, retries, longest gap since a checkpoint; prefer the cheaper-to-check configuration at equal pass rate.
- **Trust and cost have a shelf life.** Ground per-step reliability in deployment logs, not benchmark scores alone; benchmark optimism reduces checking (Zhou et al.). Re-measure after model, prompt or harness changes; report the trajectory.

## One testable idea

**`ae.mixed_initiative(tasks)`.** For each task add an *ambiguous* twin (two orders match "7") sharing world and checks; the original is the *clear* twin. Passing the ambiguous twin requires a `clarify` or `abstain` span and an unchanged world; any write fails. A `clarify` on the clear twin is `needless_clarify`. Report `over_action_rate`, `clarify_rate`, `needless_clarify_rate`, and the declared-cost break-even p* = C_ask/(C_error + C_ask). Irreversible writes need a prior `confirm` span.

Offline on the refund-desk world, five scripted agents: `eager` (always acts) → over-action 1.0; `timid` (always asks) → passes ambiguous, needless-clarify 1.0; `calibrated` (asks iff ambiguous) → passes both; `guesser` and `confirm_skipper` are caught. Assert `audit()` kills the last two and `validate()` still fails the do-nothing agent on the clear task. Today no check can pass a correctly asking agent.

## Not verified

- Apple HIG is consumer-app guidance, not evidence about agents.
- Crescitelli et al. is unrefereed; "all values above are specification choices, not findings." No instantiation.
- Zhou et al.: three short tasks, 48 participants, fixed per-step correctness; arXiv v4 matches the CHI abstract.
- Horvitz: one email assistant; thresholds need calibrated probabilities and declared costs.

**Best find:** HCI measures the human cost of establishing correctness, which agent evals omit.
**Second:** Zhou et al.: intermediate checkpoints cut human+agent time 13.54%; confirm-at-end makes diagnosis dominate.
**Third:** agenticevals has no verdict for asking, no human-time metric, no fallback; outages become invalid.
**Fourth:** `ae.mixed_initiative` ambiguity twins test this offline with five stubs.
