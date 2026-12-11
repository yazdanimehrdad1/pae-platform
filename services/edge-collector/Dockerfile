# syntax=docker/dockerfile:1
# Build context: services/edge-collector (never the monorepo root).
# The image a box runs (deploy/edge/): no API, no port; state in /data.

# ---------------------------------------------------------------------------
# Builder: install the locked runtime dependencies into a venv
# ---------------------------------------------------------------------------
FROM python:3.11-slim AS builder

# uv pinned to an exact version so image builds are reproducible.
COPY --from=ghcr.io/astral-sh/uv:0.11.15 /uv /bin/uv

ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev

# ---------------------------------------------------------------------------
# Runtime: slim, non-root, no build tooling, no tests
# ---------------------------------------------------------------------------
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    PYTHONPATH=/app/src \
    EDGE_DATA_DIR=/data \
    EDGE_TOKEN_FILE=/data/token

WORKDIR /app

RUN groupadd --system --gid 999 app && \
    useradd --system --uid 999 --gid app --home-dir /app --shell /usr/sbin/nologin app && \
    mkdir /data && chown app:app /data

COPY --from=builder /opt/venv /opt/venv
COPY src/ ./src/

USER app
VOLUME ["/data"]

# Healthy while the collect loop runs (it touches /data/heartbeat every round, and every 30 s while
# the box waits for its token).
HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
    CMD ["python", "-m", "edge_collector.healthcheck"]

CMD ["python", "-m", "edge_collector"]
