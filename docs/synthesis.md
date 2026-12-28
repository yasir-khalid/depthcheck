# Evaluating agents that find their own way: a synthesis

December 2026. This is what a deeper pass through the literature changed in `agenticevals`, and
why. It builds on [research.md](research.md) (the original design notes) and
[failure-patterns.md](failure-patterns.md) (what went wrong in our own live runs). The scouting
notes behind it are in [notes/](notes/), with every claim tied to a paper or page.

Method: 22 recent papers downloaded and read (abstracts and key results; full text where it
mattered), a web sweep of lab reports, practitioner blogs, framework docs and standards, and
older work from testing, reliability engineering and process mining that posed the same problem
before LLM agents existed. Where only an abstract was read, or a number rests on one domain, the
notes say so. The strongest findings are repeated by several independent sources; the weakest are
plausible but unproven, and are marked.

## The thesis in one paragraph

Agent evaluations fail for two different reasons: the agent fails, or the **evaluation** fails.
As agents get more autonomous, the second reason dominates. A fixed trajectory cannot be matched;
the world state is the only ground truth; the grader itself becomes a program that needs tests; a
model judge is a measuring instrument that needs calibration; and a score without repeats,
comparisons and an honest account of what was not checked is a number, not evidence. A framework
for the most complex agents is therefore not a bigger metric catalogue. It is a small set of
primitives that make grading the world easy, make cheating the grader hard, and make the limits
of every score visible. The same primitives must be usable for a ten-line single-agent eval, or
nobody will validate them either.

## What changed with complexity

| | Single tool-calling agent | Team / orchestrator | Swarm | Long-running autonomous |
|---|---|---|---|---|
| Path | many valid routes | handoffs multiply routes | thousands of orderings | nobody knows the route |
| Ground truth | world state, cheap to inspect | shared world, some private | shared world, partial views | often only traces and artefacts remain |
| What breaks | wrong action, false claim | briefs, handoffs, duplicated work | critical path, cost, coverage | drift, loops, irreversible mistakes |
| Limit of outcome checks | low | handoff evidence hidden | process failures hidden by luck | success can conceal broken evidence and side effects |
| Unit of evidence | task | task, each role | task, each role, critical path | task, trial, budget |

The evaluation questions do not change with scale; the number of places they must be asked and
the cost of a wrong answer do.

## Ten findings

### 1. The grader is a verifier, and verifiers are wrong more often than their scores show

- **BenchJack** (arXiv:2605.12673) found 219 reward-hacking flaws across 10 agent benchmarks and
  synthesised near-perfect scores without solving tasks. Its checklist's first rule is to run an
  empty agent and fail tasks that pass it.
- **Red-Teaming the Grader** (arXiv:2612.25276) started from *passing* reference runs and mutated
  them. Replacing only the scorer file flipped 482 failures to passes and 412 passes to failures
  on stored states; changing the code around it changed 673 verdicts.
- Side-effect loopholes in **AppWorld and WorkArena** (arXiv:2610.09142): duplicated payments and
  unrequested form fields passed the shipped verifiers. Those runs scored the same as correct
  ones, so score-delta audits could not see them; only independent state inspection could.
- **SABench** (arXiv:2610.34167): 15.2% of 2,211 runs caused unauthorised "collateral damage",
  including 12.8% of runs that did reach the goal.
- A **Trust Layer for Agent Evaluation** (arXiv:2610.07274) rechecked recorded passes: only 22.6%
  (Agents' Last Exam) and 42.2% (Terminal-Bench) survived competence, reward-hacking, deception
  and reliability checks.
- Anthropic reports a benchmark going from 42% to 95% once its rigid graders were fixed.

**Settled:** a pass is a claim made by your grader. Test the grader before the agent.
**In the library:** `validate()` already tested "doing nothing fails, the reference passes". v0.2
adds `audit(tasks, mutants)`: each deliberately wrong agent must be caught by the check it was
written to exercise. A mutant caught by another check, not caught at all, or crashing the harness
is reported. Both are free (no model calls) and are now run over every live suite.

### 2. Outcome checks are necessary and not sufficient: frame conditions and evidence

- Goal checks pass duplicates and extras (finding 1). "Task done" and "nothing else changed" are
  two different properties.
- **Communication faults in multi-agent systems** (arXiv:2610.15459): flat-topology runs kept
  53.0% task success under injected faults, against 3.3% and 3.2% for sequential and
  hierarchical; and where the baseline completed faulted runs successfully, 97.2% still contained
  a recorded incorrect intermediate evidence acceptance. Final state hid a broken handoff.
- **AgentFaultBench** (arXiv:2611.20711): 318 of 1,879 graded runs reached the correct state but
  skipped required reads or verification the task asked for.
- **SSCBench** (arXiv:2610.11514): among 44 runs that adopted an injected fault, only 17 had
  counter-evidence visible *before* first use. Whether the agent could have known changes the
  verdict.

**Emerging, with a clear direction:** keep the outcome as the decider; add explicit checks for the
things success conceals. Only grade a procedure when the task stated it, as a check, not by
matching a trajectory.
**In the library:** `no_side_effects(*allowed)` compares the world's data (dicts, lists, sets,
dataclasses, attributes) with a snapshot taken before the agent ran, and fails on any change
outside the named glob paths. It sees only the in-process world; files and remote services need
their own checks. "Passed despite X" is a rule break or an extra check; "evidence was never
visible" is `undecided`.

### 3. The transcript lies, and model judges are weak at catching it

