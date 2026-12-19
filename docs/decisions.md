# Decisions

The ledger of decisions made in this project by humans and agents.
Read the entries that touch your task before changing code.
Append a decision before the work that depends on it.

Rules:

- Entries are append-only. To change a decision, append a new one that supersedes it.
- `Depends on` lists the decisions this one assumes. When one of those changes, this one is reviewed.
- Run `python3 .orchestrate/scaffold.py impact D-000N` before changing a decision.
- Run `python3 .orchestrate/scaffold.py check` after editing this file.

Statuses: `proposed`, `accepted`, `needs-review`, `superseded`, `retired`.
`Decided by` starts with `human`, `agent`, or `inherited`.

## D-0001: Decisions are recorded in this ledger

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: none
- Supersedes: none
- Enforced by: `python3 .orchestrate/scaffold.py check` in the verify command

Context: Agents and humans both make choices in this project, and chat history does not survive.

Decision: Every choice that a future contributor could reasonably make differently is recorded here before the work that depends on it.
Decisions are linked through `Depends on` and `Supersedes`, and a changed decision triggers a review of everything that rests on it.

Consequences: Work that contradicts an accepted decision is reverted or preceded by a superseding entry.

Reconsider when: the ledger grows too large for one file to stay readable.

## D-0002: The product is a personal benchmark for local models

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: none
- Supersedes: none
- Enforced by: review of each change against docs/discovery.md

Context: Local models fail on real tasks that state-of-the-art models normally pass.
The user wants to see whether new local models fix those failures.

Decision: The project measures local large language models on real examples that the user met.
State-of-the-art models are the baseline, and they should normally pass every scenario.
The user is the only intended user.

Consequences: A scenario that a state-of-the-art model fails needs a review of the scenario.
When local models saturate the set, the user revises the scenarios.

Reconsider when: other people need to run the benchmark or compare published scores.

## D-0003: A human writes every scenario definition

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0002
- Supersedes: none
- Enforced by: review by tobrun of every change to a scenario definition

Context: The value of the set comes from real failures that the user met.
Definitions that a model generates would measure something else.

Decision: The user selects and writes each scenario definition by hand.
An agent never writes or rewrites the definition of a scenario.

Consequences: Agents build the tooling around the scenarios, not the scenarios.
Test data for the tooling must be clearly separate from the real scenarios.

Reconsider when: the user decides to accept generated scenarios.

## D-0004: OpenCode is the only harness

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0002
- Supersedes: none
- Enforced by: architecture.json rule BOUNDARY-002 and invariant INV-001

Context: The benchmark must run many different models through the same agent loop.
OpenCode makes it easy to change the model.

Decision: Every model, local or state-of-the-art, runs through OpenCode.
The project does not call a model API directly to run a scenario.

Consequences: A score describes a model together with one OpenCode version and configuration.
Scores from different OpenCode versions are not automatically comparable.

Reconsider when: OpenCode cannot run a model or a scenario type that the benchmark needs.

## D-0005: The main result is progress over time

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0002
- Supersedes: none
- Enforced by: the see-progress journey in `make verify`

Context: The user wants to see whether new local models fix known failures.

Decision: The main report shows, for each scenario, which models pass and when a local model first passed.
The project keeps a permanent history of results.

Consequences: Results must hold enough data to compare runs that are months apart.
A ranking of current models is secondary.

Reconsider when: the user mainly uses the benchmark to select a model.

## D-0006: State-of-the-art models are an assumed baseline

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0002
- Supersedes: none
- Enforced by: review by tobrun when a scenario is added

Context: A baseline run would find defective scenarios, but each run costs API money.

Decision: The project assumes that state-of-the-art models pass each scenario.
It does not run them as a gate or as part of a normal run.

Consequences: No result proves that a scenario can be passed.
A defective scenario can look the same as a model failure.

Reconsider when: every local model fails a scenario and the cause is not clear.

