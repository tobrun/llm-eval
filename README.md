# llm-eval

A personal benchmark that shows the progress of local language models.
Each scenario is a real example that a local model failed, selected and written by hand.
Every model runs through [OpenCode](https://opencode.ai) with the same clean configuration.

The results are in [results/REPORT.md](results/REPORT.md).

## Before you start

- You need macOS, `uv`, `make`, `git`, and OpenCode 2.6.4.
- **Runs have no sandbox.** A model can read, change, or delete any file that your account can access.
- This repository is public. Remove private data from each scenario before you commit it.

## Add a model

Create `models/<id>.toml`. This file is public:

```toml
name = "Example 8B"
weights = "example/Example-8B-Instruct"
quantization = "Q4_K_M"
server = "home"
served_name = "example-8b"
settings = "temperature 0.6, context 32768"
released = 2026-01-31
```

`settings` is a note about the server settings.
The tool does not send these values.
`served_name` is the model name that the server reports.

Put the private address in `servers.local.toml`, which Git ignores:

```toml
[home]
base_url = "http://localhost:8000/v1"
```

The server must have an OpenAI-compatible interface.

## Add a scenario

Create a folder in `scenarios/`. Use lowercase letters, digits, and dashes in its name.

| File | Necessary | Purpose |
|---|---|---|
| `scenario.toml` | Yes | The settings below |
| `prompt.md` | Yes | The exact prompt |
| `workspace/` | No | The files that the model starts with |
| `check` | For `script` only | An executable file that gives the verdict |
| `examples/good/`, `examples/bad/` | No | Answers that the check must accept and reject |

```toml
title = "A short name for the failure"
kind = "coding"            # coding, agent, text, or visual
verdict = "script"         # script or manual (judge is not available yet)
time_limit_minutes = 15    # optional
```

The check starts in the changed workspace.
It exits with 0 for a pass and 1 for a failure.
Each other exit code makes the attempt invalid.
Two variables give it more evidence:

- `LLM_EVAL_RESPONSE` is a file with the final answer.
- `LLM_EVAL_TRANSCRIPT` is a file with the OpenCode events, one JSON object on each line.

An example folder can contain `workspace/`, `response.md`, and `transcript.jsonl`.

A scenario with results is frozen.
To correct it, copy it to a new id.

## Commands

```bash
uv run llm-eval validate                      # check the scenarios, models, and history
uv run llm-eval run --model <id>              # run the missing attempts, 3 for each scenario
uv run llm-eval run --model <id> --scenario <id>
uv run llm-eval verdict <attempt> pass        # or fail, for a manual scenario
uv run llm-eval report                        # show the progress and write results/REPORT.md
```

An interrupted run continues with the missing attempts.
Transcripts and output files stay in `runs/`, which Git ignores.
For a manual verdict, look at `runs/<attempt>/workspace/` and `runs/<attempt>/response.md`.

## Change the tool

Read [AGENTS.md](AGENTS.md) first.
`make verify` must pass.

`make live BASE_URL=http://localhost:8000/v1 SERVED_NAME=example-8b` runs one small scenario with the real OpenCode.
