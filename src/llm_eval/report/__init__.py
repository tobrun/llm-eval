"""Turn the history into the progress view. This module only reads (D-0024)."""

from collections.abc import Sequence

from llm_eval.core import ATTEMPTS, Attempt, Model, Outcome, Scenario


def solved(attempts: Sequence[Attempt]) -> bool:
    return sum(a.outcome is Outcome.PASS for a in attempts) >= ATTEMPTS  # D-0028


def terminal(
    scenarios: Sequence[Scenario], models: Sequence[Model], attempts: Sequence[Attempt]
) -> str:
    rows = _rows(scenarios, models, attempts)
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    lines = [
        "  ".join(cell.ljust(w) for cell, w in zip(row, widths, strict=True)).rstrip()
        for row in rows
    ]
    lines.insert(1, "  ".join("-" * w for w in widths))
    waiting = [a.id for a in attempts if a.outcome is Outcome.PENDING]
    if waiting:
        lines += ["", "These attempts wait for your verdict:", *(f"  {i}" for i in waiting)]
    return "\n".join(lines) + "\n"


def markdown(
    scenarios: Sequence[Scenario], models: Sequence[Model], attempts: Sequence[Attempt]
) -> str:
    rows = _rows(scenarios, models, attempts)
    lines = [
        "# Progress",
        "",
        "`llm-eval report` generates this file. Do not edit it.",
        "",
        f"Each cell shows the passed attempts. A model solves a scenario with {ATTEMPTS} passes.",
        "Models are in the order of their release date.",
        "",
        *_table(rows),
        "",
        "## Models",
        "",
    ]
    details = [["Model", "Released", "Weights", "Quantization", "Settings", "OpenCode"]]
    for model in _ordered(models):
        versions = sorted({a.opencode_version for a in attempts if a.model == model.id})
        details.append(
            [
                model.name,
                model.released.isoformat(),
                model.weights,
                model.quantization,
                model.settings,
                ", ".join(versions) or "-",
            ]
        )
    return "\n".join([*lines, *_table(details)]) + "\n"


def _ordered(models: Sequence[Model]) -> list[Model]:
    return sorted(models, key=lambda m: (m.released, m.id))


def _rows(
    scenarios: Sequence[Scenario], models: Sequence[Model], attempts: Sequence[Attempt]
) -> list[list[str]]:
    ordered = _ordered(models)
    rows = [["Scenario", "Kind", *(m.name for m in ordered), "First solved by"]]
    for scenario in scenarios:
        cells, first = [], "-"
        for model in ordered:
            own = [a for a in attempts if (a.scenario, a.model) == (scenario.id, model.id)]
            cells.append(_cell(own))
            if first == "-" and solved(own):
                first = f"{model.name} ({model.released.isoformat()})"
        rows.append([scenario.id, scenario.kind, *cells, first])
    return rows


def _cell(attempts: Sequence[Attempt]) -> str:
    counted = [a for a in attempts if a.outcome is not Outcome.INVALID]
    if not counted:
        return "-"
    waiting = sum(a.outcome is Outcome.PENDING for a in counted)
    text = f"{sum(a.outcome is Outcome.PASS for a in counted)}/{len(counted) - waiting}"
    return f"{text} ({waiting} waiting)" if waiting else text


def _table(rows: Sequence[Sequence[str]]) -> list[str]:
    lines = ["| " + " | ".join(c.replace("|", "\\|") for c in row) + " |" for row in rows]
    lines.insert(1, "|" + "---|" * len(rows[0]))
    return lines
