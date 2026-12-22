# Basic commands of the project. Run `make help` to list them.
# Every command uses the versions pinned in uv.lock.

.DEFAULT_GOAL := help
SHELL := /bin/bash
UV := uv run --frozen
IMAGE ?= tender-agents:local
# Extra flags for `docker build`, for example behind a proxy that inspects TLS:
#   --network host --build-arg https_proxy=... --secret id=extra_ca,src=/path/to/ca.pem
DOCKER_BUILD_FLAGS ?=
export IMAGE DOCKER_BUILD_FLAGS

.PHONY: help install lint format test build test-image check clean

help: ## List the available commands
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  %-12s %s\n", $$1, $$2}'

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

test: ## Run the tests that do not need Docker
	$(UV) pytest -m "not image"

build: ## Build the image
	docker build $(DOCKER_BUILD_FLAGS) -t $(IMAGE) .

test-image: build ## Build the image and test it
	$(UV) pytest -m image

check: lint test test-image ## Everything a pull request must pass

clean: ## Remove caches and build outputs
	rm -rf .mypy_cache .ruff_cache .pytest_cache .coverage .coverage.* coverage.xml htmlcov build dist
