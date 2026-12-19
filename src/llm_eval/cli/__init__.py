"""The command line. It connects the other modules and owns the run sequence (D-0021)."""

import argparse
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path

from llm_eval import harness, history, report, scenarios, scoring
from llm_eval.core import ATTEMPTS, Attempt, Ending, EvalError, Model, Outcome, Reason, Scenario

REPORT = Path("results/REPORT.md")


def main(arguments: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="llm-eval", description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(), help="the project folder")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("validate", help="check the scenarios, the models, and the history")
    run = commands.add_parser("run", help="run the missing attempts of one model")
    run.add_argument("--model", required=True, help="the name of a file in models/")
    run.add_argument("--scenario", help="run only this scenario")
    verdict = commands.add_parser("verdict", help="give your verdict on one attempt")
    verdict.add_argument("attempt")
    verdict.add_argument("outcome", choices=["pass", "fail"])
    show = commands.add_parser("report", help="show the progress and write the Markdown report")
    show.add_argument("--check", action="store_true", help="fail if the Markdown is out of date")
    options = parser.parse_args(arguments)
    root: Path = options.root.resolve()
    try:
        if options.command == "validate":
            _validate(root)
        elif options.command == "run":
            _run(root, options.model, options.scenario)
        elif options.command == "verdict":
            with history.lock(root):
                outcome = Outcome(options.outcome)
                history.add_verdict(root, options.attempt, outcome, date.today().isoformat())
            print(f"{options.attempt}: {outcome}")
        else:
            _report(root, options.check)
    except EvalError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


def _validate(root: Path) -> None:
    loaded, models = scenarios.load_all(root), harness.load_models(root)
    attempts = history.load(root)
    for model in models:
        for scenario in loaded:
            _require_unchanged(scenario, model, attempts)
    if problems := [p for scenario in loaded for p in scoring.prove_examples(scenario)]:
        raise EvalError("\n".join(problems))
    print(f"valid: {len(loaded)} scenarios, {len(models)} models, {len(attempts)} attempts")


def _run(root: Path, model_id: str, scenario_id: str | None) -> None:
    selected = [s for s in scenarios.load_all(root) if scenario_id in (None, s.id)]
    if not selected:
        raise EvalError(f"scenarios/{scenario_id or ''}: no scenario found")
    model = harness.load_model(root, model_id)
    base_url = harness.load_base_url(root, model)
    harness.check_version()
    with history.lock(root):
        attempts = history.load(root)
        for scenario in selected:  # Find each problem before the first attempt starts.
            scoring.require_ready(scenario)
            _require_unchanged(scenario, model, attempts)
        for scenario in selected:
            _run_scenario(root, scenario, model, base_url)


def _run_scenario(root: Path, scenario: Scenario, model: Model, base_url: str) -> None:
    while True:
        own = [a for a in history.load(root) if (a.scenario, a.model) == (scenario.id, model.id)]
        if sum(a.outcome is not Outcome.INVALID for a in own) >= ATTEMPTS:
            print(f"{scenario.id}: {ATTEMPTS} attempts are complete")
            return
        attempt_id = f"{model.id}.{scenario.id}.{len(own) + 1}"
        history.archive_path(root, attempt_id)
        result = harness.run(
            scenario.prompt, scenario.workspace, model, base_url, scenario.time_limit_seconds
        )
        if result.ending is Ending.FAULT:
            outcome, reason = Outcome.INVALID, Reason.HARNESS_FAULT
        elif result.ending is Ending.TIME_LIMIT:
            outcome, reason = Outcome.FAIL, Reason.TIME_LIMIT
        else:
            outcome, reason = scoring.score(scenario, result.evidence)
        history.add_attempt(
            root,
            Attempt(
                id=attempt_id,
                scenario=scenario.id,
                scenario_digest=scenario.digest,
                model=model.id,
                model_digest=model.digest,
                date=date.today().isoformat(),
                method=scenario.method,
                outcome=outcome,
                reason=reason,
                seconds=result.seconds,
                input_tokens=result.input_tokens,
                output_tokens=result.output_tokens,
                opencode_version=result.opencode_version,
            ),
        )
        folder = history.archive(root, attempt_id, result.folder)
        print(f"{attempt_id}: {outcome} ({reason}, {result.seconds} s)", flush=True)
        if outcome is Outcome.INVALID:
            raise EvalError(f"{attempt_id}: the attempt is invalid, see {folder}")


def _require_unchanged(scenario: Scenario, model: Model, attempts: Sequence[Attempt]) -> None:
    for attempt in attempts:
        if attempt.scenario == scenario.id and attempt.scenario_digest != scenario.digest:
            raise EvalError(
                f"scenarios/{scenario.id}: the scenario has results and must not change; "
                "restore it, or copy it to a new id (D-0012)"
            )
        if attempt.model == model.id and attempt.model_digest != model.digest:
            raise EvalError(
                f"models/{model.id}.toml: the entry has results and must not change; "
                "restore it, or make a new entry (D-0023)"
            )


def _report(root: Path, check: bool) -> None:
    data = scenarios.load_all(root), harness.load_models(root), history.load(root)
    text, path = report.markdown(*data), root / REPORT
    if check:
        if not path.is_file() or path.read_text(encoding="utf-8") != text:
            raise EvalError(f"{REPORT} is out of date; run llm-eval report")
        print(f"{REPORT} is current")
        return
    print(report.terminal(*data), end="")
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    print(f"\nwrote {REPORT}")
