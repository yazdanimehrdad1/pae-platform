# edge-mux

Owns: the program that runs on our box at an **edge-mode** site (hybrid acquisition). It reads the
site's Modbus devices locally, as backend-ot's poll plan lists them, keeps every reading in a disk
queue, and pushes the queue to PlusDAS over outbound HTTPS. It is read-only (no Modbus writes), has no
UI and no API, and never opens a port.
Does NOT own: the point list (backend-ot owns it; the box only follows it), pairing and tokens
(backend-ot, `/api/edge-muxes`), storage, or anything upstream of it. Cloud-mode sites never
involve it. Box provisioning lives in `deploy/edge/`, not here.

## How it works (src/edge_mux/)
- `config.py`: settings (`EDGE_*`, see `.env.example`). Only the cloud address and the token are
  per box; everything else comes from the poll plan.
- `cloud.py`: backend-ot's `/api/edge/*` with `Authorization: Bearer <token>` and
  `X-Edge-Mux-Version`. 401 (unknown or replaced token) and 409 (site not in edge mode) are
  `CloudRefusedError`: it keeps collecting and waits for someone to fix the pairing.
- `runner.py`: four independent loops, so a WAN outage never stops collection:
  - collect: every 10 s, read each device in the cached plan and queue the batches;
  - plan: every 2 min, compare fingerprints; on a change (or hourly anyway), fetch the plan;
  - upload: send the oldest queued batches (one fingerprint per upload, up to 200), backing off
    to 5 min while the cloud is out;
  - status: every minute, `POST /api/edge/status` with each device's read state (`ok`, `partial`
    = some scan ranges failed, `failing` = none read), its last complete read and latest error,
    the queue depth and the held fingerprint. It is sent even when nothing can be read (then there
    is nothing to upload), never queued (the next one replaces it), and kept in memory only
    (`device_health.py`).
- `plan_cache.py`: the plan on disk (atomic write). The box needs the cloud once (pairing and the
  first plan), then collects from the cache through outages and restarts. Without a plan it doesn't collect.
- `queue.py`: SQLite (stdlib, WAL) in `EDGE_DATA_DIR`. A batch leaves the queue only after
  backend-ot answers 200, and storing it twice changes nothing (backend-ot upserts). Over
  `EDGE_MAX_QUEUE_BATCHES` (about a month of 3 devices) the oldest are dropped and logged.
- `modbus_reader.py`, `decode.py`, `poll.py`: **its own copy** of backend-ot's read and decode
  logic (no code is shared across services). It covers scan ranges in 125-register chunks, the
  one_based offset, word and byte order, scale (0 or null means 1, rounded to 5 decimals), skipping
  unrecorded points, and not queueing a batch whose every value is unreadable.
- `healthcheck.py`: the container is healthy while `/data/heartbeat` is fresh. Every collect
  round touches it, and so does the wait for a token.
- `__main__.py`: until a token exists (`EDGE_TOKEN_FILE`, or `EDGE_TOKEN`), it waits, healthy, and
  checks again every 30 s.

## Commands
Run from the repo root as `make -C services/edge-mux <target>`. `make help` lists all of them.
uv only. The dependencies are pymodbus, httpx, pydantic and pydantic-settings; ask before adding any.
- `install`, `lint`, `lint-fix`, `format`, `typecheck` (pyright), `test` (pytest, no Docker, no
  network: fakes for Modbus and the cloud).
- `run`: on the host, state in `./data`, cloud `EDGE_CLOUD_URL` (default the dev stack's web
  origin, `http://localhost:5173`). It must be `https://` except for localhost and the dev
  stack's names (`constants.py`), or with `EDGE_ALLOW_PLAIN_HTTP=true` (tests only): the box
  sends its token on every call.
- In the dev stack (root `make up`), it runs as the box: it reads mock-modbus and pushes through
  web-plusdas (`deploy/compose/edge-mux.dev.override.yaml`). It idles until paired:
  - Root `make seed-edge-site` seeds "Site With Edge Box" (edge mode, the same mock-modbus devices
    as Alpha Solar Farm, which the cloud polls) and pairs the box with it.
  - `make -C services/edge-mux dev-pair SITE=1002` (or `SITE_NAME="..."`) sets the site to edge, pairs it (aggregator
    `mock-modbus:502`), and pipes the token straight into the container's `/data/token`, never to
    the terminal.
  - `dev-unpair SITE=1002` reverses it: no token, no plan, and the site goes back to cloud.
- Standalone: `build`, `up`, `down`, `logs`, `ps`, `restart`, `clean` (refused while the dev
  stack runs). `down-all` deletes the data volume, and with it the unsent readings: only when asked.

## Contracts (consumer only; it provides none)
- `contracts/openapi/backend-ot.openapi.json`, the `/api/edge` routes. The mirrors in
  `schemas/backend_ot.py` **ignore unknown fields**, so a box in the field keeps working through
  an additive backend-ot change. `tests/test_backend_ot_contract.py` checks every field it reads
  or sends against the contract, so a rename or removal fails here.
- `contracts/modbus/backend-ot.decode-cases.json`: `tests/test_decode_cases.py` runs every case
  through `decode.py`. When backend-ot changes its decoder, the file changes and this service must follow.
- Both are read only by tests. The image never reads `contracts/`; its build context is this directory.

## Gotchas
- **Never compute the fingerprint here.** Keep the string backend-ot sends and compare it as is.
- Timestamps are the box's clock at read time (UTC). backend-ot drops batches more than 5 min in
  the future, so the box needs NTP.
- In a dev clone, `data/` (from `make run`) is local state: it is never committed and never goes
  into the image (`.dockerignore`).
- The image is pushed with the others (`pae-edge-mux:<sha>`), but deploy never puts it on the
  cloud VM: boxes run it (`deploy/edge/`). How boxes get permission to pull it, and remote access
  to boxes, are deliberately not decided yet.
