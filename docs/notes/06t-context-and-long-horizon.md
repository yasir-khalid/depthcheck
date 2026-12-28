## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Mojeek (403), Stract (404) and Marginalia's main host failed; `old-search.marginalia.nu` returned a niche Pi compaction post. Jargon switches: "execution capability", "self-conditioning", "horizon length"; "context compression failure modes"; "long-term interactive memory abilities". Sinha et al. cite METR's time-horizon paper (abstract only); a memory-benchmark search reached Letta's LoCoMo post (unused). Du et al. test whether retrieval explains the seed's Lost-in-the-Middle curve.

## Sources

1. **Yufeng Du et al., "Context Length Alone Hurts LLM Performance Despite Perfect Retrieval", Findings of EMNLP 2025 (arXiv:2510.05381).** https://arxiv.org/abs/2510.05381
> "even when models can perfectly retrieve all relevant information, their performance still degrades substantially (13.9%–85%) as input length increases…"
Five LLMs, math/QA/code plus summation; even best-positioned evidence with masked filler (two open models) fails as length grows; recite-then-solve helps.

2. **Akshit Sinha, Arvindh Arun, Shashwat Goel, Steffen Staab, Jonas Geiping, "The Illusion of Diminishing Returns: Measuring Long Horizon Execution in LLMs", ICLR 2026 (arXiv:2509.09677).** https://arxiv.org/abs/2509.09677
> "models become more likely to make mistakes when the context contains their errors from prior turns."
Isolates execution (dictionary-sum); defines **horizon length** H_s as the first step where mean accuracy falls below s (s=0.5). Accuracy falls with turn count even on healed history, and further with injected errors; a 32B non-thinking model drops below 50% within 15 turns. A manual AgentErrorBench analysis finds 20%/48%/33% of GAIA/ALFWorld/WebShop failures self-conditioning-like.

3. **Yifei Wang, Ziteng Wang, Yuling Shi et al., "Context Compression for LLM Agents: A Survey of Methods, Failure Modes, and Evaluation", EMNLP 2026.** https://aclanthology.org/2026.emnlp-main.2396/
Organizes "recurring failures in compressed execution into F1: Pre-compression Decision Error, F2: In-compression Information Loss, and F3: Post-compression Access Failure." Taxonomy of agent-trajectory compression; contexts interleave observations, reasoning and tool calls, so compression must preserve temporal dependencies, actionable state and structural fidelity.

4. **Di Wu et al., "LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory", ICLR 2025 (arXiv:2410.10813).** https://arxiv.org/abs/2410.10813
> "five core long-term memory abilities … information extraction, multi-session reasoning, temporal reasoning, knowledge updates, and abstention"; systems show "a 30% accuracy drop" on sustained interactions.
Long-context models lose 30–60% versus oracle retrieval at ~115k tokens; ChatGPT "often modify this information when it compresses the history, resulting in information loss."

## What it changes for agenticevals

`Report` gives pass rate, `pass_all`, token/cost totals, critical steps—no horizon, per-step accuracy, context size, compaction or resume test. Add `Task.horizon` (nominal steps/turns; default 1); print pass by horizon bucket, H50/H80 over ≥3 distinct horizons (else "descriptive only"), and reached-step accuracy/hazard curve. 100% on 10-step tasks says nothing about a 500-step run; all-zero frontier tasks yield a censored bound (`H50 < shortest horizon`), not a broken-task verdict; `validate` only checks `solution` when given; frontier rungs need an expert reference, not deletion.

**(a) Simple agents.** Horizon is 1, yet context is an axis: duplicate a task at short, long and masked-filler lengths, decisive clause first/middle/last. Du et al. move answers by length alone; report the "context tax" (long minus short control) beside `tokens_in`. Keep single-call defaults.

**(b) Complex agents.**
- **Horizon vs self-conditioning.** A late failure may be context load or the agent's own earlier errors. Report per-call context tokens (spans store `tokens_in`; `Report` only sums), turn accuracy by step, and accuracy given prior wrong steps; or replay the healed-history counterfactual. A rising post-error hazard is the self-conditioning signature; `diagnose()` only names a first failure. Restart-from-world vs continue is the treatment.
- **Compaction.** Emit a `compaction` span (tokens before/after, kept tail, summary hash), attribute failures to F1/F2/F3 windows, and check constraint retention: early rules must still hold and a probe of summary + workspace must find facts needed later. Full-context vs compacted arms separate information loss (pass→fail) from distraction relief (fail→pass).
- **Memory/workspace.** Grade the configuration (model + harness + tools + store), not "memory", on knowledge updates, temporal order, multi-session aggregation and abstention (an outcome check, not `Verdict(None)`). A resume trial stops at step k and rebuilds with only `world` and task input; compare with transcript resume. Report `workspace_adequacy`; a filesystem may suffice, so score whether memory survives in the graded world.

## One testable idea

`ae.horizon_report(runs)`, offline over saved runs plus optional span fields (`llm.context_tokens`, `compaction{tokens_before, tokens_after, kept}`): group by `Task.horizon`, print pass/total per bucket and H50/H80 only with ≥3 horizons; print reached-step accuracy and first-failure hazard by decile, flag a post-error jump, count failures whose first bad span falls within five steps of a compaction; return them as is. Test offline: a 60-step synthetic task, 100 seeded runs each of `steady` (constant 2% per-step error), `decay` (hazard rises with step), `snowball` (hazard triples after first wrong step), `amnesiac` (drops an early rule after a step-30 compaction). Assert flat hazard for `steady`, a post-error jump at matched length for `snowball`, late-only decay for `decay`, post-compaction clustering for `amnesiac`, H80 < H50, and identical pass rates for all four on a 10-step, compaction-free slice—today's blind spot. On existing suites, require "no horizon annotation; no compactions", never a fitted number.

## Not verified

- Mojeek 403, Stract 404; Marginalia's bot-wait blocked follow-ups.
- Pi is a vendor engineering post; Letta is vendor self-report with unmatched harness. METR (arXiv:2503.14499) and Liu et al. (TACL 2024) read as abstracts only, not sources above.
- Sinha's controlled task is synthetic; the GAIA/ALFWorld/WebShop percentages are a subjective scan. LongMemEval is chat memory; its compression finding comes from two commercial systems. Du, Sinha and LongMemEval: abstracts plus HTML result sections; Wang: abstract only.
- No code or API calls were run.
