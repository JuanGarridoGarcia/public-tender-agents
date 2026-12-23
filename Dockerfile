# syntax=docker/dockerfile:1.7
# The image of the system, the same on every machine and on AWS Lambda (D-013).
# The builder installs the locked dependencies; only the finished environment is copied, so
# uv, caches and build tools never reach the final image.
# Base images are pinned by version and digest in FROM lines, where Dependabot reads them.

FROM astral/uv:0.13.13@sha256:b22461f453ec935bce4a4c3f81f6a0b108868936a28d19ba268187a561bb27af AS uv
FROM python:3.12.16-slim-trixie@sha256:d348349087e79cfc52b4a3eda389c62ff9cee8f71f01cafb9e0f4e3e7eb70c14 AS python-base

# ---------------------------------------------------------------- builder
FROM python-base AS builder
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_PROJECT_ENVIRONMENT=/opt/venv
WORKDIR /app
# Dependencies first: this layer is reused while pyproject.toml and uv.lock do not change.
# The optional "extra_ca" secret is for networks behind a proxy that inspects TLS. It is
# mounted only during this step and never stored.
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=bind,source=uv.lock,target=uv.lock \
    --mount=type=bind,source=pyproject.toml,target=pyproject.toml \
    --mount=type=secret,id=extra_ca \
    if [ -f /run/secrets/extra_ca ]; then export SSL_CERT_FILE=/run/secrets/extra_ca; fi; \
    uv sync --frozen --no-default-groups --no-install-project
# The project itself, as a regular package and not as an editable one.
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv \
    --mount=type=secret,id=extra_ca \
    if [ -f /run/secrets/extra_ca ]; then export SSL_CERT_FILE=/run/secrets/extra_ca; fi; \
    uv sync --frozen --no-default-groups --no-editable

# ---------------------------------------------------------------- the engine of CatBoost
# Only the part that predicts (D-040). It is updated by hand: Dependabot does not read this line.
FROM scratch AS engine
ADD --checksum=sha256:de32f8e147ee8f969599a00b7145e8561b943e916b0132b811037f8f71952a0e \
    https://github.com/catboost/catboost/releases/download/v1.2.10/libcatboostmodel-linux-x86_64-1.2.10.so \
    /libcatboostmodel.so

# ---------------------------------------------------------------- final image
FROM python-base AS runtime
LABEL org.opencontainers.image.source="https://github.com/JuanGarridoGarcia/public-tender-agents"
# pip came with the base image. Nothing here installs packages, and it has known faults.
RUN python -m pip uninstall --yes --quiet --root-user-action=ignore pip
RUN groupadd --system --gid 10001 app \
 && useradd --system --uid 10001 --gid app --no-create-home --shell /usr/sbin/nologin app
ENV PATH="/opt/venv/bin:${PATH}" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
COPY --from=builder /opt/venv /opt/venv
COPY --from=engine --chmod=555 /libcatboostmodel.so /opt/catboost/
WORKDIR /app
USER app
# Lambda starts this connector, which passes each request to the handler. Any other command
# is run with `docker run --entrypoint`.
ENTRYPOINT ["python", "-m", "awslambdaric"]
CMD ["tender_agents.lambda_handler.handler"]
