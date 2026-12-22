# Basic commands of the project. Run `make help` to list them.
# Every command uses the versions pinned in uv.lock.

.DEFAULT_GOAL := help
SHELL := /bin/bash
UV := uv run --frozen

.PHONY: help install lint format test check clean

help: ## List the available commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-10s %s\n", $$1, $$2}'

install: ## Create the environment from uv.lock and install the git hooks
	uv sync --frozen
	$(UV) pre-commit install

lint: ## Check style, format and types, and that uv.lock matches pyproject.toml
	uv lock --check
	$(UV) ruff check .
	$(UV) ruff format --check .
	$(UV) mypy

format: ## Fix what can be fixed automatically
	$(UV) ruff check --fix .
	$(UV) ruff format .

test: ## Run the tests
	$(UV) pytest

check: lint test ## Everything a pull request must pass

clean: ## Remove caches and build outputs
	rm -rf .mypy_cache .ruff_cache .pytest_cache .coverage .coverage.* coverage.xml htmlcov build dist
