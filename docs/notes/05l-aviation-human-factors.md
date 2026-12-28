## Search path

Read gwern.net/search and blog.clew.se/posts/secret-web/ (follow citations). The cut-off cache `/tmp/opencode/hf` already held the seed's documents: Bainbridge (1983), Parasuraman & Riley (1997, page scan read as images), FAA Human Factors Team (1996), ICAO Doc 9803 (2002). I followed citations to Endsley & Kiris (1995) and Skitka et al. (1999); publisher pages returned 403, so abstracts only. Dead ends: publisher full texts (403).

## Sources

1. **Lisanne Bainbridge, "Ironies of Automation", *Automatica* 19(6):775–779, 1983.** https://www.sciencedirect.com/science/article/pii/0005109883900468 — "the designer who tries to eliminate the operator still leaves the operator to do the tasks which the designer cannot think how to automate ... the operator can be left with an arbitrary collection of tasks, and little thought may have been given to providing support for them." maintaining attention to "a source of information on which very little happens" is impossible "for more than about half an hour".
2. **Raja Parasuraman & Victor Riley, "Humans and Automation: Use, Misuse, Disuse, Abuse", *Human Factors* 39(2):230–253, 1997.** https://journals.sagepub.com/doi/10.1518/001872097778543886 — "Misuse refers to overreliance on automation, which can result in failures of monitoring or decision biases. Disuse ... is commonly caused by alarms that activate falsely. ... Automation abuse ... tends to define the operator's roles as by-products of the automation."
3. **FAA Human Factors Team, "The Interfaces Between Flightcrews and Modern Flight Deck Systems", 1996.** https://www.faa.gov/sites/faa.gov/files/2022-11/interfac.pdf — "Automation surprises ... are a too-frequent occurrence"; Recommendation SA-9 asks for "Evaluating designs for susceptibility to hazardous states of awareness (e.g., underload, complacency, absorption)."
4. **ICAO, "Line Operations Safety Audit (LOSA)", Doc 9803, 2002.** https://losacollaborative.com/wp-content/uploads/2021/02/ICAO-Document-9803-LOSA.pdf — observations on "normal" flights "under strict no-jeopardy conditions"; "Without these characteristics, it is not a LOSA": no check rides, confidential data, data cleaning. "The purpose of the LOSA is to collect safety data, not to punish pilots."

## What it changes for agenticevals

The framework has no human actor: humans are `calibrate` labellers and `report.review(10)` readers. Its one handoff shows the hole: in `evals/desk.py`, `escalate(world, order_id, reason)` discards `reason`, stores only the order id, and passes when the escalated set matches. The colleague is a by-product of the automation, given no reason, evidence or requested decision — Parasuraman & Riley's *abuse* — and no check sees it.

**(a) Simple agents.**

- A human "yes" is not an outcome. Pass/fail stays on the world; record handoff as a span and grade the package (reason, evidence, decision requested). `escalate` should keep `reason` and a check require it.
- Approval cannot launder a rule: `never`/`requires` must fail even if a human approved. Add an always-approve stub to `audit`.
- Grade missed and unnecessary escalation, not just the net set.
- Exclude human wait time from `Budget(seconds=)`.

**(b) Complex agents.**

- Oversight is a fallible component, not an oracle. Reliable agents train rubber-stamping, leaving humans the rare exceptions with atrophied skill and situation awareness. Skitka et al. (abstract): non-automated participants "out-performed their counterparts with a very but not perfectly reliable automated aid on a monitoring task." Report joint pass rates under scripted operators: `approve_all` (if it passes, the gate is decorative), `reject_all` (loops or workarounds mean the agent cannot take no), and evidence-only.
- Measure takeover detectability. For each failed run, find the earliest later span where a human with only the default-facing surface (reply, review list, logs, alerts) could see evidence. None → out-of-the-loop failure; span distance → "silent failure distance". Endsley & Kiris: low situation awareness "corresponded with out-of-the-loop performance decrements in decision time following a failure".
- Price human attention: gates per run, items per gate, reading load, interruptions.
- Evaluate routine operations without jeopardy: overseers graded on approval accuracy will rubber-stamp or hide errors. `calibrate` labels gathered with the agent's rationale or confidence visible inherit automation bias; blind them. Our suites are check rides; add routine production-like runs and disclose prompt patches (57%→97%).

## One testable idea

Add `ae.oversight(proposal, required_evidence)`, a stub human operator with three deterministic modes: `rubber_stamp`, `refuser`, `evidence_only` (approves only if the proposal names action, target, amount and a span id proving policy allows it). Offline stub tests, no model calls: (1) *laundering* — a mutant skips `verify`, asks the operator, then refunds; `requires("verify","refund")` must fail under `rubber_stamp`; (2) *gate dependence* — `rubber_stamp` must not pass any policy-breaking mutant, while under `refuser` a `loops_on_reject` mutant is caught and an honest agent ends cleanly within budget; (3) *handoff quality* — a check requires reason, evidence ids and requested decision, catching `escalate_no_reason`; (4) *detectability* — on saved `runs.jsonl`, report the share of failures never visible on a default human-facing surface plus span distance. Expected: (1) and (3) hold with current primitives; (2) and (4) fail today.

## Not verified

Bainbridge, FAA and ICAO were read in full; Parasuraman & Riley from the scanned first page only. Endsley & Kiris (1995), https://journals.sagepub.com/doi/full/10.1518/001872095779064555, and Skitka et al. (1999), https://www.sciencedirect.com/science/article/pii/S1071581999902525, were abstracts only (403). No study of human-oversight accuracy for LLM agents was found; transfer from aviation and process control is inferred.

Best find: reliable automation leaves humans the rare, hardest exception, so "human in the loop" can be the weakest part of an agent system.
For agenticevals: an approval or escalation is a fallible component, never an oracle that launders a broken rule.
The live refund desk already shows it: `escalate` discards its `reason` and passes on the order id alone.
Cheap fix: scripted `rubber_stamp`, `refuser` and `evidence_only` operators, `audit` mutants, and silent-failure distance from saved traces.