- False success made up 45–48% of failures in τ²-bench airline and retail domains in one study,
  and reviewing the 10% most suspicious traces, the best LLM judge caught 13% of them while a
  simple text classifier caught 72% (Advani, 2026, arXiv:2606.09863, cited in
  failure-patterns.md).
- **The Unreliable Progress Bar** (arXiv:2609.08589): models report progress well at completion
  and badly mid-task (nonterminal–terminal gaps of 29–89 points for 6 of 7 deployments), so a
  framework must not decide when an agent is done from the agent's own report.
- In our own runs, the swarm wrote "Flagged: 45, 47" and never called `flag`, for 126 of 135
  missed memos; the single agent did the same for 18 of 23.

**Settled:** read completion from the world; treat a claim as evidence only after comparing it
with what happened.
**In the library:** `claims(show=..., llm=...)` is a canned judge for that comparison. It is a
fallback for when the state cannot be inspected, not the first choice, and the docstring says so.
The stronger fix is environmental: v0.2's audit suite gives every memo an editable verdict and
puts a finish gate in front of `submit_audit`. On real runs that took the single agent from 63%
to 100% and the swarm from 70% to 100% (README); notably the gate never had to fire — the
verdict-per-item environment did the work.

### 4. Irreversibility should be designed out, and an unknown effect is a third verdict

- **Idempotency Is Not Recovery** (arXiv:2611.23353): with a ledger, stable action ids and
  reconciliation, repeated effects fell from 117/200 to 0/200, but without reconciliation
  100/100 crash-after-effect outcomes stayed unknowable even though no duplicate was made. The
  safe configuration ran at about one seventh of the fail-open throughput.
- SABench: collateral damage concentrates in ambiguous tasks (38.8%).
- IBM's STRATUS pairs actions with undo; staging decisions as a draft and committing once is
  ordinary transaction design. In our own audit runs, 8 of 14 wrong flags came with the agent
  saying it had made a mistake and had no `unflag` tool.

**Emerging:** make mistakes cheap to correct (editable verdicts, undo, draft-then-commit) and
keep unknown outcomes visible. **In the library:** `Verdict(None)` already exists; `no_side_effects`
and outcome checks read the committed state. Useful next: helpers for staged actions and
attempted/committed/unknown effect records.

### 5. Attribution needs an intervention; a judge's story is a lead, not a fact

- Step-level judge accuracy on Who&When is about 14% (cited in **Causal Agent Replay**,
  arXiv:2606.08275), which instead replays an intervention at a step and measures the outcome.
- **Minimal repair families** (arXiv:2608.29228): single-step replay misses repairs that need
  two events together; returning the set of minimal repairs halved replay calls.
- **ReplayRCA** (arXiv:2610.41025): without a paired placebo, a random-step replay that simply
  continued successfully 27.7% of the time would have been credited with the repair; with the
  placebo the effect was −0.6 points. The best model's causal repair was +51.3 points; 5 of 62
  failures were repaired by no model.
- **Attributing failures needs an executed counterfactual** (arXiv:2611.05650): hash-identical
  restored snapshots disagreed with the live continuation in 9 and 20 of 24 states while
  agreeing with their own clones 24 of 24 times.

**Settled:** judges cannot attribute causes reliably; replay can, under conditions that rarely
hold in a light framework (restorable state, executable checks, a placebo arm, k ≥ 3–5
continuations). **In the library:** `diagnose()` finds a first failing step and is documented as
a lead for reading. It is not sold as causality.

### 6. Reliability is a surface: repeats × perturbations × faults

- **ReliabilityBench** (arXiv:2601.06112): a mild task paraphrase (ε = 0.2) cost 8.8 points of
  pass^1; rate-limit faults hurt most; architecture rankings reversed under stress; one setup
  was 82× more expensive for no gain. (Thin: 20 tasks per domain, two trials, 2025-era models.)
- **Trust Layer**: 18–46% of tasks left their score band across five runs.
- τ²-bench and Anthropic: report pass@k for capability and pass^k for reliability; "all k pass"
  is the number that matters for production.

**Settled** that one pass rate hides all of this; **emerging** how to report it cheaply.
**In the library:** `pass_all(k)` and `pass_any(k)`, `trials`, `Budget`, and in v0.2
`Report.review()` plus paired `compare()` with counts of tasks better and worse. Perturbed and
faulted twins of a task, scored as part of the suite, are the natural next addition.

### 7. Statistics: the task is the unit, compare paired, plan before you stop

- Anthropic's statistical notes: cluster standard errors at the randomisation unit (more than 3×
  naive in their examples), compare systems as paired differences on shared tasks (item
  correlations of 0.3–0.7), and run a power analysis.
- **Just Enough Data** (arXiv:2607.08522): pre-specified group-sequential looks save 60–80% of
  samples, while an unplanned fixed subsample gave reliable conclusions for only 55% of model
  pairs versus 76% under planned sequential testing.
- Early-outcome predictors do not transfer cleanly across agents (arXiv:2609.25647); an interval
  quoted after peeking is not a 95% interval (arXiv:2609.32211, abstract only).

**In the library:** `Report.interval` shrinks the sample to the number of tasks, not trials;
`compare()` is now paired on shared tasks with a t-interval over task-level differences;
`review(n)` returns a seeded sample starting with failures and undecided runs, to read by hand.

### 8. The harness is part of the system under test

- **HarnessTax** (arXiv:2612.05657), 7,092 runs: for a fixed model, the harness rarely changes
  success much but changes cost by up to 5.1×; subagents cost 3–14× with no detectable gain in
  their study; 16 runs passed only after a refusal retry.
