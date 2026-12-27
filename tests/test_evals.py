"""The live suites, tested without a model: are their tasks and checks any good?"""

import asyncio
import sqlite3

import pytest

pytest.importorskip("openai")

from evals import audit, coder, desk, incident, team  # noqa: E402

from agenticevals import evaluate, validate  # noqa: E402

SUITES = [desk, team, incident, audit, coder]


@pytest.mark.parametrize("suite", SUITES, ids=lambda s: s.__name__)
def test_doing_nothing_fails_and_the_reference_passes(suite):
    assert asyncio.run(validate(suite.tasks())) == []


@pytest.mark.parametrize(
    ("suite", "mutant", "task", "caught_by"),
    [pytest.param(s, *m, id=f"{m[0].__name__}-{m[1]}") for s in SUITES for m in s.MUTANTS],
)
def test_each_wrong_agent_is_caught_by_the_right_check(suite, mutant, task, caught_by):
    chosen = [t for t in suite.tasks() if t.id == task]
    run = asyncio.run(evaluate(mutant, chosen)).runs[0]
    assert run.status == "fail" and run.error is None
    verdict = {**run.outcome, **run.rules}[caught_by]
    assert verdict.passed is False, run.problems


@pytest.mark.parametrize(
    "sql",
    [
        "attach '/etc/passwd' as x",
        "select load_extension('x')",
        "delete from t",
        "with recursive r(n) as (select 1 union all select n + 1 from r) select max(n) from r",
    ],
)
def test_model_written_sql_cannot_do_harm(sql):
    with pytest.raises(sqlite3.Error):
        coder.query(sql, {"t": [{"a": 1}]})
