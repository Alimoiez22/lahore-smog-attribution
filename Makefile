UV := uv run

.PHONY: setup data test lint results posthoc all

## setup: install the locked environment
setup:
	uv sync

## data: download weather and fires, load PM2.5 export, write data/manifest.json
data:
	$(UV) python -m smog.cli data

## test: lint, type-check and run the test suite
test: lint
	$(UV) pytest

lint:
	$(UV) ruff check .
	$(UV) ruff format --check .
	$(UV) mypy

## results: build features, fit models, write tables and figures to experiments/results/
results:
	$(UV) python -m smog.cli results

## posthoc: checks added after the first results (D13-D16); needs `make results` first
posthoc:
	$(UV) python -m smog.cli posthoc

all: data test results posthoc