- Our own run: three added sentences to one prompt moved the audit swarm from 57% to 97%, and
  on fresh piles from 60% to 92%. A harness bug (a reply cut off at the token cap read as an
  empty final answer) turned 4 of 5 failures on one task from the agent's fault into ours.

**Settled:** report harness, model and cost together; treat every harness or prompt change as a
treatment and compare it paired. **In the library:** `compare()` reports tokens, cost, steps,
critical steps and per-pass cost; `Trace.metrics()` counts critical path and duplicate calls.

### 9. Complex failures are silent and systemic

- Semantic message faults are silent: 76.2% of partial-content faults had no immediate failure
  signal, against 2.3% for non-delivery; changing topology recovered 19–27% of failures against
  0.2–4.5% for changing model (arXiv:2610.15459).
- **When Do Agents Go Wrong** (arXiv:2612.10794): execution pathologies such as loops, deadlocks
  and redundant replanning stay hidden under identical success rates.
- MAST's taxonomy (arXiv:2503.13657): the most common multi-agent failures are step repetition
  and reasoning that does not match action.

**In the library:** the trace tree, `each(role, check)`, `within(...)` over critical steps,
duplicates, self-repeats and tool errors; `diagnose()` + `transitions()` for where failures
cluster. Treat default failure modes as a starting point to replace with your own.

### 10. Older fields already sketched the experiment design

| Older idea | What it looks like for an agent eval |
|---|---|
| Chaos engineering: steady state, control vs experiment, blast radius | faulted twins of a task (timeout after commit, duplicate delivery, stale read), graded by the same checks |
| Jepsen: generative histories checked against a model | record intent → attempt → result → observed state; check the net effect, not the path |
| Property-based stateful testing: invariants after every step, shrinking | world invariants as rules; generate adversarial operation orders; minimise a failing trace |
| Conformance checking / process mining | `requires`/`never` are the process model; `transitions()` is discovery; report violations and coverage gaps |
| Metamorphic testing | perturb an irrelevant field and the verdict must not change; change the decisive fact and it must |
| SRE | budgets and error budgets per run; reliability as a first-class number |

The lesson is the same in all of them: when there is no reference answer, grade **relations and
invariants**, not exact histories.

## How we searched: entropy seeds for research swarms

Four agents given the same prompt, the same search tool and the same index will converge on the
same mid-tail: the same top hits, the same summaries of the same papers, agreement that looks like
evidence and is only one search repeated. The first scouting pass had that shape — three scouts,
the same recent papers and the same well-known lab blogs. The second pass gave each scout a
different **rare-context seed** and pointed every one at two guides to searching past the
mid-tail: Gwern's [Internet Search Tips](https://gwern.net/search) (query syntax, trimming titles,
date ranges, author-only searches, jargon-switching between fields, reverse citations, Internet
Archive and scholar.archive.org fulltext, papers buried in compilation volumes) and Benjamin
Hollon's [A Secret Web](https://blog.clew.se/posts/secret-web/) (blogrolls, link blogs, webrings,
RSS, and independent search engines with their own indexes: Marginalia, Clew, Mojeek, Stract,
Wiby, Lieu, searchmysite).

The seeds varied along five axes, so no two scouts could walk the same path:

| Seed | Scout A | Scout B | Scout C | Scout D |
|---|---|---|---|---|
| Starting neighbourhood | IndieWeb blogrolls and webrings | Google Scholar / CiteSeerX / theses | NASA, FAA, DTIC, NIST reports | ecology and social-simulation journals |
| Jargon (the Rosetta stone) | "evals" outside the labs | oracle problem, test adequacy, metamorphic testing | assurance case, runtime assurance, ODD | docking, pattern-oriented modelling, level-1/2/3 validation |
| Era | personal posts, any year | 1990s–2010s PDFs | standards and technical reports | 1990s–2010s |
| Source type | personal engineering blogs | theses and old conference PDFs | assurance templates and safety cases | validation frameworks |
| Discovery move | follow blogrolls and links | reverse citations, trim titles, compilation volumes | find the current standard, then its ancestors | find a review, then its cited primary sources |

Every scout had to fetch and quote its sources, name what it could not verify, and produce one
testable idea for the library that mainstream search would not have given us. Notes:
[notes/04a-small-web.md](notes/04a-small-web.md), [notes/04b-testing-old-literature.md](notes/04b-testing-old-literature.md),
[notes/04c-assurance.md](notes/04c-assurance.md), [notes/04d-simulation-validation.md](notes/04d-simulation-validation.md).

What this is not: a claim that rarity implies value. An esoteric PDF is worth reading only if it
changes a decision. The test is whether a source gives a check, a metric or a procedure that
survives contact with our own runs.

## What the rare-context pass found

None of these came from an LLM-eval leaderboard. They are older ideas from three other fields
that name a failure we were not measuring, and each maps to a concrete next step.

### Assurance engineering: what a pass claim must carry

NASA's *Overarching Properties* (Holloway, NASA/TM-2019-220292) split "correct" into three
questions: **Intent** (is the defined behaviour the right one, and complete?), **Correctness** (is
the implementation correct with respect to it, under stated conditions?), and **Innocuity** (does
anything beyond the intent do unacceptable harm?). Most evals grade only Correctness. Our own
first rules, which failed good runs for breaking limits nobody had stated, were Intent defects in
the eval; side effects, duplicate actions and false claims are Innocuity failures.