## D-0007: Scenarios cover four kinds of task

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0002, D-0003
- Supersedes: none
- Enforced by: tests/test_scenarios.py

Context: The real failures that the user met are not all of one type.

Decision: The first set covers coding in a repository, tool use and agent loops, questions with a text answer, and visual or creative output.

Consequences: A scenario can hold a prompt only, or a prompt with a workspace.
One scoring method cannot serve all four kinds.

Reconsider when: a real failure does not fit one of the four kinds.

## D-0008: A saturated scenario stays in the set

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0005
- Supersedes: none
- Enforced by: review by tobrun when a scenario is removed

Context: Local models will pass some scenarios reliably after some time.

Decision: A saturated scenario stays in the set for now.
The user can retire it later.

Consequences: The set and the run time grow.
The first release does not need a retirement function.

Reconsider when: the run time of saturated scenarios becomes a problem.

## D-0009: Good and bad examples for a check are optional

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0003, D-0006
- Supersedes: none
- Enforced by: tests/test_scoring.py

Context: A known-good and a known-bad example can prove that a check works without a model run.
The user does not want to supply both for every scenario.

Decision: A scenario can include known-good and known-bad examples.
When they exist, the tool proves that the check accepts the good one and rejects the bad one.
When they do not exist, the scenario is still valid.

Consequences: A defective check without examples can stay hidden.

Reconsider when: a defective check gives wrong results in the history.

## D-0010: A script, the user, or a model judge gives the verdict

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0007
- Supersedes: none
- Enforced by: tests/test_scenarios.py

Context: A test can score code, but it cannot score most visual output.

Decision: Each scenario states one verdict method: a check script, a manual verdict from the user, or a model judge.

Consequences: Verdicts from a model judge cost money and can change when the judge model changes.
Each verdict must record its method, and a model judge verdict must record the judge model.

Reconsider when: the judge and the user disagree often.

## D-0011: Each model makes three attempts on each scenario

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0005
- Supersedes: none
- Enforced by: tests/test_cli.py

Context: Local models give different results each time, and more attempts increase the run time.

Decision: A model makes three attempts on each scenario.

Consequences: The result separates always, sometimes, and never, but the pass rate is rough.

Reconsider when: three attempts often give a different result in a repeated run.

## D-0012: A scenario with results cannot change

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0005
- Supersedes: none
- Enforced by: tests/test_cli.py

Context: An edit to a prompt, a file, or a check makes earlier results incomparable.

Decision: When a scenario has recorded results, its content is frozen.
Each correction needs a new scenario with a new id.

Consequences: All results of one scenario id are comparable.
The tool must detect an edit to a frozen scenario and refuse to run it.

Reconsider when: small corrections create many almost equal scenarios.

## D-0013: OpenCode runs with a clean, fixed configuration

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0004, D-0005
- Supersedes: none
- Enforced by: tests/test_harness.py

Context: The personal OpenCode setup loads instructions, skills, and an MCP server that change often.
A test on 2026-12-19 with OpenCode 2.6.4 showed that a separate home directory loads none of them.

Decision: Each run uses a separate home directory and only the OpenCode configuration that the project supplies.
Personal instructions, skills, and MCP servers never reach a run.

Consequences: Scores describe the model in a plain setup, not the daily experience of the user.

Reconsider when: a real failure only occurs with a specific skill or MCP server.

## D-0014: Runs execute on the Mac in a temporary folder

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0004
- Supersedes: none
- Enforced by: tests/test_harness.py

Context: OpenCode must approve commands automatically in an unattended run.
A container isolates commands but adds setup and excludes macOS tools.

Decision: Each attempt runs directly on the Mac in a new temporary folder, not in a container.

Consequences: macOS tools are available to scenarios.
The temporary folder alone does not stop a command that leaves the folder.

Reconsider when: a run changes or reads data outside its folder.

## D-0015: One fixed judge model runs through OpenCode

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0004, D-0010
- Supersedes: none
- Enforced by: review until the judge configuration has an automated check

