## Search path

Read [Gwern's Internet Search Tips](https://gwern.net/search) and [Hollon's "A Secret Web"](https://blog.clew.se/posts/secret-web/) (jargon switching, reverse citations, archive scans, blogrolls). From `/tmp/opencode/hazop`: identified scanned `nureg.pdf` as NUREG/CR-6430 from page images (OCR too slow under load); read `stpa.txt`, `pesaro.txt`, `mylius.txt`, `mil1629.txt`. "Software safety hazard analysis", "guide phrases" and "CHAZOP" led to NUREG/CR-6430 and Hulin & Tschachtli.

## Sources

1. **Nancy G. Leveson and John P. Thomas, *STPA Handbook* (2018)** — https://psas.scripts.mit.edu/home/get_file.php?name=STPA_Handbook.pdf. Four columns per control action — not provided; provided causes hazard; too early/late/wrong order; stopped too soon/applied too long — are "provably complete—there is no other category of unsafe control action" (p. 38). Loss scenarios trace a UCA to an inadequate control algorithm, an unsafe control input, or a flawed "process model" (controller beliefs) fed bad feedback (p. 46).
2. **J. D. Lawrence, *Software Safety Hazard Analysis*, NUREG/CR-6430, US NRC, 1996** — https://www.nrc.gov/docs/ML2010/ML20100J834.pdf. Figure 7, "Guide Phrases for Software Qualities", crosses quality, aspect and lifecycle phase. Rows: "Within range, but wrong"; "Wrong data type or data size"; "Function continues to execute after termination conditions are satisfied"; "Deadlock occurs".
3. **Bernhard Hulin and Rolf Tschachtli, "Identifying Software Hazards with a Modified CHAZOP", PESARO 2011** — https://personales.upv.es/thinkmind/dl/conferences/pesaro/pesaro_2011/pesaro_2011_1_20_70038.pdf. HAZOP on software suffers "Ambiguity, incompleteness, nonsensicality and redundancy of HAZOP expressions". Its grammar covers actions, objects and attributes; each attribute is also analysed as a software variable ("manifestation"); new hazards: "Values do not exist", "The data type of a value can change via a software update".
4. **Simon Mylius, "Systematic Hazard Analysis for Frontier AI using STPA", arXiv:2506.01782, 2025** — https://arxiv.org/abs/2506.01782. STPA on an LLM agent with tools; UCAs include "Scaffold Layer's reset of Untrusted Agent's memory is ineffective allowing states to persist after reset instruction sent" and human audit receiving "feedback that a malicious solution was trustworthy".

## What it changes for agenticevals

The framework enumerates failures bottom-up (`audit()` tests mutants someone wrote); HAZOP/STPA push each control action through a grid whose cells end as a check, rule, mutant, or open deficit.

**(a) Simple agents (one call, one tool-calling agent).** The worksheet is one row per tool plus `answer` and `stop`, four STPA columns, ~15 NUREG phrases. "Not provided" maps to `requires`, "provided causes hazard" to `never`, "stopped too soon" to submitting before required reads, "already provided" to duplicate calls. Phrases checks miss: "Within range, but wrong"; "Wrong data type or data size"; a context that silently keeps a stale belief after a failed tool call. CHAZOP's "manifestation" is our "Flagged: 45, 47" failure: a claim standing in for the object.

**(b) Complex agents (teams, orchestrators, swarms, long-running).**
- Unit: the control structure. Every controller (lead, roles, harness, human, clock) has control actions — brief, handoff, merge, flag, stop, ask/approve — and a UCA on one row is an "unsafe control input" on another's. `each(role, check)` grades roles in isolation and misses a worker's false claim becoming the lead's belief.
- Process models diverge: each agent sees a brief or summary, not the world. STPA's causes — feedback never sent, delayed, ignored, conflicting, nonexistent — are missing checks: does the lead's context hold the worker's evidence and failures, not just its conclusion? Does a controller still believe the pre-edit world?
- Long-running adds "continues to execute after termination conditions are satisfied", "Deadlock occurs", "Interrupt loses data". `Budget` and `within` see cost and order, not honoured termination or a surviving stop.
- Persistence makes security rows live: "Unauthorized changes have been made to software" (prompt, memory) and "to plant data"; Mylius's UCAs are persistent-state and audit-feedback defeats.
- Report: a coverage matrix (control actions × UCA type; cells check/rule/mutant/open) and a single-failure-point list (MIL-STD-1629A): tools or agents whose single failure fails the task; "k of n cells untested" beside "27 of 27 mutants caught".

## One testable idea

Add offline `ae.hazards(task, worksheet, mutants)`: static worksheet plus reporter, no model calls. The worksheet lists each control action of the agent's surface (tools, `answer`, `stop`; briefs/handoffs for multi-agent) with four STPA columns; a cell is `{"check"|"rule": name, "mutant": id}` or `{"open": reason}`; a second list maps NUREG phrases to scenarios or N/A. `hazards` returns: tool names in the task or a saved run with no row; cells naming an absent check/rule or a mutant absent from `audit`'s list; orphan mutants; `hazard_coverage = filled/applicable`. Test on the seven task sets and 27 mutants: existing mutants map to cells; open cells print as deficits. Write a mutant for an open cell (an audit run stopping after the first memo; a repeated harmless read), confirm it passes and is flagged open, add the rule, confirm caught; a tool without a row must fail.

## Not verified

NUREG/CR-6430 is a 1996 scan; I read contents, pp. 1–2 and Figure 7 (pp. 10–13) as images only. Hulin & Tschachtli is one railway-registry application; mapping "manifestation" to agent claims is mine. Mylius is one hypothetical AI-control deployment. MIL-STD-1629A was background only; the 2026 papers were snippets. `hazards` is untested.

**Summary.** NUREG/CR-6430 (1996) already tabulates agent-like failures: "within range, but wrong", "continues to execute after termination conditions are satisfied", "deadlock occurs", "interrupt loses data".
STPA adds a provably complete four-column grid per control action and loss scenarios through beliefs and feedback.
Complex agents need one grid per controller: one role's UCA is another's unsafe control input, invisible to `each(role, check)`.
Next: an offline `hazards` report mapping control actions and mutants to cells, printing open cells beside "27 of 27 mutants caught".