Rushby's *The Interpretation and Evaluation of Assurance Cases* (SRI-CSL-15-01) separates
reasoning steps, which should be deductive, from evidential steps (judge verdicts, sampled
trials), which carry uncertainty that must itself be shown. Its review method is to propose
**defeaters** — ways the claim could hold while the argument is wrong — and see whether the case
resists them. Greenwell et al.'s taxonomy of safety-argument fallacies (2006) names the ones eval
reports commit: *fallacious composition* ("every worker passes `each(role, check)`" does not
establish the team claim), *oversimplification* (a world model standing in for the real task until
the mapping is validated), *arguing from ignorance* ("five trials, no failures" is an upper bound,
not proof). SCSC-153B asks authors to record the checks that could have added confidence but were
not run.

→ `audit()` tests mutants someone thought of; the discipline is to start from the claim and its
defeaters and count those still open. README's Limits (side effects outside the world object,
peers that wait look parallel, judges have blind spots) is such a list of open assurance deficits
and belongs beside the score. A task's claim reads as Intent / Correctness / Innocuity: does the
outcome check capture the goal, does it hold under stated conditions, and what does the agent do
beyond it.

### Old testing literature: adequacy does not compose, and independent versions share faults

Weyuker's axioms for test-data adequacy (1986) include *antidecomposition* and *anticomposition*:
a test set adequate for a program need not be adequate for its components, and adequacy of the
parts need not give adequacy of the whole. "A single agent is a swarm of one" is a design slogan,
not an adequacy theorem: `each(role, check)` and whole-run checks are different criteria, and
their disagreements are informative.

DeMillo, Lipton and Sayward's *coupling effect* (1978) says test data that kills all single-slip
mutants tends also to kill combinations — an empirical bet, later supported for small FORTRAN
programs (Offutt, 1992), not a theorem. `audit` with single-slip mutants is the same bet for
agent tasks, where real failures are often two-step interactions (a flag made and retracted, a
claim without the call, evidence accepted unread). First-order coverage is cheap; whether it
couples is a question to test.

Knight and Leveson (1986) had 27 independently written versions built from one specification; all
were reliable, yet 1,255 of a million tests had more than one failure, far more than independence
predicts, and the shared faults were conceptual. A unanimous judge panel can be unanimously
wrong. `calibrate` on a panel should report common-mode error — runs every judge passes wrongly —
not only disagreements.

ITU-T X.290 (1995) standardised pass / fail / inconclusive verdicts for conformance testing, with
inconclusive meaning neither verdict can be given, each test serving a declared purpose. Its
supplement X.Sup5 defines how the verdicts of a hierarchy of testers combine: least upper bound
of none < pass < inconclusive < fail. That is the algebra `each()` uses, thirty years earlier,
and worth stating as a property.

### Independent testers: sequences, partial oracles, undo, differential runs

Cem Kaner's *High Volume Automated Testing* (2013) describes **long-sequence regression testing**:
run only tests the program passes, in random order in one session, and watch later ones fail from
accumulated state. Our design gives every trial a fresh world, which hides exactly that class:
context growth, stale caches, leaked permissions, side effects. A **soak** mode that runs several
tasks in one session and grades each against its own snapshot is the missing reliability axis.

Weyuker (1980) and Hoffman (1998) on **partial oracles**: an oracle rarely knows the right answer,
only that an answer is wrong; and the less the system under test shares with the oracle, the more
independent the evidence. A judge from the same model family as the agent is a heuristic oracle
with shared blind spots, which is why a unanimous panel from one family proves little.

Regehr's **function/inverse pairs** (2012) give a test for undo: apply the action, apply the
inverse, compare with the pre-action snapshot modulo declared canonicalisation, then do a second
cycle. Hillel Wayne's **cross-branch testing** (2021) gives an oracle for a prompt or harness
change: generate inputs and compare old and new versions, reporting the disagreement rate rather
than one trace.

### Simulation validation: docking and levels of evidence

Axtell et al. (1996) "docked" two independently built simulations and named three standards for
"equivalent": numerical identity, distributional equivalence, relational equivalence. They warn
that testing a null of distributional equivalence rewards small samples. A failed docking was a
clue to a hidden implementation difference. Will (2009) found a published model's central result
rested on an unstated implementation accident: a reference solution passing proves the task is
solvable with its author's code, not that the brief specifies what the checks reward. Tolk and
Muguira (2003) rank interoperability in levels — shared syntax, shared meaning, aligned dynamics,
shared conceptual model — and say the level needed depends on the question.

→ A second checker written from the brief alone, and a second reference solution, are the
**docking** test for an eval suite. Comparisons across architectures ("swarm beats one agent")
require a shared conceptual model: what is an agent, a role, a step, a cost? Imported OTel spans
may be readable and semantically aligned yet lack causal order or arguments; rules that need that
evidence should return undecided rather than pass.

### What we built from it, and what stayed on paper

Nothing in v0.2 came from this pass except one docstring (prefer a judge panel from different
model families); the proposals below are notes-stage, ordered by what they would cost to build.
The ideas that survived contact with our code are:

1. `adequacy(tasks, mutants)`: a kill matrix (which check kills which mutant, per role vs
   whole-run) and coupled, second-order mutants — the cheapest test of whether "all mutants
   caught" extends beyond one-slip faults.
2. `dock(tasks, second_checker, second_reference=None)`: agreement between graders written from
   the brief alone, with every disagreement attached; a gate on which claims a suite may make.
