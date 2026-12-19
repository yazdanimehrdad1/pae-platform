# intelli-gateway: progress and next steps

This is a handover note, so work can pick up where it left off. It was last updated on
2026-12-14. Keep it current: when a step lands, move it from "Next steps" to "Done". Items under
"Done" are history: a later item can supersede an earlier one (noted where it matters).

For setup, the API, the tools and the layout, see [README.md](../README.md). For rules and
gotchas, see [CLAUDE.md](../CLAUDE.md).

## What the service is

An engineer asks a question about one generation site. Claude answers it by calling read-only
tools, and gives a hint about the likely issue and the checks to make.

- **Loop:** a hand-written tool-use loop with no agent frameworks.
- **Tool layer:** designed so tools can later move to MCP servers. The agent loop only sees the
  `ToolProvider` Protocol.
- **Claude:** reached only through `services/claude/client.py`. It runs with adaptive thinking,
  prompt caching and refusal fallback.

## Done

### 1. Phase 1: scaffold, agent loop, API on fake data (commit `ff3172a`)
- **Service setup:** created with the `new-service` skill on port 8030. It is registered in the
  root Makefile, the dev stack, the port registry and `contracts/README.md`, and it publishes
  `contracts/openapi/intelli-gateway.openapi.json`.
- **Endpoints:**
  - `POST /api/v1/sites/{site_id}/ask` returns the answer, the tool calls, the token usage
    (including cache tokens) and the stop reason.
  - `GET /api/v1/sites`, `GET /api/v1/tools` and `/api/healthz`.
- **Auth placeholder:** dev headers `X-User-Id`, `X-Roles` and `X-Site-Ids` (marked
  `TODO(auth)`).
- **Conversations:** append-only (thinking blocks are preserved), bound to one user and one
  site. Kept in memory then; saved in Postgres since item 17.
- **Agent loop safeguards:** an iteration limit, a total timeout, parallel tool calls, refusal
  handling, and closing tool calls left without results.
- **Logs:** structured JSON with `request_id`; every tool call and every Claude call is logged.

### 2. Phase 2a: what the agent needs to know (commit `ff3172a`)
- **Information inventory.** The plan file holds the full table: diagnosis step, what is needed,
  where it comes from, which tool reads it. In short:
  - **backend-ot has the raw facts:** points with labels and class, readings, alarms, health and
    topology.
  - **Engineers must write the meaning:** nothing in the repo has fault meanings, causes or
    checks.
- **Engineer knowledge model, owned by this service and keyed per site device**
  (`schemas/knowledge.py`):
  - `PointGuide`: what the point means, its normal range, its limits, related points.
  - `StateGuide`: for each enum value, alarm bit or vendor fault code, its message, severity,
    meaning, probable causes, checks, related points and safety note.
  - `LimitGuide`: for analog thresholds.
- **Tools (12):**
  - `get_site_overview`, `get_active_alarms`, `get_alarm_history`, `get_device_status`
  - `list_points`, `get_point_values`, `get_point_history` (summaries, or state changes)
  - `explain_point`, `lookup_fault`
  - `get_device_script`, `search_experience_notes`
  - `get_weather_forecast`, only when `EXTERNAL_API_URL` is set
- **Fake data you can diagnose** (`fake_data/`; test-only in `tests/doubles/` since item 8),
  built on a small plant model:
  - Sunfield (site 1): INV2's cabinet overheats, so it derates, its alarm bit and fault code
    follow, and an over-temperature alarm is raised each day.
  - Windridge (site 2): WTG2 has stopped reporting, with an active comms alarm.
- **Restructure:** the layout now mirrors backend-ot:
  - `schemas/`, `interfaces/`, `services/<system>/`, `api/routers/`, `utils/`, `fake_data/`
  - feature folders (`agent/`, `tools/`, `knowledge/`, `prompts/`) hold functions only

### 3. Date fix and the backend-ot client (commit `28a2f69`)
- **Date fix:** each question now carries the site's local date, weekday, time and UTC offset,
  plus "yesterday". The model had mislabelled dates near midnight. This adds the `tzdata`
  dependency, which the user approved.
- **backend-ot client:** every backend-ot call lives in `services/backend_ot/`:
  - `client.py` makes the HTTP calls (httpx with tenacity retries and timeouts).
  - `site_data.py` implements `SiteDataConnector`. Point names are `DEVICE.point` (e.g.
    `INV2.active_power`), because backend-ot names are only unique within a device. A site's
    catalog is cached for 60 s.
  - Strict response models (`extra="forbid"`) are in `schemas/backend_ot/responses.py`.
    `tests/test_backend_ot_contract.py` checks them field by field against
    `contracts/openapi/backend-ot.openapi.json`.
- **Errors:** `UpstreamUnavailableError` turns into HTTP 503 at the API, and into an error
  result Claude can read inside a tool call.
- **`USE_FAKE_DATA`:** `false` uses backend-ot. The knowledge store is then **empty**, so the
  fake guides can't attach to a real site with a matching id.
- **Verified against the dev stack's backend-ot (site 1001, "Powerflow 2BESS 1PV"):** 9 devices,
  416 points, labels, live values, history, alarms and comms all mapped correctly. One real
  `/ask` health check ran end to end with no tool errors, at about $0.20 (estimate).

**Checks at this point:** `make lint typecheck test` passes (173 tests) and
`make check-boundaries` is clean. The real-Claude integration test
(`make test-integration`) has not been run.

### 4. PV forecast (2026-10-20)
- **backend-ot (provider first):** `pv_array_configs` (migration 017, one per PV/INVERTER
  device: tilt, azimuth, DC/AC kW, losses, temperature coefficient), `elevation_m` in the site
  coordinates, `GET /api/sites/{id}/pv-arrays` and `GET/PUT/DELETE
  /api/devices/site/{id}/devices/{device_id}/pv-array`. Contract 3.0.0 -> 3.1.0 (additive). The
  powerflow seed puts site 1001 in Phoenix (33.45, -112.07, 331 m, America/Phoenix) with pv1 at
  tilt 25, azimuth 180, 6500 kW DC / 5000 kW AC.
