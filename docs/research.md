# Why it works this way

Notes from December 2026 on how agents are evaluated, and what each finding became in the code. "Abstract only" marks papers whose full text was not read.

How others handle each failure we saw, and what is left to build, is in [failure-patterns.md](failure-patterns.md). A deeper pass over the 2026 literature — 22 papers read in full, practitioner blogs and older fields — and what it changed in v0.2 is in [synthesis.md](synthesis.md), with the raw scouting notes in [notes/](notes/).

## What the frontier labs do

**Anthropic**, [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents). Grade the outcome, meaning the final state of the environment, rather than the transcript's claims about it. Checking exact sequences of steps is "overly brittle", because agents find valid routes nobody anticipated. Isolate each trial, give judges a way to say "unknown", judge one dimension at a time, and prove that tasks are solvable with a reference solution. A 0% pass rate usually means a broken task. Report pass@k for capability and pass^k for reliability.
→ `outcome`, `setup` per trial, abstaining judges, `validate`, `pass_any`, `pass_all`

**Anthropic**, [How we built our multi-agent research system](https://www.anthropic.com/engineering/multi-agent-research-system). Even from the same start, agents take different valid paths, so judge the end state and break long work into checkpoints. Typical coordination failures were subagents duplicating each other's work and spawning 50 subagents for a simple query. Multi-agent runs used about 15× the tokens of a chat.
→ `milestones`, `cross_agent_duplicates`, `compare`

**METR**, [Frontier Risk Report](https://metr.org/blog/2026-05-19-frontier-risk-report/) and [Five basic questions about reward hacking](https://metr.org/notes/2026-12-19-five-basic-questions-about-reward-hacking/). Runs that cheat score zero. On tasks over 8 hours, at least 16% of successful runs were illegitimate on review. Judges differ sharply on what counts: on 30 hand-labelled transcripts GPT-6 Luna agreed with the author every time, and Claude Opus 5.5 on 80%, mostly by missing cheats. The author's view is that "vibe-coded LLM judges cannot be trusted on any nontrivial classification problem."
→ a broken rule fails a run that reached its goal; `no_cheating`; panels that must agree; `calibrate`

**OpenAI**, [Evaluate agent workflows](https://developers.openai.com/api/docs/guides/agent-evals). Grade the final response and the important intermediate actions, including handoffs. Compare traces before and after a change to find the step that regressed. OpenAI also [stopped reporting SWE-bench Verified](https://openai.com/index/why-we-no-longer-evaluate-swe-bench-verified/) over contamination, one more reason to write your own tasks.
→ `each`, `transitions`

**Google**, [ADK evaluation criteria](https://adk.dev/evaluate/criteria/). Offers exact, in-order and any-order trajectory matching for regression tests, next to rubric criteria and multi-turn task success that need no reference path. Cost and speed are always reported and never graded.
→ metrics are informational unless you put them in `within`

## Hamel Husain

From [How do I evaluate agentic workflows?](https://hamel.dev/blog/posts/evals-faq/how-do-i-evaluate-agentic-workflows.html), the wider [evals FAQ](https://hamel.dev/blog/posts/evals-faq/) and [evals skills](https://hamel.dev/blog/posts/evals-skills/):

- **Work in two phases.** Treat the agent as a black box and ask whether it met the goal. Only then look at steps. → `outcome` decides, `diagnose` explains
- **Record the first upstream failure,** and count failures in a transition matrix from the last good state to the first bad one. → `Cause`, `transitions`
- **Check authorization and preconditions.** A valid-looking call can still be wrong. → `requires(..., same=...)`
- **Use binary verdicts,** not 1 to 5 scales. For gradual progress, use several binary checks. → `Verdict`, `milestones`
- **Validate judges** against human labels, looking at true positive and true negative rates separately. → `calibrate`
- **Avoid generic metrics.** They "waste time and create false confidence". → no built-in helpfulness or coherence scores
- **Read your traces.** Find failure modes by error analysis on your own data. → readable `print(trace)`, replaceable `modes`

The matrix is usually drawn for a fixed pipeline. In a swarm there is no fixed order, so here the "last good step" is worked out from the trace: whatever last finished before the failing step under the same parent.

## Multi-agent and swarm research

- [MAST](https://arxiv.org/abs/2503.13657) sorts multi-agent failures into 14 modes in three groups: system design, misalignment between agents, and verification. The most common were step repetition (15.7%) and reasoning that did not match action (13.2%). → the default `MODES`, condensed
- [TraceElephant](https://arxiv.org/abs/2604.22708) (abstract only) reports up to 76% better failure attribution with full traces than with agent outputs alone. → spans keep inputs as well as outputs
- [MP-Bench](https://icml.cc/virtual/2026/77945) (abstract only) argues that a failure can have several valid attributions. → a `Cause` is documented as a lead, not a fact
- [LEAD-RL](https://arxiv.org/abs/2611.17041) (abstract only) measures delegation by critical-path cost, the longest branch, since more subagents do not shorten an unbalanced one. → `critical_steps`, `critical_tokens`, `parallelism`
- [MS-Eval](https://arxiv.org/abs/2610.22869) (abstract only) finds that delegating to subagents generally raises cost, with conditional benefit. → `compare` against a single agent

## Open-source libraries

| Library | Good at | What we took, or did differently |
|---|---|---|
| [Inspect AI](https://github.com/UKGovernmentBEIS/inspect_ai) | Complete research harness: sandboxes, scorers, logs, a viewer | The span tree as the common format. Ours is a fraction of the size and wraps an existing agent |
| [Harbor](https://github.com/harbor-framework/harbor) | Containers at scale, Terminal-Bench | A verifier that inspects what was left behind |
| [τ²-bench](https://github.com/sierra-research/tau2-bench) | Tool, agent and user simulation | Reference actions only *derive* the target state; any route to it passes |
| [Strands Evals](https://github.com/strands-agents/evals) | Many evaluators, root-cause analysis | Diagnosis as its own step. We let the judge browse a trace where they prune and chunk it |
| [LangChain agentevals](https://github.com/langchain-ai/agentevals) | Trajectory matching: strict, unordered, subset, superset | The approach this library exists to avoid |
| [DeepEval](https://github.com/confident-ai/deepeval) | Large catalogue of metrics, pytest integration | No catalogue. The code was not reviewed |

Use Inspect or Harbor if you need managed sandboxes or public benchmarks. An `agenticevals` world can wrap a container, but does not manage a fleet of them.

## Choices of our own

- **Undecided is a result.** It is never a pass, and never quietly dropped.
- **Harness failures are kept apart** from agent failures and left out of the score, visibly.
- **The interval accounts for clustering.** 100 trials of 5 tasks are not 500 independent facts. The sample size is shrunk by how much tasks differ, and by how few tasks there are to judge that from (Korn and Graubard).
- **Everything the agent started is cancelled before grading,** so a leftover background agent cannot change the world while it is being checked.
- **Budgets raise a `BaseException`,** which an agent's own `except Exception` retry loop cannot swallow.

## Left out on purpose

Simulated users (write one inside your agent function), a web viewer, production monitoring, dataset management and a metric catalogue.

## v0.2: what the second literature pass added

Full argument and sources in [synthesis.md](synthesis.md). In one line each:

- **Test the checks.** `audit(tasks, mutants)` (Red-Teaming the Grader, BenchJack, AppWorld/WorkArena verifier loopholes): a deliberately wrong agent must be caught by the check meant for it.
- **Frame conditions.** `no_side_effects(*allowed)` (SABench, AppWorld loopholes): outcome checks say the job was done, not that nothing else changed. Compares the world with a snapshot taken before the agent ran.
- **False success.** `claims(show=...)` (false-success study, Unreliable Progress Bar, our own runs): a canned judge, a fallback for when the state cannot be inspected; weak at deception, so calibrate.
- **Paired comparisons.** `compare()` now pairs on shared tasks and counts tasks better and worse (Anthropic's statistical notes: item correlations of 0.3–0.7 make pairing the largest free gain).
- **Read traces.** `Report.review(n)` returns failures and undecided runs first, then a seeded sample (Hamel Husain: about 100 traces, at least 30 by hand).
- **Any endpoint as judge.** `openai_compatible(...)` (OpenRouter, DeepSeek, vLLM, a gateway), so the live suites can run on a subscription rather than one broker.

Not built, and why, is in synthesis.md's last two sections: fault and perturbation twins, finish-gate helper, judge provenance, replay, larger suites.
