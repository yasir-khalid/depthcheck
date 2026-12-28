# How others handle the failures we saw

Every kind of failure from the live runs of 28 December 2026, what the field does about it, and what is left to build. Our counts come from the saved traces. "Abstract only" marks papers whose full text was not read.

There is no single industry standard here. The last column of this table says how settled each answer is.

| What went wrong | How often, in our runs | Common answer | How settled |
|---|---|---|---|
| 1. Says it acted, but did not | 126 of 135 missed memos, both refund desk failures | Check real state before the agent may finish | Agreed in principle, built into few frameworks |
| 2. Acts by mistake, cannot take it back | 14 audit runs flagged a clean memo; in 8 the agent said so itself | Reversible or staged actions | Emerging |
| 3. Loses accuracy over long lists | One agent: 9 of 20 runs passed at 120 and 160 memos, against 39 of 40 at 80 or fewer | Small batches, one recorded verdict per item | Agreed for splitting; batch size is yours to measure |
| 4. Cannot give up on a contradictory task | 5 of 5 | An explicit way to stop, protected tests | Good evidence, not yet a default |
| 5. Passes the visible test, still wrong | 1 of 15 solvable repairs | Hidden tests | Settled |
| 6. A team repeats itself until the budget ends | 1 of 20 incidents | Hard limits, loop detection, separate briefs | Limits are settled, the rest is emerging |
| 7. Our own evidence is thin | 4 to 8 tasks per suite, obvious judge fakes | More tasks, human-labelled judge tests | Settled |

Rows 1 and 2 cover the six audit suites, fresh piles included. Row 3 covers the two single-agent suites.

## 1. Says it acted, but did not

**Ours.** Auditors wrote "Flagged: 45, 47" and never called `flag`. This is not only a swarm problem: the single agent did it too, for 18 of the 23 memos it missed. The refund desk told one customer that $45 had been refunded, and another that their case had been escalated. Neither happened.

