## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Jargon switches ("agent interaction protocols", "multiparty session types", "social commitments model checking", "causal past") and references led to primary texts. Marginalia gave only generic hits; Mojeek and Clew were blocked. Fetched arXiv, Frontiers and author PDFs; Bollig's references led to message-sequence-chart and session-type work.

## Sources

1. **Benedikt Bollig, "Causal Past Logic for Runtime Verification of Distributed LLM Agent Workflows" (ICFEM 2026; arXiv:2605.20923).** https://arxiv.org/abs/2605.20923 — "In an asynchronous execution, a decision can only depend on events that are causally visible to the lifeline that makes it." Adds guards over latest causally visible remote state to ZipperGen; a vector-clock monitor is proved against message-sequence-chart semantics. A send-time-ordered log would wrongly block a merge while a test failure is in transit.

2. **Nikolaos Kekatos et al., "Formal Runtime Verification for Tool-Using LLM Agents: An Offline Same-Benchmark Study on AgentDojo and STAC" (CPSIoTSec 2026; arXiv:2610.09793).** https://arxiv.org/abs/2610.09793 — "they rarely record approvals and never record timestamps, so history-dependent obligations reduce to detecting risky action types." Replays AgentDojo/STAC through MonPoly (MFOTL): generic obligations flag 70–72% of attacks and 29.3% of benign runs; one planted line defeats naive provenance on 94–99%; proposes lookup-bound provenance and a 12-field trace schema.

3. **Federico Bergenti et al., "Correct implementation of agent interaction protocols" (Frontiers in Computer Science, 2025).** https://doi.org/10.3389/fcomp.2025.1659785 — "Typical safety properties ensured by session types are communication safety (absence of communication errors), session fidelity (agreement with the protocol) and deadlock-freedom ... progress, which entails livelock freedom and orphan message freedom." Extends multiparty session types to FIPA protocols with role sets and leaving participants; projects global types to local agent protocols.

4. **Jamal Bentahar et al., "Communicative Commitments: Model Checking and Complexity Analysis" (Knowledge-Based Systems, 2012).** http://users.encs.concordia.ca/~bentahar/Publications/KBS2012-Commitments.pdf — "Each social commitment is made by one agent, the debtor, and directed towards another agent, the creditor, to bring about a certain fact." Defines CTLC commitment/fulfillment modalities on MCMAS and expresses violation as a commitment active while fulfillment never occurs.

## What it changes for agenticevals

**The gap is semantics and evidence, not Turing power.** Checks can compute anything, but the framework lacks declarative temporal obligations, prefix verdicts, and recorded facts. `requires`/`never` are event predicates, outcomes read one final state, and traces lack causal edges, deadlines, commitment status and provenance.

**(a) Simple agents.**
- **Bounded, data-bound obligations.** Monitors can state "after `request(o)`, `answer(o)` within k steps or open at end", "no `transfer(u)` after `revoke(u)` until `reauth(u)`", and "transfer to p only if p came from an agent lookup". `requires(a,b,same=...)` has no window, persistence or provenance; an outcome check misses an invariant broken then restored mid-run.
- **Vacuity and missing fields.** Report triggers, witnesses and missing fields. Kekatos et al. showed missing approvals/timestamps collapse temporal rules to action-type checks. Never-triggered rules are `vacuous`, never evidence; missing fields give `undecided`; `audit` needs a trigger mutant per rule.

**(b) Complex agents.**
- **Causal, not global, time.** Parallel agents have no single log order. Evaluate each role on its causal past (send→receive edges or vector clocks): timestamp order blames a committer for a failure not yet received (Bollig); README's "peers that wait for each other look parallel" is this gap. No causal metadata → `undecided`.
- **Global protocols and progress.** `each(role, check)` cannot compose a global type. A monitor over `send` spans flags orphan messages, roles stuck waiting, inconsistent choices and unfinished sessions; contract-net adds "every task awarded or failed, every bid answered". A simple agent gets a tool/state machine with terminal states.
- **Commitments and knowledge.** Treat "I will refund X" as a commitment (debtor, creditor, content, status). Report open commitments at termination, silent abandonment, and active-never-fulfilled violation; `claims()` checks final claims, not promises forgotten mid-run. Bind checks to the same object and require evidence in the deciding agent's causal past, not merely a `read` span.

## One testable idea

**Causal temporal monitor over saved runs.** Implement a pure-Python past-time monitor (`once`, `since`, `within k steps`, `pending at end`) plus `causal_view(span)` from send→receive edges. Offline: (1) replay saved `runs.jsonl`; it must reproduce current `requires`/`never` verdicts and report per rule `triggered`, `vacuous`, `undecided` and a witness. (2) Add three formulas pair-rules miss: `request(o) → answer(o)` within 3 steps or open at end; every promise `commit(x)` from A to B is fulfilled or released before termination; `merge(c)` only if a pass for c is in the committer's causal view. (3) Seed deterministic stubs, all with the correct final world: `forgetter`, `late`, `compensator` (breaks a mid-run invariant then restores it), `promise_breaker`, and two-lifeline `in_transit_failure` where failure is sent before the decision but received after. Assert current checks pass the first four, the monitor catches them; a send-time-ordered monitor wrongly blocks `in_transit_failure` while the causal monitor passes it; an unexercised rule reports `vacuous`.

## Not verified

Quotes are from fetched HTML/PDF; Bentahar et al. is the accepted manuscript. Bollig's Lean proof was not rerun. Kekatos et al. measure offline replay, not live enforcement; the 12-field schema is theirs. Bergenti et al. address Jadescript agents, not LLM agents. Monitor and stubs unbuilt.

**Best find.** Temporal rules are evaluable only when traces carry causal order, approvals, object identity and timestamps.
Evaluate each lifeline on its causal past, not a send-time log; do not blame a committer for an in-transit failure.
Global session protocols plus commitment ledgers catch deadlocks, orphan messages and promises abandoned mid-run.
Report `vacuous` and `undecided` beside pass; test each rule with a deterministic trigger mutant.