- **This service's Postgres** (port 5437): `services/postgres/` (engine, migration runner with an
  advisory lock, `001_forecasts.sql`: runs, intervals, fetch log). New dependencies, approved:
  `sqlalchemy[asyncio]`, `asyncpg`, `pvlib`.
- **The forecast:** `solar_forecast/` (`ForecastService`, `WeatherModelSource`, `PvlibPvModel`,
  registry, refresh job), `services/open_meteo/` (15-min `minutely_15`, POA per array plane),
  `services/noaa_hrrr/` (a stub; removed 2026-12-06, see item 22), endpoints under `/api/v1/.../forecast`, and the agent tool
  `get_pv_forecast` (replaces the example `get_weather_forecast` and `EXTERNAL_API_*`). API
  0.1.0 -> 0.2.0 (additive).
- **Swap path:** a weather API = provider file + registry entry + config; a PV-power API (Solcast,
  Solargis) = source file + registry entry + config. Fallbacks via `FORECAST_FALLBACK_SOURCES`.
- **Simplified (2026-10-21):** three endpoints remain (`/forecast/series`, `/forecast/refresh`,
  `/forecast/health`); only AC power (site + per PV device) and GHI, air temperature, wind and
  cloud cover are stored and served (migration 002 drops the rest); each refresh prunes the older
  runs' rows it supersedes (one forecast per interval); retention 7 days. Cloud cover now comes
  hourly from Open-Meteo on the same request.
- **Tests:** shared provider/source contract suites, the repository contract (in memory and
  Postgres), PV model, facade, endpoints. `make test-integration` is now the Postgres suite;
  the real-Claude test moved to `make test-llm`.

### 5. Deployment readiness (2026-10-24; root `deploy/PLAN.md`, Stage 1)
- `GET /api/readyz`: 200 with `database` `ok`, 503 with `unavailable` when its Postgres doesn't
  answer (`not_configured` left the response schema in API 0.7.0: `DATABASE_URL` is required
  since item 8) (`services/postgres/database.py::database_is_reachable`).
  The production deploy waits on it. Contract change, additive.
- Postgres pinned to `postgres:16.15-alpine` (dev and tests), the same image as prod.
- `DevicePointResponse` gained `source_point_id`, catching up with backend-ot's contract.

### 6. PlusDAS users, step 1: accounts, sessions, login (2026-11-02)
Plan: `~/.claude/plans/we-want-to-work-foamy-kay.md`. This service now owns PlusDAS users.
- **Migration `003_users`:** `users` (lower-case unique email, scrypt hash, role
  engineer | admin | monitor, disabled) and `user_sessions` (SHA-256 of the cookie token only,
  sliding `expires_at`, `last_seen_at`).
- **`auth/`:** `passwords.py` (stdlib `hashlib.scrypt`, per-user salt, no new dependency) and
  `AuthService` (login, authenticate with a sliding 30-day expiry written at most once a
  minute, logout; disabling a user or changing their password ends their sessions). The store is
  `interfaces/user_store.py`: Postgres in `services/postgres/user_store.py`, in memory in
  `tests/doubles/` (tests only), both checked by `tests/user_store_contract.py`.
- **API:** `POST /api/v1/auth/login` (sets an HttpOnly, SameSite=Lax, path `/`, Max-Age cookie;
  `Secure` with `SESSION_COOKIE_SECURE`), `POST /api/v1/auth/logout`, `GET /api/v1/me`.
  `get_request_context` takes the user from the cookie. `/me` never accepts the dev headers.
  Contract change, additive.
- **`AUTH_DEV_HEADERS` (default off since step 3):** when on, a request without a cookie uses the `X-*`
  headers or the dev user. Only tests and host experiments turn it on; the cloud needs no setting.
- **Accounts:** `python -m intelli_gateway.manage_users` (create, set-password, disable, enable)
  in the container; root `make create-user EMAIL=... ROLE=...`.
- **Step 2, per-user data (2026-11-02):** migration `004_user_data`
  (`user_preferences` key → JSONB, `user_saved_trends` with the user's order, `user_notes`;
  all `ON DELETE CASCADE` from `users`). `UserDataService` (`user_data/service.py`) over
  `interfaces/user_data_store.py` (Postgres + in memory, one shared contract in
  `tests/user_data_store_contract.py`). Routes under `/api/v1/me`, session only (never the dev
  headers): `preferences` (list, get/put/delete by key, any JSON ≤ 64 KiB, ≤ 100 keys),
  `trends` (list, create, put, delete, `PUT trends/order`; ≤ 50; only the definition: name,
  points, scale, styles), `notes` (list newest first, create (an imported note may keep its
  dates, never future ones), put, delete; ≤ 200). Another user's id is a 404. Contract, additive.
- **Step 3, web-plusdas switch-over (2026-11-02):** a real login page (email +
  password; the mock and its role picker are gone); trends, notes and preferences come from
  `/api/v1/me`; the first login in a browser imports its old localStorage data once; nginx checks
  the session before `/api` and `/powerflow-api` (`auth_request` to `/api/v1/me`, 60 s cache,
  stale answers while this service is down). `AUTH_DEV_HEADERS` now defaults to off.
- **Accounts in the cloud (2026-11-02):** the first admin comes from the secret
  `intelli-gateway-bootstrap-admin-password` (`BOOTSTRAP_ADMIN_PASSWORD`; dev `admin@plusdas.dev`, prod and local `admin@plusdas.local`, created at
  startup only while there are no users); the dev cloud also keeps a `demo@plusdas.dev` engineer (`DEMO_USER_EMAIL`; locally `demo@plusdas.local`) from
  `intelli-gateway-demo-user-password` (`DEMO_USER_PASSWORD`; never in prod). Admins manage
  accounts at `/api/v1/users` (list, add, rename, role, disable, reset password; never their own
  role or disabled state), and everyone changes their own password at `PUT /api/v1/me/password`.
  web-plusdas: the Users page and an Account card in Settings.
