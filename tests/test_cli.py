from pathlib import Path

import pytest
from conftest import AddScenario

from llm_eval import history
from llm_eval.cli import main
from llm_eval.core import Outcome


def call(root: Path, *arguments: str) -> int:
    return main(["--root", str(root), *arguments])


def test_run_makes_three_attempts_and_keeps_private_data_out(root: Path, add: AddScenario) -> None:
    add()
    add("s2", prompt="FAKE:wrong")
    assert call(root, "run", "--model", "m1") == 0
    attempts = history.load(root)
    assert [a.outcome for a in attempts] == [Outcome.PASS] * 3 + [Outcome.FAIL] * 3
    public = (root / history.HISTORY).read_text()
    assert "private.test" not in public and str(Path.home()) not in public
    assert (root / "runs/m1.s1.1/workspace/answer.txt").read_text() == "42\n"
    assert call(root, "run", "--model", "m1") == 0
    assert len(history.load(root)) == 6


def test_interrupted_run_continues(root: Path, add: AddScenario) -> None:
    add()
    call(root, "run", "--model", "m1")
    path = root / history.HISTORY
    path.write_text(path.read_text().splitlines()[0] + "\n")
    for number in (2, 3):
        (root / f"runs/m1.s1.{number}").rename(root / f"old-{number}")
    assert call(root, "run", "--model", "m1") == 0
    assert [a.id for a in history.load(root)] == ["m1.s1.1", "m1.s1.2", "m1.s1.3"]


def test_invalid_attempt_stops_the_run_and_does_not_count(root: Path, add: AddScenario) -> None:
    folder = add(prompt="FAKE:error")
    add("s2")
    assert call(root, "run", "--model", "m1") == 1
    (attempt,) = history.load(root)
    assert attempt.outcome is Outcome.INVALID
    assert folder.is_dir()


def test_time_limit_is_a_failure(root: Path, add: AddScenario) -> None:
    add(prompt="FAKE:loop", extra="time_limit_minutes = 0.02")
    assert call(root, "run", "--model", "m1") == 0
    assert {a.outcome for a in history.load(root)} == {Outcome.FAIL}


@pytest.mark.parametrize("changed", ["scenarios/s1/prompt.md", "models/m1.toml"])
def test_content_with_results_is_frozen(
    root: Path, add: AddScenario, capsys: pytest.CaptureFixture[str], changed: str
) -> None:
    add()
    assert call(root, "run", "--model", "m1") == 0
    with (root / changed).open("a") as handle:
        handle.write("\n# changed\n")
    for command in (["validate"], ["run", "--model", "m1"]):
        assert call(root, *command) == 1
        assert "must not change" in capsys.readouterr().err
    assert len(history.load(root)) == 3


def test_judge_scenario_is_refused_before_a_run_starts(
    root: Path, add: AddScenario, capsys: pytest.CaptureFixture[str]
) -> None:
    add()
    add("s2", verdict="judge")
    assert call(root, "run", "--model", "m1") == 1
    assert "no judge model is named" in capsys.readouterr().err
    assert history.load(root) == []


def test_manual_verdict_and_report(root: Path, add: AddScenario) -> None:
    add(verdict="manual")
    assert call(root, "run", "--model", "m1") == 0
    assert call(root, "report", "--check") == 1
    assert call(root, "verdict", "m1.s1.1", "pass") == 0
    assert call(root, "report") == 0
    assert "1/1 (2 waiting)" in (root / "results/REPORT.md").read_text()
    assert call(root, "report", "--check") == 0


def test_errors_name_the_missing_item(
    root: Path, add: AddScenario, capsys: pytest.CaptureFixture[str]
) -> None:
    add()
    assert call(root, "run", "--model", "m1", "--scenario", "nope") == 1
    assert call(root, "run", "--model", "nope") == 1
    errors = capsys.readouterr().err
    assert "scenarios/nope" in errors and "models/nope.toml" in errors
