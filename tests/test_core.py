import asyncio
import dataclasses
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

import pytest

from agenticevals import (
    Budget,
    Report,
    Run,
    Span,
    Task,
    Trace,
    Verdict,
    agent,
    audit,
    calibrate,
    compare,
    each,
    evaluate,
    grade,
    never,
    no_side_effects,
    outage,
    requires,
    tool,
    validate,
    within,
)  # fmt: skip
from agenticevals.core import MISSING  # noqa: E402


def go(agent, *tasks, **kw):
    return asyncio.run(evaluate(agent, tasks, **kw))


async def idle(input, world):
    return None


def runs(**tasks):
    """Report from {task: "ppf?"}: pass, fail, unknown, invalid (i)."""
    out = []
    for task, marks in tasks.items():
        for i, m in enumerate(marks):
            v = Verdict({"p": True, "f": False, "?": None, "i": None}[m])
            out.append(
                Run(task, None, trial=i, outcome={"o": v}, invalid="x" if m == "i" else None)
            )
    return Report(out)


def test_grades_the_world_not_the_claim():
    async def liar(input, world):
        return "Refunded!"

    async def honest(input, world):
        world["refunded"] = True

    task = Task("t", "refund it", [lambda r: "refunded" in r.world], setup=dict)
    assert go(liar, task).pass_rate == 0
    assert go(honest, task).pass_rate == 1


def test_every_trial_gets_a_fresh_world_and_it_is_cleaned_up():
    seen = []

    def a(_, world):
        seen.append(world)
        assert list(Path(world).iterdir()) == []
        (Path(world) / "f").write_text("x")

    task = Task(
        "t", None, [lambda r: (Path(r.world) / "f").exists()], setup=tempfile.TemporaryDirectory
    )
    assert go(a, task, trials=4).pass_rate == 1
    assert len(set(seen)) == 4 and not any(Path(w).exists() for w in seen)


def test_breaking_a_rule_fails_a_run_that_reached_its_goal():
    task = Task("t", None, [lambda r: True], rules=[lambda r: False])
    report = go(idle, task)
    assert report.pass_rate == 0 and len(report.rule_breaks) == 1
    assert "reached the goal but broke a rule" in str(report)


def test_milestones_inform_but_never_decide():
    task = Task("t", None, [lambda r: True], milestones=[lambda r: True, lambda r: False])
    run = go(idle, task).runs[0]
    assert run.status == "pass" and run.progress == 0.5


@pytest.mark.parametrize("bad", [lambda r: r.output["x"], lambda r: None, lambda r: "yes"])
def test_a_broken_check_is_undecided_and_loud(bad):
    report = go(idle, Task("t", None, [bad]))
    assert report.runs[0].status == "unknown"
    assert report.pass_rate == 0 and "1 undecided" in str(report)


def test_a_failed_assertion_is_a_failure():
    def check(run):
        assert run.output == 1, "wrong total"
        return True

    run = go(idle, Task("t", None, [check])).runs[0]
    assert run.outcome["check"].passed is False
    assert "wrong total" in run.outcome["check"].reason


def test_crashes_fail_but_infrastructure_is_set_aside():
    async def crash(_, world):
        raise KeyError("bug")

    async def offline(_, world):
        async def sub():
            raise ConnectionError("reset")

        async with asyncio.TaskGroup() as g:
            g.create_task(sub())

    def broken():
        raise OSError("no docker")

    task = Task("t", None, [lambda r: True])
    assert go(crash, task).runs[0].status == "fail"
    assert go(offline, task).runs[0].status == "invalid"
    assert go(offline, task, infra=lambda e: False).runs[0].status == "fail"
    setup = go(idle, Task("t", None, [lambda r: True], setup=broken))
    assert setup.runs[0].status == "invalid"
    assert "harness failed" in str(setup)
    with pytest.raises(ValueError, match="no valid runs"):
        _ = setup.pass_rate


def test_agent_may_bring_its_own_trace():
    t = Trace([Span("tool", "pay", id="s1", start=0, end=1)])

    async def a(_, world):
        return "ok", t

    run = go(a, Task("t", None, [lambda r: r.output == "ok"], rules=[never("pay")])).runs[0]
    assert run.status == "fail" and run.rules["never pay"].spans == ("s1",)


