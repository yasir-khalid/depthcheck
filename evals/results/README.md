# Saved results

Full traces (`*.jsonl`, one `Run` per line) are written here by the live suites and are not
committed: they are 30 MB of mostly repeated model output. Regenerate any of them with the commands in [../README.md](../README.md), for example:

```bash
export OPENROUTER_API_KEY=...
uv run python -m evals.run desk --trials 5                  # writes desk.jsonl
EVAL_BACKEND=opencode EVAL_PREFIX=oc- uv run python -m evals.run audit-ledger-swarm --trials 5
EVAL_BACKEND=opencode uv run python -m evals.claims_test     # writes oc-claims.json (or claims.json)
```

Small summary files are committed:

- `oc-claims.json`: `claims` judge calibration on saved audit-swarm and desk runs
  (written by `evals.claims_test` on 28 December 2026).
- `judges.json`: calibration of the suite judges on doctored traces (written by `evals.judges`).

The headline numbers from the OpenCode Go runs of 28 December 2026 are in the README's
"Live suites" section; the exact files they were read from are `oc-audit-swarm.jsonl`,
`oc-audit-single.jsonl`, `oc-audit-ledger-single.jsonl`, `oc-audit-ledger-swarm.jsonl`,
`oc-coder.jsonl`, `oc-coder-exit.jsonl` and `oc-claims.json`.
