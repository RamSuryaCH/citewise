PY ?= python3.12
VENV := .venv
BIN := $(VENV)/bin

.PHONY: install test lint format run run-mock eval eval-ollama clean

install:
	$(PY) -m venv $(VENV)
	$(BIN)/pip install -U pip
	$(BIN)/pip install -e ".[dev]"

test:
	$(BIN)/pytest -q

lint:
	$(BIN)/ruff check .
	$(BIN)/ruff format --check .

format:
	$(BIN)/ruff format .
	$(BIN)/ruff check --fix .

run:
	$(BIN)/citewise serve

run-mock:
	CITEWISE_EMBEDDER=mock CITEWISE_GENERATOR=mock $(BIN)/citewise serve

eval:
	$(BIN)/python eval/run_eval.py --embedder mock

eval-ollama:
	$(BIN)/python eval/run_eval.py --embedder ollama

clean:
	rm -rf data .pytest_cache .ruff_cache
