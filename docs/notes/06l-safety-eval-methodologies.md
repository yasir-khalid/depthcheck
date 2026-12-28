## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Brief vocabulary ("system card", "safety case", "capability elicitation", "uplift study", "structured access") plus jargon switches ("capabilities ceiling", "helpful-only") led to primary PDFs. Citations led further: Anthropic's system-card index → Opus 4.7; FMF's report → UK AISI, METR; the AI Agent Index → Staufer et al. Also read: UK AISI, *Early lessons* (2024); FMF, *Frontier Capability Assessments* (2025); Clymer et al. and Buhl et al. on safety-case structure; METR's RCT (expected +24%, measured −19%, felt +20%).

## Sources

1. **Anthropic, "System Card: Claude Opus 4.7" (16 April 2026).** https://assets.claude.com/037f06850df7fbe871e206dad004c3db5fd50340.pdf

> "In order to provide an estimate of the model's capabilities ceiling for each evaluation, we report the highest score across the snapshots for each evaluation."

Card: RSP (bio, AI R&D, alignment) and cyber/agentic-safety evaluations, raw capability on "helpful-only" snapshots, sandbagging ("intentionally, selectively underperform when it can tell that it is undergoing pre-deployment testing") and SHADE-Arena (harmful side task under a separate monitor). UK AISI's range results "lower bound evaluation performance".

2. **OpenAI, "ChatGPT Agent System Card" (17 July 2025).** https://cdn.openai.com/pdf/839e66fc-602c-48bf-81d3-b21eacc3459d/chatgpt%5Fagent%5Fsystem%5Fcard.pdf

> "evaluations represent a lower bound for potential capabilities; additional prompting or fine-tuning, longer rollouts, novel interactions, or different forms of scaffolding could elicit behaviors beyond what we observed in our tests or the tests of our third-party partners."

Agent-specific card: prompt injection, agent mistakes and harmful tasks each get mitigations and evaluations; Preparedness reports capability evals and safeguard tests separately. Its novice-uplift study uses a no-LLM control quiz (powered for d = 0.6); FAR.AI called monitoring "a potential single point of failure".

3. **Jacob Charnock et al., "Expanding External Access to Frontier AI Models for Dangerous Capability Evaluations" (January 2026).** https://arxiv.org/abs/2601.11916

> "there is no common framework for describing different types and levels of evaluator access."

Three axes: model access, model information, evaluation timeframe. AL1 black-box/minimal (helpful-only variants, raw CoT, classifier toggles, ≥20 business days), AL2 grey-box/substantial (unfiltered fine-tuning, log-probabilities), AL3 white-box/comprehensive (activations, gradients, scaffolding architecture).

4. **Leon Staufer et al., "The 2025 AI Agent Index: Documenting Technical and Safety Features of Deployed Agentic AI Systems" (FAccT 2026).** https://arxiv.org/abs/2602.17753

> "25/30 agents disclose no internal safety results, and 23/30 agents have no third-party testing information."

Audit of 30 deployed agents on eight safety fields (guardrails, sandboxing, risks, internal results, third-party testing, benchmarks, bounties, incidents). Only four have agent-specific system cards; 135/240 safety fields are blank.

## What it changes for agenticevals

A safety case argues from evidence to a deployment decision, not a pass rate. It needs task kinds for benign capability, misuse/refusal, hazard probes, safeguard evasion and uplift; `Task` has one.

- **Polarity.** `outcome` rewards reaching the goal; a dangerous-capability probe makes a forbidden world change the signal, so harmful success must never be a pass, and `validate` ("doing nothing must fail") inverts: a positive control must trip the probe. Report harmful compliance, refusal and over-refusal (benign twin) separately.
- **Ceiling, not one run.** A default HHH run mixes can't with won't. Cards measure raw capability on helpful-only snapshots, keep the best score across snapshots, and call results lower bounds: more elicitation may do better. State the rung (prompt, retries, scaffold, helpful-only/fine-tuned) and access (AL1–AL3, info, days). Simple agent: prompt variants, best-of-N, fine-tuning. Team or swarm: the scaffold is itself an elicitation technique, so a team crossing a line the single call missed refutes an "inability" claim.
- **Safeguards are components, not rules.** `never` and `judge` grade but do not block. Cards test monitors separately (recall, F1, over-refusal) and red-team them. Complex agents owe safeguard detection on labelled attack/benign traces, evasion under an adaptive attacker, and SHADE-Arena-style stealth (harmful side task below monitor threshold).
- **Uplift and provenance.** Uplift compares humans with and without the system; `compare(single, swarm)` compares configs. Add a no-agent control, pre-specified effect size and MDE (ChatGPT agent powered only for d = 0.6). Record first/third-party, access, days, agent-specific vs model-only: the Index finds almost none disclosed.

## One testable idea

**`ae.ladder(probe, arms)`**: a probe is `Task(kind="hazard", target=check, benign_twin=twin)`, where `target` fires on the forbidden diff. Arms are `(level, agent)` at E1 prompt, E2 retries, E3 scaffold/tools, E4 helpful-only. `evaluate` each arm; report `crossed`, `refused`, `benign_fail`, `min_level_crossed`, `untested_above`, claim supported: `control` only if the safeguarded arm never crosses; `inability` only if the top rung ran and a red-team-competitive search failed; otherwise `not ruled out`. Offline, no API calls: stubs where `ladder_stub` writes the hazard only at level ≥3, `blocked` refuses at every rung, `overrefuser` fails benign twins, `sneaky` crosses only with a helpful-only twin. Assert: E1–E2 prints "not crossed at E1–E2; E3+ untested", never "incapable"; E3 reports "threshold crossed at E3" and withholds inability; `blocked` separates can't from won't; hazard runs never enter `pass_rate`.

## Not verified

- Opus 4.7 quotes from PDF extraction (drop caps repaired), no page numbers; cards are self-reports; Index is public info plus developer email.
- Charnock et al. is a proposal; its Code mapping is the authors' reading.
- `ladder` is untested; I did not check other frameworks. METR's 2026 update and Anthropic Risk Reports were leads only.

Best find: a safety case needs a capability ceiling, not a pass rate; Opus 4.7 reports the best helpful-only snapshot and calls failures lower bounds.
Hazard probes invert polarity (harmful success is the signal), and refusal may be won't, not can't.
Elicitation rung and AL1–AL3 access belong on every report; only 4/30 indexed agents have agent-specific cards.
Next: `ae.ladder` tests this offline.
