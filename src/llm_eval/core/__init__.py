"""Shared types. Each other module can import this one, and it imports none of them."""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum
from pathlib import Path

ATTEMPTS = 3  # D-0011


class EvalError(Exception):
    """A problem that the user can correct. The command line shows the message."""


class Kind(StrEnum):
    CODING = "coding"
    AGENT = "agent"
    TEXT = "text"
    VISUAL = "visual"


class Method(StrEnum):
    SCRIPT = "script"
    MANUAL = "manual"
    JUDGE = "judge"


class Outcome(StrEnum):
    PASS = "pass"
    FAIL = "fail"
    INVALID = "invalid"
    PENDING = "pending"


class Reason(StrEnum):
    """Fixed codes only. Free text could bring private data into the public history (D-0018)."""

    CHECK = "check"
    CHECK_ERROR = "check-error"
    CHECK_TIME_LIMIT = "check-time-limit"
    TIME_LIMIT = "time-limit"
    HARNESS_FAULT = "harness-fault"
    MANUAL = "manual"


class Ending(StrEnum):
    COMPLETE = "complete"
    TIME_LIMIT = "time-limit"
    FAULT = "fault"


@dataclass(frozen=True)
class Scenario:
    id: str
    title: str
    kind: Kind
    method: Method
    time_limit_seconds: float
    prompt: str
    directory: Path
    workspace: Path | None
    digest: str


@dataclass(frozen=True)
class Model:
    id: str
    name: str
    weights: str
    quantization: str
    server: str
    served_name: str
    settings: str
    released: date
    digest: str


@dataclass(frozen=True)
class Evidence:
    """What a verdict can use: the changed workspace, the final answer, and the events."""

    workspace: Path
    response: Path
    transcript: Path


@dataclass(frozen=True)
class Run:
    folder: Path
    evidence: Evidence
    ending: Ending
    seconds: float
    input_tokens: int
    output_tokens: int
    opencode_version: str


@dataclass(frozen=True)
class Attempt:
    """One public result. Add a field only if it can never hold private data (D-0018)."""

    id: str
    scenario: str
    scenario_digest: str
    model: str
    model_digest: str
    date: str
    method: Method
    outcome: Outcome
    reason: Reason
    seconds: float
    input_tokens: int
    output_tokens: int
    opencode_version: str
