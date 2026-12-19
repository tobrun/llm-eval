# Discovery

The record of the interview that preceded this project's foundation.
The interview was on 2026-12-19 with tobrun.
After round 5, tobrun accepted the remaining recommendations and asked for no more questions.
Those decisions have `Decided by: agent` in the ledger, and tobrun did not confirm a final summary.

## Product contract

`llm-eval` is a personal benchmark for local language models.
Each scenario is a real example that tobrun met, selected and written by hand.
The main question is: which known failures do new local models correct over time?

The first release validates scenarios, runs each model three times on each scenario through OpenCode, and gives a verdict.
A check script or tobrun gives the verdict.
The release keeps a permanent history, and it shows the progress in the terminal and in Markdown.

The project does not rank models for other people, generate scenarios, or run state-of-the-art models as a baseline.
It does not call a model API directly.
A model judge is planned, but it does not exist yet.

## Coverage

Every topic has exactly one disposition.

| Area | Topic | Status | Evidence |
|---|---|---|---|
| Product | Purpose and users | decided | D-0002 |
| Product | Scope and non-goals | decided | D-0002, D-0004, D-0006, D-0007 |
| Product | Success criteria | decided | D-0005, D-0028 |
| Product | Critical user journeys | decided | D-0005, D-0010, D-0012, and docs/features.md |
| Domain | Domain model and invariants | decided | D-0011, D-0012, D-0023, D-0028 |
| Domain | Data ownership and lifecycle | decided | D-0003, D-0008, D-0018, D-0029 |
| Domain | Ambiguous and edge-case behavior | decided | D-0028, D-0029, D-0030 |
| Interfaces | External systems and integrations | deferred | OpenCode and the model server are settled (D-0013, D-0026). The judge model is open (D-0019) - owner: tobrun, trigger: the first judge scenario |
| Interfaces | Public interface and compatibility | decided | D-0030, D-0034 |
| Interfaces | Trust boundaries and untrusted input | decided | D-0014, D-0016, D-0017, D-0018 |
| Architecture | Module responsibilities | decided | D-0021 |
| Architecture | Communication between modules | decided | D-0021, D-0022 |
| Architecture | State and concurrency | decided | D-0029 |
| Architecture | Failure modes and recovery | decided | D-0025, D-0028, D-0029 |
| Architecture | Configuration and environments | decided | D-0013, D-0023, D-0026 |
| Architecture | Hazardous capabilities | decided | D-0017, D-0033 |
| Quality | Performance and scale | decided | D-0011, D-0025, D-0029 |
| Quality | Security and privacy | decided | D-0016, D-0017, D-0018 |
| Quality | Accessibility and localization | decided | D-0034 |
| Quality | Observability | decided | D-0018, D-0029 |
| Delivery | Platforms and runtime | decided | D-0014, D-0020, D-0034 |
| Delivery | Build and distribution | decided | D-0031, D-0034 |
| Delivery | Release and rollback | decided | D-0034 |
| Delivery | Dependency policy | decided | D-0020 |
| People | Ownership and approval | decided | D-0032 |
| People | Agent authority limits | decided | D-0003, D-0032 |
| People | Constraints and deadlines | decided | D-0032 |
| Legacy | Existing debt and violations | not-applicable | Greenfield: no source code existed |
| Legacy | Migration and compatibility with current users | not-applicable | Greenfield: there were no users |

## Assumptions

- State-of-the-art models pass each scenario - if wrong: a defective scenario looks like a weak model.
- The user keeps the model entries correct - if wrong: results of different weights or settings mix.
- The fake OpenCode behaves like version 2.6.4 - if wrong: the checks pass, but real runs fail. `make live` finds this.
- A separate home folder keeps all personal settings out - if wrong: scores change with the personal setup. This was true for OpenCode 2.6.4.
- The model server handles one request at a time from this tool only - if wrong: other load changes the timing and can cause time limit failures.

## Risks and edge cases

| Risk or edge case | Handled by |
|---|---|
| A model deletes or reads private files, because there is no sandbox | Accepted in D-0017. The separate home folder and the clean environment reduce the risk |
| A model finds the checks in the repository on the same disk | Accepted in D-0017. The run folder contains no path to the repository |
| Future models train on the public scenarios | Accepted in D-0016. Look for a sudden pass of all scenarios by one model |
| A committed file contains an address, a path, or a name | D-0018, D-0023, and tests/test_history.py. Scenario content needs a human review |
| A defective check has no examples, and the failure stays hidden | Accepted in D-0009 |
| A defective Python check exits with 1 and looks like a model failure | D-0030. The file check.txt in the run folder shows the error |
| The model server stops during a run | D-0028. The attempt is invalid, and the run stops |
| The model server accepts a request and never answers | Open gap: it counts as a time limit failure. See docs/backlog.md |
| The model finishes but leaves a background server | D-0028 and tests/test_harness.py |
| The Mac stops during a run | D-0029. The next run continues with the missing attempts |
| OpenCode updates itself | D-0026. The tool refuses the new version |
| The run time grows with each scenario and model | D-0008 has the trigger. With ten times more scenarios, use `--scenario` or retire some |
| The manual verdicts become too much work | D-0015 and D-0019 permit a judge later |
| Three attempts give a lucky result | Accepted in D-0011 |
| Model output contains instructions for the judge | Must be settled together with the judge (D-0019) |

## Open questions

- Which model is the judge, and how does the project limit instructions in the model output? - owner: tobrun - due: the first judge scenario
- Which license does the public repository use? - owner: tobrun - due: before the first push
- Does the folder `runs/` need a backup? - owner: tobrun - due: the first result that cannot be made again