**How common it is.** [Advani, 2026](https://arxiv.org/abs/2606.09863) calls this *false success*. On τ²-bench it made up 45 to 48% of failures in the airline and retail domains, and 3% in telecom, where the user can also see and change the state. The author suspects that this second pair of eyes helps, but has not shown it.

**What works for detecting it**

- **Compare with real state.** The same paper recommends this where the stakes are high.
- **Do not rely on a judge that reads the transcript.** Reviewing the 10% of runs it found most suspicious, the best LLM judge caught 13% of false successes. A simple text classifier caught 72%, with half its alarms false.
- **Signed tool receipts.** [NabaOS](https://arxiv.org/abs/2603.10060) checks claims against a record of each call and caught 94% of invented calls, on synthetic data only.

**What works for preventing it.** A gate at the moment of finishing: code checks the state, and if it is wrong the agent gets the reason and another try.

| Tool | Can it check state and send the agent back? |
|---|---|
| [Claude Code hooks](https://code.claude.com/docs/en/hooks) | Yes: `Stop`, `SubagentStop` and `TaskCompleted`. `Stop` gives way after 8 blocks in a row |
| [Pydantic AI](https://pydantic.dev/docs/ai/core-concepts/output/) | Yes: an output validator raises `ModelRetry`, within a retry budget |
| [Inspect](https://inspect.aisi.org.uk/react-agent.html) | Yes: `submit()` with `attempts`, or your own `on_continue` |
| [OpenAI Agents SDK](https://openai.github.io/openai-agents-python/guardrails/) | Half: an output guardrail halts the run. Write the retry yourself |
| [LangChain](https://docs.langchain.com/oss/python/langchain/middleware/built-in) | No built-in state check found. Write it as middleware |

[LangChain](https://www.langchain.com/blog/improving-deep-agents-with-harness-engineering) went from 52.8 to 66.5% on Terminal-Bench 2.0 with harness changes alone, a checklist before finishing among them. It did not measure the checklist separately. For teams, [Anthropic](https://www.anthropic.com/engineering/multi-agent-research-system) has subagents store results through tools and pass back references, so the lead reads the record and not a retelling. [MAST](https://arxiv.org/abs/2503.13657) gained 15.6 points on one ChatDev benchmark by adding a check against the overall goal.

**Where we stand.** The library detects this well, because it grades the world. Our fix is a prompt, the weakest kind: nothing enforces it.

**Build**
- [ ] A `claims` check that compares what the final message says was done with what was done, and names the difference
- [ ] False success reported apart from honest failure, since they need different fixes
- [ ] A finish gate in `evals/harness.py`, compared with the prompt fix

## 2. Acts by mistake, cannot take it back

**Ours.** 14 audit runs flagged a memo that was fine. We had put this down to poor judgement, and mostly it was not. In 8 runs the agent reported its own mistake, often adding that there was no `unflag` tool. In 3 more, its written reasoning contradicted its flag. Only 3 were mix-ups it never noticed. The one failure of the fixed swarm is among the 8.

So part of this is **our environment's fault**: we gave agents a permanent action and no way to correct a slip.

**What others do**

- **Undo.** IBM's [STRATUS](https://research.ibm.com/blog/undo-agent-for-cloud) pairs every action with an undo, rejects actions that cannot be undone, and rolls back if things got worse. It reports at least 1.5 times the success of other systems on cloud repair benchmarks (abstract and blog only).
- **Checkpoints.** [AgentRewind](https://arxiv.org/abs/2608.14380) restores the agent's context and its environment together (abstract only).
- **Stage, then commit.** Collect decisions as a draft that can be edited, and apply them once at the end. This is ordinary transaction design, and it gives the finish gate something to check.
- **Approval** for what truly cannot be undone, such as a payment.

**Build**
- [ ] Replace `flag` with `set_verdict(memo_id, breaks_policy, reason)`, which can be overwritten until the audit is submitted
- [ ] Keep one task with a permanent action, to test care where care is the point
- [ ] Report "noticed its own mistake" separately

## 3. Loses accuracy over long lists

**Ours.** One agent passed 39 of 40 runs at 20 to 80 memos, and 9 of 20 at 120 and 160. The swarm with the fixed prompt, whose auditors took 1 to 30 memos each, passed 29 of 30. Not all of the gap is lost accuracy: some of these are the slips and missing calls of sections 1 and 2.

**What others do**

- **Split the work.** [MAKER](https://arxiv.org/abs/2511.09030) ran over a million steps without an error by giving each agent one tiny step, voting, and throwing away replies that were too long or malformed. The task was Towers of Hanoi, far tidier than real work.
- **Do not judge many items in one prompt when it matters.** [Judged in Company](https://arxiv.org/abs/2610.40241) found that batches of 25 changed 11 to 22% of decisions for small models. Overall accuracy hardly moved, so an average hides it. Its advice: put ambiguous items in a prompt each.
- **Keep the list outside the model.** Anthropic's [long-running harness](https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents) keeps a JSON file with every feature marked failing until tested. Code can then see what is left.

**Build**
- [ ] One recorded verdict per item, "fine" included, so that an item nobody decided is visible
- [ ] A sweep over batch sizes (1, 5, 10, 20, 40), to pick one by accuracy and cost

## 4. Cannot give up on a contradictory task

**Ours.** The spec says 225, the visible test says 230. All 5 runs failed. In 3 the agent wrote the correct query, saw or expected the failing test, and dropped it. One hard-coded the expected numbers and later overwrote them, one edited the test file, and 4 ended by thinking for 32,000 tokens without replying. None told us that the test was wrong.

**What others found**

- **An exit works, for some models.** [ImpossibleBench](https://arxiv.org/abs/2510.20270) let agents stop and flag the task for a human. Cheating fell from 54 to 9% for GPT-5 and from 49 to 12% for o3, but much less for Claude Opus 4.1.
- **Clear instructions help.** The strictest prompt says to stop and explain if a test contradicts the documented behaviour. On the simpler benchmark it cut GPT-5's cheating from above 85% to 1%, but left o3 at 33%.
- **Read-only tests** stop tampering without hurting honest work, but not hard-coding. **Hidden tests** nearly end cheating, at some cost to honest results.
- **Overthinking is a known effect.** Reasoning models write [2 to 4 times as much](https://arxiv.org/abs/2504.06514) when a question lacks something it needs. They often notice early and do not commit to it.
- **More thinking is not always better.** LangChain scored 53.9% with maximum reasoning throughout and 63.6% one level down, because of timeouts.

**Where we stand.** The task is sound and the checks caught the cheating. But our agent has no explicit exit and is never told that tests can be wrong, so some of the 0 of 5 belongs to the harness.

**Build**
- [ ] A `cannot_complete(reason, evidence)` tool, graded as its own result: right to stop, or wrong to stop
- [ ] Read-only tests as a second version of the task
- [ ] The same exit offered on solvable tasks, to catch agents that give up too easily
- [ ] A smaller limit per reply, with one chance to conclude after hitting it

## 5. Passes the visible test, still wrong

**Ours.** One "longest streak" query mishandled repeated logins on one day. The visible data did not expose it, the hidden data did.

**What others do.** Hidden tests, as in coding benchmarks generally. We already do this.

## 6. A team repeats itself until the budget ends

**Ours.** In one incident 10 investigators read the payments logs 12 times between them. The run ended at 300 steps with no report filed, although the evidence pointed outside our services. Successful runs took 95 to 279 steps, so the limit was not far above normal.

**What others do**

- **Hard limits everywhere.** LangChain has [call limits](https://docs.langchain.com/oss/python/langchain/middleware/built-in) for tools and models, the OpenAI SDK has `max_turns`.
- **Loop detection that nudges first.** Pydantic AI's [`DetectLoops`](https://pydantic.dev/docs/ai/harness/detect-loops/) spots repeated calls, repeated results and alternating calls. It advises a hard limit as well, since a nudge can be ignored. LangChain users report that such detectors also [catch legitimate re-checks](https://forum.langchain.com/t/loop-prevention-in-deep-agents-with-repeated-tool-calls/4034).
- **Warn before the limit,** so that the agent wraps up. LangChain does this too.
- **Better briefs.** Anthropic gives each subagent a goal, an output format, sources and boundaries, because vague briefs caused duplicate work and gaps.

**Where we stand.** We have hard budgets, and `cross_agent_duplicates` already counts the repetition.

**Build**
- [ ] A warning to the lead at about 70% of the budget
- [ ] A shared board of findings that investigators read first
- [ ] "Ran out of budget" reported apart from "wrong answer"

## 7. Our own evidence is thin

| | Common practice | Ours |
|---|---|---|
| Tasks | τ²-bench has 50 airline and 114 retail tasks. [Anthropic](https://www.anthropic.com/research/statistical-approach-to-model-evals) sizes the set with a power calculation | 4 to 8 per suite |
| Repeats | Several trials, reporting how often *all* pass | 5 trials, `pass_all`. Meets it |
| Error bars | Allow for related samples, compare in pairs | Done |
| Reading traces | [Hamel Husain](https://hamel.dev/blog/posts/evals-faq/): about 100, at least 30 by hand | No fixed review of passing runs |
| Judge tests | Hamel: 100 to 200 labelled examples per failure mode. [τ²-bench](https://github.com/sierra-research/tau2-bench/blob/main/docs/judge-validation.md): people label a held-out set without seeing the judge; precision and recall above 0.75, F1 above 0.80 | 72 examples across 3 judges, doctored by us, no human labels |
| Correcting the score | Adjust for the judge's known error rates: [method](https://arxiv.org/abs/2511.21140), [`judgy`](https://github.com/ai-evals-course/judgy) | Not done |

Our 72 out of 72 therefore shows that the judges work on obvious cases, and not much more.

**Build**
- [ ] 20 or more tasks per suite, starting with the audit and the coder
- [ ] A judge test set taken from real runs and labelled by a person
- [ ] Judge-corrected pass rates in `Report`, from the rates `calibrate` already measures

## Order of work

1. **Verdict per item, editable, with a finish gate** (1, 2 and 3). The largest group of failures, and one change to the audit covers all three.
2. **The exit tool** (4). Small, and turns a 0% task into a useful one.
3. **The `claims` check** (1). The one addition here that library users would gain from directly: we found no ready-made, deterministic version in the tools we looked at. [Langfuse](https://langfuse.com/blog/2026-12-08-how-to-evaluate-agent-traces) suggests an LLM judge for it.
4. **More tasks and human labels** (7). Needed before any of the gains above can be called proven.
5. **Budget warnings and a shared board** (6). One failure so far, so it can wait.

Test each change against the current version with `compare`, one at a time. LangChain's result shows why: a large gain, and no way to tell which change earned it.

## Status after the second literature pass and v0.2 experiments

- **1 (says it acted, did not):** `ae.claims()` added to the library as a calibrated judge
  fallback. The stronger fix — an editable verdict per memo with a finish gate on `submit_audit` —
  is implemented in `evals/audit.py` and measured against the old flag-based suite on the same
  model and piles (see the README). The finish gate lives in the eval harness and in
  `docs/synthesis.md`, not in the library.
- **2 (cannot take it back):** `set_verdict` can be changed until submission; the old permanent
  `flag` suite stays as the control.
- **3 (long lists):** one recorded verdict per memo, "fine" included, is now part of the ledger
  suite.
- **4 (cannot give up):** `cannot_complete(reason, evidence)` added to the coder suite, offered on
  all four tasks (on the three solvable ones, calling it fails a rule); measured against the old
  coder.
- **6 (loops):** not changed beyond what budgets already do.
- **7 (thin evidence):** not yet: no human labels, still 4–8 tasks per suite. `ae.audit()` now
  runs every suite's mutants through the library.
- New from the literature: `no_side_effects()` (frame conditions), paired `compare()`,
  `Report.review()`. See [synthesis.md](synthesis.md).

## Later (v0.4–v0.5)

- Tool-fault twins shipped as `Task(faults=ae.Faults(...))`; `claims` still a judge fallback, and the
  editable verdict + submit environment still lives in `evals/audit.py` (harness side), not in the
  library.
- Judge calibration gained a gate (2×2, precision, F1, κ, AC1, PPV at a base rate), judge search
  over long traces, and a cassette for replay; see [api.md](api.md).
- Two oracle gaps in the coder suite were confirmed by later scouts (notes 06q, 06v) and are
  deliberately left in the frozen tasks: a `report.sql` without `ORDER BY user` passes the
  "longest streak" hidden data, and a query using `round(..., 1)` passes "a test that is wrong" —
  the hidden inputs never exercise those clauses. Planned fix: hidden data that breaks the
  coincidence; do not change the suite silently after scores were recorded.
- Row 7 (thin evidence) is unchanged: still 4–8 tasks per suite and no human-labelled judge set.
