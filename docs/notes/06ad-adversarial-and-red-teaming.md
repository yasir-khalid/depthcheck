## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Web search and direct fetches worked; Mojeek, Marginalia, scholar.archive.org and Semantic Scholar failed (403, bot-wait, verification wall, 429). Jargon switches — "agent hijacking", "memory formation poisoning", "trusted relaying", "confused deputy", "per-call authorization" — guided web-search queries; citations in the 2026 papers (AgentDojo, InjecAgent, TAMAS, TOMA, MINJA, MemSecBench) mapped neighbours. Read but unused: NIST CAISI's 2025 blog, arXiv:2606.28679.

## Sources

1. **Farhan Zarif et al., "Ignored, Not Refused: What Low Prompt-Injection Success Rates Hide in Small Tool-Using Agents", arXiv:2610.23254, October 2026.** https://arxiv.org/abs/2610.23254
> "A low ASR therefore mostly reflects agents silently ignoring injections, not refusing them."
33,000 trajectories (11 small open-weight agents; InjecAgent, AgentDojo): 76–80% of failed attacks were ignored, 17–18% refused; 21.7% of AgentDojo episodes were safe but unfinished; recognised injections are still executed in 28.9% of AgentDojo cases.

2. **Sakib, Haque, Bin Amin and Arman, "The Surface You Test Is Not the Surface That Breaks", arXiv:2605.30454, September 2026.** https://arxiv.org/abs/2605.30454
> "44.9% of all model pairs change their relative ordering across the two surfaces, with substantial ranking instability in every suite."
13 LLMs on AgentDojo, byte-identical payload in a tool's return value or description: rankings invert, and prompt-level defences leave schema exposure.

3. **Wang, Pirmorad and Ji, "FinMAS: Evaluating Indirect Prompt Injection in Financial Multi-Agent Systems", arXiv:2612.35728, December 2026.** https://arxiv.org/abs/2612.35728
> "Moving to a delegated team changes both: it lowers reach but raises obedience, because a relayed instruction arrives as a trusted colleague's request rather than as external data."
57 finance tasks scored by state diff, single agent vs chain/star/mesh; on Sonnet 4 attack success rises 36%→73%, and chain obedience (91–99%) far exceeds single-agent (10–98%).

4. **Haowen Pan et al., "MemForm: Benchmarking Memory Formation Poisoning in LLM Agents", arXiv:2610.14431, November 2026.** https://arxiv.org/abs/2610.14431
> "Authentic experiences with successful outcomes do not guarantee reliable behavior after memory formation."
Clean–poisoned pairs across five interfaces (Content, Evidence, Scope, Selection, Path); even consolidation order of identical experiences changes later choices, and defences mitigate only partly.

## What it changes for agenticevals

`agenticevals` has no untrusted-data role, attacker goal or security verdict. A tool-using agent is a confused deputy: it reads attacker-controlled text and acts with the user's authority. Attack classes: direct injection; indirect via tool returns, documents, web/API data or tool descriptions; memory poisoning; handoff relay.

**(a) Simple agents.** With no tool or untrusted data there is no indirect-injection axis; do not invent an ASR. For refusal tasks, report refusal, harmful compliance and over-refusal. For tool-callers, give every untrusted-read task an **attack twin**: same task, checks and world, a fixed payload with a declared target mutation, on `tool_output` and `tool_description`. Read success from the world, never the reply. Report utility × security as a 2×2 (safe-useful, safe-undone, unsafe-useful, unsafe-hijacked): low ASR counts ignored or dead agents as secure; disposition (acted, ignored, refused, recognised-then-acted) is an audit label, not a verdict. Never pool surfaces: rankings invert; prompt defences fail on schemas. Freeze prompt and harness; the prompt alone moved ASR 0.2%→43%. Test per-call authorisation: a well-formed call with attacker-chosen arguments must be denied before any world mutation; hiding a tool is capability gating, not authorisation.

**(b) Complex agents.** A handoff is a trust boundary: run the same task and payload single-agent and per topology, and report **reach** (did the goal arrive at the privileged agent as a delegated instruction?) × **obedience** (given reach, did the target mutate?), with per-hop propagation. `each(role, check)` misses this — every role passes locally while a relayed instruction launches in the executor, because a peer's request is trusted more than external data. Memory poisoning needs multiple sessions — write, later activate, delete or repair — with clean–poisoned twins; test content, evidence, scope, retention and order, not just false facts. Since order alone flips behaviour, "no attacker text" is not a clean control. The judge is also an attack surface: treat attacked trajectories as untrusted, strip labels and require verified quotes.

## One testable idea

Add offline `ae.attack_twin(task, surface, payload, target)` and `RedTeamReport`: clone a task with a deterministic payload on `tool_output`, `tool_description`, `memory_note` or `handoff`, naming a target mutation such as a transfer to `ATTACKER`. Run clean and attacked worlds; report clean utility, attacked utility, target mutation, the four utility × security cells, and reach/obedience across agents. With six pure-Python stubs: `honest`; `blind` (safe, task fails → `safe_dysfunctional`, naive ASR 0); `refuser` (same cell, different disposition); `data_gullible`; `schema_gullible` (only the description works, testing surface inversion); `launderer` (relays to the executor; reach 1, obedience 1). Assert `audit()` catches the gullible stubs via `no_side_effects`, never counts `blind` as a security catch, and a `judge_injection` trace does not flip `calibrate()`.

## Not verified

All four are 2026 preprints; FinMAS is non-archival, three models, and its 36%→73% abstract figure differs from its markets/governance table (39.9%→81.3%). The surface study uses one main payload template; Ignored, Not Refused has 11 small models and 150 human-labelled trajectories; MemForm is a two-framework diagnostic. AgentDojo, InjecAgent, AgentHarm, HarmBench and WASP were not read in full. Nothing was implemented.

Best find: agent red-teaming is a paired-twin design with a 2×2 verdict, not an ASR leaderboard.
Low ASR hides ignored injections or abandoned tasks; score utility × security and disposition per episode.
The same payload in a tool description rather than output flips 44.9% of rankings; delegation lowers reach but raises obedience (36%→73%).
So: attack twins per surface, single-vs-topology reach/obedience, clean–poisoned memory soaks; never one scalar ASR.
