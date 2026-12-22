# Technical document

How the system is built and where each thing is. The reasons are in [decisions.md](decisions.md), and each section links to the ones it depends on. This page describes what exists today. What is only planned says so.

## 1. The whole picture

| Piece | What it does | State |
|---|---|---|
| Data audit | Measures what the public data contains | Done, in `audit/` |
| Evaluation protocol | Sets the rules before there is anything to judge | Written in [evaluation.md](evaluation.md) |
| PDF reader | Gives the text of a document page by page | Provisional, in `src/tender_agents/pdf.py` |
| Image | Carries the system, the same on every machine and on AWS Lambda | Works, without real work inside |
| Client of the paid model | Calls Qwen with a limit of money | Works, and its accounts match the invoice |
| Data store | Tenders as they were known on each date | Planned, phase F2 |
| Model of competition and price | Estimates a single bid and the winning discount | Planned, phase F3 |
| Agents | Read the documents and write the report | Planned, phases F4 and F5 |
| Cloud | Runs the system on AWS without servers | Planned, phase F6 |

## 2. Where each thing is

| Folder | Content |
|---|---|
| `src/tender_agents/` | The system. The only code that enters the image |
| `ci/` | Small programs that only continuous integration needs |
| `tests/repository/` | Tests that do not need Docker |
| `tests/client/` | Tests of the client of the model, with an imitation of OpenRouter |
| `tests/image/` | Tests that build the image and use it |
| `tests/fixtures/` | The one real document of the repository, with its source (D-014), and the real answers of the model about it |
| `audit/`, `evaluation/` | The analysis of phase F0 and the measurement of the cost. They are not part of the system |
| `docs/` | These documents |

## 3. Working on it

`make help` lists every command. The usual ones are `make install` once, `make format` while writing and `make check` before a pull request.

- **Environment.** uv creates it from `uv.lock`, with Python 3.12. Everybody gets the same versions. The version of uv is fixed too, in `pyproject.toml` and in the `Dockerfile`, and both change together (E-009).
- **Style and types.** ruff and mypy, in strict mode for the system. The analysis of phase F0 is only formatted.
- **Before each commit.** The git hooks check style, types, large files and secrets.

## 4. What a pull request must pass

Three jobs run in parallel, and each one stops after 5 minutes. The rules of main ask for the three, for a branch that is up to date with main, and for a pull request. Nobody can skip them.

| Job | What it checks | The same on your machine |
|---|---|---|
| `quality` | Style, types, the lock file, the workflows, and secrets in the whole history | `make lint secrets` |
| `tests` | All the tests, with and without Docker, and the two minimums of coverage (D-016) | `make test test-image coverage` |
| `security` | Known vulnerabilities in the image and in every package (D-015) | `make build scan` |

Every Monday another run looks for new vulnerabilities in main. Dependabot proposes updates once a week, when they are at least 7 days old.

## 5. The image

It starts from the official slim Python image (D-013) and is built in two stages, so the tools that build it are not inside. It runs without privileges and does not need to write on the disk. `.dockerignore` lets in only the code (E-007).

AWS Lambda starts `tender_agents.lambda_handler.handler`, which today only answers with its version. Any other command runs like this:

```
docker run --rm --entrypoint python -v "$PWD/document.pdf:/document.pdf:ro" \
  tender-agents:local -m tender_agents.pdf /document.pdf
```

## 6. Keys and money

- No key is written in the repository, in the image or in a log. The scanner knows the format of the OpenRouter keys (E-006).
- No test can call the paid model, on any machine (E-008). Continuous integration has no key.
- What does spend goes through one door, which is the next section.

## 7. Calling the model

| File of `src/tender_agents/` | What it does |
|---|---|
| `model.toml` | The model, the provider, the prices and the limits. Changing them does not touch the code |
| `settings.py` | Reads that file |
| `model.py` | The only code that calls the model. It waits, repeats and uses the backup as decided in D-018 |
| `budget.py` | The accounts of a round, in a file. It refuses a call that may not fit (D-019) |
| `recordings.py` | Saves answers and repeats them without paying |

What happens in each call:

1. The most it can cost is computed. A token takes at least one byte, so the size of the question is a safe maximum.
2. That amount is written in the accounts, or the call is refused.
3. The call leaves with a fixed provider, a maximum price and a maximum length.
4. The real cost replaces the maximum in the accounts. If the program dies before, the maximum stays.

The accounts also keep the provider, the rate and the tokens of each call. They are a file on the disk, so phase F6 has to find them another place in AWS Lambda.

## 8. Private data

The public records name the winner of each contract, who can be a person. No tax number of a person is published in this repository, and a test looks for them in every file (T1.3).
