"""The public surface stays small, documented and consistent: the library is read by people and
LLMs, and both rely on every exported name explaining itself."""

import inspect
import tomllib
from pathlib import Path

import agenticevals as ae

ROOT = Path(__file__).resolve().parent.parent


def test_every_public_name_has_a_docstring_and_a_signature():
    assert len(ae.__all__) == len(set(ae.__all__))
    undocumented = [n for n in ae.__all__ if not (getattr(ae, n).__doc__ or "").strip()]
    assert undocumented == []
    for name in ("evaluate", "grade", "validate", "audit", "calibrate", "compare", "judge", "each"):
        assert "(" in str(inspect.signature(getattr(ae, name)))


def test_module_guide_runs_as_written():
    """The example in `help(agenticevals)` is executed so it cannot rot."""
    code = ae.__doc__.split("The whole workflow\n------------------\n")[1].split("\nWhat is what")[
        0
    ]
    code = "\n".join(line[4:] if line.startswith("    ") else line for line in code.splitlines())
    scope = {}
    exec(code, scope)  # noqa: S102 - our own documentation example
    assert scope["report"].pass_rate == 1 and list(scope["report"].runs[0].outcome) == [
        "order 7 refunded"
    ]


def test_version_and_typing_marker_match_the_package():
    meta = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert ae.__version__ == meta["version"]
    assert (ROOT / "src" / "agenticevals" / "py.typed").exists()


def test_guides_for_llms_exist_and_name_the_key_files():
    for file, needles in {
        "AGENTS.md": ["docs/api.md", "cookbook/README.md", "validate"],
        "llms.txt": ["AGENTS.md", "docs/api.md", "cookbook/08_judges.py"],
        "docs/api.md": ["Task(", "evaluate(", "each(", "no_side_effects", "calibrate(", "to_otel"],
    }.items():
        text = (ROOT / file).read_text()
        for needle in needles:
            assert needle in text, f"{file} should mention {needle}"


def test_the_command_line_prints_the_guide():
    import subprocess
    import sys

    done = subprocess.run(
        [sys.executable, "-m", "agenticevals"], capture_output=True, text=True, timeout=30
    )
    assert (
        done.returncode == 0 and "The whole workflow" in done.stdout and "evaluate(" in done.stdout
    )
