# pae-backend-ot

Owns: polling Modbus TCP devices (SEL RTACs) on a schedule and storing their
register/point readings as time-series in PostgreSQL 16, plus the sites → devices →
device-points CRUD, live register streaming, and CSV export API (all under `/api`). A device's
NATIVE points also go in and out as CSV (`helpers/device_points/points_csv.py` = the format,
`points_csv_parse.py` / `points_csv_plan.py` = the rules, all pure, models in `schemas/points_csv_models.py`;
`points_csv_import.py` = DB; routes in `api/routers/device_points_csv.py`): `GET /device-points/csv-template`, `GET .../device/{id}/csv`, and
`POST .../device/{id}/csv-import` (a `text/csv` body, no python-multipart; a dry run by default; applied
in one transaction, nothing while the file has a problem).
Does NOT own: the upstream Modbus aggregator/RTAC itself (external, `AGGREGATOR_MODBUS_HOST`),
the DAS data-acquisition API (`pae-das-api`), or any downstream dashboard/analytics.

## Python setup — read this
- **uv only.** Deps are pinned in `uv.lock`; `make install` = `uv sync --frozen`. Add deps with
  `uv add` / `uv add --dev` (dev tools live in the `[dependency-groups] dev` group, never shipped
  in the image). The Dockerfile installs from the lock with `uv sync --frozen --no-dev`.
- Divergences from the global Python rules: types are checked with **mypy, not pyright**
  (`make typecheck`, blocking); formatting is **black + ruff** (line-length 100).
- Imports are flat — modules import as `from config import ...`, `from db.connection import ...`,
  NOT a package. pytest gets `src` via `pythonpath` in pyproject, so plain `uv run pytest` works;
  other entry points (`scripts/*.py`, the dev-only `tools/*.py` (contract + Postman export, not in the
  image), the image) put `src` on the path themselves.
- **Auth (`api/auth.py`):** every `/api` route needs `Authorization: Bearer <jwt>` from the OIDC issuer
  `AUTH_ISSUER` (RS256/ES256, checked against its JWKS by `services/auth/token_verifier.py`; audience
  `AUTH_AUDIENCE`), except `/api/healthz`, `/api/readyz` (Docker and deploy health checks) and `/api/edge/*`
  (the box's own token). Each router declares `dependencies=[Depends(authorize(<write permission>))]`:
  GET needs `read`, changes the router's permission (roles -> permissions in `constants/auth.py`), and a
  `site_id` path/query param must be a site the caller can access (403). Cross-site lists filter to the
  caller's sites. A new router without `authorize` fails `tests/unit/api/test_auth.py`. Tests: unit tests
  build `create_app(token_verifier=FakeIssuer().verifier())` (`tests/unit/auth_tokens.py`); the integration
  `client` sends a super_admin token, `client_for(role, site_ids=[...])` any other caller.
- Audit (`api/middleware/audit.py`, table `audit_events`, `GET /api/audit-events`): every authenticated
  POST/PUT/PATCH/DELETE is recorded (never bodies or tokens) and kept 30 days, pruned daily by the
  audit_events_prune job. The API serves the standard audit shape shared with intelli-gateway
  (`AuditEvent` / `AuditEventsPage`, mapped from the stored rows by `helpers/audit/events.py`): keep
  field names, types and order identical in both services.

## Commands
Run from the repo root as `make -C services/backend-ot <target>` (or `make <target>` in this
directory). Same Makefile on Windows — it runs recipes in Git for Windows' sh. `make help` lists all.
- Setup: `make install` (uv sync → `.venv`).
- Unit tests: `make test` — host, no Docker. Narrow with `make test TEST_PATH=tests/unit/helpers/modbus`.
- Integration tests: `make test-integration [TEST_PATH=...]` — throwaway postgres + redis
  (`compose.test.yaml`, project `backend-ot-test-<worktree dir>`, tmpfs, no host ports), migrates
  from zero, runs `tests/integration`, tears down. Never touches the dev stack; parallel worktrees
  don't collide. `make test-all` = both.
- Lint / format / types: `make lint` (ruff, CI-enforced) · `make lint-fix` · `make format` (black + ruff) · `make typecheck` (mypy).
- Development normally uses the whole platform from the **repo root** (`make up` / `make seed-mock-modbus` /
  `make seed-2bess-1pv` / `make e2e`; `make up` there resets every platform container). Running this service alone is
  the exception: `make down` at the root first. The targets below refuse while the dev stack runs.
- Standalone stack (Docker, `compose.yaml`): `make up` / `make up-build` (postgres, redis, app;
  migrations auto-run in the entrypoint) · `make down` · `make logs` · `make seed-db-mock-modbus` ·
  `make apply-migration`. Reads the Modbus aggregator at `host.docker.internal:502` (a standalone
  mock-modbus). See the `run-platform` skill. Compose service names: `backend-ot`, `backend-ot-postgres`,
  `backend-ot-redis`.
- Run on the host: `make run` (needs pg+redis reachable) · `make migrate`.
- Schema changes: use the `add-migration` skill. API changes: use the `add-endpoint` skill.
- Postman: `make postman` writes `postman/backend-ot.postman_collection.json` from the app's OpenAPI
  spec (`tools/postman_collection.py`). The folder is gitignored: each developer generates it locally.
  Rerun it after route changes; requests use `{{baseUrl}}`.
- Checks: the root `test-runner` agent runs lint/tests and reports only failures.

## Contracts (rules: `contracts/README.md`, procedure: root `contracts` skill)
- **Provides** `contracts/openapi/backend-ot.openapi.json`: `make contract` regenerates it, and
  `make test` fails while it is stale (`tests/unit/test_contract.py`). The contract version is
  `version=` in `create_app()` (`src/app.py`). Consumers: `services/web-plusdas` and
  `services/mobile-plusdas` (each generates its TypeScript types from it with
  `make -C services/<consumer> api-types`).
- **Site function labels:** each `SiteEndpoint` in a site's `profile.py` says who uses it:
  `ai_assistant=True` lets intelli-gateway's AI assistant use it (after the site admin approves it
  in the gateway); `user_visible=False` hides it from the historian and reports (a function
  written only for the AI). At least one must be True. intelli-gateway reads the labels from
  `GET /api/site-functions/site/{site_id}`, so changing one changes what the AI may run.
