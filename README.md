# public-tender-agents

A team of AI agents that reads Spanish public tenders and helps a company decide whether to bid.

The project is being built. What it does and for whom is in [docs/problem.md](docs/problem.md), and how it will be judged is in [docs/evaluation.md](docs/evaluation.md).

## Development

It needs [uv](https://docs.astral.sh/uv/) 0.13.13 and Docker.

```
make install   # create the environment and install the git hooks
make check     # everything a pull request must pass
```

Source of the data: Ministerio de Hacienda. The Ministry does not take part in this project or endorse it.