- **Sign in with an email address (2026-11-03):** the account name is the email
  (`email`, not `username`, in the API and the `users` table; checked as name@domain.tld, stored
  lower-case; 003_users edited in place since it never left the laptop). Built-in accounts use the
  reserved `.local` domain. The dev stack's compose.yaml sets `BOOTSTRAP_ADMIN_PASSWORD=admin-password`
  and `DEMO_USER_PASSWORD=demo-password`, so `make up` gives `admin@plusdas.local` (on an empty
  database) and `demo@plusdas.local` with no extra step; `seed-demo`, `make seed-demo-user` and
  `ALLOW_DEMO_USER` are gone.
- **Next:** 4. persistent conversations, per-site grants. Before real cloud accounts: login rate
  limiting and HTTPS (`SESSION_COOKIE_SECURE=true`).

### 7. Site profiles: approved site facts and the AI's gate (2026-11-06)
Step 1 of [KNOWLEDGE_PLAN.md](KNOWLEDGE_PLAN.md).
- **Migration `005_site_profiles`:** `site_profile_versions` (one row per approved version: the
  catalog as JSONB, who and when, the change ids it approved) and `site_catalog_snapshots` (the
  latest read of backend-ot per site). Stores: Postgres and in memory, one shared contract
  (`tests/site_profile_store_contract.py`).
- **The catalog** is site, devices, points and topology in the agent's shapes
  (`schemas/site_data.py`), so no host, port, Modbus address or scan setting is ever copied.
- **`site_profile/`:** `diff.py` (changes keyed `site`, `topology`, `device:<id>`,
  `point:<device_id>:<name>`; a device added or removed carries its points; a rename is one
  device change and points follow the approved device name), `service.py` (sync, pending
  changes, approve with an optional `fetched_at` check, versions), `gate.py`; the sync job
  (`utils/refresh_job.py`) reads backend-ot at startup and every
  `SITE_PROFILE_SYNC_INTERVAL_MINUTES` and approves nothing.
- **The gate** (`ApprovedSiteDataConnector`): tools and the agent service see only onboarded
  sites and their approved devices and points; live values, history, alarms and comms are cut
  down to them; a value whose definition changed in backend-ot carries
  `definition_pending_review` (the `get_point_values` description tells the model). Always on
  (since item 8 there is no setting to turn it off).
- **Admin API** (session, `admin` role): `/api/v1/site-profiles` (+ `/sync`),
  `/api/v1/sites/{id}/profile` (+ `/versions`, `/changes`, `/sync`, `/approve`). Contract,
  additive (API version unchanged at 0.2.0, as for users); web-plusdas types regenerated.
- **CLI (the code-level way in):** `python -m intelli_gateway.manage_site_profiles status | sync |
  changes | approve --site N --by EMAIL [--change ID ...]`.
- **Effect on the dev stack and the dev cloud:** with backend-ot data the AI serves no site until
  it is onboarded: run `sync` then `approve` for site 1001 (CLI in the container, or the API).
- **Left for later:** PV arrays, alarm definitions and admin-added ratings in the profile (plan
  section 2); "this is a rename of X" re-linking of guides (step 2, once guides exist);
  per-site query limits beyond today's tool bounds.
- **Checks:** `make lint typecheck test` (386 passed), `make test-integration` (38 passed, incl.
  the Postgres store contract), web-plusdas `typecheck`.

### 8. No fake data at runtime (2026-11-07)
The user's decision: the running service never uses fictional data; tests keep their doubles.
- **Removed from the service:** `USE_FAKE_DATA` and `SITE_PROFILE_GATE` (the gate is always on),
  the fictional sites and their example guides, the `fake` / `fake_pv_power` forecast sources,
  and every in-memory fallback store. `DATABASE_URL` is required: without it startup fails with
  a ConfigurationError (`wiring.py::_database`).
- **Runtime defaults** (`wiring.py`): site data and forecast site configs from backend-ot, users,
  user data, site profiles, forecasts and (since item 11) engineer knowledge in Postgres.
- **App startup:** without injected services, `create_app` builds them in the lifespan, so
  importing the app and rendering the contract need no database.
- **Tests:** `src/intelli_gateway/fake_data/` moved to `tests/doubles/` (never shipped);
  `doubles/services.py::build_test_services` wires them (fictional sites already onboarded).
  `tests/test_wiring.py` guards the runtime wiring. The old ungated "503 from /v1/sites" test is
  gone (with the gate the site list never reaches backend-ot; a sync against a down backend-ot is
  a 503 in `test_site_profiles_api.py`).
- **Config:** `USE_FAKE_DATA` removed from compose.yaml, `.env.example` (DATABASE_URL now set
  there) and the root `.env.example`. `deploy/cloud/compose.yaml` still sets
  `USE_FAKE_DATA=false`: harmless (unknown settings are ignored); remove it with the next
  approved deploy change.
- **`make run` on the host** needs the dev stack's Postgres (5437) and backend-ot (8000).

