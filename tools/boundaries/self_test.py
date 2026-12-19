"""Prove that the boundary checker rejects forbidden imports in fixtures and in the project."""

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = Path(__file__).resolve().parent / "fixtures"
COMMAND = ["make", "--no-print-directory", "boundaries"]
SKIP = shutil.ignore_patterns(".git", ".venv", "runs", "__pycache__", ".*_cache")


def check_fixtures() -> list[str]:
    problems = []
    cases = json.loads((FIXTURES / "cases.json").read_text("utf-8"))
    for case in cases:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "project"
            shutil.copytree(FIXTURES / "base", root)
            (root / case["path"]).write_text(case["source"], "utf-8")
            command = [sys.executable, str(Path(__file__).with_name("check.py")), "imports"]
            result = subprocess.run([*command, "--root", str(root)], capture_output=True, text=True)
        expected = case["expect"]
        if expected is None:
            correct = result.returncode == 0
        else:
            correct = result.returncode == 1 and f": {expected}: " in result.stderr
        if not correct:
            problems.append(f"{case['name']}: expected {expected}, got:\n{result.stderr}")
    print(f"fixtures: {len(cases)} cases")
    return problems


def check_real_command() -> list[str]:
    """Plant a forbidden import in a copy of the project, and run the command that CI runs."""
    problems = []
    with tempfile.TemporaryDirectory() as temporary:
        root = Path(temporary) / "project"
        shutil.copytree(ROOT, root, ignore=SKIP)
        planted = root / "src/llm_eval/harness/planted.py"
        planted.write_text("from llm_eval.scenarios import load_all\n", "utf-8")
        rejected = subprocess.run(COMMAND, cwd=root, capture_output=True, text=True)
        planted.unlink()
        accepted = subprocess.run(COMMAND, cwd=root, capture_output=True, text=True)
    if rejected.returncode == 0 or "BOUNDARY-001" not in rejected.stderr:
        problems.append(f"the planted import was not rejected:\n{rejected.stderr}")
    else:
        print("planted import rejected:")
        print("\n".join(x for x in rejected.stderr.splitlines() if not x.startswith("make")))
    if accepted.returncode != 0:
        problems.append(f"the clean copy was rejected:\n{accepted.stderr}")
    return problems


def main() -> int:
    problems = check_fixtures() + check_real_command()
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