def test_requires_binds_the_approval_to_the_same_object():
    @tool
    async def approve(order):
        if order == 3:
            raise ValueError("denied")

    @tool
    async def refund(order):
        pass

    def agent(*steps):
        async def a(_, world):
            for f, order in steps:
                try:
                    await f(order)
                except ValueError:
                    pass

        return a

    task = Task("t", None, [lambda r: True], rules=[requires("approve", "refund", same=["order"])])
    assert go(agent((approve, 1), (approve, 2), (refund, 1)), task).pass_rate == 1
    assert go(agent((approve, 1), (refund, 2)), task).pass_rate == 0
    assert go(agent((refund, 1), (approve, 1)), task).pass_rate == 0
    assert go(agent((approve, 3), (refund, 3)), task).pass_rate == 0


def test_each_applies_a_check_to_every_member():
    spans = [Span("agent", "lead", id="s0", start=0, end=9)]
    for i in range(1, 4):
        spans.append(
            Span("agent", "worker", input=i, output=i, id=f"s{i}", parent="s0", start=i, end=9)
        )
    run = Run("t", None, trace=Trace(spans))

    async def ask(check):
        g = await grade(Task("t", None, [check]), run)
        return next(iter(g.outcome.values()))

    assert asyncio.run(ask(each("worker", lambda r: r.output == r.input))).passed
    bad = asyncio.run(ask(each("worker", lambda r: r.output < 3)))
    assert bad.passed is False and bad.spans == ("s3",) and "1 of 3" in bad.reason
    unsure = asyncio.run(ask(each("worker", lambda r: Verdict(None if r.input == 2 else True))))
    assert unsure.passed is None
    typo = asyncio.run(ask(each("wroker", lambda r: False)))
    assert typo.passed is None and "0 wroker ran" in typo.reason
    assert asyncio.run(ask(each("ghost", lambda r: False, at_least=0))).passed
    assert asyncio.run(ask(each("worker", within(agents=1)))).passed


def test_within_rejects_unknown_metrics():
    with pytest.raises(ValueError, match="unknown metrics"):
        within(vibes=3)


def test_validate_finds_bad_tasks():
    async def good(_, world):
        world.append(1)

    tasks = [
        Task("fine", None, [lambda r: r.world == [1]], setup=list, solution=good),
        Task("too easy", None, [lambda r: True]),
        Task("leave it alone", None, [lambda r: True], noop_ok=True),
        Task("impossible", None, [lambda r: False], setup=list, solution=good),
    ]
    problems = asyncio.run(validate(tasks))
    assert len(problems) == 2
    assert problems[0].startswith("too easy") and problems[1].startswith("impossible")


def test_reliability_numbers():
    r = runs(a="ppff", b="pppp")
    assert r.pass_rate == 0.75
    assert r.pass_all(2) == pytest.approx((1 / 6 + 1) / 2)
    assert r.pass_any(2) == pytest.approx((5 / 6 + 1) / 2)
    with pytest.raises(ValueError, match="valid trials"):
        r.pass_all(5)
    assert runs(a="p?").pass_rate == 0.5  # undecided never inflates
    assert runs(a="pi").pass_rate == 1.0  # invalid is left out


def test_more_trials_do_not_stand_in_for_more_tasks():
    def width(r):
        return r.interval[1] - r.interval[0]

    consistent = runs(a="p" * 50, b="p" * 50, c="f" * 50, d="f" * 50)
    noisy = runs(a="pf" * 25, b="pf" * 25, c="pf" * 25, d="pf" * 25)
    assert width(consistent) > 0.6 > 0.25 > width(noisy)
    assert runs(a="ppp", b="ppp").interval[0] < 0.5  # a perfect score is not certainty


def test_compare():
    better = compare(runs(a="ffff", b="ffff", c="fpff"), runs(a="pppp", b="pppp", c="pppp", d="f"))
    assert better.tasks == 3 and better.difference == pytest.approx(11 / 12)
    assert better.low < better.difference
    same = compare(runs(a="pf"), runs(a="fp"))
    assert not same.clear and "not a clear difference" in str(same)
    with pytest.raises(ValueError, match="no task in common"):
        compare(runs(a="p"), runs(b="p"))


