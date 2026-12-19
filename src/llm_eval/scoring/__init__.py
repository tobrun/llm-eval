"""Give a verdict on the evidence of one attempt (D-0010)."""

import contextlib
import os
import signal
import subprocess
import tempfile
from pathlib import Path
from shutil import copytree

from llm_eval.core import EvalError, Evidence, Method, Outcome, Reason, Scenario

CHECK_LIMIT_SECONDS = 300.0


def require_ready(scenario: Scenario) -> None:
    """Refuse a judge scenario until a decision names the judge (D-0019)."""
    if scenario.method is Method.JUDGE:
        raise EvalError(f"{scenario.id}: no judge model is named yet; see D-0019")


def score(
    scenario: Scenario, evidence: Evidence, limit_seconds: float = CHECK_LIMIT_SECONDS
) -> tuple[Outcome, Reason]:
    require_ready(scenario)
    if scenario.method is Method.MANUAL:
        return Outcome.PENDING, Reason.MANUAL
    folder = evidence.response.parent
    environment = {
        "PATH": os.environ.get("PATH", os.defpath),
        "HOME": str(folder),
        "LANG": "en_US.UTF-8",
        "LLM_EVAL_RESPONSE": str(evidence.response),
        "LLM_EVAL_TRANSCRIPT": str(evidence.transcript),
    }
    with (folder / "check.txt").open("wb") as output:
        try:
            process = subprocess.Popen(
                [str((scenario.directory / "check").resolve())],
                cwd=evidence.workspace,
                env=environment,
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        except OSError:
            return Outcome.INVALID, Reason.CHECK_ERROR
        try:
            code = process.wait(timeout=limit_seconds)
        except subprocess.TimeoutExpired:
            # The check runs code from the model, so an endless check is a failure of the model.
            return Outcome.FAIL, Reason.CHECK_TIME_LIMIT
        finally:
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()
    if code in (0, 1):
        return (Outcome.PASS if code == 0 else Outcome.FAIL), Reason.CHECK
    return Outcome.INVALID, Reason.CHECK_ERROR


def prove_examples(scenario: Scenario) -> list[str]:
    """Run the check on the optional good and bad examples, and return the problems (D-0009)."""
    problems = []
    for name, expected in (("good", Outcome.PASS), ("bad", Outcome.FAIL)):
        example = scenario.directory / "examples" / name
        if scenario.method is not Method.SCRIPT or not example.is_dir():
            continue
        with tempfile.TemporaryDirectory(prefix="example-") as temporary:
            folder = Path(temporary).resolve()
            work = folder / "workspace"
            work.mkdir()
            for source in (scenario.workspace, example / "workspace"):
                if source is not None and source.is_dir():
                    copytree(source, work, dirs_exist_ok=True)
            evidence = Evidence(work, folder / "response.md", folder / "transcript.jsonl")
            for target in (evidence.response, evidence.transcript):
                source = example / target.name
                target.write_bytes(source.read_bytes() if source.is_file() else b"")
            outcome, reason = score(scenario, evidence)
        if outcome is not expected:
            problems.append(
                f"{scenario.id}: the check must give {expected} for the {name} example, "
                f"but it gave {outcome} ({reason})"
            )
    return problems