- **Consumes** `contracts/modbus/mock-modbus.devices.json` (dev seed only): seed devices and points
  are built from it (`tests/seed_db/mock_modbus_seed.py`). Never hand-edit seeded devices or points.
  Change the mock and run `make -C services/mock-modbus contract`.
- **Consumes** `contracts/powerflow/sites.json` and `contracts/modbus/powerflow.registers.json` (dev
  seed only): `tests/seed_db/powerflow_seed.py` builds a powerflow site (its profile from `PROFILE_BY_SITE`, one
  device per point-standard device reading `powerflow:502` directly, zero-based, its `demo`
  registers (at most 15, checked by `validate_device_registers`) as NATIVE points, the SLD, and for 2bess_1pv report templates and six dashboards (`build_dashboards`, together every panel type, on the site's free ranks; one is re-created only if no dashboard has its name)).
  The edge dev site ("Site With Edge Box", `seed_db.py mock-modbus-edge`, `make seed-db-mock-modbus-edge`;
  root `make seed-edge-site` also pairs the box) has Alpha's mock-modbus devices in edge mode.
  `make seed-db-powerflow SITE=<site> [REPLACE=1]` (dev stack; root `make seed-2bess-1pv`, or
  `make seed-powerflow-site SITE=<site>`). `REPLACE=1` (`--replace`) deletes the powerflow site
  first and seeds it fresh; it refuses any site without powerflow's marker in its description. Strict models: `schemas/tests_models/powerflow_contract.py`.
- Several seeds can coexist: the seeder matches devices and points within their site.
- The seeder writes rows directly, not through the API, so **anything `create_device` (or another
  create path) does must be mirrored in `tests/seed_db/seed_db.py`**. Today that's the
  STANDARDIZED points (`generate_standardized_points`) and their links to real points
  (`apply_point_link`, the check behind `PUT .../{point_id}/link`). `tests/integration/seed_db/` fails if a
  seeded device differs from one created through the API.

## The feature comes first; tests prove it
The feature is the priority. Build it to the highest standard first — correct behavior,
correct HTTP status codes and error types, clean layering, the conventions in this file —
and *then* write unit and integration tests that prove it works as intended.
- Tests describe the behavior the feature **should** have. Never shape a test (or an
  assertion) around what the code happens to do today.
- If a test exposes a defect, fix the feature — don't weaken the test to pass. A strict
  `xfail` is only for a defect that is genuinely out of scope for the current change, and
  must be called out to the user.
- A green suite over a sub-standard feature is not done. Passing tests are the proof, not
  the goal.

## Typing: Pydantic models, not dicts — everywhere, including tests
Structured data is always a Pydantic model. This applies to app code, unit tests,
integration tests, and seed/mock data alike.
- **Reuse before you define.** Request/response bodies, payloads, and results use the models
  in `src/schemas/` (`api_models/`, `internal_models.py`, `modbus_models/`, …). Only define a
  new model when none fits.
- **All models live under `src/schemas/`.** A model used *only* by unit/integration tests or
  the seeder goes in `src/schemas/tests_models/<topic>.py` (re-exported from its
  `__init__.py`). App code (`api/`, `db/`, `helpers/`, `services/`, `scheduler/`) never
  imports `schemas.tests_models`. When an endpoint gains a real `response_model`, move its
  model to `schemas/api_models/` and delete the test-only copy.
- **No `Any`, no bare `dict`/`list`** for structured data. Precise generics are fine only
  for true lookup maps (e.g. `dict[str, Site]`, `dict[str, str]` enum labels).
- **Every route declares a `response_model`.** (Legacy exception today: `/readyz` — its
  test-only mirror is in `schemas/tests_models/api_responses.py`.)
- **In tests:** build requests with the model (`SiteCreateRequest(...)`, the
  `integration.factories` builders) and send `model.model_dump(mode="json")`
  (`exclude_unset=True` for partial updates); parse every response with
  `Model.model_validate(response.json())` or a `TypeAdapter(list[Model])`, then assert on
  attributes (`site.site_id`), never `response.json()["site_id"]`. The one exception is a
  deliberately invalid payload for a 4xx test — dump a valid model and override the bad
  field (`valid.model_dump(mode="json") | {"name": ""}`) so the corruption is explicit.
- Validate raw input with `Model.model_validate(raw)`, not `Model(**raw)`.

## Constants live in `src/constants/`, nowhere else
Every fixed value (limit, size, duration, pattern, fixed text, job id) is defined in
`src/constants/<category>.py` (modbus, historian, dashboards, reports, edge, ...; the list is in its
`__init__.py`) and imported from there: never a module-level constant in a controller, router,
helper or schema. Values set per environment go in `config.py` instead; a site's own values stay in
its site profile package. Name each one `<FEATURE>_<WHAT>` (`HISTORIAN_EXPORT_MAX_READINGS_PER_EXPORT`,
not `MAX_READINGS`) with a one-line comment on what it is for. The constants modules import only the
standard library (annotation-only types under `TYPE_CHECKING`), so schemas can import them freely.

## Unit tests are required for every feature and bug fix
Every new feature, behavior change, or bug fix ships with unit tests **in the same change**.
A change is not done until `make test` passes and `make lint` is clean.
- **Layout mirrors `src/`:** tests for `src/<path>/<module>.py` live in
  `tests/unit/<path>/test_<module>.py` — e.g. `src/helpers/modbus/poll_cycle.py` →
  `tests/unit/helpers/modbus/test_poll_cycle.py`. Create missing folders as needed.
- **Every test folder needs an `__init__.py`.** Without it pytest puts `tests/unit/` on
  `sys.path` and `tests/unit/helpers/` shadows `src/helpers/`.
- **Shared test data** lives in plain modules under `tests/unit/` (e.g.
  `tests/unit/data_type_fixtures.py`), imported as `from unit.data_type_fixtures import ...`.
- **No I/O in unit tests** — no DB, redis, network, or real clock. Pass fakes in or patch at
  the boundary. Anything that needs postgres/redis belongs in `tests/integration/`.
- **Bug fixes include a regression test** that fails without the fix.
- Cover the invariant, not just the happy path: rejected inputs, edge cases, and the
  "these two lists must not drift apart" checks (see `tests/unit/helpers/modbus/`).
- Group tests in `Test*` classes per behavior, with a module docstring saying what
  invariant the file guards. Test code follows the same ruff rules as `src/`.

## Integration tests are required for API changes
Any new or changed endpoint (`src/api/routers/`) ships with integration tests in
`tests/integration/api/routers/test_<router>.py` **in the same change**, and a change touching
the API isn't done until `make test-integration` passes too. See `tests/integration/README.md`.
- **Same layout rules as unit tests:** mirror `src/`, `__init__.py` in every folder, shared
  helpers in plain modules imported as `from integration.factories import ...`.
- **Use the fixtures in `tests/integration/conftest.py`:** `client` (httpx AsyncClient on
  a fresh app; lifespan/scheduler not run) and `db` (raw asyncpg connection). The autouse
  `reset_state` truncates all tables + flushes redis before each test, so tests are
  independent. Never add a test that depends on another test's data.
- **Arrange through the API** (`factories.create_site/create_device/upsert_points`). Use raw
  SQL via `db` only for what the API can't create (e.g. `factories.insert_reading`).
- **Assert status codes and response bodies**, and cover the error paths (404/409/400/422),
  not just the happy path. Bodies are parsed into Pydantic models first (see "Typing:
  Pydantic models, not dicts"); AppError bodies parse as `schemas.tests_models.ApiErrorResponse`.
- **Found a bug while writing a test?** Fix the feature (see "The feature comes first").
  Only if the fix is out of scope: assert the *correct* behavior, mark it
  `@pytest.mark.xfail(strict=True, reason="BUG: ...")`, and tell the user. Never weaken the
  assertion to match the bug. Remove the marker in the change that fixes it (strict XPASS
  fails the run).
- **Safety guard:** tests only run when `INTEGRATION_DB_RESET_ALLOWED=1` (set by
  `compose.test.yaml` and CI); otherwise they skip. Never set it against a real DB.
- **Anything needing Modbus** (polling, live stream, `/health_modbus_client`) waits for the
  mock Modbus server (`services/mock-modbus`), to be added as a service in `compose.test.yaml`.

## Linting is CI-enforced — every change must leave `ruff check` clean
`make lint` (`ruff check src tests`) is the gate; root CI is planned (`deploy/PLAN.md`, Stage 2)
and will run it, so treat any ruff error as blocking. Before finishing any Python
change, make sure ruff passes with zero errors. Config lives in `pyproject.toml` under
`[tool.ruff.lint]` (line-length 100; rule sets `E,W,F,I,B,C4,UP`; `E501`/`B008` ignored).
Concretely, write code that already satisfies these:
- **Modern typing (UP):** use built-in generics and unions — `list[int]`, `dict[str, X]`,
  `X | None` — NOT `typing.List`/`Dict`/`Optional`/`Union`. Don't import those from `typing`.
- **Sorted imports (I001):** stdlib → third-party → first-party, each group alphabetized.
- **Exception chaining (B904):** inside an `except`, always chain — `raise HTTPException(...)
  from err` when the caught exception is meaningful, or `... from None` for a deliberate
  translation (e.g. converting a lookup miss to a 404). Never a bare `raise X(...)` in `except`.
- **No trailing/blank-line whitespace (W29x)**, files end with a newline, no unused imports (F401).
- If a rule genuinely shouldn't apply, add a scoped `# noqa: <CODE>` with a reason — don't
  broaden the global ignore list without asking.
- Run `make lint` (check) and `make lint-fix` (auto-fix imports/typing/whitespace; B904 must
  be fixed by hand). ruff comes from `uv.lock`, so the version is the same everywhere.
- The monorepo-root pre-commit hook (`make hooks` enables it) runs this lint when backend-ot has staged changes.

## What this service owns
- Postgres tables: `sites`, `devices`, `device_points`, `device_points_readings`, `alarm_*`, `report_*`,
  `site_slds` (one single line diagram per site, JSONB, saved with a revision for optimistic
  locking), `report_templates` and `report_runs` (the reports module, below), `site_dashboards`
  (below), `schema_migrations`. `sites.profile` is nullable and unique: a profile is one
  site's own code (NULL = no site-specific code; there is no shared default profile). Migrations were squashed on 2026-09-22 into a 4-file baseline
  (`001`–`004`, one per table); the old `device_register_map`, `*_configs`,
  `register_readings_raw` and `register_readings_translated` tables no longer exist — don't
  reference them. No `create_hypertable` call exists in any migration, so these are plain
  Postgres tables (image `postgres:16.15-alpine`, the same in dev, tests and prod; no TimescaleDB).
- Reports (`src/reports/`, models in `src/schemas/reports/`, router `api/routers/reports.py`): templates
  (a ReportDefinition: window + blocks) and runs (queued, then generated by the leader-only scheduler job
  `report_worker` into a stored ReportSnapshot the UI renders). Schedules (`report_schedules`, cadence on
  the site's clock) are turned into queued runs by the job `report_schedule_dispatch`, which also prunes
  each schedule's own reports (keep_last / keep_days). It reads backend-ot data only through
  `reports/data_source.py` (`backend_ot_source.py` implements it in process), so it can be split out later.
  A new block kind: definition + result models, a resolver in `reports/blocks/`, its checks in `validation.py`.
- Site dashboards (`src/dashboards/`, models in `src/schemas/dashboards/`, router
  `api/routers/site_dashboards.py`): per-site DashboardDefinitions (time range + panels on a 24-column
  grid) that engineers build in web-plusdas. backend-ot only stores them and checks them against the
  site (`dashboards/validation.py`, the same site context reports use): a save naming a point/device/
  site function not on the site is 400, a read returns what stopped fitting as `problems`. Saves name
  the `version` they replace (409 otherwise). Up to 5 per site carry a `rank` (1-5, unique per site,
  partial unique index): the Sites page shows them in that order. The first created gets rank 1;
  `PUT .../ranking` sets them all at once and doesn't bump versions. Writes need the `edit_dashboards` permission
  (engineer and up), one dependency on that router.
- Data acquisition (`src/acquisition/`, models in `src/schemas/acquisition/`): `store_readings(ReadingBatch)` is
  the ONE way readings enter `device_points_readings`. Each site picks `acquisition_mode` at onboarding:
  `cloud` (the `modbus_poll` job reads it) or `edge` (an edge mux on site will push batches; the poller
  skips it, and the `/healthz/site/...` probes answer 409). Nothing that reads stored readings may check the
  mode. The cloud link and edge pairing live in their own tables, never as `sites` columns: a cloud
  site's aggregator address is `cloud_poll_links` (`/api/cloud-links/site/{id}`, applied per poll by
  `helpers/modbus/poll_cycle.py`, and used by the `/healthz/site/...` probes); no row = the global
  `AGGREGATOR_MODBUS_HOST/PORT`.
- Edge muxes (`src/edge/`, models in `src/schemas/edge/`, table `edge_muxes`, one per edge site):
  users pair a box at `/api/edge-muxes/site/{id}` (edge sites only; the token is returned once and
  stored as a SHA-256). The box calls `/api/edge/*` with `Authorization: Bearer <token>` (nginx skips the
  user login there): `GET poll-plan` (poll-enabled devices with scan ranges and their NATIVE points, at
  the pairing's aggregator address when the device reads from the aggregator), `GET poll-plan/fingerprint`,
  `POST readings` (kept only for recorded points the plan still lists, then `store_readings`), `POST status`
  (each device's read state, replacing the last report in `edge_device_status`; devices the plan no longer
  lists are dropped). Users see that health on `GET /api/edge-muxes/site/{id}` (`devices`) and the
  points the box reads on `GET .../site/{id}/poll-plan`. The
  fingerprint is `<count>@<newest updated_at, UTC, to the second>` over those points, their devices and the
  pairing (`edge/fingerprint.py`); triggers (migration 029) set `updated_at` on every UPDATE of `devices`
  and `device_points`, so raw SQL and the seeder move it too. What the box reports never moves it.
- Decode cases: `make contract` also writes `contracts/modbus/backend-ot.decode-cases.json`
  (`tools/decode_cases.py`; expected values come from `map_modbus_data_to_device_points`). Changing the
  decoder changes the file: the edge mux must then match it.
- Redis: APScheduler leader election and live-stream sessions only (not a message bus, not a
  cache). The `/api/cache/*`, `/db_health` and `/redis_health` endpoints were removed
  (2026-12): they exposed internals with no login; don't bring them back.
- Publishes no events to any broker; there is no DAS API integration.

## Gotchas
- Host ports are remapped: app 8000, **postgres 5435→5432, redis 6380→6379** (override with
  `BACKEND_OT_HTTP_PORT` / `_POSTGRES_PORT` / `_REDIS_PORT` in the shell). A local `.env` for
  host-run tools must target those host ports; inside containers compose sets the internal ones.
- Migrations are raw numbered SQL in `src/db/migrations/NNN_*.sql`, applied and tracked in
  `schema_migrations` by `scripts/migrate_db.py`. No Alembic — add a new `NNN_*.sql` to change schema.
- Scheduler uses Redis leader election: only ONE replica polls (job `modbus_poll`, every
  `POLL_INTERVAL_SECONDS`, default 10). If Redis is down it retries in the background and
  `/readyz` is 503 until it runs (README "Scheduler and Redis"); `SCHEDULER_ENABLED=false`
  disables it. Polling targets are read from the DB (sites → devices → device-points), cloud-mode
  sites only (`sites.acquisition_mode`).
- **One connection per endpoint.** Each cycle reads one lane per host:port (across sites) over one
  session, and every Modbus connection (lanes, probes, `/health_modbus_client`) holds a slot of
  `services/modbus/endpoint_gate.py` first. Never open a Modbus connection outside it: SEL RTACs
  refuse parallel sessions, and the refused reads show up as gaps in the historian (README
  "Modbus reads").
- A global `validate_time_range` middleware (`src/api/middleware/`) runs on every request
  and rejects bad start/end query params.
- `main.py` auto-reloads only with `API_RELOAD=true` (`make run` sets it); the Dockerfile runs a
  single uvicorn process.
  There is no gunicorn config in this repo.

## Output style (keep token usage down)
- Keep responses short. Lead with the answer; no recap tables or restated diffs unless asked.
- Don't re-print file contents you just edited.
