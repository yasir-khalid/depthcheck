## Search path

Read [Gwern, *Internet Search Tips*](https://gwern.net/search) and [Hollon, *A Secret Web*](https://blog.clew.se/posts/secret-web/). Five dialogue-evaluation PDFs sat in `/tmp/opencode/dlg` from a scout cut off at the usage cap; I read them and verified metadata by search. Forward citation from PARADISE surfaced Foster et al. 2009 (P09-1099), a later application with low explained variance and a reversed dialogue-length effect; I fetched it. Old vocabulary ("PARADISE", "simulated user") found primary papers; generic LLM-evaluation queries returned recent surveys.

## Sources

1. **Walker, Litman, Kamm & Abella (1997), "PARADISE: A Framework for Evaluating Spoken Dialogue Agents", ACL/EACL, 271–280.** https://aclanthology.org/P97-1035/ — Task success "is measured by how well the agent and user achieve the information requirements of the task by the end of the dialogue", as chance-corrected κ over an attribute-value matrix of required slots. Score: "Performance = (α · N(κ)) − Σ wi · N(ci)" — Z-scored predictors, weights fitted by regressing user satisfaction on κ and costs. The authors warn: "researchers should be cautious about generalizing a derived performance function to other agents … or tasks."
2. **Hajdinjak & Mihelič (2006), "The PARADISE Evaluation Framework: Issues and Findings", *Computational Linguistics* 32(2).** https://aclanthology.org/J06-2004.pdf — Predictors' "absolute values of the correlation coefficients must not be greater than 0.7. If they do, small errors or variations in the values of sample observations can have a large effect on the weights." Two Wizard-of-Oz experiments: R² = .58/.59 against one satisfaction target, .26/.46 against another; costs correlated up to .8.
3. **Schatzmann, Weilhammer, Stuttle & Young (2006), "A survey of statistical user simulation techniques for reinforcement-learning of dialogue management strategies", *Knowledge Engineering Review* 21(2).** doi:10.1017/S0269888906000944 — "current standard evaluation practice of learning and testing strategies with the same user model can produce highly misleading results"; learned strategies "often perform well because they exploit deficiencies in the user model" and "when tested on human users, the strategies are … likely to perform much worse".
4. **Foster, Giuliani & Knoll (2009), "Comparing Objective and Subjective Measures of Usability in a Human-Robot Dialogue System", ACL-IJCNLP.** https://aclanthology.org/P09-1099.pdf — "The explained variance of the performance functions was generally low"; "longer dialogues were associated with higher user satisfaction disagrees with the results of many previous PARADISE-style evaluation studies."

## What it changes for agenticevals

**(a) Simple agents (one call, single tool-calling, chat-shaped).**
- **Chance-corrected success for conversational tasks.** When the goal is information exchange, not a world mutation, a binary outcome check conflates task difficulty with luck. Report slot agreement — P(A), P(E), κ over required attributes — next to `pass_rate` as a milestone, never deciding pass. It needs several scenarios, not one run; it gives no credit for better answers; on skewed slots, high agreement with κ≈0 is the point.
- **Repair tax as a reported cost.** PARADISE separates efficiency costs (turns, time) from quality costs (repair utterances, missing responses). A passing run with eight re-clarifications looks identical to a clean one in steps and tokens. Add `repair_tax` (re-asked questions, identical tool calls, clarification turns, retries after errors) to the report, never to a pass rule. It also shows whether finish gates actually removed repair work.

**(b) Complex agents (teams, orchestrators, swarms, long-running).**
- **No fitted composite across levels.** Z-scored weights come from one population of dialogues; a composite fitted on the desk suite is meaningless for swarms. `compare()` reports outcome, interval and cost separately — keep it, ship no weighted "agent score".
- **`each(role, check)` is subdialogue scoring.** PARADISE assumed whole-dialogue predictors hold within subdialogues but said this "should be tested empirically". Per-role pass rates cover different populations (only roles that ran), so a team claim must state its criterion.
- **Simulated users/workers are part of the gauge.** A team graded against one scripted counterparty or one LLM "user" can exploit its deficiencies, as RL dialogue policies did. Test against two independently built simulators or held-out human logs and report the gap.
- **Do not import "shorter is better".** Foster et al.'s sign reversal shows efficiency costs invert for social, teaching or embodied dialogue; declare cost direction per task type. Long soak runs should count repeated re-planning as repair cost.

## One testable idea

**Chance-corrected agreement and repair tax over saved runs — offline, no API calls.** (1) Implement `kappa(keys, observed)`; unit-test on PARADISE's confusion matrices (P(E)=.079; Agent A κ=.777, Agent B κ=.555). (2) Apply to `evals/results/*.jsonl`: build slot keys (desk: order ids, refunded/escalated; ledger: memo id → verdict; coder: report fields) from the task and compare with recorded world/output; report raw pass rate, P(E) and κ per suite. Prediction: where the key majority is one value (compliant memos), raw slot agreement is high while κ≈0, so chance correction changes cross-suite ordering. (3) Tag spans as repairs deterministically (repeated tool+args, call after an error, message to the same recipient with no new child span); report `repair_share`. Prediction: 63–70% ledger baselines carry more repairs than 100% verdict+gate runs, and critical_steps understates the gap. Falsified if κ ordering equals raw pass ordering and repair share is flat across variants.

## Not verified

- Quotes come from extracted PDF text (noisy OCR in the PARADISE scan), not printed originals.
- Unread: Walker et al. 1998 *Computer Speech and Language*, Walker et al. 2000, the 2020 survey (snippets only).
- I did not check whether `evals/results/*.jsonl` stores recoverable slot keys; the idea assumes so.
- No script was written or run; the testable idea is a proposal only.
