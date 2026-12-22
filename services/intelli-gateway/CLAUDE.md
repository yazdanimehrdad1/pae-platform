# intelli-gateway

The AI helper for site engineers: Claude answers questions about a generation site using
read-only tools. It is a hand-written tool-use loop with no agent frameworks. The tool layer is
MCP-ready.

**Owns:**
- the Claude integration (`services/claude/client.py`)
- the agent loop and the **saved conversations** (`services/postgres/conversation_store.py`,
  migration `008_conversations`): per user and site, the raw history plus one turn record per
  question (what the AI read: tools and arguments, never values; tokens; the user's 👍/👎).
  Its user can rename it or delete it for good (its turns go too); otherwise it is kept (no
  automatic retention yet). Asking needs a real user (session,
  or a numeric `X-User-Id` in dev-header mode); a user sees only their own conversations, for
  the sites they can access. API `/api/v1/sites/{id}/ask`, `/api/v1/conversations`.
- **per-user ask limits** (`interfaces/ask_limiter.py`, `services/postgres/ask_limiter.py`,
  migration `010_ask_limits`): at most `ASK_QUOTA_PER_HOUR` (30) asks in any rolling hour and one
  ask running at a time, kept in Postgres so every instance shares them; over it, `/ask` answers
  429 with `Retry-After`. Only an ask that reaches Claude counts (failed ones too); `ask_events`
  is kept as a usage log. A running ask holds a lease (`AGENT_TIMEOUT_S` + 60 s) that expires
  on its own if its instance dies.
- the tool layer and its authorization
- engineer-written knowledge: site prompts (the admin's general information about the site, as
  named texts in order, first in the AI's site context, each optionally linked to points, site
  functions, documents and device ratings), point guides (meaning, limits, and per
  state, alarm bit or vendor fault code: message, severity, causes, checks, safety note), manuals, IM scripts, procedures,
  experience notes and device ratings, in its own Postgres (`knowledge/`, migration
  `006_knowledge`; `007_site_prompts` renamed stored site scripts). Admins edit a draft and publish the whole site at once; the AI reads only
  the published version (`knowledge/published_store.py`). Guides are keyed per site device by
  the point's name within the device. API `/api/v1/sites/{id}/knowledge`, CLI
  `python -m intelli_gateway.manage_knowledge` (JSON export/import; never commit those files).
- the HTTP API under `/api/v1`
- **site profiles** (`site_profile/`, migration `005_site_profiles`): the approved copy of each
  site's facts from backend-ot. The AI reads site data only through `site_profile/gate.py`
  (approved sites, devices and points); backend-ot changes wait until a site admin approves
  them (admin API `/api/v1/site-profiles` and `/api/v1/sites/{id}/profile/...`, or the CLI
  `python -m intelli_gateway.manage_site_profiles`). Plan: [docs/KNOWLEDGE_PLAN.md](docs/KNOWLEDGE_PLAN.md).
- **site functions for the AI:** which of backend-ot's site functions the AI may run. backend-ot
  computes them and labels each `ai_assistant`; the profile copies only those, and each is
  approved like a point. Tools `list_site_functions` / `run_site_function`, and the admin's
  `POST /api/v1/sites/{id}/functions/{name}/test-run`, share `site_profile/functions.py`
  (window limits; a series function at most `TOOL_SERIES_MAX_HOURS`, 6). backend-ot computes
  the functions; this service only reduces a series: the first reading of each 15-minute
  interval (the default) or every reading (`resolution: raw`), plus its gaps and coverage. The
  test-run also returns backend-ot's untouched result (`backend_ot_result`, never sent to the AI)
  so the admin page can check the reduction.
- **PlusDAS users** (`auth/`, migration `003_users`): accounts (signed in by email address; admin-created with
  `manage_users`, no self-signup), login and sessions (an opaque token in an HttpOnly cookie; only
  its SHA-256 is stored), and per-user data next. `get_request_context` takes the user from the
  cookie; the `X-*` dev headers work only while `AUTH_DEV_HEADERS` is on, and only with
  `DEPLOY_ENV=local` (outside local it refuses to start, and `/docs` and `/openapi.json` are off).
  **Roles** (migrations `013_roles_sites_mfa`, `015_site_admin_role`): `super_admin` (accounts,
  every site), `site_admin` (configures its granted sites), `engineer` (works on its granted sites); site access is
  `users.all_sites` or `user_site_grants`. **Two-factor sign-in** (`auth/totp.py`, TOTP): required
  for site admins and super admins (403 `mfa_setup_required` until set up), optional for engineers.
  Sessions end after 8 h unused or 7 days; the auth event log (`auth_events`) records logins and
  account changes, kept 30 days, pruned daily (`audit_events_prune_job`); super admins read it at
  `GET /api/v1/audit-events` in the standard `AuditEvent` shape shared with backend-ot (actor =
  token sub, the actor's role at the time). **Token issuer** (`services/identity/`, behind `interfaces/identity_provider.py`):
  `/api/v1/auth/introspect` turns the cookie into a 5-minute RS256 token that nginx forwards to
  backend-ot (OIDC discovery + JWKS under `/api/.well-known/`); calls of its own to backend-ot
  carry a read-only service token. Key `JWT_SIGNING_KEY` (generated locally). Keycloak switch:
  [docs/IDENTITY.md](docs/IDENTITY.md). Unsafe methods from another site are refused
  (`api/middleware/cross_site.py`).
  **Login limits** (`services/postgres/login_limiter.py`, migration `011_login_attempts`): 5
  attempts per account and 30 per client address (`X-Real-IP` from nginx) in 15 minutes, then
  429 with `Retry-After`; a new password must pass the policy in `auth/service.py::_check_password`
  (constants in `constants/auth.py`).
- the **PV forecast** (`solar_forecast/`, see its README.md): per-site PV power forecasts with a
  replaceable source (Open-Meteo now), refreshed by a lifespan task, stored in this service's
  own Postgres (`services/postgres/`, numbered SQL migrations applied at startup)
- the **load forecast** (`load_forecast/`, see its README.md, migration `009_load_forecasts`):
  a similar-day profile of the site's total load, built from one point per site that its admin
  chooses (stored here, not in backend-ot). Temperature correction is marked `Option 3:`, not built.
- **utility rates** (`utility_rates/`, `services/urdb/`): electricity tariffs from OpenEI's
  Utility Rate Database for the BESS sizing page, normalized (`schemas/utility_rates.py`).
  Read-only and stored nowhere here: the page hands the chosen rate to the optimizer. API
  `/api/v1/utility-rates` (search, one rate, `/status`: ended or superseded). Key
  `URDB_API_KEY`; without it the routes answer 503 "not set up".

**Does NOT own** (it reads them over the network, next step):
- site, device, point, reading and alarm data, which belong to backend-ot. Every backend-ot call
  goes through one package, `services/backend_ot/` (client + connector); nothing else may
  talk to backend-ot. Its response models are in `schemas/backend_ot/`.
- writes to plant systems: every tool is read-only, and no tool executes anything

**Where things stand:** read [docs/PROGRESS.md](docs/PROGRESS.md) first. It covers what is
done, what is staged or uncommitted, the next steps in order, and the known issues. Update it
when a step lands.

## Commands
Run from the repo root as `make -C services/intelli-gateway <target>` (or `make <target>` here).
Recipes run in Git for Windows' sh. `make help` lists every target.
- **Setup:** `make install` runs uv sync into `.venv`. Add dependencies with `uv add` /
  `uv add --dev`, but ask the user first.
- **Checks:**
  - `make lint` (ruff, blocking) · `make format`
  - `make typecheck` (pyright; strict everywhere except `api/`, `knowledge/`, `prompts/`)
  - `make test` (pytest, no Docker, test doubles from `tests/doubles/`, scripted LLM)
- **`make test-integration`:** Postgres tests on a throwaway container stack
  (`compose.test.yaml`, tmpfs, no host ports, torn down after).
- **`make test-llm`:** calls the real Claude API, which costs tokens. It needs
  `ANTHROPIC_API_KEY`, and the test is skipped unless `RUN_LLM_TESTS=1` (the target sets it).
- **`make run`:** the API on the host at http://127.0.0.1:8030. It needs `DATABASE_URL` and a
  reachable backend-ot (the dev stack's, on ports 5437 and 8000): there are no fictional sites.
- **Running it:** development normally uses the whole platform via `make up` at the repo root.
  `make up` / `down` / `logs` here run the service alone on host port `INTELLI_GATEWAY_HTTP_PORT`
  (8030) with its Postgres on `INTELLI_GATEWAY_POSTGRES_PORT` (5437), and refuse while the root
  dev stack runs.

## Contracts
- **Provides:** `contracts/openapi/intelli-gateway.openapi.json`, generated by `make contract`.
  `tests/test_contract.py` fails while it is stale. The version is `API_VERSION` in `src/intelli_gateway/app.py`.
- **Consumes:** `contracts/openapi/backend-ot.openapi.json`
  through strict response models. It never imports backend-ot code.

## Rules (from the design; don't change them without asking)
- **Layout (same as backend-ot):** Pydantic models only in `schemas/`, Protocols only in
  `interfaces/`, external clients only in `services/<system>/`, routers only in `api/routers/`,
  logging and exceptions in `utils/`, every test double in `tests/doubles/` (never in `src/`). Feature folders (`agent/`,
  `tools/`, `knowledge/`, `prompts/`, `solar_forecast/`, `load_forecast/`, `site_profile/`,
  `utility_rates/`) hold functions only.
- **PV forecast:** routers and tools call only `ForecastService`. Only `services/<provider>/` (and
  its wire-format models in `schemas/<provider>/`) knows a provider's format. Every source returns
  the normalized `PVForecast`; a new one is a file + a `registry.py` entry + config, and must pass
  `tests/test_forecast_source_contract.py`. The free Open-Meteo API is non-commercial only.
- **Claude client:** only `services/claude/client.py` imports `anthropic`. The model, effort and
  limits come from `config.py`, never hard-coded elsewhere.
- **Site profile gate:** tools and the agent service get the gated `SiteDataConnector`
  (`wiring.py`); only `SiteProfileService` reads the ungated one. Never copy network or Modbus
  details into a profile, and a sync never changes an approved profile: only an approval does.
  The gate also runs only approved site functions (approved device, declared parameters).
- **Agent loop:** the loop talks to tools only through `ToolProvider` (`list_tools` /
  `call_tool`). Never call tool functions directly.
- **Tools:**
  - nothing in `tools/` imports FastAPI, request objects or module-level state
  - a tool gets its validated input and a `RequestContext`; the site comes from the context,
    never from arguments
  - every call goes through `tools/authz.check`
  - expected failures raise `ToolError(error, hint)`; the provider turns every error into a
    result and never raises to the loop
  - outputs are bounded: row limits, summarized history, truncated text
- **Read-only:**
  - no raw-SQL tool and no write tool
  - a future action tool needs explicit human approval; don't build one in v1
- **Keep the three MCP concepts separate:** `tools/` (tools), `knowledge/` (resources),
  `prompts/` (prompts).
- **No frameworks:** no LangChain/LangGraph, vector DB, MCP server or queue unless asked.
- **No fake data at runtime** (decided 2026-11-07): the service always reads backend-ot (through
  the gate) and its own Postgres; `DATABASE_URL` is required; no fake forecast source, no
  in-memory fallback store, no switch to fictional sites. Fictional sites, in-memory stores and
  fake sources exist only in `tests/doubles/`, for tests (`doubles/services.py::build_test_services`).
- **No real plant data** in the repo, tests included.

## Gotchas
- **Error text a client sees:** 4xx errors show their message (write it for the user). Errors
  about a system this service depends on (503: backend-ot, Claude, forecast sources, config)
  show only the error's `public_message` (`utils/exceptions.py`, a class default or one given
  at the raise); their detail is logged (`request_failed`) with the request id, which every
  error body carries. A bug answers a JSON 500 (`api/middleware/request_id.py`). Never put
  paths, status codes or setting names in a `public_message`.
- **Prompt cache order:** tools (sorted), then the static system block, then the site block
  (`cache_control`), then messages. Anything that varies per request (the current time, ids)
  goes in the user turn, never in the system prompt. Check `usage.cache_read_input_tokens`.
- **History is append-only:**
  - assistant content is stored exactly as returned (thinking blocks included), and earlier
    turns are never edited
  - a stopped run (timeout, max iterations) closes dangling `tool_use` blocks with error results
  - the next question extends a trailing user turn rather than adding a second one
  - Claude sees only the last `AGENT_HISTORY_MAX_TURNS` (10) questions, cut only where a
    question starts (`agent/loop.py::recent_history_start`); the whole history stays saved.
    Past the cap the cut moves every ask, so earlier messages are no longer a cache hit
- **No URLs in logs:** `httpx`/`httpcore` are held at WARNING (`utils/logger.py`): Open-Meteo's
  and URDB's API keys travel in the query string. The URDB client raises `from None` so an
  httpx error (which carries the URL) never reaches a traceback.
- **Refusal fallback:** `fallbacks: "default"` is Claude API only. On Bedrock, Vertex or
  Foundry, switch to the SDK's client-side middleware in `services/claude/client.py`. After a mid-output
  fallback, `echo_content` drops the declined model's non-text blocks before the marker.
- **Missing credentials** surface as a 503 on the first `/ask` (the SDK raises `TypeError`),
  not at startup.
- **The tests' fictional sites are a plant model** (`tests/doubles/site_data.py::PlantModel`): derived points read other
  points (INV2 status from cabinet temperature, POI = sum). Tests assert on its values at
  `tests/doubles/fakes.py::FIXED_NOW`, so changing a signal can move many tests.
- **One ask at a time per user** (the ask lease), so a user can't run two asks on the same
  conversation at once. A lease that outlives its ask (instance crash) blocks that user's next
  ask until it expires (`AGENT_TIMEOUT_S` + 60 s).
