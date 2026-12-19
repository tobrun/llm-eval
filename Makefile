.PHONY: verify boundaries boundaries-self-test invariants lint types test journeys scenarios format live

PYTHON := uv run --quiet python

# The single gate. CI runs the same command.
verify: boundaries boundaries-self-test invariants lint types test journeys scenarios
	python3 .orchestrate/scaffold.py check

boundaries:
	$(PYTHON) tools/boundaries/check.py imports

boundaries-self-test:
	$(PYTHON) tools/boundaries/self_test.py

invariants:
	$(PYTHON) tools/boundaries/check.py invariants

lint:
	uv run --quiet ruff format --check .
	uv run --quiet ruff check .

types:
	uv run --quiet mypy

test:
	uv run --quiet pytest

journeys:
	$(PYTHON) tools/driver/drive.py --all

# The real scenarios, models, and history, and the generated report.
scenarios:
	uv run --quiet llm-eval validate
	uv run --quiet llm-eval report --check

format:
	uv run --quiet ruff format .
	uv run --quiet ruff check --fix .

# One small scenario with the real OpenCode. Not part of verify (D-0027).
live:
	$(PYTHON) tools/live.py --base-url "$(BASE_URL)" --served-name "$(SERVED_NAME)"
