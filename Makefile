UV := uv run

.PHONY: setup data test lint results all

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

all: data test results
