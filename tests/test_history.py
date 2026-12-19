import json
from dataclasses import fields, replace
from pathlib import Path

import pytest

from llm_eval import history
from llm_eval.core import Attempt, EvalError, Method, Outcome, Reason

ATTEMPT = Attempt(
    "m1.s1.1", "s1", "d1", "m1", "d2", "2026-01-02", Method.MANUAL, Outcome.PENDING,
    Reason.MANUAL, 1.5, 100, 15, "2.6.4",
)  # fmt: skip


def test_only_permitted_fields_become_public() -> None:
    """Add a field here only if it can never hold a path, an address, or model output (D-0018)."""
    assert {field.name for field in fields(Attempt)} == {
        "id", "scenario", "scenario_digest", "model", "model_digest", "date", "method",
        "outcome", "reason", "seconds", "input_tokens", "output_tokens", "opencode_version",
    }  # fmt: skip


def test_results_are_appended_and_the_last_verdict_applies(tmp_path: Path) -> None:
    assert history.load(tmp_path) == []
    history.add_attempt(tmp_path, ATTEMPT)
    assert history.load(tmp_path) == [ATTEMPT]
    before = (tmp_path / history.HISTORY).read_text()
    history.add_verdict(tmp_path, ATTEMPT.id, Outcome.PASS, "2026-01-03")
    history.add_verdict(tmp_path, ATTEMPT.id, Outcome.FAIL, "2026-01-04")
    assert (tmp_path / history.HISTORY).read_text().startswith(before)
    assert history.load(tmp_path) == [replace(ATTEMPT, outcome=Outcome.FAIL)]


def test_verdict_needs_a_manual_attempt(tmp_path: Path) -> None:
    with pytest.raises(EvalError, match="no such attempt"):
        history.add_verdict(tmp_path, "x", Outcome.PASS, "2026-01-03")
    for attempt in (
        replace(ATTEMPT, id="a", method=Method.SCRIPT, reason=Reason.CHECK),
        replace(ATTEMPT, id="b", outcome=Outcome.INVALID, reason=Reason.HARNESS_FAULT),
    ):
        history.add_attempt(tmp_path, attempt)
        with pytest.raises(EvalError, match="does not accept"):
            history.add_verdict(tmp_path, attempt.id, Outcome.PASS, "2026-01-03")


@pytest.mark.parametrize(
    "line",
    [
        "{",
        "[]",
        "{}",
        '{"type": "other"}',
        '{"type": "verdict", "attempt": "x", "outcome": "pass"}',
    ],
)
def test_defective_record_names_its_line(tmp_path: Path, line: str) -> None:
    history.add_attempt(tmp_path, ATTEMPT)
    with (tmp_path / history.HISTORY).open("a") as handle:
        handle.write(line + "\n")
    with pytest.raises(EvalError, match=r"history\.jsonl:2"):
        history.load(tmp_path)


def test_duplicate_attempt_is_rejected(tmp_path: Path) -> None:
    history.add_attempt(tmp_path, ATTEMPT)
    history.add_attempt(tmp_path, ATTEMPT)
    with pytest.raises(EvalError, match="two times"):
        history.load(tmp_path)


def test_one_run_at_a_time(tmp_path: Path) -> None:
    with history.lock(tmp_path), pytest.raises(EvalError, match="active"), history.lock(tmp_path):
        pass


def test_record_is_one_json_line(tmp_path: Path) -> None:
    history.add_attempt(tmp_path, ATTEMPT)
    (line,) = (tmp_path / history.HISTORY).read_text().splitlines()
    assert json.loads(line)["outcome"] == "pending"
