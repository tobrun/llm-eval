"""Read the public model entries and the private server addresses (D-0023)."""

import hashlib
import tomllib
from datetime import date
from pathlib import Path
from typing import Any

from llm_eval.core import EvalError, Model

TEXT_FIELDS = ("name", "weights", "quantization", "server", "served_name", "settings")
SERVERS_FILE = "servers.local.toml"


def load_models(root: Path) -> list[Model]:
    return [_load(path) for path in sorted((root / "models").glob("*.toml"))]


def load_model(root: Path, model_id: str) -> Model:
    for model in load_models(root):
        if model.id == model_id:
            return model
    raise EvalError(f"models/{model_id}.toml: file is missing")


def load_base_url(root: Path, model: Model) -> str:
    entry = _read(root / SERVERS_FILE).get(model.server)
    url = entry.get("base_url") if isinstance(entry, dict) else None
    if not isinstance(url, str) or not url:
        raise EvalError(f"{SERVERS_FILE}: add [{model.server}] with base_url")
    return url


def _load(path: Path) -> Model:
    data = _read(path)
    expected = {*TEXT_FIELDS, "released"}
    if data.keys() != expected:
        wrong = ", ".join(sorted(data.keys() ^ expected))
        raise EvalError(f"{path}: these fields are missing or unknown: {wrong}")
    for field in TEXT_FIELDS:
        if not isinstance(data[field], str) or not data[field].strip():
            raise EvalError(f"{path}: {field} must be text")
    released = data["released"]
    if type(released) is not date:
        raise EvalError(f"{path}: released must be a date, for example 2026-12-19")
    return Model(
        id=path.stem,
        released=released,
        digest=hashlib.sha256(path.read_bytes()).hexdigest(),
        **{field: data[field] for field in TEXT_FIELDS},
    )


def _read(path: Path) -> dict[str, Any]:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise EvalError(f"{path}: file is missing") from error
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise EvalError(f"{path}: cannot read the file: {error}") from error
