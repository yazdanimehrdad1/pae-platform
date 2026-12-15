# Modbus TCP FastAPI Microservice

A FastAPI-based REST API service for communicating with Modbus TCP servers using pymodbus.

## Features

- **GET /api/healthz**: Liveness check (no I/O; the Docker HEALTHCHECK and production health checks hit it). `/api/readyz` checks postgres, redis and that the scheduler is running
- Robust error handling with proper HTTP status codes
- Environment variable configuration
- Clean connection management (no socket leaks)
- **Distributed Scheduler**: APScheduler with Redis-based leader election so only one instance polls, even with several replicas

## Scheduler and Redis

APScheduler runs the jobs (Modbus polling, alarm evaluation, profile virtual points, reports)
inside the API process (`src/scheduler/engine.py`). Redis is used for leader election and
live-stream sessions only; the rest of the API doesn't need it.

**Leader election** (`src/scheduler/locks.py`)
- Only the replica holding the leader lock runs jobs. The key is
  `scheduler:<CACHE_KEY_PREFIX>:leader`: scoped per environment, so environments sharing a
  Redis don't compete for one leader.
- A replica's name is `POD_NAME`, else its host name (the container id under Docker).
- The lock is taken with `SET NX EX` (`SCHEDULER_LEADER_LOCK_TTL`, 30 s) and renewed by a
  heartbeat every `SCHEDULER_HEARTBEAT_INTERVAL` (10 s). Renew and release are atomic Redis
  scripts that act only if this replica still holds the lock, so a replica never extends or
  deletes another replica's lock.
- There is no per-job lock: only the leader runs jobs, and each job is added with
  `max_instances=1`, so a run still going at the next tick makes APScheduler skip that tick.
- A new replica (e.g. after a redeploy) may wait up to one lock TTL for the previous holder's
  lock to expire before it leads.

**When Redis is down**
- The Redis client fails fast: `REDIS_RETRIES` (default 1) retries with exponential backoff
  capped at `REDIS_RETRY_BACKOFF_CAP_S` (0.5 s), instead of redis-py's default of 10 retries
  (about 30 s per call). Under Docker a call to a stopped Redis fails in about 2.6 s per
  attempt (the name lookup), so about 5 s with the default.
- Startup does one Redis check and carries on: the API serves without Redis.
- If Redis is down at startup, the scheduler doesn't give up: it retries in the background,
  first after `SCHEDULER_LEADER_RETRY_INTERVAL` (5 s), doubling up to 60 s, and starts as soon
  as Redis answers.
- `/api/readyz` returns 503 with `checks.redis` and/or `checks.scheduler` false until then
  (`SCHEDULER_ENABLED=false` counts as ready). The cloud stack uses `/api/readyz` as the
  container health check, so a scheduler that can't start shows as unhealthy instead of
  polling being silently off.
- A leader that loses Redis stops leading; the heartbeat takes the lock again once Redis is
  back.

**Modbus reads** are planned per poll cycle as one **lane per endpoint** (host:port), across
all cloud-mode sites, and each lane is read over **one connection** (SEL RTACs refuse parallel
sessions). Lanes run in parallel on a dedicated thread pool (`MODBUS_POLL_WORKERS` lanes at
once, default 4), never on the event loop, so a slow or dead device can't stall the API.
- An aggregator device is read at its site's cloud link, else `AGGREGATOR_MODBUS_HOST/PORT`,
  with `MODBUS_TIMEOUT_S`; a direct device at its own address with its own `timeout`.
- A refused connection fails the lane for the cycle; a failed read fails only its block, and
  the lane goes on. Nothing is retried within a cycle: the next cycle is the retry.
- A read starts only if it can time out before the next cycle
  (`POLL_INTERVAL_SECONDS` − `MODBUS_LANE_DEADLINE_MARGIN_S`); a device whose read failed is
  read last in its lane next cycle.
- An endpoint that fails to connect `MODBUS_DEAD_ENDPOINT_FAILURES` cycles in a row is tried
  every `MODBUS_DEAD_ENDPOINT_BACKOFF_CYCLES` cycles until it connects.
- Every connection (lanes, `/health_modbus_client`, `/healthz/site/...` probes) holds a slot of
  `MODBUS_SESSIONS_PER_ENDPOINT` (default 1) for its host:port; a probe that can't get one in
  time reports the endpoint busy.

## Installation

