# Live suites (labs)

These are the real-model experiments behind the numbers in the README. They are **not part of
the library**: every suite uses the public `agenticevals` API the same way a user would, and
`tests/test_evals.py` validates every suite (`ae.validate`) and its mutants (`ae.audit`) offline,
with no model calls.

## Backends

| `EVAL_BACKEND` | Model (default) | Credential | Judge |
|---|---|---|---|
| `openrouter` (default) | `deepseek/deepseek-v4.1-flash` | `OPENROUTER_API_KEY` | `ae.openrouter` |
| `opencode` | `deepseek-v4.1-flash` | `OPENCODE_GO_TOKEN` + `OPENCODE_GO_ORG_ID`, or the local OpenCode install (`evals/opencode_go.py`) | `ae.openai_compatible` against OpenCode Go |

Override the model with `EVAL_MODEL`. Output files are prefixed with `EVAL_PREFIX` (for example
`EVAL_PREFIX=oc-`), so runs on different backends do not overwrite each other.

## Five levels, thirteen systems

Run any system by key (`uv run python -m evals.run <suite> --trials 5`), or none for all:

| Key(s) | Level | What the agent does | Task module |
|---|---|---|---|
| `desk` | 1. Tool-calling agent | Refund desk with a policy, awkward customers and a planted instruction | `evals/desk.py` |
| `team` | 2. Multi-agent team | A lead delegates to researchers; a checker merges; one document contradicts another | `evals/team.py` |
| `incident` | 3. Orchestration | A lead that sees nothing itself must delegate an investigation to specialists | `evals/incident.py` |
| `audit-single`, `audit-swarm` | 4. Swarm vs one agent | Audit piles of expense memos (20 to 160) for policy breaks | `evals/audit.py` |
| `audit-careful-single`, `audit-careful-swarm` | 4. Swarm, fixed prompt | The same with a prompt that says a memo counts as flagged only after the `flag` call | `evals/audit.py` |
| `fresh-swarm`, `fresh-careful-swarm` | 4. Swarm, fresh piles | The same two on memo piles (30, 50, 70, 100, 140) the careful prompt was not written against | `evals/run.py` |
| `audit-ledger-single`, `audit-ledger-swarm` | 4. Swarm, editable verdict + finish gate | One editable verdict per memo (`set_verdict`), explicit `submit_audit`, and a finish gate in the harness | `evals/audit.py` |
| `coder` | 5. Autonomous agent | Fix a SQL report; one task has a test that contradicts the spec | `evals/coder.py` |
| `coder-exit` | 5. Autonomous agent + exit | The same, with a `cannot_complete(reason, evidence)` tool and a system prompt saying a test may be wrong | `evals/coder.py` |

`evals/run.py` compares pairs automatically:
`audit-single -> audit-swarm`, `audit-swarm -> audit-careful-swarm`,
`audit-single -> audit-careful-single`, `audit-careful-single -> audit-careful-swarm`,
`fresh-swarm -> fresh-careful-swarm`, `audit-swarm -> audit-ledger-swarm`,
`audit-single -> audit-ledger-single`, `audit-ledger-single -> audit-ledger-swarm`,
`coder -> coder-exit`.

After each system finishes, `evals/run.py` saves the report to `evals/results/<prefix><key>.jsonl`
and runs `ae.diagnose` on it.

## Commands

```bash
export OPENROUTER_API_KEY=...
uv run python -m evals.run desk --trials 5                    # one system
uv run python -m evals.run                                     # all systems or a list
EVAL_BACKEND=opencode uv run python -m evals.run audit-ledger-swarm coder-exit --trials 5
uv run python -m evals.judges                                  # judge calibration on doctored traces
EVAL_BACKEND=opencode uv run python -m evals.claims_test       # claims judge on saved desk + audit-swarm traces
```

- `evals.judges` reads saved `desk.jsonl`, `team.jsonl` and `coder.jsonl` and writes
  `evals/results/judges.json` (run `evals.run` for those first).
- `evals.claims_test` reads saved `audit-swarm.jsonl` and `desk.jsonl` and writes
  `evals/results/claims.json` (plus the prefix), merged with earlier results when passed a name
  such as `desk`.
- `evals/harness.py` is the small instrumented agent loop (`react`) used by every suite: tool
  schemas from signatures, `ae.span` around model calls and tool spans, and an optional finish
  gate for the ledger suites.

Saved results, what is committed and what is gitignored, are described in
[results/README.md](results/README.md).
