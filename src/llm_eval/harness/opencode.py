"""Start OpenCode in an isolated home folder and read its events."""

import contextlib
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from llm_eval.core import Ending, EvalError, Evidence, Model, Run

OPENCODE_VERSION = "2.6.4"  # D-0026


def check_version() -> None:
    try:
        result = subprocess.run(["opencode", "--version"], capture_output=True, text=True)
    except FileNotFoundError as error:
        raise EvalError("opencode is not installed or not on PATH") from error
    words = result.stdout.split()
    found = words[-1].removeprefix("v") if words else "unknown"
    if found != OPENCODE_VERSION:
        raise EvalError(f"OpenCode {OPENCODE_VERSION} is necessary, but {found} is installed")


def run(
    prompt: str, workspace: Path | None, model: Model, base_url: str, limit_seconds: float
) -> Run:
    """Run one attempt. The caller must move or delete the returned folder."""
    # The system temp folder is outside the repository and the home folder. OpenCode therefore
    # finds no personal AGENTS.md, and the run folder gives no path to the checks (D-0017).
    folder = Path(tempfile.mkdtemp(prefix="attempt-")).resolve()
    home, work = folder / "home", folder / "workspace"
    if workspace is None:
        work.mkdir()
    else:
        shutil.copytree(workspace, work)
    config = home / ".config" / "opencode" / "opencode.json"
    config.parent.mkdir(parents=True)
    config.write_text(json.dumps(_config(model, base_url)), encoding="utf-8")
    (folder / "tmp").mkdir()
    # Only these values reach the model. The credentials of the user do not (D-0017).
    environment = {
        "PATH": os.environ.get("PATH", os.defpath),
        "HOME": str(home),
        "TMPDIR": str(folder / "tmp"),
        "LANG": "en_US.UTF-8",
        "TERM": "dumb",
    }
    subprocess.run(["git", "init", "-q"], cwd=work, env=environment, check=True)

    transcript, errors = folder / "transcript.jsonl", folder / "stderr.txt"
    command = ["opencode", "run", "--standalone", "--auto", "--format", "json"]
    command += ["--model", f"local/{model.served_name}", "--", prompt]
    started = time.monotonic()
    with transcript.open("wb") as out, errors.open("wb") as err:
        process = subprocess.Popen(
            command,
            cwd=work,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=out,
            stderr=err,
            start_new_session=True,
        )
        code: int | None = None
        try:
            code = process.wait(timeout=limit_seconds)
        except subprocess.TimeoutExpired:
            pass
        finally:
            _stop_group(process)
    seconds = time.monotonic() - started

    events = read_events(transcript)
    response = folder / "response.md"
    response.write_text(final_text(events), encoding="utf-8")
    tokens = [e["part"].get("tokens", {}) for e in events if e.get("type") == "step_finish"]
    shutil.rmtree(home, ignore_errors=True)
    shutil.rmtree(folder / "tmp", ignore_errors=True)
    return Run(
        folder=folder,
        evidence=Evidence(workspace=work, response=response, transcript=transcript),
        ending=classify(code, events),
        seconds=round(seconds, 1),
        input_tokens=sum(int(t.get("input", 0)) for t in tokens),
        output_tokens=sum(int(t.get("output", 0)) + int(t.get("reasoning", 0)) for t in tokens),
        opencode_version=OPENCODE_VERSION,
    )


def classify(code: int | None, events: list[dict[str, Any]]) -> Ending:
    """Separate a model failure from a server fault (D-0028). Code None means the time limit."""
    last = events[-1].get("type") if events else None
    if code is None:
        if last == "retry":
            return Ending.FAULT
        return Ending.COMPLETE if last == "background_wait" else Ending.TIME_LIMIT
    if code != 0 or last in (None, "error", "retry"):
        return Ending.FAULT
    return Ending.COMPLETE


def read_events(transcript: Path) -> list[dict[str, Any]]:
    """Read the events. A stopped process can leave an incomplete last line."""
    events = []
    for line in transcript.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def final_text(events: list[dict[str, Any]]) -> str:
    """Join the text parts of the last message that has text."""
    parts = [e["part"] for e in events if e.get("type") == "text"]
    last = parts[-1].get("messageID") if parts else None
    return "".join(p.get("text", "") for p in parts if p.get("messageID") == last).strip() + "\n"


def _config(model: Model, base_url: str) -> dict[str, Any]:
    name = f"local/{model.served_name}"
    return {
        "$schema": "https://opencode.ai/config.json",
        "autoupdate": False,
        "share": "disabled",
        "provider": {
            "local": {
                "npm": "@ai-sdk/openai-compatible",
                "name": "local",
                "options": {"baseURL": base_url},
                "models": {model.served_name: {}},
            }
        },
        "model": name,
        "small_model": name,
    }


def _stop_group(process: subprocess.Popen[bytes]) -> None:
    """Stop OpenCode and each background command that the model left behind."""
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(process.pid, signal.SIGKILL)
    process.wait()
