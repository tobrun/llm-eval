from pathlib import Path

import pytest
from conftest import AddScenario

from llm_eval import scenarios
from llm_eval.core import EvalError, Kind, Method


def test_loads_a_complete_scenario(add: AddScenario) -> None:
    folder = add(extra="time_limit_minutes = 0.5")
    (folder / "workspace").mkdir()
    loaded = scenarios.load(folder)
    assert (loaded.id, loaded.kind, loaded.method) == ("s1", Kind.CODING, Method.SCRIPT)
    assert loaded.time_limit_seconds == 30
    assert loaded.workspace == folder / "workspace"


def test_default_time_limit_is_15_minutes(add: AddScenario) -> None:
    assert scenarios.load(add()).time_limit_seconds == 900


@pytest.mark.parametrize("kind", ["coding", "agent", "text", "visual"])
def test_accepts_each_kind(add: AddScenario, kind: str) -> None:
    folder = add()
    path = folder / "scenario.toml"
    path.write_text(path.read_text().replace("coding", kind))
    assert scenarios.load(folder).kind == kind


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ('title = "T"\nkind = "coding"\nverdict = "script"\ntimeout = 3', "unknown setting"),
        ('kind = "coding"\nverdict = "script"', "title is missing"),
        ('title = "T"\nkind = "poem"\nverdict = "script"', "set kind"),
        ('title = "T"\nkind = "text"\nverdict = "guess"', "set kind"),
        ('title = "T"\nkind = "text"\nverdict = "manual"', "only when verdict is script"),
        ('title = "T"\nkind = "text"\nverdict = "script"\ntime_limit_minutes = 0', "above 0"),
        ('title = "T"\nkind = "text"\nverdict = "script"\ntime_limit_minutes = nan', "above 0"),
        ("title = ", "cannot read"),
    ],
)
def test_rejects_bad_settings(add: AddScenario, settings: str, message: str) -> None:
    folder = add()
    (folder / "scenario.toml").write_text(settings)
    with pytest.raises(EvalError, match=message):
        scenarios.load(folder)


def test_rejects_missing_and_defective_files(add: AddScenario) -> None:
    with pytest.raises(EvalError, match="prompt is empty"):
        scenarios.load(add("empty", prompt=" \n"))
    with pytest.raises(EvalError, match="only when verdict is script"):
        scenarios.load(add("no-check", check=None))
    folder = add("not-executable")
    (folder / "check").chmod(0o644)
    with pytest.raises(EvalError, match="executable"):
        scenarios.load(folder)
    with pytest.raises(EvalError, match="lowercase"):
        scenarios.load(add("Bad_Name"))
    folder = add("linked")
    (folder / "link").symlink_to(Path("/etc/hosts"))
    with pytest.raises(EvalError, match="symbolic"):
        scenarios.load(folder)


def test_hash_sees_each_change_except_examples(add: AddScenario) -> None:
    folder = add()
    first = scenarios.digest(folder)
    (folder / "examples/good").mkdir(parents=True)
    (folder / "examples/good/response.md").write_text("x")
    (folder / ".DS_Store").write_text("x")
    assert scenarios.digest(folder) == first
    (folder / "workspace").mkdir()
    (folder / "workspace/a").write_text("x")
    second = scenarios.digest(folder)
    (folder / "workspace/a").rename(folder / "workspace/b")
    assert len({first, second, scenarios.digest(folder)}) == 3