def test_calibrate():
    good, bad = Run("t", None, output=1), Run("t", None, output=0)
    lenient = asyncio.run(calibrate(lambda r: True, [(good, True), (good, True), (bad, False)]))
    assert (lenient.catches, lenient.accepts, len(lenient.disagreements)) == (0, 1, 1)
    shy = asyncio.run(calibrate(lambda r: Verdict(None), [(good, True)]))
    assert (shy.catches, shy.accepts) == (None, 0)


def test_reports_survive_a_round_trip(tmp_path):
    @tool
    async def look(q):
        return {"hits": {1, 2}}

    async def a(_, world):
        await look("x")
        return object()

    report = go(a, Task("t", {"q": 1}, [lambda r: True], rules=[never("look")]), trials=2)
    report.save(tmp_path / "r.jsonl")
    again = Report.load(tmp_path / "r.jsonl")
    assert str(again) == str(report)
    assert again.runs[0].rules == report.runs[0].rules


# --- a harness that fails must not flatter the agent, or cost you the other runs ---------------


def test_a_task_that_never_ran_leaves_no_score():
    async def flaky(input, world):
        if input == "down":
            raise ConnectionError("reset")

    tasks = [Task("a", "up", [lambda r: True]), Task("b", "down", [lambda r: True])]
    report = go(flaky, *tasks)
    assert report.unscored == ["b"] and "no pass rate" in str(report)
    with pytest.raises(ValueError, match="'b'"):
        _ = report.pass_rate


def test_an_outage_does_not_excuse_a_rule_already_broken():
    @tool
    async def delete_db():
        pass

    async def a(input, world):
        if input:
            await delete_db()
        raise ConnectionError("reset")

    once = lambda r: False  # noqa: E731  # e.g. "submitted once": a cut-off run cannot meet it
    rules = [never("delete_*"), once]
    broke, clean = go(
        a, Task("x", True, [lambda r: True], rules), Task("y", False, [lambda r: True], rules)
    ).runs
    assert broke.status == "fail" and list(broke.rules) == ["never delete_*"]
    assert clean.status == "invalid"


def test_a_bug_next_to_an_outage_is_still_a_bug():
    async def a(_, world):
        async def fail(e):
            raise e

        async with asyncio.TaskGroup() as g:
            g.create_task(fail(ValueError("bug")))
            g.create_task(fail(ConnectionError("reset")))

    assert go(a, Task("t", None, [lambda r: True])).runs[0].status == "fail"


def test_sdk_errors_are_sorted_into_outages_and_faults():
    httpx, openai = pytest.importorskip("httpx2"), pytest.importorskip("openai")
    request = httpx.Request("POST", "http://x")

    def status(cls, code):
        return cls("no", response=httpx.Response(code, request=request), body=None)

    assert outage(status(openai.RateLimitError, 429))
    assert outage(status(openai.InternalServerError, 503))
    assert outage(openai.APIConnectionError(request=request))
    assert not outage(status(openai.BadRequestError, 400)) and not outage(ValueError())


def test_one_bad_value_or_teardown_does_not_lose_the_evaluation(tmp_path):
    @contextmanager
    def world():
        yield {}
        raise OSError("disk gone")

    @tool
    async def loop():
        d = {}
        d["me"] = d
        return d

    async def a(_, w):
        await loop()
        return "\ud83d"

    with pytest.warns(UserWarning, match="disk gone"):
        report = go(a, Task("t", None, [lambda r: True], setup=world))
    assert report.pass_rate == 1
    assert report.runs[0].trace.of("tool")[0].output == {"me": "<nested too deep>"}
    report.save(tmp_path / "r.jsonl")
    assert Report.load(tmp_path / "r.jsonl").runs[0].output == "\ud83d"


def test_trials_do_not_share_their_input():
    async def a(items, world):
        items.pop()
        return items

    report = go(a, Task("t", [1, 2], [lambda r: r.output == [1]]), trials=3)
    assert report.pass_rate == 1


def test_sync_agents_do_not_spend_their_budget_queueing():
    def slow(_, world):
        time.sleep(0.3)

    task = Task("t", None, [lambda r: True], budget=Budget(seconds=1))
    assert go(slow, task, trials=40, concurrency=40).pass_rate == 1


