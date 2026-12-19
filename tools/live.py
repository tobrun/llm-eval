"""Run one small scenario with the real OpenCode and a real server (D-0027)."""

import argparse
import json
import tempfile
from pathlib import Path

from llm_eval import harness, history
from llm_eval.cli import main as llm_eval
from llm_eval.core import Outcome

PROMPT = "Create the file answer.txt. It must contain only the number 42."
CHECK = '#!/bin/sh\n[ "$(tr -d "[:space:]" < answer.txt)" = 42 ]\n'


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--served-name", required=True)
    options = parser.parse_args()
    if not options.base_url or not options.served_name:
        parser.error("set BASE_URL and SERVED_NAME")
    with tempfile.TemporaryDirectory(prefix="live-") as temporary:
        root = Path(temporary).resolve()
        folder = root / "scenarios/live"
        folder.mkdir(parents=True)
        (root / "models").mkdir()
        (root / "servers.local.toml").write_text(
            f"[live]\nbase_url = {json.dumps(options.base_url)}\n"
        )
        (root / "models/live.toml").write_text(
            'name = "Live"\nweights = "-"\nquantization = "-"\nserver = "live"\nsettings = "-"\n'
            f"served_name = {json.dumps(options.served_name)}\nreleased = 2026-01-01\n"
        )
        (folder / "scenario.toml").write_text(
            'title = "Live"\nkind = "coding"\nverdict = "script"\ntime_limit_minutes = 3\n'
        )
        (folder / "prompt.md").write_text(PROMPT)
        (folder / "check").write_text(CHECK)
        (folder / "check").chmod(0o755)
        code = llm_eval(["--root", str(root), "run", "--model", "live"])
        attempts = history.load(root)
    print(f"OpenCode {harness.OPENCODE_VERSION}: {[str(a.outcome) for a in attempts]}")
    tokens = all(a.input_tokens > 0 and a.output_tokens > 0 for a in attempts)
    return 0 if code == 0 and tokens and all(a.outcome is Outcome.PASS for a in attempts) else 1


if __name__ == "__main__":
    raise SystemExit(main())