This service lives in the `pae-platform` monorepo at `services/backend-ot`. Dependencies are
managed with **uv** and pinned in `uv.lock`; Make is the only entry point (on Windows too — the
Makefile runs its recipes in Git for Windows' sh). From the repo root:

```bash
make -C services/backend-ot install     # uv sync → services/backend-ot/.venv (incl. dev tools)
make -C services/backend-ot help        # every target
```

## Configuration

Settings are pydantic-settings fields in `src/config.py`, read from environment variables and
from `services/backend-ot/.env` (anchored to the service directory, so it loads the same way
from any working directory). Start from the template: `cp .env.example .env`.

- **Containers don't need a `.env`:** `compose.yaml` supplies dev defaults, and sets every
  container-network value (postgres/redis hostnames, internal ports, the Modbus target) in
  `environment:`, which wins over `.env`.
- **Host runs** (`make run`, `make migrate`) need `POSTGRES_PASSWORD` and must target the
  remapped host ports: postgres **5435**, redis **6380**.

The Modbus aggregator is `AGGREGATOR_MODBUS_HOST` / `AGGREGATOR_MODBUS_PORT` (host-run defaults
`localhost:502`; compose overrides them, see below).

## Running Locally

### The whole platform (recommended)

From the monorepo root, backend-ot runs next to the DEV-ONLY Modbus simulator
(`services/mock-modbus`) on one network, seeded with devices that match it. The root takes
priority: `make up` first stops every platform container, including services started on their
own, then starts everything fresh.

```bash
make up      # reset: stop all platform containers, build + start every service, wait until healthy
make seed-mock-modbus  # load the mock-modbus dev site (built from mock-modbus's contract)
make seed-2bess-1pv    # load powerflow's 2bess_1pv site as a real site (and run it in powerflow)
make e2e     # check backend-ot polls mock-modbus and every value is in range
make down    # stop every platform container (data volumes are kept)
make down-all  # DESTRUCTIVE: also delete volumes (postgres/redis data), images and networks
```

### backend-ot standalone

Run `make down` at the repo root first: `up`/`up-build`/`build` refuse while the dev stack runs.

```bash
make -C services/backend-ot up          # postgres + redis + app; migrations run on start
make -C services/backend-ot seed-db-mock-modbus  # dev data
make -C services/backend-ot health      # GET /api/healthz
make -C services/backend-ot logs        # follow the app's logs
make -C services/backend-ot down
```

Standalone, the app polls the Modbus aggregator at `host.docker.internal:502`, i.e. a
standalone mock-modbus (`make -C services/mock-modbus up`) or anything else listening on the
host. Point it elsewhere with `BACKEND_OT_AGGREGATOR_HOST` / `BACKEND_OT_AGGREGATOR_PORT`.

Host ports default to 8000 (API), 5435 (postgres), 6380 (redis); override them in the shell if
something else on your machine uses them, e.g.
`BACKEND_OT_HTTP_PORT=18000 BACKEND_OT_POSTGRES_PORT=15435 BACKEND_OT_REDIS_PORT=16380 make -C services/backend-ot up`.

### On the host (no app container)

With postgres and redis reachable (e.g. the standalone stack's containers) and a `.env` as
described above:

```bash
make -C services/backend-ot migrate     # apply SQL migrations
make -C services/backend-ot run         # uvicorn with reload, from src/
```

The API is at `http://localhost:8000/api`; Swagger UI at `http://localhost:8000/docs`.

### Tests and lint

```bash
make -C services/backend-ot test              # unit tests, no Docker
make -C services/backend-ot test-integration  # throwaway postgres + redis in Docker, then torn down
make -C services/backend-ot lint              # ruff (blocking)
```

## Docker Details

### Architecture Decision

**Single Container Approach:** The FastAPI service and Modbus client are kept in the same container because:
- The Modbus client is a Python library/module, not a separate service
- They share the same Python process - no network boundary needed
- Simpler deployment, debugging, and resource management
- Standard microservice pattern

### Image

`docker/Dockerfile`, built with the service directory as context (`make -C services/backend-ot
build`): dependencies are installed from `uv.lock` with `uv sync --frozen --no-dev`, the runtime
image runs as uid 999, and its entrypoint applies pending migrations before starting uvicorn.
The compose services are `backend-ot`, `backend-ot-postgres` and `backend-ot-redis`.

## Example curl Commands

### Health Check

```bash
curl http://localhost:8000/api/healthz
```

Response (nothing is contacted; nginx serves it without a login, so it carries no
configuration):
```json
{"ok":true,"detail":"API is healthy"}
```

## Error Handling

The service translates Modbus errors into appropriate HTTP status codes:

- **400 Bad Request**: Invalid Modbus parameters or illegal function/data address
- **503 Service Unavailable**: Connection failures
- **504 Gateway Timeout**: Request timeouts
- **500 Internal Server Error**: Unexpected errors

Example error response:
```json
{
  "detail": "Illegal data address - The data address received is not valid"
}
```

## TODO

### Observability (not implemented)

The `src/telemetry/` package (tracing + metrics) and the `/api/metrics` router were
removed and still need to be re-implemented:

- [ ] **Tracing** — OpenTelemetry spans around Modbus polls, DB writes, and API requests,
      exported to an OTLP collector. Propagate trace context across the scheduler jobs.
- [ ] **Metrics** — Prometheus metrics + a `/api/metrics` scrape endpoint. At minimum:
      poll duration/success/failure counters per device, register read latency,
      device_points_readings write throughput, scheduler leader-election state.

### Other

- [ ] Persistent pooled client connections
- [ ] Batch polling multiple addresses
- [ ] Word/byte-order conversions for 32/64-bit values

## Testing with a Modbus Simulator

The monorepo ships one: `services/mock-modbus` (DEV-ONLY), which serves three simulated devices.
Run it together with backend-ot from the repo root (`make up && make seed-mock-modbus && make e2e`, above), or,
after a root `make down`, standalone with a standalone backend-ot (`make -C services/mock-modbus up`).