Context: A change of judge model can look like progress of the tested model.

Decision: The repository names one strong model as the judge for all judge scenarios.
The judge runs through OpenCode.
A change of judge model needs a new decision.

Consequences: Judge scenarios need access to a paid model.
Verdicts from different judge models are not comparable.

Reconsider when: the judge model is no longer available.

## D-0016: The repository is public

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0002
- Supersedes: none
- Enforced by: review by tobrun before each push

Context: Private scenarios stay out of training data and can hold private code.
The user prefers an open project.

Decision: The tool, the scenarios, and the committed results are public.

Consequences: The user must remove private data from each scenario.
Future models can train on the scenarios, and their scores can then be too high.
Private addresses, paths, and credentials must not enter committed files.

Reconsider when: a model appears to know a scenario from its training data.

## D-0017: Runs have no operating system sandbox

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0013, D-0014
- Supersedes: none
- Enforced by: tests/test_harness.py

Context: A test on 2026-12-19 showed that OpenCode works inside the macOS `sandbox-exec` tool.
The user does not want this extra layer.

Decision: A run has the file access of the user account.
The runner gives each run a separate home directory and an environment without the credentials of the user.

Consequences: A model can still read or delete any file that the account can reach through an absolute path.
A model can also find the scenario checks on the same disk, so the runner never puts a check or an example in the run folder before the model stops.

Reconsider when: a run changes or reads data outside its folder.

## D-0018: The public repository holds verdicts and metrics only

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0005, D-0016
- Supersedes: none
- Enforced by: tests/test_history.py

Context: A test transcript contained the Mac username.
Transcripts can also contain addresses and file content.

Decision: The repository holds the verdict, the time, the tokens, the model, and the versions of each attempt.
Transcripts and output files stay on the Mac in an ignored folder.

Consequences: A reader cannot inspect a failure from the repository alone.
The local folder has no backup unless the user makes one.

Reconsider when: readers need the transcripts to trust the results.

## D-0019: The judge model is named at first use

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0015
- Supersedes: none
- Enforced by: tests/test_cli.py

Context: The first scenarios can use scripts and manual verdicts.

Decision: No judge model is named now.
The tool refuses to run a judge scenario until a decision names the judge.

Consequences: No paid account is necessary for the first release.

Reconsider when: the first judge scenario is ready.

## D-0020: The tool uses Python with uv and no runtime dependencies

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0002
- Supersedes: none
- Enforced by: tests/test_project.py

Context: The tool starts processes, reads TOML and JSON, and writes text.
The Python standard library covers all of these.

Decision: The tool is written in Python and managed with uv.
It has no runtime dependencies.
Development uses pytest, ruff, and a strict type checker.

Consequences: Scenario checks can still be any executable script.
A new runtime dependency needs a new decision.

Reconsider when: the report needs rich interactive charts.

## D-0021: The tool has seven modules with one connecting module

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0010, D-0018, D-0020
- Supersedes: none
- Enforced by: architecture.json and the boundary checker

Context: Four task kinds, three verdict methods, and a permanent history need clear owners.
One simple script is better only for a very small set with script checks.

Decision: The modules are core, scenarios, harness, scoring, history, report, and cli.
Each module can import core.
Only cli can import the other modules, and it connects them with core types.

Consequences: A change that needs two modules to work together goes through cli.
The boundary checker rejects every other import between modules.

Reconsider when: cli collects logic that belongs to a module.

## D-0022: Only the harness module starts OpenCode

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0004, D-0013, D-0017, D-0021
- Supersedes: none
- Enforced by: architecture.json and the boundary checker

Context: One entry point keeps the isolation the same for each tested model and for the judge.

Decision: Only harness starts OpenCode.
The harness module receives a prompt and a folder, and it never imports scenarios.
The scoring module prepares a judge request, cli runs it through harness, and scoring reads the answer.

