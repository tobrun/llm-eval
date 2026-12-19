from dataclasses import replace
from datetime import date
from pathlib import Path

from test_history import ATTEMPT

from llm_eval import report
from llm_eval.core import Kind, Method, Model, Outcome, Scenario

OLD = Model("old", "Old", "w", "q", "lab", "x", "a|b", date(2025, 1, 1), "d")
NEW = replace(OLD, id="new", name="New", released=date(2026, 1, 1))
SCENARIO = Scenario("s1", "T", Kind.TEXT, Method.MANUAL, 1, "p", Path(), None, "d")


def results(model: str, *outcomes: Outcome) -> list[object]:
    return [
        replace(ATTEMPT, id=f"{model}{i}", model=model, outcome=o) for i, o in enumerate(outcomes)
    ]


def show(*attempts: object) -> str:
    rows = report.terminal([SCENARIO], [NEW, OLD], attempts)  # type: ignore[arg-type]
    return " ".join(rows.splitlines()[2].split())


P, F, X, W = Outcome.PASS, Outcome.FAIL, Outcome.INVALID, Outcome.PENDING


def test_three_passes_mean_solved_and_models_are_in_release_order() -> None:
    assert show() == "s1 text - - -"
    assert show(*results("old", P, P, F), *results("new", P, P, P)) == (
        "s1 text 2/3 3/3 New (2026-01-01)"
    )
    assert show(*results("new", P, P, P), *results("old", P, P, P)).endswith("Old (2025-01-01)")


def test_invalid_attempts_do_not_count() -> None:
    assert show(*results("old", X, X)) == "s1 text - - -"
    assert show(*results("old", X, P, P, P)) == "s1 text 3/3 - Old (2025-01-01)"


def test_waiting_attempts_are_listed() -> None:
    text = report.terminal([SCENARIO], [OLD], results("old", P, W))  # type: ignore[arg-type]
    assert "1/1 (1 waiting)" in text
    assert "wait for your verdict:\n  old1" in text


def test_markdown_escapes_cells_and_shows_versions() -> None:
    text = report.markdown([SCENARIO], [OLD], results("old", P))  # type: ignore[arg-type]
    assert "a\\|b | 2.6.4 |" in text
