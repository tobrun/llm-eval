# Verification plan

Every technique in the verification catalog has exactly one disposition here.
`adopted` means it runs now: state the command or mechanism.
`planned` means it is wanted and not built: state the trigger that makes it due.
`not-applicable` means it cannot apply to this project: state the reason.

The verify command is `make verify`.
It runs every adopted pre-production technique that is fast enough to block a change, and CI runs it on every change.

Check this file with `python3 .orchestrate/scaffold.py check`.

| Phase | Technique | Status | Evidence |
|---|---|---|---|
| Pre-production | Unit tests | adopted | `make test` |
| Pre-production | Functional tests | adopted | `make test`, in tests/test_cli.py |
| Pre-production | Component tests | adopted | `make test`, one test file for each module |
| Pre-production | Fuzz tests | planned | When a real OpenCode transcript breaks the event reader |
| Pre-production | Property based tests | not-applicable | The rules are small and have few cases, so example tests cover them |
| Pre-production | Formal verification | not-applicable | There is no concurrent protocol, because attempts run one at a time |
| Pre-production | Static analysis | adopted | `make boundaries boundaries-self-test invariants types` |
| Pre-production | Mutation tests | planned | When a defect passes the tests |
| Pre-production | Coverage tests | planned | When the tool has more than about 2000 lines |
| Pre-production | Benchmark tests | not-applicable | The model uses almost all of the run time, not the tool |
| Pre-production | Contract tests | adopted | `make live` confirms that the real OpenCode agrees with the fake. Run it after each change of the pinned version. It is not in `make verify`, because it needs a model server |
| Pre-production | Lint tests | adopted | `make lint` |
| Pre-production | Acceptance tests | adopted | `make journeys` |
| Pre-production | Regression tests | planned | With the first corrected defect |
| Pre-production | Smoke tests | adopted | `make journeys` starts the installed program |
| Pre-production | Usability tests | not-applicable | The owner is the only intended user and uses the tool directly |
| Pre-production | UI/UX tests | not-applicable | The output is plain text, and the journeys check it |
| Pre-production | Penetration tests | not-applicable | There is no network service. D-0017 accepts that a run can reach the files of the user |
| Pre-production | Threat modeling | adopted | The risk table in docs/discovery.md and the risk list in architecture.json |
| Pre-production | Performance tests | not-applicable | There is no performance target for the tool |
| Deploy | Integration tests | adopted | `make live` uses the real OpenCode and the real server, on request |
| Deploy | Tap compare | not-applicable | There is no deployed service and there are no remote users |
| Deploy | Load tests | not-applicable | There is no deployed service and there are no remote users |
| Deploy | Shadowing | not-applicable | There is no deployed service and there are no remote users |
| Deploy | Config tests | adopted | `make scenarios` validates the real scenarios, models, and history |
| Deploy | Soak tests | not-applicable | There is no deployed service and there are no remote users |
| Release | Canarying | not-applicable | There is no deployed service and there are no remote users |
| Release | Monitoring | not-applicable | There is no deployed service and there are no remote users |
| Release | Traffic shaping | not-applicable | There is no deployed service and there are no remote users |
| Release | Feature flagging | not-applicable | There is no deployed service and there are no remote users |
| Release | Exception tracking | not-applicable | There is no deployed service and there are no remote users |
| Post-release | Teeing | not-applicable | There is no deployed service and there are no remote users |
| Post-release | Profiling | not-applicable | There is no deployed service and there are no remote users |
| Post-release | Logs/events | adopted | Each attempt keeps its transcript in runs/ |
| Post-release | Chaos testing | not-applicable | There is no deployed service and there are no remote users |
| Post-release | Monitoring | not-applicable | There is no deployed service and there are no remote users |
| Post-release | A/B tests | not-applicable | There is no deployed service and there are no remote users |
| Post-release | Tracing | not-applicable | There is no deployed service and there are no remote users |
| Post-release | Dynamic exploration | not-applicable | There is no deployed service and there are no remote users |
| Post-release | Real user monitoring | not-applicable | There is no deployed service and there are no remote users |
| Post-release | Auditing | adopted | The append-only file results/history.jsonl, in Git |
| Post-release | Oncall experience | not-applicable | There is no deployed service and there are no remote users |
