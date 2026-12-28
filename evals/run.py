"""Run the live suites: `EVAL_BACKEND=opencode uv run python -m evals.run [suite ...] --trials 5`

With `EVAL_BACKEND=openrouter` (the default) the model and judge come from OpenRouter and
OPENROUTER_API_KEY; with `EVAL_BACKEND=opencode` they come from OpenCode Go (see
evals/opencode_go.py). Traces land in evals/results/<system>.jsonl; set EVAL_PREFIX to keep a
run's files apart, e.g. EVAL_PREFIX=oc-. Every system and command is listed in evals/README.md.
"""

import argparse
import asyncio
import os
import time
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import agenticevals as ae
from evals import audit, coder, desk, incident, team
from evals.harness import BACKEND, MODEL, judge_llm, providers

RESULTS = Path(__file__).parent / "results"
PREFIX = os.environ.get("EVAL_PREFIX", "")
# The careful prompt was written after reading failures on the usual piles, so it is also tested on
# piles that nobody had looked at.
fresh_piles = SimpleNamespace(tasks=partial(audit.tasks, sizes=(30, 50, 70, 100, 140)))
ledger = SimpleNamespace(tasks=audit.ledger_tasks)
with_exit = SimpleNamespace(tasks=coder.exit_tasks)
SYSTEMS = {
    "desk": (desk.agent, desk),
    "team": (team.agent, team),
    "incident": (incident.agent, incident),
    "audit-single": (audit.single, audit),
    "audit-swarm": (audit.swarm, audit),
    "audit-careful-single": (audit.careful_single, audit),
    "audit-careful-swarm": (audit.careful_swarm, audit),
    "fresh-swarm": (audit.swarm, fresh_piles),
    "fresh-careful-swarm": (audit.careful_swarm, fresh_piles),
    "audit-ledger-single": (audit.ledger_agent, ledger),
    "audit-ledger-swarm": (audit.ledger_swarm, ledger),
    "coder": (coder.agent, coder),
    "coder-exit": (coder.agent_with_exit, with_exit),
}

COMPARE = [
    ("audit-single", "audit-swarm"),
    ("audit-swarm", "audit-careful-swarm"),
    ("audit-single", "audit-careful-single"),
    ("audit-careful-single", "audit-careful-swarm"),
    ("fresh-swarm", "fresh-careful-swarm"),
    ("audit-swarm", "audit-ledger-swarm"),
    ("audit-single", "audit-ledger-single"),
    ("audit-ledger-single", "audit-ledger-swarm"),
    ("coder", "coder-exit"),
]


async def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("systems", nargs="*", metavar="suite", help=", ".join(SYSTEMS))
    args.add_argument("--trials", type=int, default=5)
    args.add_argument("--concurrency", type=int, default=12)
    args = args.parse_args()
    if unknown := set(args.systems) - set(SYSTEMS):
        raise SystemExit(f"no such suite: {', '.join(unknown)}; choose from {', '.join(SYSTEMS)}")
    RESULTS.mkdir(exist_ok=True)
    print(f"{BACKEND}: {MODEL}", flush=True)
    llm, reports = judge_llm(), {}
    for name in args.systems or SYSTEMS:
        agent, suite = SYSTEMS[name]
        start = time.time()
        reports[name] = report = await ae.evaluate(
            agent, suite.tasks(llm), trials=args.trials, concurrency=args.concurrency
        )
        await ae.diagnose(report, llm=llm)
        report.save(RESULTS / f"{PREFIX}{name}.jsonl")
        print(f"=== {name} ({time.time() - start:.0f}s)\n{report}\n", flush=True)
    for a, b in COMPARE:
        if {a, b} <= reports.keys():
            print(f"=== {a} -> {b}\n{ae.compare(reports[a], reports[b])}\n")
    total = sum(
        x.trace.metrics()["cost"] for r in reports.values() for rs in r.by_task.values() for x in rs
    )
    print(f"list cost of these runs: {total:.4f}; served by: {dict(providers.most_common())}")


if __name__ == "__main__":
    asyncio.run(main())