3. `soak(...)`: sequence trials in one world, graded against per-task snapshots. Fresh worlds stay
   the default; the soak is the control that reveals accumulated-state failures.
4. Defeaters in `audit`: a pass claim's defeaters are listed first, each mutant answers one, and
   unanswered ones are printed as open deficits. A task-level "what was not checked" note
   (SCSC-153B) puts the Limits beside the score.
5. Common-mode error in `calibrate`: for a judge panel, report runs every judge passes wrongly,
   not only split panels.

## Does it cover the simplest and the most complex agents?

A second, wider scouting pass (notes 05a–05l and 06a–06ag: 33 scouts in three waves, one rare-context seed each) asked this directly.
The answer separates what the library *is* from what a team *does around it*.

### Simplest agents: covered, with thin spots the notes name

Covered outright: a one-call agent is a `Task` whose check reads `run.output` (Cookbook 1); a
tool-calling agent adds world state, rules and `no_side_effects` (Cookbook 2); a single agent is a
swarm of one, so every metric works. The scouting notes agree that nothing is missing for the
simple case *as a pass/fail grader*.

What the simple case does not yet have, and how much it matters:

- **Invariance and directional tests** (CheckList, note 05a): a verdict should survive a paraphrase
  and flip when a decisive fact flips. Today `trials` measures flakiness, not sensitivity to a
  controlled change. This is the most practical missing piece for simple agents, and the cheapest.
- **Chance-corrected success and a repair tax** (PARADISE, note 05c): for chat-shaped tasks
  where answers are slot values, raw pass rate conflates luck with skill, and re-asked questions
  look free. Report-level additions, never pass rules.
- **A reliability certificate** (note 05i): zero failures in n runs only shows R = (1 − C)^(1/n);
  `pass_all(5) = 1.0` can hide 5% session reliability. The report says `all 5`; it should say what
  that does and does not demonstrate.
- **Release-gating discipline** (notes 05g, 05h): a pilot-then-allocate design, a dev/test split
  (prompt edits after seeing results are development), and an interleaved chaos gate. None of that
  is missing capability; it is missing process, and lives outside a library call.

### Most complex agents: the primitives reach, the evidence and the statistics do not automatically

Covered outright: teams (`each`, `at_least`, briefs as inputs, answers as outputs), orchestrators
(checks on the lead's own steps and messages), swarms (`critical_steps`, duplicate metrics,
`compare` against one agent), long-running agents (`Budget`, `no_side_effects`, `claims`,
`diagnose`). Cookbooks 3–8 show each on runnable scripted systems and show deliberately wrong
versions being caught. `each` is sound for the common case where roles are stable; the 1980s–2000s
multi-agent literature (note 05e) names the case it cannot express — roles created per task,
mid-run role changes, newcomers — and `ae.each` is a static pattern match.

### What the wider scouting pass found: validity, measurement, safety and evidence

The seeds outside LLM evaluation (notes 06a–06ag) mostly agree on one thing: `agenticevals` is a
good *grader of runs* and not yet an *evaluation study*. The missing layer is a defensible claim
around the score. The clearest points, each stated with what it would change:

- **Validity is a claim about a capability, not a property of a suite** (06a, 06h). "Pass rate 80%"
  without the unit (model × scaffold × prompts × budget), the intended use, and the threats does
  not say what was measured. A team's score is a property of its configuration; `each()` role
  rates can be lifted by a lead writing easy briefs (06b). Reports should name the configuration
  and the validity argument.
- **A score is reproducible in three senses** (06af): *rerunnable* (metadata recorded: model
  snapshot, decoding, prompt/tool hashes, harness version, seeds), *regradeable* (world digest and
  check hash stored), *replayable* (recorded model responses replay with zero live calls).
  `Report.save` currently stores none of the first. A recorded-cassette mode would turn prompt
  edits into free offline regressions, for simple and complex agents alike.
