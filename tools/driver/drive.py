"""Run a named journey through the real command line, in a pseudo-terminal.

Usage: drive.py --list | --all | <journey> [--out DIR]
"""

import argparse
import json
import os
import pty
import subprocess
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[2]
PROGRAM = Path(sys.executable).with_name("llm-eval")
CHECK = '#!/bin/sh\n[ "$(cat answer.txt)" = 42 ]\n'


class Journey:
    """A clean project with the fake OpenCode, and a record of each step."""

    def __init__(self, out: Path, root: Path) -> None:
        self.out, self.root = out, root
        self.steps: list[dict[str, str]] = []
        (root / "scenarios").mkdir()
        (root / "models").mkdir()
        (root / "servers.local.toml").write_text('[lab]\nbase_url = "http://lab.test/v1"\n')
        for name, released in (("old", "2025-01-01"), ("new", "2026-01-01")):
            (root / f"models/{name}.toml").write_text(
                f'name = "{name.title()} Model"\nweights = "w"\nquantization = "q"\n'
                f'server = "lab"\nserved_name = "{name}"\nsettings = "s"\nreleased = {released}\n'
            )

    def scenario(self, name: str, prompt: str, verdict: str = "script") -> Path:
        folder = self.root / "scenarios" / name
        folder.mkdir()
        (folder / "scenario.toml").write_text(
            f'title = "Driver test"\nkind = "coding"\nverdict = "{verdict}"\n'
        )
        (folder / "prompt.md").write_text(prompt)
        if verdict == "script":
            (folder / "check").write_text(CHECK)
            (folder / "check").chmod(0o755)
        return folder

    def step(self, name: str, *arguments: str, expect: str, code: int = 0) -> None:
        if any(step["status"] == "failed" for step in self.steps):
            return
        found, text = run_in_terminal([str(PROGRAM), "--root", str(self.root), *arguments])
        capture = f"{len(self.steps) + 1:02d}-{name.replace(' ', '-')}.txt"
        (self.out / capture).write_text(f"$ llm-eval {' '.join(arguments)}\n{text}")
        passed = found == code and expect in text
        observed = (
            f"exit {found}, and the text {'contains' if expect in text else 'lacks'} {expect!r}"
        )
        self.steps.append(
            {
                "name": name,
                "status": "passed" if passed else "failed",
                "observed": observed,
                "capture": capture,
            }
        )


def run_in_terminal(command: list[str]) -> tuple[int, str]:
    path = f"{REPOSITORY / 'tests/fakes'}{os.pathsep}{os.environ['PATH']}"
    ours, theirs = pty.openpty()
    process = subprocess.Popen(
        command,
        stdin=subprocess.DEVNULL,
        stdout=theirs,
        stderr=theirs,
        env={**os.environ, "PATH": path},
    )
    os.close(theirs)
    chunks = []
    while True:
        try:
            chunk = os.read(ours, 4096)
        except OSError:  # Linux reports the end of a terminal as an error.
            break
        if not chunk:
            break
        chunks.append(chunk)
    os.close(ours)
    return process.wait(), b"".join(chunks).decode().replace("\r\n", "\n")


def validate_scenarios(j: Journey) -> None:
    folder = j.scenario("first", "FAKE:solve")
    j.step("accept a correct set", "validate", expect="valid: 1 scenarios, 2 models, 0 attempts")
    bad = folder / "examples/bad/workspace"
    bad.mkdir(parents=True)
    (bad / "answer.txt").write_text("42\n")
    j.step("reject a defective check", "validate", expect="must give fail for the bad", code=1)


def run_model(j: Journey) -> None:
    folder = j.scenario("first", "FAKE:solve")
    j.step("run three attempts", "run", "--model", "new", expect="new.first.3: pass (check")
    j.step("skip complete attempts", "run", "--model", "new", expect="3 attempts are complete")
    (folder / "prompt.md").write_text("changed")
    j.step("refuse a changed scenario", "run", "--model", "old", expect="must not change", code=1)


def give_verdict(j: Journey) -> None:
    j.scenario("picture", "FAKE:solve", "manual")
    j.step("run a manual scenario", "run", "--model", "new", expect="new.picture.1: pending")
    j.step("see the waiting attempts", "report", expect="wait for your verdict")
    for number in ("1", "2", "3"):
        attempt = f"new.picture.{number}"
        j.step(f"accept attempt {number}", "verdict", attempt, "pass", expect=f"{attempt}: pass")
    j.step("see the solved scenario", "report", expect="New Model (2026-01-01)")


def see_progress(j: Journey) -> None:
    j.scenario("first", "FAKE:solve")
    j.scenario("second", "FAKE:wrong")
    j.step("run the old model", "run", "--model", "old", expect="old.second.3: fail")
    j.step("run the new model", "run", "--model", "new", expect="new.second.3: fail")
    j.step("see who solved it first", "report", expect="Old Model (2025-01-01)")
    j.step("confirm the Markdown file", "report", "--check", expect="is current")


JOURNEYS: dict[str, Callable[[Journey], None]] = {
    "validate-scenarios": validate_scenarios,
    "run-model": run_model,
    "give-verdict": give_verdict,
    "see-progress": see_progress,
}


def drive(name: str, out: Path) -> bool:
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="journey-") as temporary:
        journey = Journey(out, Path(temporary).resolve())
        JOURNEYS[name](journey)
    passed = all(step["status"] == "passed" for step in journey.steps)
    result = {
        "journey": name,
        "status": "passed" if passed else "failed",
        "steps": journey.steps,
        "captures": [step["capture"] for step in journey.steps],
    }
    print(json.dumps(result, indent=2))
    return passed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journey", nargs="?", choices=JOURNEYS)
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--all", action="store_true")
    parser.add_argument("--out", type=Path)
    options = parser.parse_args()
    if options.list:
        print("\n".join(JOURNEYS))
        return 0
    names = list(JOURNEYS) if options.all else [options.journey]
    if names == [None]:
        parser.error("name a journey, or use --list or --all")
    with tempfile.TemporaryDirectory(prefix="captures-") as temporary:
        base = options.out or Path(temporary)
        results = [drive(name, base / name if options.all else base) for name in names]
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
