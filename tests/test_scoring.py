from pathlib import Path

import pytest
from conftest import AddScenario

from llm_eval import scenarios, scoring
from llm_eval.core import Evidence, Outcome, Reason


def evidence(tmp_path: Path, answer: str = "42") -> Evidence:
    folder = tmp_path / "evidence"
    (folder / "workspace").mkdir(parents=True)
    (folder / "workspace/answer.txt").write_text(answer)
    (folder / "response.md").write_text("final answer\n")
    (folder / "transcript.jsonl").write_text('{"type": "text"}\n')
    return Evidence(folder / "workspace", folder / "response.md", folder / "transcript.jsonl")


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("exit 0", (Outcome.PASS, Reason.CHECK)),
        ("exit 1", (Outcome.FAIL, Reason.CHECK)),
        ("exit 2", (Outcome.INVALID, Reason.CHECK_ERROR)),
        ("kill -9 $$", (Outcome.INVALID, Reason.CHECK_ERROR)),
        ("sleep 60", (Outcome.FAIL, Reason.CHECK_TIME_LIMIT)),
        ('grep -q final "$LLM_EVAL_RESPONSE"', (Outcome.PASS, Reason.CHECK)),
        ('grep -q text "$LLM_EVAL_TRANSCRIPT"', (Outcome.PASS, Reason.CHECK)),
        ('[ -z "$SECRET_API_KEY" ]', (Outcome.PASS, Reason.CHECK)),
    ],
)
def test_check_gives_the_verdict(
    add: AddScenario,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    body: str,
    expected: tuple[Outcome, Reason],
) -> None:
    monkeypatch.setenv("SECRET_API_KEY", "secret")
    scenario = scenarios.load(add(check=f"#!/bin/sh\n{body}\n"))
    assert scoring.score(scenario, evidence(tmp_path), limit_seconds=2) == expected


def test_check_that_cannot_start_is_invalid(add: AddScenario, tmp_path: Path) -> None:
    scenario = scenarios.load(add(check="#!/no/such/program\n"))
    assert scoring.score(scenario, evidence(tmp_path))[0] is Outcome.INVALID


def test_manual_scenario_waits(add: AddScenario, tmp_path: Path) -> None:
    scenario = scenarios.load(add(verdict="manual"))
    assert scoring.score(scenario, evidence(tmp_path)) == (Outcome.PENDING, Reason.MANUAL)


def test_examples_are_optional_and_prove_the_check(add: AddScenario) -> None:
    folder = add()
    assert scoring.prove_examples(scenarios.load(folder)) == []
    for name, answer in (("good", "42"), ("bad", "41")):
        (folder / "examples" / name / "workspace").mkdir(parents=True)
        (folder / "examples" / name / "workspace/answer.txt").write_text(answer)
    assert scoring.prove_examples(scenarios.load(folder)) == []
    (folder / "check").write_text("#!/bin/sh\nexit 0\n")
    (problem,) = scoring.prove_examples(scenarios.load(folder))
    assert "must give fail for the bad example" in problem
