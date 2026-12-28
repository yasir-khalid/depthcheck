"""The docs stay in sync with the code: examples run, links resolve, lists are complete."""

import ast
import contextlib
import io
import re
from pathlib import Path

import agenticevals as ae

ROOT = Path(__file__).resolve().parent.parent

GUIDES = [
    "README.md",
    "AGENTS.md",
    "llms.txt",
    "cookbook/README.md",
    "evals/README.md",
    "evals/results/README.md",
    "docs/api.md",
    "docs/comparison.md",
]


def _python_block_after(path: str, marker: str) -> str:
    section = (ROOT / path).read_text().split(marker, 1)[1]
    return section.split("```python", 1)[1].split("```", 1)[0]


def test_the_three_quick_examples_run_as_written():
    for path, marker in (
        ("README.md", "## Quick start"),
        ("AGENTS.md", "## Minimal example"),
        ("docs/api.md", "## The whole eval in ten lines"),
    ):
        code = _python_block_after(path, marker)
        scope = {}
        with contextlib.redirect_stdout(io.StringIO()):
            exec(code, scope)  # noqa: S102 - our own documentation examples
        assert scope["report"].pass_rate == 1, f"{path}: the example should pass its own task"


def test_relative_markdown_links_resolve():
    files = [ROOT / g for g in GUIDES] + [
        ROOT / "docs" / "synthesis.md",
        ROOT / "docs" / "research.md",
    ]
    broken = []
    for md in files:
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", md.read_text()):
            if target.startswith(("http", "mailto:", "#")):
                continue
            path = (md.parent / target.split("#")[0]).resolve()
            if not path.exists():
                broken.append(f"{md.relative_to(ROOT)} -> {target}")
    assert broken == []


def test_every_public_name_is_in_the_api_reference_and_cookbook_is_listed():
    api = (ROOT / "docs" / "api.md").read_text()
    assert [n for n in ae.__all__ if n not in api] == []
    cookbook = (ROOT / "cookbook" / "README.md").read_text()
    scripts = sorted(p.name for p in (ROOT / "cookbook").glob("0*.py"))
    assert scripts and [s for s in scripts if s not in cookbook] == []
    # each cookbook names its own uv command in the module docstring
    for s in scripts:
        first = (ROOT / "cookbook" / s).read_text().split('"""', 2)[1]
        assert "uv run python cookbook/" in first or s in first, s


def test_every_live_suite_is_documented():
    tree = ast.parse((ROOT / "evals" / "run.py").read_text())
    systems = next(
        [k.value for k in node.value.keys]
        for node in tree.body
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "SYSTEMS"
    )
    readme = (ROOT / "evals" / "README.md").read_text()
    missing = [key for key in systems if f"`{key}`" not in readme]
    assert missing == []
    assert "evals/README.md" in (ROOT / "README.md").read_text()
    assert "evals/README.md" in (ROOT / "AGENTS.md").read_text()
