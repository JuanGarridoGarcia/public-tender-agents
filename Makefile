# Basic commands of the project. Run `make help` to list them.
# Every command uses the versions pinned in uv.lock.

.DEFAULT_GOAL := help
SHELL := /bin/bash
UV := uv run --frozen
IMAGE ?= tender-agents:local
# Extra flags for `docker build`, for example behind a proxy that inspects TLS:
#   --network host --build-arg https_proxy=... --secret id=extra_ca,src=/path/to/ca.pem
DOCKER_BUILD_FLAGS ?=
GITLEAKS := zricethezav/gitleaks:v8.30.0@sha256:691af3c7c5a48b16f187ce3446d5f194838f91238f27270ed36eef6359a574d9
export IMAGE DOCKER_BUILD_FLAGS

.PHONY: help install lint format test build test-image coverage secrets scan scan-report check eval ingest recount clean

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
	$(UV) zizmor --quiet --offline .github

format: ## Fix what can be fixed automatically
	$(UV) ruff check --fix .
	$(UV) ruff format .

# Each core of the machine takes tests, so a model that is trained in one of them uses only one.
test: ## Run the tests that do not need Docker
	OMP_NUM_THREADS=1 COVERAGE_FILE=.coverage.unit $(UV) pytest -m "not image" --numprocesses auto --dist worksteal --cov --cov-report=

build: ## Build the image
	docker build $(DOCKER_BUILD_FLAGS) -t $(IMAGE) .

test-image: build ## Build the image and test it
	COVERAGE_FILE=.coverage.image $(UV) pytest -m image --cov --cov-report=

coverage: ## The two minimums (D-016), after `make test` and `make test-image`
	$(UV) coverage combine --keep .coverage.unit .coverage.image
	$(UV) coverage report
	$(UV) coverage json -q
	$(UV) coverage xml -q
	$(UV) python -m ci.branches coverage.json 85
	$(UV) diff-cover coverage.xml --compare-branch=origin/main --fail-under=90

secrets: ## Look for secrets in the whole history
	docker run --rm -v "$(CURDIR):/repo:ro" $(GITLEAKS) git --redact --no-banner -c /repo/.gitleaks.toml /repo

scan: ## Known vulnerabilities in the image and in the packages (D-015)
	sh ci/scan.sh $(IMAGE)

scan-report: ## The same, showing also those without a fix
	sh ci/scan.sh $(IMAGE) report

check: lint test test-image coverage secrets scan ## Everything a pull request must pass

RUNS ?= $(error RUNS is missing, the folder with the reports of each system)
PDF ?= $(error PDF is missing, the folder with the documents of the tenders)

eval: ## Mark the reports of each system: make eval RUNS=folder PDF=folder
	$(UV) python -m evaluation.score $(RUNS) $(PDF)

# Which files `make ingest` and `make recount` use: state or regions.
DATASET ?= state
# The reason to load a month that the checks refuse (D-024).
ACCEPT ?=
MONTH ?= $(error MONTH is missing, such as MONTH=202611)

ingest: ## Download and load months of tenders: make ingest MONTH=202611
	$(UV) python -m tender_agents.ingest $(MONTH) --dataset $(DATASET) --accept "$(ACCEPT)"

recount: ## Compare a loaded month with its original: make recount MONTH=202611
	$(UV) python -m ci.recount data/originals/$(DATASET)/$(MONTH).zip data/store/$(DATASET)

clean: ## Remove caches and build outputs
	rm -rf .mypy_cache .ruff_cache .pytest_cache .coverage .coverage.* coverage.json coverage.xml htmlcov build dist
