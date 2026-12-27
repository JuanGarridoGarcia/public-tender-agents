# public-tender-agents

A team of AI agents that reads Spanish public tenders and helps a company decide whether to bid.

A small company that wants to work for the public sector has to read long documents, check whether it meets the requirements, estimate the competition and choose a price, all before a deadline. This system will read the documents, look at how similar tenders ended, and prepare a report. Every fact taken from a document carries its page, and a person approves every report.

## Status

The project is being built, phase by phase. The agents have already been tried with 20 tenders that they had never seen, against two rivals: one agent alone, and the same agent spending as much as the team.

**The team is clearly better than the single agent, and it ties with the one that spends the same.**

| 20 new tenders, three readings of each | Single agent | Single agent, same budget as the team | Team |
|---|---|---|---|
| Tenders where nothing that leaves the company out is missed | 83 % | 90 % | 90 % |
| Serious risks that it sees | 57 % | 69 % | 73 % |
| Documents that have to be sent | 83 % | 88 % | 94 % |
| Warnings that are true | 90 % | 88 % | 90 % |
| Cost per tender | 0.012 $ | 0.023 $ | 0.023 $ |

The rules were written before opening the exam. How sure each figure is, what each better reading costs and the limitations are in the [protocol](docs/evaluation.md#12-the-exam). Which system stays is not decided yet. The rules for a tie were also written before (D-101).

| Phase | Content | Status |
|---|---|---|
| F0 | Problem, data audit and evaluation protocol | Done |
| F1 | Repository, tests, continuous integration and the paid model under control | Done |
| F2 | Data: tenders, awards and documents page by page | Done |
| F3 | Model of competition and price | Done |
| F4 | Evaluation and a single agent | Done |
| F5 | The team of agents, compared with the single agent on the same budget | In progress |
| F6 | The system on AWS, without servers | |
| F7 | Monitoring, and a trial with tenders not yet awarded | |
| F8 | Final documentation | |

## Documents

| Document | What it answers |
|---|---|
| [Problem](docs/problem.md) | Who uses it, what they receive and what it does not do |
| [Data audit](docs/data_audit.md) | What the public data contains and which defects it has |
| [Evaluation](docs/evaluation.md) | How it is judged, written before any agent existed, and the result of the exam |
| [Labelling guide](docs/labelling_guide.md) | How the correct answers are written and marked |
| [Technical document](docs/technical.md) | How it is built, and where each thing is |
| [Card of the price model](docs/model_card.md) | What it is for, how much it misses and when not to use it |
| [Decisions](docs/decisions.md) | What was chosen, what was discarded and why |
| [Errors](docs/errors.md) | What failed, why and what changed |
| [Tests](docs/tests.md) | Every test, what it protects and its history |

## Development

It needs [uv](https://docs.astral.sh/uv/) 0.13.13 and Docker.

```
make install   # create the environment and install the git hooks
make check     # everything a pull request must pass
```

## Authorship

Designed and directed by **Juan Garrido García**, and implemented with AI agents. He takes every design decision after weighing its alternatives, and he approves every test before it is written.

## Source of the data

Origen de los datos: Ministerio de Hacienda, Plataforma de Contratación del Sector Público. The files used so far go from January 2018 to November 2026 and were downloaded on 22 December 2026. The Ministry does not take part in this project or endorse it.