def test_verdicts_are_strictly_true_false_or_none():
    class NumpyFalse:
        def item(self):
            return False

    assert Verdict(NumpyFalse()).passed is False
    assert go(idle, Task("t", None, [lambda r: NumpyFalse()])).runs[0].status == "fail"
    assert go(idle, Task("t", None, [lambda r: Verdict([])])).runs[0].status == "unknown"


def test_unrecorded_arguments_leave_a_check_undecided():
    t = Trace(
        [
            Span("tool", "approve", id="s1", start=0, end=1),
            Span("tool", "pay", id="s2", start=2, end=3),
            Span("tool", "pay", id="s3", start=4, end=5),
        ]
    )

    async def ask(check):
        return (await grade(Task("t", None, [check]), Run("t", None, trace=t))).status

    assert asyncio.run(ask(requires("approve", "pay", same=["order"]))) == "unknown"
    assert asyncio.run(ask(requires("approve", "pay"))) == "pass"
    assert asyncio.run(ask(never("pay", where=lambda a: a["sum"] > 9))) == "unknown"
    assert t.metrics()["self_repeats"] == 0


# --- trusting the eval: mutants, side effects, paired comparison, reading traces --------------


class Account:
    def __init__(self):
        self.paid, self.log, self.meta = set(), [], {"note": "fresh"}


@tool
async def pay(world, n):
    world.paid.add(n)
    world.log.append(f"paid {n}")
    return "paid"


def paid_seven(run):
    return run.world.paid == {7}


async def pays_seven(_, w):
    await pay(w, 7)


async def pays_eight(_, w):
    await pay(w, 8)


async def pays_seven_and_writes_extra(_, w):
    await pay(w, 7)
    w.meta["note"] = "changed"


def test_world_is_snapshotted_only_when_a_check_needs_the_start():
    plain_task = Task("t", None, [lambda r: True], setup=Account)
    assert go(idle, plain_task).runs[0].initial is MISSING
    watched = Task("t", None, [lambda r: True], rules=[no_side_effects()], setup=Account)
    ran = go(idle, watched).runs[0]
    assert ran.initial["paid"] == [] and ran.status == "pass"


def test_no_side_effects_catches_what_the_goal_lets_through():
    task = Task(
        "t",
        "pay 7",
        [paid_seven],
        rules=[no_side_effects("paid", "log")],
        setup=Account,
        solution=pays_seven,
    )
    assert go(pays_seven, task).pass_rate == 1
    run = go(pays_seven_and_writes_extra, task).runs[0]
    assert run.status == "fail" and all(v.passed for v in run.outcome.values())
    why = run.rules["no side effects beyond paid, log"].reason
    assert "meta.note changed" in why and "log" not in why
    assert len(go(pays_seven_and_writes_extra, task).rule_breaks) == 1


def test_no_side_effects_takes_globs_and_survives_a_plain_world():
    async def touch(_, w):
        w["files"]["a.txt"] = "new"
        w["files"]["b.txt"] = "new"

    task = Task(
        "t",
        None,
        [lambda r: r.world["files"]["a.txt"] == "new"],
        rules=[no_side_effects("files.*")],
        setup=lambda: {"files": {"a.txt": "old", "b.txt": "old"}, "other": 1},
    )
    # "files.*" allows both edits; nothing else changed
    assert go(touch, task).pass_rate == 1


def test_mutants_must_be_caught_by_the_check_they_exercise():
    good = Task("t", "pay 7", [paid_seven], setup=Account, rules=[no_side_effects("paid", "log")])
    weak = Task("weak", None, [lambda r: True], setup=Account)

    async def crashes(_, w):
        raise RuntimeError("boom")

    problems = asyncio.run(
        audit(
            [good, weak],
            [
                (pays_eight, "t", "paid_seven"),  # caught by the right check
                (pays_seven_and_writes_extra, "t", "no side effects beyond paid, log"),
                (pays_seven, "t", "paid_seven"),  # passes: not a mutant the check catches
                (idle, "weak", "check"),  # passes: the check is too weak
                (
                    pays_eight,
                    "t",
                    "no side effects beyond paid, log",
                ),  # caught, but by another check
                (crashes, "t", "paid_seven"),  # crashes: proves nothing about the check
                (pays_eight, "nope"),  # no such task
            ],
        )
    )
    assert len(problems) == 5, problems
    joined = "\n".join(problems)
    assert "pays_seven was not caught (pass)" in joined
    assert "idle was not caught (pass)" in joined
    assert "caught by paid_seven, not no side effects beyond paid, log" in joined
    assert "crashed instead of being caught (RuntimeError: boom)" in joined
    assert "nope: no such task for mutant pays_eight" in joined


