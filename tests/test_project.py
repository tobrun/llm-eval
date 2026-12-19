import tomllib
from pathlib import Path

ROOT = Path(__file__).parents[1]


def test_the_tool_has_no_runtime_dependencies() -> None:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    assert project["dependencies"] == []  # D-0020
