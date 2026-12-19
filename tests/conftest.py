"""Build disposable projects. The scenarios here test the tool and are not benchmark content."""

import os
from collections.abc import Callable
from pathlib import Path

import pytest

FAKES = Path(__file__).parent / "fakes"
CHECK = '#!/bin/sh\n[ "$(cat answer.txt 2>/dev/null)" = 42 ]\n'
MODEL = """name = "Test Model"
weights = "test/weights"
quantization = "none"
server = "lab"
served_name = "test-model"
settings = "default"
released = 2026-01-02
"""
AddScenario = Callable[..., Path]


@pytest.fixture
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("PATH", f"{FAKES}{os.pathsep}{os.environ['PATH']}")
    project = tmp_path / "project"
    for folder in ("scenarios", "models"):
        (project / folder).mkdir(parents=True)
    (project / "models/m1.toml").write_text(MODEL)
    (project / "servers.local.toml").write_text('[lab]\nbase_url = "http://private.test/v1"\n')
    return project


@pytest.fixture
def add(root: Path) -> AddScenario:
    def build(
        name: str = "s1",
        prompt: str = "FAKE:solve",
        verdict: str = "script",
        check: str | None = CHECK,
        extra: str = "",
    ) -> Path:
        folder = root / "scenarios" / name
        folder.mkdir()
        (folder / "scenario.toml").write_text(
            f'title = "Test"\nkind = "coding"\nverdict = "{verdict}"\n{extra}'
        )
        (folder / "prompt.md").write_text(prompt)
        if verdict == "script" and check is not None:
            (folder / "check").write_text(check)
            (folder / "check").chmod(0o755)
        return folder

    return build