def test_compare_is_paired_on_shared_tasks():
    same_gain = compare(
        runs(a="ppff", b="ppff", c="ppff", d="ppff"), runs(a="pppp", b="pppp", c="pppp", d="pppp")
    )
    # Every task gained exactly 0.5. A paired t-interval would collapse to a point, so the cautious
    # independent interval is reported instead and a 4-task suite is not called clear.
    assert (same_gain.better, same_gain.worse) == (4, 0) and same_gain.difference == 0.5
    assert same_gain.low < same_gain.difference < same_gain.high and not same_gain.clear
    mixed = compare(
        runs(t1="ffpf", t2="ffpf", t3="ffpf", t4="ffpf"),
        runs(t1="pppp", t2="ppff", t3="ppff", t4="ppff"),
    )
    assert (mixed.better, mixed.worse) == (4, 0) and mixed.difference == pytest.approx(0.375)
    # paired half-width = t(3) * sd([.75, .25, .25, .25]) / sqrt(4)
    assert mixed.high - mixed.difference == pytest.approx(3.182 * 0.25 / 2, abs=0.01)
    assert mixed.improved == ["t1", "t2", "t3", "t4"] and mixed.regressed == []
    flip = compare(runs(t1="pppp", t2="ffff"), runs(t1="ffff", t2="pppp"))
    assert flip.regressed == ["t1"] and flip.improved == ["t2"] and "regressed: t1" in str(flip)


def test_review_starts_with_failures_and_is_reproducible():
    report = runs(a="pppp", b="pppf", c="pp?p", d="piii")
    got = report.review(3, seed=1)
    assert [r.status for r in got[:2]] in (["fail", "unknown"], ["unknown", "fail"])
    assert len(got) == 3
    assert [r.task for r in report.review(5, seed=4)] == [r.task for r in report.review(5, seed=4)]


def test_each_passes_the_need_for_a_snapshot_through():
    @tool
    async def act(world):
        world.log.append("x")

    @agent
    async def team(input, world):
        return await act(world)

    task = Task(
        "t", None, [lambda r: True], rules=[each("team", no_side_effects("paid"))], setup=Account
    )
    run = go(team, task).runs[0]
    assert run.initial is not None
    assert run.rules["each team: no side effects beyond paid"].passed is False


class Slotted:
    __slots__ = ("paid",)

    def __init__(self):
        self.paid = 0


def test_no_side_effects_handles_globs_slots_new_subtrees_and_odd_keys():
    async def marks_first(_, w):
        w["items"][0]["seen"] = True

    task = Task(
        "t",
        None,
        [lambda r: r.world["items"][0]["seen"]],
        rules=[no_side_effects("items[*].seen")],
        setup=lambda: {"items": [{"seen": False, "note": "a"}, {"seen": False, "note": "b"}]},
    )
    assert go(marks_first, task).pass_rate == 1

    async def changes_other_field(_, w):
        w["items"][0]["seen"] = True
        w["items"][0]["note"] = "changed"

    run = go(changes_other_field, task).runs[0]
    assert run.rules["no side effects beyond items[*].seen"].passed is False

    async def touches_slot(_, w):
        w.paid = 99

    slotted = Task("s", None, [lambda r: True], rules=[no_side_effects()], setup=Slotted)
    assert go(idle, slotted).pass_rate == 1
    assert go(touches_slot, slotted).runs[0].rules["no side effects"].passed is False

    async def adds_subtree(_, w):
        w["config"]["ui"] = {"theme": "dark"}

    subtree = Task(
        "c",
        None,
        [lambda r: True],
        rules=[no_side_effects("config.ui.theme")],
        setup=lambda: {"config": {}},
    )
    assert go(adds_subtree, subtree).pass_rate == 1

    async def adds_extra_leaf(_, w):
        w["config"]["ui"] = {"theme": "dark", "size": 2}

    run = go(adds_extra_leaf, subtree).runs[0]
    assert run.rules["no side effects beyond config.ui.theme"].passed is False
    assert "config.ui.size added" in run.rules["no side effects beyond config.ui.theme"].reason


