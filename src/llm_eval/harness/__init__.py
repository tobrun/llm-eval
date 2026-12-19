"""Run one prompt with one model through OpenCode. No other module starts OpenCode (D-0022)."""

from llm_eval.harness.models import load_base_url, load_model, load_models
from llm_eval.harness.opencode import OPENCODE_VERSION, check_version, run

__all__ = [
    "OPENCODE_VERSION",
    "check_version",
    "load_base_url",
    "load_model",
    "load_models",
    "run",
]
