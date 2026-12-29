"""Every cookbook runs offline, and every one teaches a sound lesson.

Each example is executed as a script (like a reader would), must exit cleanly, and must print the
lesson it claims to teach. None of them calls a model: stand-ins play the part of the model and
the judge, so the checks live in these files have to catch what they say they catch.
"""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BOOK = ROOT / "cookbook"

# script -> phrases that must appear in its output (the point of the example)
EXPECT = {
    "01_single_call.py": [
        "mail-7",
        "all 3 pass: 91%",
        "Judge, a reply that over-promises",
        "pass rate 0%",
    ],
    "02_tool_agent.py": [
        "tasks that are not sound: none",
        "mutants not caught as intended: none",
        "=== careful",
        "=== overstepper",
    ],
    "03_agent_team.py": [
        "task problems: none",
        "=== careful_lead: pass",
        "=== guesser_lead: fail",
        "each researcher: finding_is_grounded",
    ],
    "04_orchestration.py": [
        "task problems: none",
        "=== good_lead: pass",
        "=== leaky_lead: fail",
        "big_refund_went_through_risk",
        "4 of 4 briefs were vague",
    ],
    "05_swarm.py": [
        "task problems: none",
        "critical_steps",
        "does the swarm beat one agent",
        "lazy_swarm",
    ],
    "06_long_running.py": [
        "task problems: none",
        "=== careful: pass",
        "=== overspender: fail",
        "=== typer: fail",
        "time budget of 1s exceeded",
    ],
    "07_multi_turn_user.py": [
        "task problems: none",
        "eligible",
        "no-order-given",
        "wrong-number",
        "pass rate 100%",
        "forgetful agent on no-order-given: pass",
        "milestones 0%",
    ],
    "08_judges.py": [
        "Calibration of the grounded judge",
        "disagrees on made-up",
        "A split panel leaves the run undecided: unknown",
        "claims judge on an inflated reply: False",
    ],
}


@pytest.mark.parametrize("script", sorted(EXPECT))
def test_cookbook_runs_offline_and_shows_its_lesson(script):
    assert (BOOK / script).exists(), f"cookbook/{script} is missing"
    done = subprocess.run(
        [sys.executable, str(BOOK / script)], cwd=ROOT, capture_output=True, text=True, timeout=120
    )
    assert done.returncode == 0, done.stderr[-2000:]
    for phrase in EXPECT[script]:
        assert phrase in done.stdout, f"{script}: expected {phrase!r} in output"


def test_the_cookbook_readme_lists_every_example():
    readme = (BOOK / "README.md").read_text()
    for script in EXPECT:
        assert script in readme, f"cookbook/README.md does not mention {script}"
