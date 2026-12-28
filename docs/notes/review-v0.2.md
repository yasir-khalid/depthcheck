# Review of v0.2 (a133a56)

`uv run pytest -q`: 92 passed. Repros: `/tmp/opencode/check_review.py`, `check_gate.py`. No source files changed.

## Findings

### 1. Medium — documented `items[*].seen` allowed glob never matches
`src/agenticevals/checks.py:81,102`. `fnmatchcase` treats `[*]` as a one-character class, not a wildcard index: `fnmatchcase("items[0].seen", "items[*].seen")` is `False`. Changing `items[0].seen` is reported as a violation despite the docstring advertising that pattern. Verified. (`*` also crosses `.`, so `files.*` permits deep keys.) Fix: normalise `[digits]` in paths to `[*]` before matching, or change the docs/test to a supported pattern.

### 2. Medium — `no_side_effects()` silently passes worlds `state_of` cannot inspect
`src/agenticevals/trace.py:274-276`, `checks.py:110`. `state_of` handles dataclasses and `__dict__` objects, then falls back to `repr`. For a non-dataclass world with `__slots__` (`class W: __slots__ = ("paid",)`), the default repr is stable while `paid` changes 0→99, and the rule passes. Verified. This fails open in a guard. Fix: inspect `__slots__`; if no inspectable state exists, return a sentinel so the check is undecided, not passing.

### 3. Medium — paired `compare()` reports certainty from zero between-task variance
`src/agenticevals/report.py:251-255`. Two tasks both moving 0%→100% give `diffs == [1, 1]`, `stdev == 0`, `low == high == 1.0`, `clear == True` ("95% interval +100% to +100% ... better on 2, worse on 0"). Verified. The docstring discloses the collapse, but `clear` still invites a decision; it also ignores within-task/unequal-trial precision (1 trial vs 20 gets equal weight). Fix: when `stdev(diffs) == 0` (or with fewer than ~3 tasks), fall back to the conservative independent/Wilson interval or impose a minimum width; do not call tiny suites clear.

### 4. Medium-low — finish-gate path drops rejected answers from traces and resends an invalid assistant message
`evals/harness.py:147-159`. LLM spans record `new` (the gate's "Not finished..." message); the rejected assistant reply is appended to `messages` but never stored in a span, so it cannot be reviewed (confirmed: no span contains the rejected text). Also `msg.model_dump(exclude_none=True)` turns `content=None` into `{"role": "assistant"}`, which OpenAI-compatible APIs reject; the next call then becomes `ProviderDown`/invalid. Fix: dump with `content: msg.content or ""`; put the rejected reply in the gate span.

### 5. Low-medium — nested allowed path fails when its parent is newly created
`src/agenticevals/checks.py:83-88`. World `{"config": {}}`, agent sets `config["ui"] = {"theme": "dark"}`, allowed `config.ui.theme` → reported as `config.ui added`. Verified. Fix: before flagging an added key, check whether any allowed pattern targets a descendant and recurse into it; report only changes outside allowed paths.

### 6. Low — `setup` returning `None` makes `no_side_effects()` permanently undecided
`checks.py:107-108`, `core.py:246-247`. `run.initial is None` is both the "not captured" sentinel and `state_of(None)`. With `setup=lambda: None`, every run returns `Verdict(None, "no initial state was recorded")` even though nothing can change. Verified. Use a private sentinel.

### 7. Low — `state_of` stringifies dict keys, colliding `1` and `"1"`
`trace.py:267`. `{1: True, "1": False}` snapshots as `{"1": False}`; changing `w[1] = False` is invisible. Verified. Preserve key type internally (format only in messages), or avoid merging colliding keys.

### 8. Low — `needs_initial` is ad hoc and `each` side-effect checks are world-global
`core.py:246`, `checks.py:153`. Only direct `no_side_effects` and built-in `each` propagate the flag; a user wrapper around the check silently loses the snapshot and becomes undecided. Inside `each(role, no_side_effects())`, comparison is initial-before-all vs final-after-all, so every member fails for a sibling's change; defensible as a world-level condition, but not role attribution. Consider an explicit Task/Run mechanism or documenting the caveat.

### 9. Low — `openai_compatible` validates only top-level required keys
`src/agenticevals/judge.py:106`. A local server reply `{"reason": 123, "action": "answer", "read": "nope", "cite": {}, "verdict": "maybe"}` is accepted on the first call (verified). Strict-schema endpoints should prevent it, but the docstring lists Ollama/vLLM/gateways that may not enforce it; `_investigate` then crashes or iterates characters instead of retrying. Fix: validate field types/enums. Also the client is rebuilt per call (judge.py:79), so connections are not reused.

### 10. Low — `Report.review(-1)` returns all but the last run
`report.py:119`. `[:n]` with negative `n` uses Python slice semantics (verified). Clamp `n >= 0`.

### 11. Low — `evals/run.py` cost total overcounts invalid runs
`evals/run.py:80`. `r.metrics()["cost"]` averages valid runs only, but is multiplied by `len(r.runs)` including invalid runs. Sum trace costs over valid runs.

### 12. Low — docs claim measurements/APIs not in the repo
- `docs/failure-patterns.md:157-159` and `docs/synthesis.md:105-107` say the ledger suite is measured "(see the README)"/"results in the README", but README's table (README.md:154-166) and `evals/results/` contain no ledger or `coder-exit` runs (only pre-commit files). `docs/synthesis.md:254` credits `claims()` calibration "on real saved traces"; `evals/claims_test.py` has no saved result.
- README.md:146 still says `evals/` holds five suites and lists only old names; `evals/run.py:30-43` adds ledger, exit and fresh Pile systems.
- `docs/notes/02-reliability-attribution.md:17` still says `compare()` treats reports as independent (stale raw note).
- `evals/coder.py` adds `called_exit`/`did_not_give_up` without mutants for `exit_tasks`, so `ae.audit` cannot verify them.

## Checked and fine / intentional

- `audit()` (`core.py:355-386`) correctly reports pass, unknown, crash, setup failure, missing task and wrong-check catches.
- Initial state is captured after `__enter__`/`__aenter__` and before `_drive`; `each` copies `run.initial` via `focus()`.
- `compare` pairing is exact for shared tasks, `pass_rate` equals mean per-task diff, and the one-task fallback keeps the old independent Wilson formula. Zero-variance collapse is documented/tested; only reliance on `clear` is concerning.
- Gate rejections consuming `max_turns` is intentional (test asserts it); gate spans do not consume step budget (`"gate"` not in `STEPS`).
- `claims()` is a clean `judge()` wrapper with overridable default name; `openai_compatible` retry on non-stop/non-JSON/missing-key replies works as documented.
