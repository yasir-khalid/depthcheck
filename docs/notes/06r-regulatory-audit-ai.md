## Search path

Read [Gwern](https://gwern.net/search) and [Hollon](https://blog.clew.se/posts/secret-web/). Jargon switches — "conformity assessment", "technical documentation Annex IV", "post-market monitoring plan", "AI management system" — beat "LLM evals". Marginalia surfaced *AI Cards* (Golpayegani et al., arXiv:2406.18211); ISO pages 403 live, read via Wayback. Fetched EUR-Lex AI Act, NIST AI 600-1, GOV.UK white paper and ATRS guidance.

## Sources

1. **Regulation (EU) 2024/1689 (EU AI Act)** — https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=OJ:L_202401689. Art. 9(8) requires testing against "prior defined metrics and probabilistic thresholds"; Annex IV 2(g) demands "test logs and all test reports dated and signed by the responsible persons". Binding; see also Arts. 12, 14, 15, 72, 55(1)(a).
2. **NIST, *AI RMF Generative AI Profile* (NIST AI 600-1), July 2024** — https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf. MS-2.5-001: "Avoid extrapolating GAI system performance or capabilities from narrow, non-systematic, and anecdotal assessments." Voluntary companion to AI RMF 1.0, with TEVV record retention (GV-1.5-003) and post-deployment monitoring (MANAGE 4.1).
3. **ISO/IEC 42001:2023 and ISO/IEC 23894:2023** — https://www.iso.org/standard/81230.html and https://www.iso.org/standard/77304.html (via Wayback). 42001 "specifies requirements for ... an Artificial Intelligence Management System (AIMS) within organizations"; 23894 "provides guidance on how organizations ... can manage risk specifically related to AI." 42001 is a certifiable organisational management system; 23894 adapts ISO 31000. Annex A controls include verification and validation (A.6.2.4), monitoring (A.6.2.6), documentation (A.6.2.7), event logs (A.6.2.8).
4. **UK DSIT / Office for AI, *A pro-innovation approach to AI regulation* (CP 815), March 2023** — https://www.gov.uk/government/publications/ai-regulation-a-pro-innovation-approach/white-paper. "We will not put these principles on a statutory footing initially"; accountability includes "providing documentation on key decisions throughout the AI system life cycle".

## What it changes for agenticevals

`agenticevals` can evidence one Annex IV item (testing procedures, metrics, logs, reports; Annex IV 2(g)) and parts of ISO/IEC 42001 A.6.2.4/A.6.2.8; never a conformity verdict. Risk class follows intended purpose, not architecture: a one-call CV screener can be high-risk; a memo swarm may not. `Report` lacks declared purpose, version, pre-registered thresholds, accountable person, monitoring plan.

**(a) Simple agents.**
- **Declare first; stratify.** Art. 9(8) wants prior-defined metrics and thresholds: add `Declaration` (purpose, version hash, metric, threshold, confidence, strata); print met / not met / underpowered. Art. 15(3) and Annex IV 3 want accuracy "for specific persons or groups": declare input strata and print per-stratum n and interval, not one pooled rate.
- **Do not manufacture artefacts.** A one-call agent has no tool events: its trace is not an Art. 12 log; `judge`/`claims` are not Art. 14 natural-person oversight. Mark those rows "not applicable — host system".

**(b) Complex agents.**
- **The configuration is the system.** Annex IV 1(a),(b), 2(c), 6 requires version, architecture and changes; topology, prompts, tools, memory and budget are the regulated object. Hash config, topology and changelog into `Report`; `compare(single, swarm)` is two systems, not one improving.
- **Oversight is an in-run control and record.** Arts. 12(3)(d), 14 expect logs naming persons verifying results and power to override or stop. Add human-decision spans (role, authority, evidence, decision, timestamp) and an override-obeyed test; `review()` is developer-only, `each(role, check)` never tests the interface.
- **Logging is a contract on the deployed harness.** Art. 12(1) requires the system itself to allow "automatic recording of events (logs) over the lifetime of the system"; imported OTel without content capture cannot serve Art. 12(2). Add `logging_contract` for per-action fields (actor, model/version, tool args/result, decision, approver).
- **Post-market monitoring is a separate system.** Art. 72(2) requires lifetime performance analysis, including "an analysis of the interaction with other AI systems". `save("runs.jsonl")` is a snapshot: add `monitoring_plan`, frozen-suite baseline re-runs, incident/override registers; any prompt, model, tool or topology change stales it.
- **Do not claim another actor's duty.** Art. 55(1)(a) evaluation is the systemic-risk GPAI provider's duty; an API-built app is the downstream system. *AI Cards* (Golpayegani et al. 2024) reports ISO/IEC 42001 and 23894 "have been found insufficient in meeting the requirements of the AI Act": map to controls as evidence, never equate. In the UK, the same facts feed a regulator or ATRS human-review record.

## One testable idea

`ae.evidence_gap(tasks, runs, dossier)` — model-free; returns `evidenced | missing | not_applicable` per row: purpose/version/topology; pre-declared threshold hash; test logs with timestamp and responsible person; per-action trace fields (actor, model/version, tool args/result, approver); human-oversight record and override test; stratified results; change log; post-market plan (interaction analysis if >1 role). Offline test: on saved `runs.jsonl` expect most rows missing, only "tests exist" evidenced; a complete dossier fills the first seven; the last is n/a for one agent, required for multi-agent; editing a threshold after runs yields `mutated_after_run`; assert "compliant" never appears.

## Not verified

- ISO/IEC 42001/23894 paywalled; read ISO public pages (Wayback), IEC blog, secondary summaries; Annex A unchecked.
- AI Act from EUR-Lex; Digital Omnibus, harmonised standards, GPAI Code of Practice, national guidance untracked.
- NIST AI 600-1 read in sections; AI RMF 1.0 unfetched. *AI Cards* read as HTML; its ISO finding relays an unread JRC report.
- ATRS template wording from search-result text; guidance read. No code run.

**Best find:** compliance evidence is declared before the run, not computed after it.
EU AI Act: prior thresholds, signed test reports, lifetime logs, oversight records, post-market monitoring; NIST/ISO/UK layers are voluntary or organisational, not equivalents.
Simple agents: declare purpose, strata, thresholds; a judge or eval trace is not oversight or a production log.
Complex agents: configuration is the system; log human decisions in-run; keep a frozen monitoring baseline. Evidence, never conformity.
