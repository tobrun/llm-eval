import json
import shutil
import subprocess
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from llm_eval import harness
from llm_eval.core import Ending, EvalError, Model, Run
from llm_eval.harness.opencode import classify, read_events

MODEL = Model("m1", "Test", "w", "q", "lab", "test-model", "default", date(2026, 1, 2), "digest")


def start(prompt: str, workspace: Path | None = None, limit: float = 30) -> Run:
    return harness.run(prompt, workspace, MODEL, "http://private.test/v1", limit)


@pytest.mark.usefixtures("root")
def test_run_is_isolated_from_the_user(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("SECRET_API_KEY", "secret")
    source = tmp_path / "source"
    source.mkdir()
    (source / "a.txt").write_text("a")
    result = start("FAKE:inspect", source)
    seen = json.loads(result.evidence.response.read_text())
    # macOS adds __CF_USER_TEXT_ENCODING, and Python can add LC_CTYPE.
    added = {"__CF_USER_TEXT_ENCODING", "LC_CTYPE", "PWD", "SHLVL", "_"}
    assert seen["environment"].keys() - added == {"PATH", "HOME", "TMPDIR", "LANG", "TERM"}
    assert seen["environment"]["HOME"] == str(result.folder / "home")
    assert not result.folder.is_relative_to(Path.home())
    assert seen["config"].keys() == {
        "$schema", "autoupdate", "share", "provider", "model", "small_model",
    }  # fmt: skip
    assert seen["files"] == [".git", "a.txt"]
    assert list(source.iterdir()) == [source / "a.txt"]
    assert not (result.folder / "home").exists()
    shutil.rmtree(result.folder)


@pytest.mark.usefixtures("root")
def test_complete_run_gives_answer_and_tokens() -> None:
    result = start("FAKE:solve")
    assert result.ending is Ending.COMPLETE
    assert result.evidence.response.read_text() == "The answer is 42.\n"
    assert (result.input_tokens, result.output_tokens) == (100, 15)
    shutil.rmtree(result.folder)


@pytest.mark.usefixtures("root")
@pytest.mark.parametrize(
    ("prompt", "ending"),
    [
        ("FAKE:loop", Ending.TIME_LIMIT),
        ("FAKE:background", Ending.COMPLETE),
        ("FAKE:down", Ending.FAULT),
        ("FAKE:error", Ending.FAULT),
    ],
)
def test_endings(prompt: str, ending: Ending) -> None:
    result = start(prompt, limit=2)
    assert result.ending is ending
    assert subprocess.run(["pgrep", "-f", "sleep 97531"]).returncode == 1
    shutil.rmtree(result.folder)


def test_classify_without_events_is_a_fault() -> None:
    assert classify(0, []) is Ending.FAULT
    assert classify(0, [{"type": "step_finish"}]) is Ending.COMPLETE


def test_incomplete_last_event_is_ignored(tmp_path: Path) -> None:
    path = tmp_path / "t.jsonl"
    path.write_text('{"type": "text"}\n{"type": "st')
    assert read_events(path) == [{"type": "text"}]


def test_version_must_match(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    harness.check_version()
    monkeypatch.setattr("llm_eval.harness.opencode.OPENCODE_VERSION", "0.0.1")
    with pytest.raises(EvalError, match=r"0\.0\.1 is necessary, but 2\.6\.4"):
        harness.check_version()
    monkeypatch.setenv("PATH", str(root))
    with pytest.raises(EvalError, match="not installed"):
        harness.check_version()


def test_model_entries_are_strict(root: Path) -> None:
    model = harness.load_model(root, "m1")
    assert harness.load_base_url(root, model) == "http://private.test/v1"
    path = root / "models/m1.toml"
    text = path.read_text()
    defects: dict[str, Any] = {
        text.replace("quantization", "quant"): "missing or unknown",
        text.replace("2026-01-02", '"soon"'): "must be a date",
        text.replace('"none"', '" "'): "must be text",
    }
    for changed, message in defects.items():
        path.write_text(changed)
        with pytest.raises(EvalError, match=message):
            harness.load_models(root)
    path.write_text(text)
    (root / "servers.local.toml").write_text("")
    with pytest.raises(EvalError, match=r"add \[lab\]"):
        harness.load_base_url(root, model)
    with pytest.raises(EvalError, match="file is missing"):
        harness.load_model(root, "m2")