Consequences: The harness cannot put a check in the run folder, because it does not know the check.

Reconsider when: a scenario type needs more than a prompt and a folder.

## D-0023: A model entry identifies the tested model

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0005, D-0016
- Supersedes: none
- Enforced by: tests/test_harness.py and tests/test_cli.py

Context: A server name can stay the same while the weights, the quantization, or the settings change.

Decision: The user writes one entry for each model with the weights, the quantization, the server, the settings, and the release date.
A change to these details makes a new entry.

Consequences: Each result refers to one model entry.
Entries are public, so the server address stays in a local file that git ignores.

Reconsider when: the server can report all of these details.

## D-0024: The report appears in the terminal and as Markdown

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0005, D-0016, D-0021
- Supersedes: none
- Enforced by: the see-progress journey in `make verify`

Context: The user reads progress in the terminal, and public readers read it on GitHub.

Decision: The report module makes a terminal table and a generated Markdown file from the same data.

Consequences: Nobody edits the Markdown file by hand.

Reconsider when: the history is too large to read as a table.

## D-0025: An attempt has a time limit of 15 minutes

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0011
- Supersedes: none
- Enforced by: tests/test_scenarios.py and tests/test_harness.py

Context: Weak models can loop without end, and slow hardware also uses the time.

Decision: The tool stops an attempt after 15 minutes.
A scenario can set a different limit.

Consequences: A score includes a small effect of speed.

Reconsider when: useful attempts often reach the limit.

## D-0026: The project pins the OpenCode version

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0004, D-0005
- Supersedes: none
- Enforced by: tests/test_harness.py

Context: A new OpenCode version can change prompts and tools, and therefore the scores.

Decision: The harness module names one OpenCode version, which is 2.6.4 now.
The tool refuses to run with another version.
The report shows the version of each result.

Consequences: A change of the pin is a deliberate change to one constant.

Reconsider when: the installed version changes so often that the pin blocks normal work.

## D-0027: Checks use a fake OpenCode, and a live test is separate

- Status: accepted
- Date: 2026-12-19
- Decided by: human (tobrun)
- Depends on: D-0004, D-0020
- Supersedes: none
- Enforced by: make verify and make live

Context: GitHub cannot reach the home model server, and real model output changes each time.

Decision: The verify command uses a small fake program that replays OpenCode events.
A separate command runs one small scenario with the real OpenCode when the user wants it.

Consequences: A real OpenCode change is only visible in the live test.
Run the live test after each change of the pinned version.

Reconsider when: the fake hides a real defect more than one time.

## D-0028: Three passes mean solved, and faults do not count

- Status: accepted
- Date: 2026-12-19
- Decided by: agent (Claude, delegated by tobrun)
- Depends on: D-0011, D-0025
- Supersedes: none
- Enforced by: tests/test_harness.py and tests/test_report.py

Context: The tool must separate a weak model from a defective server.
A probe of OpenCode 2.6.4 showed `retry` events when the server is down.
It also showed a `background_wait` event when the model is finished but a background command still runs.

Decision: A model solves a scenario when all three attempts pass.
An attempt that reaches the time limit fails.
An attempt is invalid when OpenCode reports an error, or when the last event at the time limit is `retry`.
An attempt that waits only for a background command at the time limit is complete, and the verdict method scores it.
An invalid attempt does not count, and it stops the run.

Consequences: A server that accepts a request and never answers looks like a model failure.
A run against a server that is down uses the full time limit of one attempt.

Reconsider when: invalid attempts hide a model failure, such as a context overflow.

## D-0029: The history is one append-only file

- Status: accepted
- Date: 2026-12-19
- Decided by: agent (Claude, delegated by tobrun)
- Depends on: D-0005, D-0012, D-0018, D-0021
- Supersedes: none
- Enforced by: tests/test_history.py

Context: Results must stay readable for years and must survive an interrupted run.