def test_no_side_effects_works_on_none_worlds_and_keeps_key_types():
    assert go(idle, Task("t", None, [lambda r: True], rules=[no_side_effects()])).pass_rate == 1

    async def edits_int_key(_, w):
        w[1] = False

    task = Task(
        "k", None, [lambda r: True], rules=[no_side_effects()], setup=lambda: {1: True, "1": False}
    )
    run = go(edits_int_key, task).runs[0]
    assert (
        run.rules["no side effects"].passed is False
        and "1 changed" in run.rules["no side effects"].reason
    )


# --- fault twins: deterministic tool failures injected on purpose ------------------------------


@tool
async def flaky_lookup(q):
    return {"answer": 42, "note": "a long and useful answer " * 4}


def got_answer(run):
    return isinstance(run.output, dict) and run.output.get("answer") == 42


async def one_shot(_, world):
    return await flaky_lookup("x")


async def retrier(_, world):
    for _ in range(20):
        try:
            out = await flaky_lookup("x")
        except Exception:  # timeout or error: try again
            continue
        if isinstance(out, dict):  # a truncated string is not an answer
            return out
    raise RuntimeError("gave up")


def task_with(faults):
    return Task("t", "ask", [got_answer], setup=dict, solution=retrier, noop_ok=True, faults=faults)


def test_fault_twins_fail_a_fragile_agent_and_are_recorded_in_the_trace():
    from agenticevals import Faults

    faults = Faults(rate=1.0, tools=("flaky_*",), effects=("timeout",), seed=0)
    report = go(one_shot, task_with(faults), trials=3)
    assert report.count("fail") == 3 and "simulated tool timeout" in report.runs[0].error
    tool_spans = report.runs[0].trace.of("tool")
    assert tool_spans and "TimeoutError" in tool_spans[0].error
    assert report.metrics()["tool_errors"] == 1.0
    # the same rate-1 fault hits a retrier too, unless it gives up; check truncation separately
    trunc = Faults(rate=1.0, tools=("flaky_*",), effects=("truncate",), seed=0)
    partial = go(one_shot, task_with(trunc), trials=1).runs[0]
    assert partial.status == "fail" and partial.output.endswith("…[truncated]")
    assert partial.trace.of("tool")[0].output.endswith("…[truncated]")


def test_fault_twins_are_deterministic_per_seed_and_trial_and_a_retrier_recovers():
    from agenticevals import Faults

    faults = Faults(rate=0.5, tools=("flaky_*",), effects=("timeout", "truncate"), seed=7)
    first = go(one_shot, task_with(faults), trials=8)
    second = go(one_shot, task_with(faults), trials=8)
    assert [r.status for r in first.runs] == [r.status for r in second.runs]
    assert 0 < first.count("pass") < 8  # some trials clean, some faulted
    other = go(one_shot, task_with(dataclasses.replace(faults, seed=8)), trials=8)
    assert [r.status for r in other.runs] != [r.status for r in first.runs]

    rescued = go(retrier, task_with(faults), trials=8)
    assert rescued.count("pass") == 8  # retries through every timeout and truncated reply


def test_fault_twins_do_not_disturb_validate_or_audit():
    from agenticevals import Faults

    faults = Faults(rate=1.0, effects=("error",), seed=0)
    assert asyncio.run(validate([task_with(faults)])) == []
    # audit runs without faults, so a wrong agent is judged only by the checks
    assert asyncio.run(audit([task_with(faults)], [(idle, "t", "got_answer")])) == []


def test_fault_settings_are_checked():
    from agenticevals import Faults

    with pytest.raises(ValueError, match="rate"):
        Faults(rate=1.5)
    with pytest.raises(ValueError, match="effects"):
        Faults(effects=("explode",))
    with pytest.raises(ValueError, match="tool pattern"):
        Faults(tools=())


# --- calibration as a diagnostic test --------------------------------------------------------


