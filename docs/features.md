# Features

The product as its user sees it: one row per thing a user can do, and the journey that exercises it.
Plans cite features by these names, and the product driver runs journeys by these names.

Run a journey with `uv run python tools/driver/drive.py <journey>`.
List the journeys with `uv run python tools/driver/drive.py --list`.
The journeys use the fake OpenCode in `tests/fakes/` (D-0027).

| Feature | Journey | What the user can do |
|---|---|---|
| Validate the scenarios | validate-scenarios | The user finds a defective scenario or check before a run. |
| Run a model | run-model | The user runs the missing attempts, and the tool protects earlier results. |
| Give a verdict | give-verdict | The user looks at an output and records a pass or a failure. |
| See the progress | see-progress | The user sees which models solve each scenario, and which model solved it first. |