Decision: The file results/history.jsonl holds one JSON record on each line.
Only the history module writes it, and it only appends.
A manual verdict is a new record, and the last verdict for an attempt applies.
Attempts run one at a time, and each result is saved immediately.
The next run continues with the missing attempts.
Each record stores the hash of the scenario and of the model entry, and a changed hash stops the run.

Consequences: No database is necessary, and Git shows each new result.

Reconsider when: the file becomes too large to load quickly.

## D-0030: A scenario is a folder

- Status: accepted
- Date: 2026-12-19
- Decided by: agent (Claude, delegated by tobrun)
- Depends on: D-0003, D-0007, D-0009, D-0010, D-0022
- Supersedes: none
- Enforced by: tests/test_scenarios.py and tests/test_scoring.py

Context: The user writes scenarios by hand, so the format must be easy to write.

Decision: Each scenario is a folder under scenarios/ with scenario.toml and prompt.md.
It can also hold a workspace folder, an executable check file, and an examples folder.
A check exits with 0 for a pass and 1 for a failure.
Each other exit code makes the attempt invalid.
The check can read the final answer and the transcript.
The tool rejects an unknown setting.
The examples folder is not part of the scenario hash, because it cannot change a result.

Consequences: A check can be written in any language.
An uncaught Python exception also exits with 1, so a defective Python check can look like a failure.

Reconsider when: a scenario needs more than one prompt.

## D-0031: One make command verifies the project

- Status: accepted
- Date: 2026-12-19
- Decided by: agent (Claude, delegated by tobrun)
- Depends on: D-0020, D-0027
- Supersedes: none
- Enforced by: make verify and .github/workflows/verify.yml

Context: Local checks and CI must give the same result.

Decision: `make verify` runs the boundary checker, the linter, the strict type checker, the tests, the journeys, and the scaffold check.
GitHub Actions runs the same command.

Consequences: The command needs make, uv, and Git.

Reconsider when: the command takes more than two minutes.

## D-0032: Agents build the tool, and tobrun owns the content

- Status: accepted
- Date: 2026-12-19
- Decided by: agent (Claude, delegated by tobrun)
- Depends on: D-0003, D-0015, D-0023
- Supersedes: none
- Enforced by: review by tobrun

Context: The value of the results depends on human content and on honest records.

Decision: The user owns the project and approves each change to the foundation.
Agents can change the tool, its tests, and its documents.
Agents must ask before they push, start a benchmark run, use a paid model, or change the judge or the pinned OpenCode version.
Agents never write scenario definitions or model entries, and they never edit the history by hand.
The project has no stated deadline or budget.

Consequences: Test data that agents write stays under tests/ and tools/.

Reconsider when: another person starts to maintain the project.

## D-0033: Two modules start processes, and imports are static

- Status: accepted
- Date: 2026-12-19
- Decided by: agent (Claude, delegated by tobrun)
- Depends on: D-0017, D-0021, D-0022
- Supersedes: none
- Enforced by: architecture.json invariants INV-001 and INV-002

Context: Runs have no sandbox, so each place that starts a process needs review.
The boundary checker cannot see dynamic imports.

Decision: Only harness and scoring start processes.
No module uses dynamic imports.
Changes to harness, scoring, history, and the CI workflow are risk surfaces and get a security review.

Consequences: The invariants check rejects other uses.

Reconsider when: a third module must start a process.

## D-0034: Users run the tool from a clone

- Status: accepted
- Date: 2026-12-19
- Decided by: agent (Claude, delegated by tobrun)
- Depends on: D-0002, D-0016, D-0020
- Supersedes: none
- Enforced by: review by tobrun

Context: The user is the only intended user, and the repository is public.

Decision: The tool runs from a clone with uv on macOS.
There is no package release and no compatibility promise for the command line.
The format of the history stays readable by later versions.
The tool and its documents are in English only.

Consequences: A rollback is a Git revert.

Reconsider when: other people ask for a released package.
