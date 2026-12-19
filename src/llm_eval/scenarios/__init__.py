"""Load, validate, and hash the scenarios that the user writes."""

import hashlib
import os
import re
import tomllib
from pathlib import Path

from llm_eval.core import EvalError, Kind, Method, Scenario

DEFAULT_TIME_LIMIT_MINUTES = 15  # D-0025
ID = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
SETTINGS = {"title", "kind", "verdict", "time_limit_minutes"}


def load_all(root: Path) -> list[Scenario]:
    base = root / "scenarios"
    if not base.is_dir():
        raise EvalError(f"{base}: folder is missing")
    folders = sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith("."))
    return [load(folder) for folder in folders]


def load(folder: Path) -> Scenario:
    if not ID.fullmatch(folder.name):
        raise EvalError(f"{folder}: use lowercase letters, digits, and single dashes in the name")
    path = folder / "scenario.toml"
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        prompt = (folder / "prompt.md").read_text(encoding="utf-8").strip()
    except FileNotFoundError as error:
        raise EvalError(f"{error.filename}: file is missing") from error
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise EvalError(f"{folder}: cannot read the scenario: {error}") from error
    if unknown := sorted(data.keys() - SETTINGS):
        raise EvalError(f"{path}: unknown setting: {', '.join(unknown)}")
    title = data.get("title")
    if not isinstance(title, str) or not title.strip():
        raise EvalError(f"{path}: title is missing")
    if not prompt:
        raise EvalError(f"{folder / 'prompt.md'}: the prompt is empty")
    try:
        kind, method = Kind(data.get("kind", "")), Method(data.get("verdict", ""))
    except ValueError as error:
        kinds, methods = ", ".join(Kind), ", ".join(Method)
        raise EvalError(
            f"{path}: set kind to one of: {kinds}. Set verdict to one of: {methods}"
        ) from error
    minutes = data.get("time_limit_minutes", DEFAULT_TIME_LIMIT_MINUTES)
    if isinstance(minutes, bool) or not isinstance(minutes, int | float) or not 0 < minutes < 1e6:
        raise EvalError(f"{path}: time_limit_minutes must be a number above 0")
    check = folder / "check"
    if (method is Method.SCRIPT) != check.is_file():
        raise EvalError(f"{check}: a check file must exist only when verdict is script")
    if method is Method.SCRIPT and not os.access(check, os.X_OK):
        raise EvalError(f"{check}: the file must be executable; run chmod +x")
    workspace = folder / "workspace"
    return Scenario(
        id=folder.name,
        title=title.strip(),
        kind=kind,
        method=method,
        time_limit_seconds=float(minutes) * 60,
        prompt=prompt,
        directory=folder,
        workspace=workspace if workspace.is_dir() else None,
        digest=digest(folder),
    )


def digest(folder: Path) -> str:
    """Hash each path and its content, so that a rename is also a change.

    Examples prove the check but cannot change a result, so the user can add them later (D-0030).
    """
    result = hashlib.sha256()
    for path in sorted(folder.rglob("*")):
        parts = path.relative_to(folder).parts
        if parts[0] == "examples" or path.name == ".DS_Store" or "__pycache__" in parts:
            continue
        if path.is_symlink():
            raise EvalError(f"{path}: symbolic links are not permitted in a scenario")
        if path.is_file():
            for part in (path.relative_to(folder).as_posix().encode(), path.read_bytes()):
                result.update(len(part).to_bytes(8, "big") + part)
    return result.hexdigest()