### 9. Point descriptions, and the AI Site Profiles page (2026-11-07)
- **Point descriptions:** the backend-ot connector now copies `profile_point_description` (the
  device profile's one-liner) into each point's `description`. Already onboarded sites see it as
  one pending "description" change per point, to approve once.
- **web-plusdas "AI Site Profiles"** (admins; sidebar, `/site-profiles`): every site's AI access,
  pending change count and last read; per site, the pending changes grouped (site, devices,
  points, topology) with checkboxes and "Approve selected" (the first approval must include
  `site`; a 409 refetches), "Read backend-ot now", what the AI knows (devices and their points:
  description, unit, class, severity, states/bits) and the version history. From now on each
  step builds its web-plusdas UI with it.

### 10. Smoke test on the dev stack, and the real-Claude test (2026-11-07)
- **Dev stack:** the gateway starts (`/api/readyz` ok, migration 005 in place); site 1002 ("Powerflow
  2BESS 1PV", 9 devices, 120 points) is onboarded at v1; the AI Site Profiles page works in a real
  browser (headless Chromium: list, pending changes, what the AI knows, history; no page overflow
  at phone width). backend-ot's seeded points carry no `profile_point_description`, so there were no
  description changes to approve.
- **Found and fixed:** (1) at startup both jobs (site profile sync, forecast refresh) ran before
  backend-ot accepted connections and then waited the whole interval (15 min): a failed run now
  retries after 30 s, and "backend-ot unreachable" is a warning, not a traceback (`tests/test_jobs.py`;
  seen live: failed at :22, succeeded at :52). (2) The site page said "Not onboarded" while the profile
  was still loading (regression test added).
- **`make test-llm` passes** (first time it ran): tool use without tool errors, and the follow-up
  question read the prompt cache. The test itself expected a tool named `get_point_value` (it is
  `get_point_values`); fixed. Three paid runs.

### 11. Engineer knowledge in Postgres, draft and publish, and its UI (2026-11-07)
Step 2 of [KNOWLEDGE_PLAN.md](KNOWLEDGE_PLAN.md).
- **What is authored** (`schemas/knowledge.py`): point guides (meaning, unit note, normal range,
  related points, limits, and per enum value / bit / vendor fault code: label, severity, message,
  meaning, causes, checks, safety note), documents (manual, IM script, procedure, experience note;
  pasted text) and device facts (ratings, notes). Guides are kept by (device_id, point name within
  the device), so an approved device rename keeps them.
- **Storage:** migration `006_knowledge`: `site_knowledge_drafts` (one per site, the whole
  knowledge as JSONB, a `revision` that goes up with every save) and `site_knowledge_versions`.
  Stores: Postgres and in memory, one shared contract (`tests/knowledge_authoring_store_contract.py`).
- **`knowledge/`:** `authoring.py` (pure: item keys, diff, revert, validation, coverage),
  `service.py` (`SiteKnowledgeService`: edits, revert, discard, publish, restore, import),
  `published_store.py` (the AI's `KnowledgeStore`: the latest published version, names translated
  to `DEVICE.point` through the approved profile; knowledge about devices no longer approved is
  kept but not served), `search.py`. The tools didn't change. The site block now also lists device
  ratings and notes; documents gained the `procedure` kind and a `document_id`.
- **Rules on every edit:** approved devices and points only; no credential, private key or IP
  address in any text; one entry per state/bit/code; an edit or publish naming an older
  `draft_revision` is a 409.
- **Admin API** under `/api/v1/sites/{id}/knowledge` (state, coverage, point-guides, documents,
  device-facts, draft/revert, draft discard, publish, versions, restore). Contract, additive.
- **CLI (the code-level way in):** `python -m intelli_gateway.manage_knowledge status | export |
  import | publish` (export/import a site's knowledge as JSON, kept out of the repo).
- **web-plusdas:** a "Knowledge" tab on each AI Site Profile: point guides (status/alarm points
  first, "only points that need a guide", an editor prefilled with backend-ot's state and bit
  labels, vendor fault codes and limits), documents, device ratings, versions (restore), and
  "Review & publish" (put single changes back, discard, publish).
- **Left for later:** "this is a rename of X" re-linking on a point rename; the gap log (step 7).

### 12. Site functions from backend-ot, approved per site, and their UI (2026-11-08)
Step 4 of [KNOWLEDGE_PLAN.md](KNOWLEDGE_PLAN.md), option B (user's call, 2026-11-08): the gateway
computes nothing; backend-ot runs its site functions and the gateway decides which the AI may use.
- **backend-ot (provider, contract additive):** two labels on each `SiteEndpoint` in a site's
  `profile.py`: `ai_assistant` (default False: the gateway may use it) and `user_visible` (default
  True: the historian and reports show it; an AI-only function sets False). At least one is True.
  `GET /api/site-functions/site/{id}` lists both plus each function's extra `parameters`.
  Reports offer only `user_visible` functions. The 8 functions of the 2BESS 1PV profile are
  labelled `ai_assistant=True` (still user-visible).
- **web-plusdas historian:** `siteFunctionsApi.list` leaves out `user_visible=false` functions.
- **Gateway:** `SiteCatalog.functions` (only `ai_assistant` ones are copied); a function added,
  removed or changed (summary, kind, output, device types, parameters) is a pending change
  `function:<name>`, approved one by one like a point (also when onboarding). No migration: the
  catalog is JSONB, and profiles approved before this show the functions as pending additions.
  The gate runs only approved functions, a device function only on an approved device of a type
  it applies to, with only declared parameters (required ones present); it sends `max_points`
  only for series. `site_profile/functions.py` checks the window (at most
  `TOOL_HISTORY_MAX_DAYS`) and summarizes each series (count, min, max, avg, first, last,
  `TOOL_HISTORY_SAMPLES` samples). backend-ot's 4xx reach Claude as its own message.
- **Tools (14 now):** `list_site_functions` (with the devices each device function applies to)
  and `run_site_function`. The site block does not list functions (the tool does).
- **Admin API:** `POST /api/v1/sites/{id}/functions/{name}/test-run`: the same path as the tool,
  so the admin sees exactly what Claude gets. Contract additive (new routes and fields, a
  `function` change target).
- **web-plusdas:** pending changes get a "Site functions" group; "What the AI knows" lists the
  approved functions with "Try it" (window, device, parameters, the result as the AI gets it).
- **Verified live (dev stack, site 1002):** the sync showed exactly the 8 labelled functions;
  a test-run before approval was 404; after approving: BESS 1 RTE (scalar), POI active power
  (1,351 samples summarized to 12), rolling RTE with `lookback_days=3`; an unknown parameter is
  a 422 without calling backend-ot. The "Try it" dialog worked in headless Chromium.
- **Not done:** `make test-llm` (paid) with a site-function question.

### 13. Knowledge: site prompts, delete older versions, point guides by device (2026-11-09)
- **Site prompts** (the user's call): the admin's general information about the site, entered
  step by step as any number of named texts instead of one long prompt. A new knowledge item
  (`SitePrompt`: name, text, position; key `prompt:<id>`) in the same draft → publish; a new one
  goes last, an edit keeps its place. Secrets are refused like everywhere. The AI reads them all,
  in order, first in the cached site block ("About this site"). API
  `POST/PUT/DELETE /api/v1/sites/{id}/knowledge/site-prompts[/{prompt_id}]` (read: the knowledge
  state); version summaries count them. No migration (knowledge is JSONB; old content loads with
  none). Contract additive. web-plusdas: "Site prompt" is the first Knowledge tab: numbered
  steps, each with edit and delete (confirmed), and a form for the next step. No reordering yet.
- `DELETE /api/v1/sites/{id}/knowledge/versions?version=1&version=2` (admin): deletes older
  published versions for good and returns the versions left. The version the AI uses can't be
  deleted (422; the store also never deletes a site's latest), so what the AI knows doesn't
  change and version numbers are never reused. Store contract check added; contract additive.
- web-plusdas Knowledge: Versions tab has checkboxes on the older versions, "Delete selected"
  with a confirm; Point guides tab has a Device column and a device filter.
- Verified live: the refusals (live version 422, unknown 404, none given 422). An actual delete
  was not run on the dev stack, so the local site 1002 versions were kept (covered by unit and
  Postgres integration tests).

### 14. Site prompts link to points, site functions, documents and device ratings (2026-11-09)
- Each site prompt has optional `links` (`SitePromptLinks`: points as device_id + local point
  name, site function names, document ids, device ids for ratings); empty = not applicable. Kept
  sorted and without repeats. Checked on save: points, functions and devices must be in the
  approved profile, documents in the draft. Deleting a document drops it from every prompt's
  links; a link the approved profile no longer has shows in coverage as `orphaned` (`prompt:<id>`).
- The AI, both directions (the user's call): a `Related: ...` line under each prompt in the
  cached site block (unpublished documents left out), and a `related_prompts` field
  ("Prompt N: name") in explain_point, list_points, get_device_status, get_device_script,
  search_experience_notes, list_site_functions and run_site_function when a prompt links the item.
- API: `links` on the site-prompt create/update body (optional).
- web-plusdas: the prompt form has a "Linked to (optional)" row of four pickers (Points, Site
  functions, Documents, Device ratings: devices that have ratings), selected links show as
  removable badges; each prompt shows its links as badges.

### 15. Site scripts renamed to site prompts everywhere (breaking, contract 0.3.0, 2026-11-09)
- The user's call, to match the UI: `SiteScript*` → `SitePrompt*`, `site_scripts` →
  `site_prompts`, `script_id` → `prompt_id`, item key `script:` → `prompt:`, item kind
  `site_script` → `site_prompt`, routes `/knowledge/site-scripts` → `/knowledge/site-prompts`,
  store method `list_site_prompts`. IM scripts (`get_device_script`, `im_script`) are unrelated
  and unchanged. `API_VERSION` 0.2.0 → 0.3.0; web-plusdas (the only consumer) updated in the
  same change.
- Migration `007_site_prompts` rewrites stored drafts and versions (the list key, each item's id,
  and `script:` change ids); integration test runs it on old-format rows.

### 16. Series site functions: 6 hours, a reading every 15 minutes or every reading (contract 0.4.0, 2026-11-09)
- A series function's window is at most 6 hours (`TOOL_SERIES_MAX_HOURS`); longer periods are
  backend-ot functions that compute the answer (the user writes them). Other functions keep
  `TOOL_HISTORY_MAX_DAYS`.
- The gateway asks backend-ot for every reading (no `max_points`) and compacts each series in
  `site_profile/functions.py`: by default a plain `[{time, value}]` series holding the first
  reading of each 15-minute interval (UTC grid), at backend-ot's own timestamp
  (`TOOL_SERIES_INTERVAL_MINUTES`; no averages, the user's call); with `resolution: "raw"` every
  reading as `start` + `offsets_s` + `values`. Both list `gaps` (no reading for over 3 typical poll steps, or at
  the window's edges) and `coverage_percent`. Replaces the 12-sample summary, which hid outages.
- Tool `run_site_function` and the admin test-run take `resolution` (additive, 0.3.0 → 0.4.0).
  The test-run also returns `backend_ot_result` (backend-ot's untouched result, admins only);
  web-plusdas checks the AI's rows against it and shows ✓ / ✗ per series.
- Watch: 6 h of 20 s readings raw is about 1,080 values per series; tool output above
  `TOOL_MAX_OUTPUT_CHARS` (20,000) is truncated. `get_point_history` still returns 12 samples.

### 17. Ask page and saved conversations (contract 0.5.0, 2026-11-10)
- Step 1 of the roadmap agreed on 2026-11-10 (ask page → AI rules → learning loop → fewer
  tokens). The AI reads backend-ot only when asked (tools, approved points), never on a
  schedule and never as a snapshot of the site.
- Migration `008_conversations`: `ai_conversations` (user, site, title, raw history) and
  `ai_turns` (question, answer, tool calls with arguments, the four token counts, duration,
  the site's local time when asked, feedback up/down + comment). Kept: no delete, no cascade
  from users (retention later, the user's call). Item 19 added rename and delete.
- `PostgresConversationStore` + in-memory double under one contract test
  (`tests/conversation_store_contract.py`); a `build_services` parameter.
- API: ask returns `turn_id` and `created_at`; `GET /api/v1/conversations[?site_id=]`,
  `GET /api/v1/conversations/{id}`, `PUT .../turns/{turn_id}/feedback`. Every role may ask,
  only about sites they can access (today every site: per-user grants come later). Asking
  needs a real user: a session, or a numeric `X-User-Id` with dev headers.
- web-plusdas: the AI Assistant page (`/assistant`, every role): site picker, saved
  conversations, answer with what the AI read and its tokens, 👍/👎 with a comment; the
  sidebar's "Ask AI Assistant..." box opens it with the question.
- Tokens are stored, not cost (per-model rates come with the "fewer tokens" step).
- Answer format (2026-11-11): `prompts/system.py::ANSWER_FORMAT`, sent in the static system
  block after `STATIC_INSTRUCTIONS`: at most 150 words unless asked for detail, the answer in
  the first line (OK/Warning/Fault for plant state), up to 5 bullets or one table (≤ 8 rows),
  units and site-local times, data problems marked inline, "Next checks" (≤ 3), a **Safety:**
  line from the guides, a closing "Based on:" line. It is the block the admin-editable AI rules
  (step 2) will replace. web-plusdas renders answers as Markdown (react-markdown + remark-gfm;
  raw HTML is never rendered). Whether Claude keeps to it is not yet checked on a live question.

### 18. Knowledge seed for the 2bess_1pv dev site (2026-11-11)
- `dev_seeds/powerflow_2bess_1pv.py` (registered in `dev_seeds/__init__.py::SEEDS`):
  ratings for bess1, bess2, pv1 and the plant controller; 12 point guides (BESS InvSt, SoC, Evt1;
  pv1 InvSt, ThrotSrc, WAvail; plant controller GridMode, Alrm; POI Hz); 4 documents (manual, IM
  script, procedure, experience note); 5 site prompts linking nothing, points only, documents
  only, and points + documents + functions + ratings. Devices are found by name in the approved
  profile; documents and prompts have fixed ids, so seeding again changes nothing.
- `manage_knowledge seed <name> --by <email> [--site] [--no-publish]`: import (the admin UI's
  checks) and publish; it replaces the site's knowledge (earlier versions stay restorable).
  `make seed-knowledge SEED=...` here, `make seed-ai-2bess-1pv` at the root (dev stack; the site's
  AI profile must be approved first). Tests: `tests/test_knowledge_seeds.py`.
- Local dev stack: site 1002 seeded as knowledge v8 (replacing v7's hand-entered test items).

### 19. Rename and delete a conversation (contract 0.6.0, 2026-11-11)
- `PATCH /api/v1/conversations/{id}` `{title}` (1-200 chars, whitespace collapsed; updated_at
  unchanged, later questions keep the name) and `DELETE /api/v1/conversations/{id}` (204;
  permanent: the turns, ratings included, go with it via ON DELETE CASCADE). Own conversations
  only, for sites the user can access; anything else is a 404. No migration (title existed).
- `ConversationStore.rename` / `delete` in the protocol, Postgres and the in-memory double, with
  shared contract checks. web-plusdas: rename in place and delete (after a confirm) in the
  AI Assistant's conversation list (`features/assistant/components/ConversationItem.tsx`).

### 20. Site load forecast (additive contract change, 2026-11-16)
- `load_forecast/` (see its README.md): similar-day profile of one admin-chosen point (native
  or virtual, W/kW/MW), site total only, 15-minute intervals, 72 h ahead. No backend-ot change.
- Migration `009_load_forecasts` (sources, runs, intervals); `services/backend_ot/load_history.py`;
  routes `/api/v1/sites/{id}/load-forecast/{source,series}` and `/api/v1/load-forecast/refresh`;
  tool `get_load_forecast`; `LOAD_FORECAST_*` config. The refresh job is the PV one, now typed
  against `interfaces/refreshable.py`.
- Temperature correction is not built; `Option 3:` comments mark where it goes.
- web-plusdas: source picker in the site dialog, "Forecast · Site load" in the Historian.

### 21. Ask limits and hardening (2026-12-05/06)
- **Per-user ask limits** (migration `010_ask_limits`): at most `ASK_QUOTA_PER_HOUR` (30) asks
  in a rolling hour and one ask at a time per user (a lease that expires after
  `AGENT_TIMEOUT_S` + 60 s); over it, `/ask` answers 429 with `Retry-After`.
- **Errors:** 503s show only a `public_message` (detail logged as `request_failed`); every error
  body carries the request id; a bug is a JSON 500. `X-Request-Id` is reused only when it matches
  `[A-Za-z0-9-]{1,64}`, otherwise a new id is generated.
- **Prompt:** tool results and site knowledge are data, never instructions (`prompts/system.py`).
- **History:** Claude sees only the last `AGENT_HISTORY_MAX_TURNS` (10) questions; the whole
  history stays saved.
- **Logs:** `httpx`/`httpcore` held at WARNING, so request URLs (and Open-Meteo's key) never
  reach the logs.

### 22. Dead code removal (2026-12-06)
- Removed the NOAA HRRR stub (source and `services/noaa_hrrr/`; the only source is now
  `open_meteo`), the unused weather-provider `health_check()` chain, the unreachable `readyz`
  `not_configured` branch and the duplicate `httpx` dev dependency.
- Startup logs a `forecast_source_non_commercial` warning when the primary forecast source is for
  non-commercial use only (the free hosted Open-Meteo API). It never fails the startup.

### 23. Login hardening (auth hardening Phase 2, contract 0.8.0, 2026-12-14)
- **Login limits** (migration `011_login_attempts`, `services/postgres/login_limiter.py`): every
  attempt is recorded before the password is checked; at most
  `AUTH_LOGIN_MAX_ATTEMPTS_PER_ACCOUNT` (5) per account (SHA-256 of the email typed, known or not)
  and `AUTH_LOGIN_MAX_ATTEMPTS_PER_IP` (30) per client address in `AUTH_LOGIN_WINDOW` (15 min);
  over either, login answers 429 with `Retry-After`. A success clears the account's count. The
  client address is nginx's `X-Real-IP` (else the TCP peer). An advisory lock per account keeps
  instances from racing past the limit.
- **Password policy** for every new password (create, set, reset, change): at least 12
  characters, at least 5 different ones, not on `AUTH_PASSWORD_COMMON`, not the email or its
  name part. Existing passwords keep working until next changed.
- **`DEPLOY_ENV`** (`local` default, `dev`, `prod`; `deploy.sh` sets it in the clouds): outside
  local, `/docs`, `/redoc` and `/openapi.json` are off, and `AUTH_DEV_HEADERS=true` refuses to
  start. `make contract` still renders the spec (`app.openapi()`).
- Constants in `constants/auth.py`.

### 24. Token issuer, roles and site grants, two-factor sign-in, audit (auth hardening Phases 3-7, contract 0.8.0, 2026-12-14)
- **Token issuer** (`interfaces/identity_provider.py`, `services/identity/`): RS256 access tokens
  for backend-ot, 5 minutes (`iss sub aud azp exp iat nbf jti sid roles site_access site_ids`),
  OIDC discovery at `/api/.well-known/openid-configuration` and keys at
  `/api/.well-known/jwks.json` (current + previous key, `kid` = RFC 7638 thumbprint).
  `GET /api/v1/auth/introspect` turns the session cookie into a token (nginx's login check;
  nginx forwards it to backend-ot). Key: `JWT_SIGNING_KEY` (Secret Manager in the clouds);
  locally generated once into `LOCAL_JWT_KEY_FILE`. The forecast jobs and the AI's tools call
  backend-ot with a read-only service token (`service-account-intelli-gateway`). Switching to
  Keycloak: [IDENTITY.md](IDENTITY.md). Migration `012_identity_links` (`users.idp`,
  `external_subject`).
- **Roles** (migration `013_roles_sites_mfa`; breaking): `super_admin` (accounts, every site),
  `site_admin` (configures its granted sites), `engineer` (works on its granted sites). `monitor` is
  gone (became engineer; the old admin became super_admin). Migration `015_site_admin_role`
  renamed the middle role `admin` to `site_admin` (same permissions; contract 0.8.0). Site
  access: `users.all_sites` or the
  rows of `user_site_grants`; tokens carry it, `get_request_context` uses it. Only super admins
  manage accounts (`/api/v1/users`, `PUT /{id}/sites`, `DELETE /{id}/mfa`) and run all-site
  refreshes; an admin configures (knowledge, AI profile, forecast source) only its sites.
- **Two-factor sign-in** (`auth/totp.py`, stdlib RFC 6238): required for admin and super admin
  (until set up, only `/me`, its setup and logout answer; everything else 403
  `mfa_setup_required`), optional for engineers. Login answers 401 `mfa_required` without a
  code; a code's time step is claimed atomically, so a code works once. Routes `/api/v1/me/mfa/*`.
- **Sessions:** 8 h idle, 7 days absolute (`constants/auth.py`); a role change, password reset or
  second-factor reset ends them. `/api/v1/me/sessions` lists them (browser, address) and logs one
  or all others out.
- **Auth event log** (`auth_events`, kept 30 days, pruned daily by `audit_events_prune_job`;
  `GET /api/v1/audit-events`, super admins, paged with `before`/`next_before`): logins, failures
  (never the typed email), logouts, account, site and second-factor changes. Served in the
  standard `AuditEvent` shape shared with backend-ot (`source` "intelli-gateway", `actor` = token
  sub, `actor_roles` = the role at the time, stored since migration 014; failed and refused logins
  are `outcome` "refused").
- **Cross-site requests:** `api/middleware/cross_site.py` refuses POST/PUT/PATCH/DELETE whose
  Sec-Fetch-Site or Origin says another site (403 `cross_site`); nginx does the same in front.
- **Local tooling:** `manage_users access-token --email ...` (DEPLOY_ENV=local only) prints a
  5-minute token; the root `make e2e`, `e2e-auth`, `seed-edge-site` and `mobile-dev` use it.

### 25. Utility rates for BESS sizing (contract 0.9.0, 2026-12-19, staged, not committed)
- **What:** electricity tariffs from OpenEI's Utility Rate Database (URDB) for the optimizer's
  sizing page. This service is the platform's door to URDB (it holds the key); it stores
  nothing. The page carries the chosen rate to the optimizer, which keeps the copies (the
  optimizer never calls this service).
- **Routes** (any logged-in user): `GET /api/v1/utility-rates?location=|utility=&sector=&radius_miles=`
  (rates in effect now, summaries), `GET /api/v1/utility-rates/{label}` (one rate, normalized:
  energy/demand periods + tiers + 12x24 weekday/weekend schedules, flat demand by month, fixed
  and minimum charges; `unsupported` lists URDB charges the model leaves out, `problems` the
  malformed parts dropped), `GET /api/v1/utility-rates/{label}/status` (ended, superseded by,
  latest revision; `found: false` when URDB no longer has it).
- **Code:** `services/urdb/client.py` (the only code that knows URDB), `schemas/urdb/`,
  `schemas/utility_rates.py`, `interfaces/utility_rate_source.py`, `utility_rates/service.py`,
  `api/routers/utility_rates.py`, `constants/utility_rates.py`. Settings `URDB_*`; without
  `URDB_API_KEY` the routes answer 503 "not set up".
- **Checked on the live API (DEMO_KEY):** the field is `supersedes` (docs: `supercedes`; both
  read); `detail=minimal` has no end date or charges; `effective_on_date` filters to rates in
  effect. An ended PG&E B-19 copy came back ended and superseded by the current B-19.
- **Open:** the cloud secret (`deploy/cloud/`, a separate approved stage); no cache (each call
  reads URDB; free keys allow about 1,000 requests an hour, DEMO_KEY far fewer).

## Decisions made with the user (don't change without asking)
- **intelli-gateway owns PlusDAS users** (login, sessions, per-user data) in its own Postgres;
  backend-ot stays data-only. Individual accounts, roles super_admin | admin | engineer (2026-12-14),
  per-site grants, no self-signup. Session = opaque token in an HttpOnly cookie, only its hash
  stored; backend-ot gets a 5-minute signed token instead (this service is the issuer, built
  so Keycloak can replace it: IDENTITY.md). TOTP required for admins, optional for engineers.
- **Engineer knowledge lives in this service** (its own Postgres), not in backend-ot. Guides are
  scoped **per site device**: (site_id, device_id, point name within the device).
- **Knowledge authoring (2026-11-07):** admins only write and publish; edits are a draft; a
  publish takes the whole site at once (one version; single drafts can be put back first);
  restore = a new version with an old version's content. Older versions can be deleted
  (2026-11-09), never the one the AI uses.
- **Every backend-ot call goes in `services/backend_ot/`.**
- **Site functions (2026-11-08):** backend-ot computes them (option B). backend-ot labels each
  `ai_assistant` (the gateway may use it) and `user_visible` (shown in the historian); the AI uses
  a labelled function only after the site admin approves it in the site profile. This is the one
  place backend-ot carries something for the AI (the user's call).
- **Series data for the AI (2026-11-09):** at most 6 hours; by default the first reading of each
  15 minutes (no avg/min/max), every reading on request; reduced in this service from every
  reading backend-ot returns.
  Longer periods: backend-ot functions that compute the answer.
- **No fake data at runtime** (2026-11-07): backend-ot and the service's Postgres only; test
  doubles live in `tests/doubles/`.
- **Repo conventions over the original guide:**
  - Python 3.11 and pyright, strict except `api/`, `knowledge/`, `prompts/`
  - numbered SQL migrations, not Alembic
  - stdlib JSON logging, not structlog
- **No frameworks:** no LangChain/LangGraph, vector DB, MCP server or queue. Site knowledge is
  sent in full in a cached system block, and a warning is logged above
  `KNOWLEDGE_TOKEN_WARN` tokens.
- **Model:** `claude-opus-5-5`, effort `high`, refusal fallback on (Claude API only).

## Next steps (in order)

The site knowledge, onboarding and answer-cost plan agreed on 2026-11-06 is
[KNOWLEDGE_PLAN.md](KNOWLEDGE_PLAN.md). Build it in its order (section 8):

1. ~~Site profile and sync with admin-approved diffs~~ (done, "7." above; leftovers listed there).
2. ~~Knowledge store in Postgres, draft/publish, code-level import~~ (done, "11." above).
3. ~~Admin API under `/api/v1/sites/{site_id}/knowledge/...`~~ (done with step 2).
4. ~~Site functions~~ (done, "12." above: backend-ot's functions labelled `ai_assistant`,
   approved per site; no gateway library, no bindings).
5. ~~web-plusdas Knowledge pages~~ (done, "11." above).
6. ~~Persistent conversations~~ (done, "17." above); ~~per-site grants~~ (done, "24.").
7. Growth loop: gap log, conversation to note, verified answers.
8. Answer cost: cost logging, direct lookups, answer cache, model per run, budgets.

Also open: run `make test-llm` (the real-Claude test) and keep it passing; cut token use
(`get_device_status` returns about 50 points per device; long point names).

## Known issues and gaps
- **Mode flags look like alarms.** backend-ot's powerflow seed marks every bitfield as an ALARM
  point, so `DERMode` shows up as an "active alarm". Claude explains it correctly, but it is
  noise. This is logged in `TODO_MONOREPO_TASKS.md` and is a backend-ot change.
- **backend-ot gaps the client works around:**
  - point descriptions are only the device profile's one-liner (`profile_point_description`,
    copied since 2026-11-07); the engineer guides cover meaning
  - no stored data quality and no poll history (a device's last reading time stands in for comms
    health)
  - no min/max/avg endpoint (history is summarized on the client)
- **Free Open-Meteo is non-commercial only:** prod needs a paid key or a self-hosted server
  (startup warns, item 22).
- **Not built yet:**
  - SSO / an external identity provider: the switch to Keycloak is written up in
    [IDENTITY.md](IDENTITY.md) (a new `IdentityProvider` implementation, backend-ot's
    AUTH_ISSUER). Passkeys (WebAuthn), and a mobile-app login (needs OAuth Auth Code + PKCE:
    the Keycloak switch).
  - TOTP secrets are stored unencrypted in Postgres (a database dump reveals them).
  - The AI's tools call backend-ot with the service token, not the asking user's: the gate
    and `tools/authz.py` limit them to the user's sites here.
  - OpenTelemetry (`utils/telemetry.py` is a no-op hook)
  - tools that perform actions; any such tool needs explicit human approval

## Useful commands

```sh
make -C services/intelli-gateway lint typecheck test       # test doubles, scripted Claude, no network
make -C services/intelli-gateway test-integration          # Postgres tests (Docker, throwaway DB)
make -C services/intelli-gateway test-llm                  # real Claude API (costs tokens)
make -C services/intelli-gateway contract                  # after any API change
make check-boundaries                                      # repo-wide boundary check
# ask a question (dev stack running, ANTHROPIC_API_KEY set, site 1002 onboarded): log in, then ask
curl -c cookies.txt -X POST localhost:8030/api/v1/auth/login -H 'Content-Type: application/json' \
  -d '{"email": "demo@plusdas.local", "password": "demo-password"}'
curl -b cookies.txt -X POST localhost:8030/api/v1/sites/1002/ask -H 'Content-Type: application/json' \
  -d '{"question": "Is BESS 1 healthy right now?"}'
```
