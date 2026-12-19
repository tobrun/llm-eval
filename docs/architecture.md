# Architecture

`architecture.json` is the only list of modules and permitted dependencies.
This file explains the reasons.

## Modules

| Module | Why it exists | Decisions |
|---|---|---|
| `core` | Holds the shared types, so that the other modules do not need each other. | D-0021 |
| `scenarios` | Keeps the rules for human-written content in one place. | D-0021, D-0030 |
| `harness` | Gives each model the same isolation and the same OpenCode version. It also reads the model entries. | D-0022, D-0023, D-0026 |
| `scoring` | Gives the verdict after the model stops. | D-0010 |
| `history` | Protects the results, because nobody can make them again. | D-0018, D-0029 |
| `report` | Shows the progress without a risk for the results. | D-0024 |
| `cli` | Connects the modules and owns the run sequence. | D-0021 |

## The run sequence

1. `cli` loads the scenarios, the model entry, and the history, and it finds each problem before the first attempt.
2. `harness` copies the workspace to a new temporary folder, runs OpenCode, and stops all its processes.
3. `scoring` runs the check in the temporary folder.
4. `history` appends the result, and then it moves the folder to `runs/`.

## Authority and untrusted data

Model output is untrusted.
It enters in three places: the OpenCode events, the changed workspace, and the check, which can run code from the model.

Runs have no sandbox (D-0017).
The harness gives a run a separate home folder and five environment variables.
A model can still use an absolute path to reach any file of the user.

Private data can leave through committed files.
The history therefore holds only the fields of `core.Attempt`, and reasons are fixed codes.

## Boundaries

| Rule | Boundary | Decision |
|---|---|---|
| BOUNDARY-001 | `harness` does not import `scenarios` | D-0022 |
| BOUNDARY-002 | `scoring` does not import `harness` | D-0022 |
| BOUNDARY-003 | `harness` does not import `scoring` | D-0022 |
| BOUNDARY-004 | `report` does not import `harness` | D-0021 |
| BOUNDARY-005 | `report` does not import `history` | D-0021 |
| BOUNDARY-006 | `scoring` does not import `history` | D-0021 |
| INV-001 | Only `harness` and `scoring` start processes | D-0033 |
| INV-002 | No module uses dynamic imports | D-0033 |

Each other dependency that `architecture.json` does not list also fails, with the rule `BOUNDARY-DENY`.

## What the checker cannot see

- **Dynamic imports.** INV-002 bans the usual forms. A hidden form, such as `getattr(builtins, "ex" + "ec")`, is an accepted gap.
- **Processes that a library starts.** The tool has no runtime dependencies (D-0020), so only the standard library matters. An unusual route, such as `ctypes`, is an accepted gap.
- **Data that passes through `cli`.** The checker sees imports, not values. `harness.run` accepts no scenario, and a review must keep it that way.
- **File access.** No rule limits which module writes files. Review and the tests cover this.
- **Code outside `src/llm_eval`.** The tests and the tools can import each module directly.

## Change the architecture

Record the decision first, then change `architecture.json`, and then change the code.
