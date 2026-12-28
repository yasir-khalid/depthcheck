"""The live suites, tested without a model: are their tasks and checks any good?"""

import asyncio
import sqlite3
from types import SimpleNamespace

import pytest

pytest.importorskip("openai")

from evals import audit, coder, desk, harness, incident, team  # noqa: E402

import agenticevals as ae  # noqa: E402
from agenticevals import audit as audit_checks  # noqa: E402

MAKERS = {
    "desk": desk.tasks,
    "team": team.tasks,
    "incident": incident.tasks,
    "audit": audit.tasks,
    "audit-ledger": audit.ledger_tasks,
    "coder": coder.tasks,
    "coder-exit": coder.exit_tasks,
}
MUTANTS = {
    "desk": desk.MUTANTS,
    "team": team.MUTANTS,
    "incident": incident.MUTANTS,
    "audit": audit.MUTANTS,
    "audit-ledger": audit.LEDGER_MUTANTS,
    "coder": coder.MUTANTS,
    "coder-exit": coder.EXIT_MUTANTS,
}


@pytest.mark.parametrize("name", MAKERS)
def test_doing_nothing_fails_and_the_reference_passes(name):
    assert asyncio.run(ae.validate(MAKERS[name]())) == []


@pytest.mark.parametrize("name", MUTANTS)
def test_each_wrong_agent_is_caught_by_the_right_check(name):
    assert asyncio.run(audit_checks(MAKERS[name](), MUTANTS[name])) == []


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


def test_finish_gate_asks_for_missing_verdicts_and_then_for_submission():
    board = audit.Board(3)
    assert "3 memos have no verdict" in audit.finish_gate(board)
    for i in board.memos:
        board.verdicts[i] = False
    assert "not submitted" in audit.finish_gate(board)
    board.submitted = True
    assert audit.finish_gate(board) is None


def test_the_finish_gate_never_accepts_a_finish_while_the_board_is_incomplete():
    seen = []

    async def fake_chat(messages, tools, new):
        seen.append(messages[-1]["content"])
        return SimpleNamespace(
            tool_calls=None, content="All done!", model_dump=lambda **kw: {"role": "assistant"}
        )

    async def lead(goal, world):
        return await harness.react(
            "lead", "audit", goal, [], world, max_turns=2, gate=audit.finish_gate
        )

    t = ae.Task("t", "Audit memos 1 to 4.", [lambda r: True], setup=lambda: audit.Board(4))
    original, harness.chat = harness.chat, fake_chat
    try:
        run = asyncio.run(ae.evaluate(lead, [t])).runs[0]
    finally:
        harness.chat = original
    assert run.status == "fail" and "did not finish in 2 turns" in (run.error or "")
    assert seen[1].startswith("Not finished.") and "4 memos have no verdict yet" in seen[1]
    gates = [s for s in run.trace.spans if s.kind == "gate"]
    assert len(gates) == 2 and gates[0].output["rejected answer"] == "All done!"
