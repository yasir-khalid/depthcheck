"""Run the live suites: `OPENROUTER_API_KEY=... uv run python -m evals.run [suite ...] --trials 5`

Traces land in evals/results/<system>.jsonl.
"""

import argparse
import asyncio
import time
from functools import partial
from pathlib import Path
from types import SimpleNamespace

import agenticevals as ae
from evals import audit, coder, desk, incident, team
from evals.harness import MODEL, providers

RESULTS = Path(__file__).parent / "results"
# The careful prompt was written after reading failures on the usual piles, so it is also tested on
# piles that nobody had looked at.
fresh_piles = SimpleNamespace(tasks=partial(audit.tasks, sizes=(30, 50, 70, 100, 140)))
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
    "coder": (coder.agent, coder),
}

COMPARE = [
    ("audit-single", "audit-swarm"),
    ("audit-swarm", "audit-careful-swarm"),
    ("audit-single", "audit-careful-single"),
    ("audit-careful-single", "audit-careful-swarm"),
    ("fresh-swarm", "fresh-careful-swarm"),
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
    llm, reports = ae.openrouter(MODEL), {}
    for name in args.systems or SYSTEMS:
        agent, suite = SYSTEMS[name]
        start = time.time()
        reports[name] = report = await ae.evaluate(
            agent, suite.tasks(llm), trials=args.trials, concurrency=args.concurrency
        )
        await ae.diagnose(report, llm=llm)
        report.save(RESULTS / f"{name}.jsonl")
        print(f"=== {name} ({time.time() - start:.0f}s)\n{report}\n", flush=True)
    for a, b in COMPARE:
        if {a, b} <= reports.keys():
            print(f"=== {a} -> {b}\n{ae.compare(reports[a], reports[b])}\n")
    print("served by:", dict(providers.most_common()))


if __name__ == "__main__":
    asyncio.run(main())