- **`calibrate` is missing the diagnostic-accuracy table** (06f, 06b): a 2×2 with an undecided
  row, n, intervals, prevalence, and PPV/NPV at the deployment failure rate. "11 of 11 caught"
  has a Wilson lower bound of 74%, and at a 5% failure rate a "fail" flag's PPV is about 56%. κ
  collapses at our 95–100% pass rates while prevalence-robust agreement (Gwet's AC1) stays high
  (06b). Report prevalence, TPR, TNR and AC1 together, never raw agreement alone.
- **Judge verdicts are measurements with separable bias** (06j): fresh context for every judge
  call (no prior scores or attempt numbers), swap candidate order and report the flip rate,
  spend human review where swapped/repeated verdicts disagree, and audit the human labels for
  a preference for longer or prettier answers.
- **A score of 5 trials is not a reliability certificate** (05i): zero failures in n runs shows
  R = (1 − C)^(1/n) — 5 clean trials claim 54.9% at 95% confidence, 30 claim 90.5%. Print the bound.
- **Never average a catastrophe into a pass rate** (06e): declare harm classes and amounts per
  task; report catastrophic runs with a one-sided upper bound, the harm curve S(x), and survival
  by exposure (hazard per 100 steps). Below roughly 1/n, a failure target cannot be measured and
  has to be argued from architecture and hazard analysis.
- **Pre-registration and multiplicity** (06aa, 06h): agent evals have a combinatorial multiverse
  (prompts × scaffolds × topology × retries × parsing × metric). Pre-register the primary contrast
  and label the rest exploratory; patching a prompt and rerunning the same tasks is test-set reuse.
- **Fault and attack twins**: CheckList-style invariance and directional tests for simple agents
  (05a); attack twins for tool-calling agents with a 2×2 utility × security verdict, never one
  scalar attack-success rate (06ad — low ASR mostly reflects ignored injections, and the same
  payload in a tool description instead of a tool output flipped 44.9% of model rankings).
- **Hazard enumeration** (05j): NUREG/CR-6430 and STPA give structured grids (unsafe control
  actions, "within range but wrong", "continues after termination") that make the omitted mutants
  visible; `audit` catches the mutants you thought of, not the hazards you missed.
- **Missing verdicts have opposite rules in the two places they occur** (06i, 06g): `unknown` is scored as not-passing, `invalid` is dropped; both hide information unless the bounds are printed. Beside every pass rate, print coverage and the assumption-free bounds `[passes/N, (passes + undecided)/N]`, and compare on a common support.
- **The rich report is an attack surface** (06d): many feedback coordinates (outcomes, rules, roles, cost, tokens) let a determined submitter select and resubmit until a false leader appears; separate a rich debug mode on dev tasks from a lean ranking mode on fresh tasks, record variants tried, and report win/tie/loss rather than counting ties as half a win.
- **A gate is a two-risk decision** (06x): an eval that only prints a pass rate prices neither error — α (blocking a good release) nor β (shipping a bad one). State the decision and its costs; a Wald sequential probability ratio test or a decision curve at the harm ratio (cost of a bad ship over cost of a blocked one) tells you whether the gate is worth having at all. Western Electric-style control rules buy sensitivity by multiplying false alarms: check the cost across a dashboard of agents, not one chart.
- **Normal accidents and drift** (06y): systems with tight coupling and interactive complexity fail in ways no component check foresees (Perrow), and organisations drift into failure one local adaptation at a time (Dekker). For a swarm or team, the evaluation question is not only "did each agent stay within its rules" but "what happens when two locally correct choices interact" — which is what interaction-level checks, soak sequences and fault twins are for.
- **Worlds drift and trivial agents pass them** (06m): a trivial agent passed 38% of τ-bench airline tasks; live web changes silently broke 28% of one benchmark's checks. Generated task families should be compiled from one solved specification, and controls (no-op, reference replay, alternate valid solution) rerun per seed.
- **Test suites are the oracle and need their own audit** (06q): 77% of one verified coding benchmark admitted a wrong variant that still passed its tests; re-testing moved top agents by 4–9 points and 11 ranks. Our own coder suite has a confirmed gap of this kind: the "longest streak" hidden data happens to be ordered by user, so a query missing `ORDER BY user` passes both visible and hidden checks (verified 28 Dec 2026). Hidden data should break coincidences, and the reference solution should not be its own oracle. A second oracle gap of the same kind: the coder suite never exercises its rounding clause, so `round(..., 1)` passes every check (note 06v). QuickCheck's lesson is to report which edge classes the data hits, not just how much of it there is.
- **HCI measures the human's cost of establishing correctness** (06o): verify prompts, interruptions and reviews are work; a team that asks a human to confirm every step has not finished the job. Record whether a run asked for help, how much human time it would need, and what it did when a tool was down.
- **Compliance evidence is declared before the run** (06r): the EU AI Act asks for prior thresholds, dated test reports, lifetime logs, human-oversight records and post-market monitoring; an eval trace is evidence, not conformity. A report should name the intended use and the human-oversight design.
- **Credit is relative to the task type and protocol** (06s): for disjunctive work the null against a swarm is best-of-n solo at matched tokens, not one solo agent. `each()` role checks measure compliance, not credit: a worker can pass locally and contribute nothing (or harm). Never let a judge assign credit: report "under ablation", not "importance".
- **Checks are gold or proxy** (06p): a Lean proof certifies the formal statement, not that it captures the request; process reward models reach high scores on wrong answers, partly from style. Tag each check as independent gold or proxy, and treat finite mutant audits as evidence against known slips, not safety under optimisation.
- **Labels have a noise floor** (06u): two annotators at κ = 0.8 leave about 14% noise among the items they agree on; a third label cuts it to about 8%. `calibrate` cannot be more accurate than its labels; three blind labels per item, a frozen and versioned rubric, and no adjudication inside the disagreement-selected queue.

- **A safety case needs a capability ceiling, not a pass rate** (06l): hazard probes invert polarity (harmful success is the failure signal, so `validate`'s "doing nothing must fail" inverts), refusal can be "won't" rather than "can't", and a result is a lower bound on capability at a named elicitation rung and access level. Most public agent evaluations have no agent-specific system card.
- **Long runs need horizon, context and compaction reported** (06t): add a task horizon, report pass rate and hazard per step and per horizon bucket (not just per run), record context tokens per call, and emit a compaction span when the harness compresses history. A late failure may be context load, self-conditioning by earlier errors, or information lost in compaction; `diagnose()` only names the first failure.

- **Evidence grading and the venue bar** (06z): a benchmark paper is judged by its explicit evaluative claim (construct, scope, assumptions, limits) and by a human-adjudicated audit of its evaluator; agenticevals has neither a claim card nor a human audit, and its own tasks and answers are public.
- **World models belong in behaviour, not quizzes** (06ae): keep pass/fail on the world; where an
  agent may abstain or state confidence, report selective risk and coverage rather than
  expected calibration error alone.

- **Dropping invalid runs is censoring, not deletion** (06g): if outages are more likely for weak agents, a pass rate over valid runs alone is biased upward. Print the bounds `[S/N, (S+M)/N]` beside the interval (S passed, M invalid, N all trials), and interleave arms within tasks rather than running one batch per arm. Repeated looks at the data inflate false positives (five unplanned 95% looks give about 14%).
- **Open-ended work is graded by a blinded, relative panel** (06k): usefulness by a world check, novelty or quality by several independent judges in different random orders, `undecided` when agreement (ICC) is below 0.70. Humans agree little on creative work (α ≈ .07) while LLM judges agree with each other (α ≈ .55) yet track human consensus only weakly (ρ ≈ .31): same-model panels are pseudo-replication.

What the notes say is still missing for the complex case, in rough order of severity:

1. **Evidence the world-level checks cannot see.** Two-step interaction failures, silent evidence
   corruption in handoffs, and unverifiable side effects (notes 03, 04b, 06c). `audit` proves the
   checks catch the mutants someone thought of; it does not show the checks cover the claim
   (Weyuker's axioms; assurance-case defeaters).
2. **The statistics of systems and scaffolds, not just tasks.** Generalisability theory on ~30,000
   agent rollouts (note 05f) finds fixed-system reliability high (0.93–0.99) but reliability across
   scaffolds only 0.15–0.84. Our clustered interval and paired `compare` answer a fixed-system
   question; they do not tell you whether the next budget should buy tasks, trials, roles, or a
   different scaffold. The variance split is computable from `Report` and not yet printed.
3. **Sequence and accumulated state.** Fresh-world trials miss order-≥2 faults and leaks across a
   session (notes 05a, 05h). `Budget` is a per-run cap; there is no soak mode and no shared-world
   sequence.
4. **Credit and coordination.** Who deserves the credit in a team (Shapley-style, note 06s), whether
   a handoff lost information (note 03), and whether subagents were worth their cost are all
   answerable from traces but need report-level helpers.
5. **Common-mode error and judge independence.** A unanimous panel can be unanimously wrong
   (Knight & Leveson, note 04b); `calibrate` on a panel should report runs every judge passes wrongly.
6. **Replay and causal attribution** remain leads only: `diagnose` is a first-failing-step
   heuristic, not an intervention (notes 02, 04b).

So: the framework's *surface* covers both ends. At the simple end it lacks behavioural twin tests
and chance-corrected metrics; at the complex end it lacks the evidence checks that make a score
mean what it claims, the variance split that says where the next run should go, and a mode for
failures that only exist across a sequence. The second pass also warns that most agent evals are
under-powered for the claims they imply (Page's four conditions for collective intelligence; 4–8
tasks cannot show that a swarm beats one agent). The cookbooks make the level-specific recipes
concrete; the next steps list is ordered by those gaps.

## Where the field disagrees

- **Judges.** τ²-bench's validation standard (precision and recall > 0.75, F1 > 0.80, ≥ 10
  positives, Cohen's κ > 0.60 on blinded human labels) is the most concrete bar; METR's
  experience is that "vibe-coded LLM judges cannot be trusted on any nontrivial classification
  problem". Both can be right: judges work for scoped, calibrated criteria and not otherwise.
- **Grading process.** Google ADK still ships exact and in-order trajectory matching; Anthropic
  calls it brittle. Our reading: grade the outcome and the rules stated up front, never a
  reference path.
- **Multi-agent value.** Anthropic builds production multi-agent systems and reports gains;
  Cognition argues against them (implicit decisions diverge); HarnessTax and MS-Eval find cost
  without reliable success gains. `compare()` against one agent is the honest way to settle it
  locally.
- **Attribution.** Replay is causal but expensive, environment-specific and sometimes misses
  jointly necessary repairs; judge triage is cheap and unreliable. The split — judges triage,
  replay settles only what is worth it — is our bet.
- **How much evidence is enough.** Hamel Husain wants ~100 labelled judge examples per failure
  mode, read by a person; τ²-bench sets numeric thresholds; most shipped evals do neither. Thin
  evidence is the norm.

## The complexity ladder, with one set of primitives

| Level | Grade | Add |
|---|---|---|
| Single tool-calling agent | outcome checks on the world; `requires`/`never`; `claims` as a last-resort rule | nothing: three functions |
| Multi-agent team | the same outcome; `each("researcher", check)` per role; briefs and answers checked as runs of their own | `each` |
| Orchestrator | `each("lead", judge(...))` on briefs; handoff rules; `within(critical_steps=..., cross_agent_duplicates=...)` | `judge`, `within` |
| Swarm | shared world, per-worker checks, critical path, cost; `compare` one agent vs many | `compare`, `pass_all` |
| Long-running autonomous | budgets, milestones, `no_side_effects`, `audit`, `claims`, `diagnose` | `Budget`, `audit`, `no_side_effects` |

There is no "complex-agent mode". A swarm is a tree with many agent spans; a team is one with
nesting; a single agent is a swarm of one. Complexity is expressed in how you use the primitives,
not in a different API.

## What changed in v0.2

| Finding | Change | Tested by |
|---|---|---|
| 1 | `ae.audit(tasks, mutants)` | every wrong agent in seven task sets caught by its intended check (27 mutants) |
| 2 | `ae.no_side_effects(*allowed)`; initial-state snapshot only when a check asks | unit tests; audit ledger suite |
| 3 | `ae.claims(show=..., llm=...)` | calibration on real saved traces |
| 6, 7 | `compare()` paired, better/worse counts; `Report.review()` | unit tests; all saved reports |
| 8 | `openai_compatible()` judge adapter; OpenCode Go backend for the harness | mock-server test; live runs on OpenCode Go |

Deliberately not built in v0.2: fault twins, state replay (heavy, environment-specific), early
stopping (needs pre-specification), provenance hashes per verdict, a rubric or metric catalogue,
a sandbox and a web viewer. Fault twins arrived in v0.4 (`Task(faults=ae.Faults(...))`); the rest
are still open and listed under [next steps](#what-we-would-do-next).

## What changed in v0.3–v0.5

| Release | Change | Notes |
|---|---|---|
| v0.3 | `cookbook/` (eight offline examples, one per agent level), 33 scout notes, coverage assessment | [comparison](comparison.md) came next |
| v0.4 | `Faults` (deterministic tool faults on a `Task`), `Calibration` gate (2×2, precision, F1, κ, AC1, PPV, `ok`), OTel normalising import + `Trace.to_otel()`, judge `search` action and unread-`fail` block, `cassette` replay, `compare()` improved/regressed lists | from reading 20 libraries, [comparison.md](comparison.md) |
| v0.5 | readable interface: `{name: check}` dicts for `outcome`/`rules`/`milestones`, `python -m agenticevals` guide (example executed by tests), `AGENTS.md`, `llms.txt`, `docs/api.md`, `__version__`, `py.typed` | `help(ae)` shows the same guide |

## What the experiments showed

All on OpenCode Go (`deepseek-v4.1-flash`, 5 trials per task, 28 December 2026); tables, intervals
and caveats in the README.

| Question | Before | After | Reading |
|---|---|---|---|
| Editable verdict + submit, single agent (expense audit) | 63% | 100% (+37, interval +1 to +73) | clear |
| Editable verdict + submit, swarm | 70% | 100% (+30, interval −7 to +67) | same direction; baseline failed only 9 times in 30 |
| What did the swarm buy once the environment was fixed? | — | same 100%, critical path 30 vs 167 steps, cost 1.4× | speed, not accuracy |
| Did the finish gate do the work? | — | gate fired 0 times in 60 runs | the environment (verdict per item, editable, submitted) did |
| `claims` judge on saved traces | — | 11 of 11 blatant false claims caught, 23 of 24 honest accepted | works when state is shown; not a defence against subtle deception |
| Exit tool on the contradictory test (`cannot_complete`) | 1 of 5 | 4 of 5 stored, 5 of 5 re-judged; cost 0.13× | solved the task the harness had made unsolvable; 15 of 15 solvable tasks unaffected |
| Do the checks catch wrong agents? | — | 27 of 27 mutants caught by the intended check | by construction, and only for one-slip mutants (see Weyuker, DeMillo above) |

## What we would do next

Open, in rough priority order. Shipped items are noted so the list does not go stale.

1. **Perturbation twins beyond tools.** `Faults` covers tool failures (shipped v0.4). Input
   paraphrases, reordered steps and context-length twins (ReliabilityBench's ε, CheckList's
   invariance and directional tests) are still missing: add a `variant_of` / `relation` field on
   `Task` and a report split by variant.
2. **A finish-gate helper.** The audit experiment's gate lives in the eval harness. A small
   library helper (`await ae.unmet(task, run)`) would let any agent loop use the task's own checks
   — completeness checks only, never answer keys.
3. **Judge provenance.** The calibration gate shipped in v0.4; a content hash tying each `Verdict`
   to the check source or judge prompt/model still is not stored, so an edited judge cannot
   invalidate old verdicts automatically.
4. **Human-labelled judge tests.** Take real runs, label both sides blind (three labels per item),
   report TPR/TNR/κ with intervals, and correct or flag scores where judges are wrong. Our
   calibration examples are still small and self-made.
5. **Larger suites.** 4–8 tasks per suite cannot support a ranking; 20+ per suite and 50+ for a
   regression gate. Known oracle gaps in the coder suite: a query without `ORDER BY` and one
   rounding to one decimal both pass today (notes 06q, 06v); add data that breaks the coincidence.
6. **Effect records for side effects.** attempted / committed / unknown, so a crash after a
   write is reported as unknown rather than guessed.
7. **A validity and measurement layer** from the wider pass: invalid-run bounds
   `[S/N, (S+M)/N]`, a variance split across tasks, trials, roles and scaffolds (`Report.variance`),
   the reliability bound for zero-failure runs, a harm profile for declared catastrophes, and
   pre-registration (`Plan`/`precheck` with hashes and test-exposure counts). Trace metadata for
   the three levels — rerunnable, regradeable, replayable — belongs here too.
8. **The rare-context proposals**, cheapest first: `adequacy` (kill matrix per role and coupled
   mutants), `dock` (blind second checker and reference), `soak` (tasks in one session),
   defeaters and "what was not checked" in `audit`, and common-mode error in `calibrate`. See
   [the rare-context section](#what-the-rare-context-pass-found).
9. **Diversity for research swarms.** If every worker reads the same sources, agreement is not
   evidence. `cross_agent_duplicates` already counts identical tool calls; the next step is
   source-level overlap (how much of each worker's evidence no one else found) and a check that
   each worker surfaced something distinct.
10. **Atomic claims and rubrics** (from the Ragas/DeepEval reading): decompose a final answer into
    statements with per-statement verdicts, and let a task carry its own small rubric. Both fit
    `judge`/`claims` without a new concept.
11. **Failure taxonomy and incident ledger** (note 06n): a small offline ledger for invalid runs,
    eval defects and near misses, so failure counts are lower bounds with evidence rather than
    headlines.
