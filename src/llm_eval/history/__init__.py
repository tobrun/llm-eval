"""Own the results. This is the only module that writes them, and it only appends (D-0029)."""

import fcntl
import json
import os
import shutil
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import asdict, fields, replace
from pathlib import Path
from typing import Any

from llm_eval.core import Attempt, EvalError, Method, Outcome, Reason

HISTORY = Path("results/history.jsonl")
RUNS = Path("runs")


def load(root: Path) -> list[Attempt]:
    path = root / HISTORY
    if not path.is_file():
        return []
    attempts: dict[str, Attempt] = {}
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        try:
            record = json.loads(line)
            kind = record.pop("type")
            if kind == "attempt":
                attempt = _parse(record)
                if attempt.id in attempts:
                    raise ValueError(f"{attempt.id} occurs two times")
                attempts[attempt.id] = attempt
            elif kind == "verdict":
                identifier = record["attempt"]
                outcome = Outcome(record["outcome"])
                attempts[identifier] = replace(attempts[identifier], outcome=outcome)
            else:
                raise ValueError(f"unknown type {kind}")
        except (ValueError, KeyError, TypeError, AttributeError) as error:
            raise EvalError(f"{path}:{number}: the record is not valid: {error!r}") from error
    return list(attempts.values())


def add_attempt(root: Path, attempt: Attempt) -> None:
    _append(root, {"type": "attempt", **asdict(attempt)})


def add_verdict(root: Path, attempt_id: str, outcome: Outcome, day: str) -> None:
    found = next((a for a in load(root) if a.id == attempt_id), None)
    if found is None:
        raise EvalError(f"{attempt_id}: no such attempt")
    if found.method is not Method.MANUAL or found.reason is not Reason.MANUAL:
        raise EvalError(f"{attempt_id}: this attempt does not accept a manual verdict")
    _append(root, {"type": "verdict", "attempt": attempt_id, "outcome": outcome, "date": day})


def archive_path(root: Path, attempt_id: str) -> Path:
    """Return the private folder for an attempt, and refuse to overwrite an earlier one."""
    path = root / RUNS / attempt_id
    if path.exists():
        raise EvalError(f"{path}: this folder is not in the history; move it, then run again")
    return path


def archive(root: Path, attempt_id: str, folder: Path) -> Path:
    target = archive_path(root, attempt_id)
    target.parent.mkdir(exist_ok=True)
    shutil.move(folder, target)
    return target


@contextmanager
def lock(root: Path) -> Iterator[None]:
    """Permit one run at a time, because parallel load changes the timing."""
    (root / RUNS).mkdir(exist_ok=True)
    with (root / RUNS / ".lock").open("w") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as error:
            raise EvalError("another run is active") from error
        yield


def _parse(record: dict[str, Any]) -> Attempt:
    if record.keys() != {field.name for field in fields(Attempt)}:
        raise ValueError("the fields do not match")
    record["method"] = Method(record["method"])
    record["outcome"] = Outcome(record["outcome"])
    record["reason"] = Reason(record["reason"])
    return Attempt(**record)


def _append(root: Path, record: dict[str, Any]) -> None:
    path = root / HISTORY
    path.parent.mkdir(exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
