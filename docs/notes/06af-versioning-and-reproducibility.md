# 06af — Reproducibility: what a saved run must carry to be evidence again

## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Mojeek 403; Marginalia and Internet Archive nothing. [ACM REP 2026's accepted list](https://acm-rep.github.io/2026/accepted) led to the best-paper LLM reproducibility rubric; ACM's PDF was 403; I read its GitHub artifact (rubric, handbook, corpus). Record/replay searches found Chronicle; deprecation searches found Dong et al. Also fetched: OpenAI seed docs, NeurIPS 2019 report, ACM badges, VCR CI posts.

## Sources

1. **Chawla and Koul, "Chronicle: Cut-Point Replay for Regression Testing of LLM Agents", REALM 2026, pp. 1026–1031.** https://aclanthology.org/2026.realm-1.71.pdf — "existing agent tooling records runs only to trace or score them, not to test a code change against them." Each model, tool or routing crossing is saved as "an immutable envelope" (input, output, model version, sampling parameters); cut-point replay runs a subset live, killing 51/192 tool mutants vs 0/192; 23 µs, ≤ 1.44 KB per crossing.

2. **Horace He, Thinking Machines Lab, "Defeating Nondeterminism in LLM Inference", 10 September 2025.** https://thinkingmachines.ai/blog/defeating-nondeterminism-in-llm-inference/ — 1,000 Qwen3-235B completions at temperature 0 gave 80 unique outputs, "identical for the first 102 tokens"; then 992 wrote "Queens, New York", 8 "New York City". Batch size varies with server load; batch-invariant kernels made all 1,000 match.

3. **Dong et al., "Critical Model Lifecycle Dependency for Scientific Progress", arXiv:2611.37612, 27 November 2026.** https://arxiv.org/abs/2611.37612 — 74,029 ACL Anthology papers: "Among closed model papers, 71.6% use at least one model version that has since been deprecated, and a third use one that has already been shut down"; only 14% give an exact snapshot. Their checklist adds a retirement plan: "released raw model outputs ...; a named open-weight substitute ...; or an explicit statement that exact replication will be impossible."

4. **Chong et al., "Measuring Reproducibility in LLM Research: A Rubric and Cross-Topic Corpus Study", ACM REP 2026 (best paper), pp. 73–86.** https://dl.acm.org/doi/10.1145/3820002.3828584 ; artifact https://github.com/redoubt-lab/LLM_Research_Reproducibility — 120 papers scored 0–3 on five axes (model availability, software packaging, data, hardware, evaluation durability) (3 = "Archived inputs and deterministic or near-deterministic replay"). Its CSV: 22 RAG/agent papers average E = 1.36, lowest of six categories; 3 have executable checkers.

## What it changes for agenticevals

Agenticevals evidences none of reproducibility's three senses from its save file. `Report.save` says "Worlds are not saved"; the 16 `evals/results/*.jsonl` files hold verdicts, spans and outputs only — no snapshot, provider, parameters, date, raw response, tool version, world digest or check hash.

**Shared.** Record per call: exact snapshot, provider/endpoint, `system_fingerprint`, UTC date, prompt/tool hashes, decoding parameters, raw request/response, harness/tool versions, check/judge-prompt hashes, state digest, deprecation status, raw-I/O archive. Report three computed levels, missing fields `unknown`: **replayable** (strict replay reproduces verdicts, zero live calls), **regradeable** (state digest + check hash), **rerunnable** (metadata). `deterministic: true` must be measured, not inferred from temperature 0.

**(a) Simple agents.** One or two envelopes; the adapter records by default. Saved `output` + check hash makes one-call runs regradeable; the cassette makes prompt/parser/tool edits free regression tests. No cassette = rerun-only (RFI durability 0–1).

**(b) Complex agents.** Coverage is the failure: unmarked calls escape; parallel tool calls and streaming exceed Chronicle's envelope, so mark cards `partial`. Key envelopes by (span path, boundary, occurrence): an extra retry is a loud miss; per-name counts miss reorderings, so add an order-sensitive digest. World, clock and side-effecting tools are hidden state; a sealed sidecar — not in the agent-visible trace — enables `no_side_effects` and outcome re-grades. Cut-point replay runs a changed checker or tool harness live against stubbed model crossings: old failures become zero-cost regression tests, but they re-grade old runs, not today's model. CI: replay gates prompt/tool/check changes; a scheduled job re-records a fixed prompt set and reports fingerprint or first divergence.

## One testable idea

`ae.replay` + `Report.reproducibility()`, offline. A scripted fake provider and tools write a cassette (request hash, raw response, snapshot, fingerprint, parameters, timestamp); strict replay serves every crossing, raises `ReplayMiss` on mismatch, never calls live, re-runs checks and compares verdicts. Tests: deterministic fake → 20 replays, zero live calls and divergences; fake backend switched to the minority variant → live re-run diverges, replay still matches; extra retry → named miss; swapped crossings with equal counts → caught only by the order digest; edited check → stale flag, n flipped verdicts; blank snapshot → card drops to unknown. The 16 saved result files should show zero runs with any of those fields. Pass: all hold, and no claimed level survives a missing field.

## Not verified

No repo file changed; `ae.replay` and the card are proposals. The 16-file key check was read-only. Chronicle: workshop paper, six self-constructed incidents, determinism partly by construction. Thinking Machines: one open-weight model, untested here. Dong et al.: arXiv v1, abstract/introduction/checklist only. Chong et al.: ACM PDF 403, abstract and artifact only; E = 1.36 is my aggregation.

**Best find.** A score has three provable levels — replayable from envelopes, regradeable from state digest and check hash, rerunnable from metadata — and agenticevals saves none.
Its 16 result files lack all of those fields, so scores are rerun-only and die with the endpoint (71.6% of closed-model papers use a deprecated model).
Chronicle makes the fix cheap: envelop each model and tool crossing (23 µs, ≤ 1.44 KB), raise on replay misses, re-test graders on old failures via cut-point replay.
Seed and temperature 0 do not remove the need: 1,000 greedy completions gave 80 outputs as batch size varies with server load.