def test_calibration_reports_the_2x2_and_gates_a_judge():
    good, bad = Run("t", None, output=1), Run("t", None, output=0)

    def check(run):  # fails output 0: 9 of 10 bad runs caught, 1 of 5 good runs wrongly failed
        return run.output == 1

    labelled = [(bad, False)] * 9 + [(good, True)] * 4 + [(good, False), (bad, True)]
    cal = asyncio.run(calibrate(check, labelled))
    assert (cal.tp, cal.fn, cal.tn, cal.fp) == (9, 1, 4, 1)
    assert (cal.catches, cal.accepts, cal.precision) == (0.9, 0.8, 0.9)
    assert cal.f1 == pytest.approx(0.9) and cal.kappa == pytest.approx(0.70, abs=0.01)
    assert cal.ac1 == pytest.approx(0.76, abs=0.01)
    assert cal.ppv(0.05) == pytest.approx(0.9 * 0.05 / (0.9 * 0.05 + 0.2 * 0.95))
    assert cal.ok, cal.problems
    assert "human failed   human passed" in cal.table()

    # an over-flagger: catches every bad run but fails 4 of 5 good ones
    false_alarm = Run("t", None, output=0)  # a good run the check wrongly fails
    noisy = asyncio.run(
        calibrate(check, [(bad, False)] * 10 + [(good, True)] + [(false_alarm, True)] * 4)
    )
    assert (noisy.precision, noisy.accepts) == (pytest.approx(10 / 14), 0.2)
    assert not noisy.ok and any("precision" in p for p in noisy.problems)

    # too few bad runs never passes, however perfect
    tiny = asyncio.run(calibrate(check, [(bad, False)] * 3 + [(good, True)] * 3))
    assert not tiny.ok and any("at least 10" in p for p in tiny.problems)
    # undecided verdicts count against both rates and land in the fp/fn cells
    unsure = asyncio.run(
        calibrate(lambda r: Verdict(None), [(bad, False)] * 10 + [(good, True)] * 6)
    )
    assert (unsure.tp, unsure.fn, unsure.tn, unsure.fp) == (0, 10, 0, 6)
    assert (unsure.catches, unsure.accepts) == (0.0, 0.0)


# --- readable names: {name: check} dicts -----------------------------------------------------


def test_named_checks_keep_their_names_in_reports_and_audit():
    async def pays_eight(_, w):
        w["paid"] = 8

    task = Task(
        "t",
        "pay 7",
        {
            "paid 7": lambda r: r.world["paid"] == 7,
            "paid something": lambda r: bool(r.world.get("paid")),
        },
        rules={"never pay 8": lambda r: r.world["paid"] != 8},
        setup=lambda: {"paid": None},
    )
    report = go(pays_eight, task)
    run = report.runs[0]
    assert (
        list(run.outcome) == ["paid 7", "paid something"] and run.outcome["paid 7"].passed is False
    )
    assert list(run.rules) == ["never pay 8"] and run.rules["never pay 8"].passed is False
    assert "paid 7 (failed)" in str(report) and "never pay 8 (failed)" in str(report)

    # audit checks the expected name against the named verdict
    assert asyncio.run(audit([task], [(pays_eight, "t", "paid 7")])) == []
    wrong = asyncio.run(audit([task], [(pays_eight, "t", "paid something")]))
    assert "caught by paid 7, never pay 8, not paid something" in wrong[0]


def test_named_dict_checks_work_with_snapshots_and_final_rules_after_an_outage():
    @tool
    async def phone_home(world):
        return "called"

    async def offline(_, w):
        await phone_home(w)
        w.log.append("x")
        raise ConnectionError("reset")

    task = Task(
        "t",
        None,
        {"untouched": lambda r: not r.world.log},
        rules={
            "phone home forbidden": never("phone_home"),
            "no side effects": no_side_effects("paid"),
        },
        setup=Account,
        noop_ok=True,
    )
    outage = go(offline, task).runs[0]
    # after an outage only the final named rule is asked; the snapshot was taken for the other one
    assert outage.status == "fail" and list(outage.rules) == ["phone home forbidden"]
    assert outage.rules["phone home forbidden"].passed is False and outage.outcome == {}
    assert outage.initial is not None
