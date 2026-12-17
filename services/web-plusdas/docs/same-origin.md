# Same-origin API calls (no CORS)

The browser only ever calls the APIs on **its own origin**: backend-ot under `/api`, the
powerflow simulator (the Simulation page) under `/powerflow-api`, and intelli-gateway (login, the
user's data, the PV forecast) under `/intelli-gateway-api`. Something on that origin forwards them
server-side (`/powerflow-api/x` becomes powerflow's `/api/x`, `/intelli-gateway-api/x`
intelli-gateway's `/api/x`), so the browser never makes a cross-origin request and no backend
needs CORS configuration (none has any). Same origin is also what makes the login work: the
session is a cookie the browser sends to all three by itself.

## The login check (container only)
PlusDAS users live in intelli-gateway. Its login sets an HttpOnly, SameSite=Lax cookie (path `/`).
nginx checks it before forwarding `/api` and `/powerflow-api` (`auth_request` to the gateway's
`/api/v1/auth/introspect`): no valid session, 401; an admin without two-factor sign-in, 403. A valid
answer carries a 5-minute access token (`X-Auth-Token`, a JWT the gateway signs), which nginx sends
to backend-ot as `Authorization: Bearer` (replacing any the client sent; the browser never sees it;
backend-ot refuses every request without one). It is cached per session for 10 s, never a 401, and
nothing gets through while the gateway is down. `/api/healthz` and `/powerflow-api/health` stay
open, and `/api/edge/` carries the edge boxes' own tokens. `/intelli-gateway-api` is checked by the
gateway itself; the token exchange is 404 from outside. A POST/PUT/PATCH/DELETE from another site
(Sec-Fetch-Site, else Origin) is refused (403). The Vite dev server (`make run`) forwards `/api` to
the dev stack's nginx (5173), so the same check applies.

| Where | Serves the SPA | Forwards `/api/*` to backend-ot |
|---|---|---|
| Container (`make up`, root `make up`, production) | nginx on :8080, non-root (host 5173; 80 on the cloud VM) | nginx `proxy_pass ${API_UPSTREAM}` (docker/nginx/default.conf.template) |
| Dev server (`make run`) | Vite on :5174 | Vite proxy, target `WEB_PLUSDAS_DEV_API_TARGET` (default `http://localhost:8000`) |
| Production behind the platform reverse proxy | nginx, same as the container | same, with `API_UPSTREAM` pointing at backend-ot |

`API_UPSTREAM` per environment: dev stack `http://backend-ot:8000` (deploy/compose/
web-plusdas.dev.override.yaml); standalone `make up` `http://host.docker.internal:8000`
(`WEB_PLUSDAS_API_UPSTREAM`).

| Where | Forwards `/powerflow-api/*` to powerflow's `/api/*` |
|---|---|
| Container | nginx `proxy_pass ${POWERFLOW_UPSTREAM}/api/` — dev stack `http://powerflow:8000`, standalone `http://host.docker.internal:8020` (`WEB_PLUSDAS_POWERFLOW_UPSTREAM`) |
| Dev server (`make run`) | Vite proxy with a path rewrite, target `WEB_PLUSDAS_DEV_POWERFLOW_TARGET` (default `http://localhost:8020`) |

The SPA's base for it is `getRuntimeConfig().powerflowBaseUrl` (`APP_POWERFLOW_BASE_URL`,
default `/powerflow-api`), used only through `powerflowClient` in `src/api/client.ts`.

| Where | Forwards `/intelli-gateway-api/*` to intelli-gateway's `/api/*` |
|---|---|
| Container | nginx `proxy_pass ${INTELLI_GATEWAY_UPSTREAM}/api/` — dev stack `http://intelli-gateway:8000`, standalone `http://host.docker.internal:8030` (`WEB_PLUSDAS_INTELLI_GATEWAY_UPSTREAM`) |
| Dev server (`make run`) | Vite proxy with a path rewrite, target `WEB_PLUSDAS_DEV_INTELLI_GATEWAY_TARGET` (default `http://localhost:8030`) |

The SPA's base for it is `getRuntimeConfig().intelliGatewayBaseUrl` (`APP_INTELLI_GATEWAY_BASE_URL`,
default `/intelli-gateway-api`), used only through `intelliGatewayClient` in `src/api/client.ts`.

## Rules

- **Never build an absolute API URL.** Every call goes through `src/api/client.ts`, whose base
  is `getRuntimeConfig().apiBaseUrl` (default `/api`). There are no `VITE_*` variables: the base
  comes from `/config.js` at runtime (`APP_API_BASE_URL` in the container), so one image works in
  every environment. Keep that value a same-origin path.
- **Never put a trailing slash on an API path in `src/api/*`.** Write `/sites`, not `/sites/`.
  backend-ot's routes have no trailing slash, and FastAPI's `redirect_slashes` answers a slashed
  path with a `307` to the unslashed one. Behind nginx that redirect stays on the web origin
  (nginx passes `Host` through), but it is a wasted round trip. In dev, the Vite proxy's
  `followRedirects: true` absorbs it server-side as a safety net.
- **Streaming (SSE) goes through the same proxy.** `src/api/sse.ts` reads server-sent events with
  `fetch`. nginx serves `/api/modbus-live-stream-raw-registers/` with buffering off; a new
  streaming route needs the same treatment in the nginx template.

## Why not CORS

The old setup set `VITE_RTAC_SERVER_BASE_URL=http://localhost:8000`, which baked a cross-origin
URL into the bundle, and the browser blocked it (backend-ot sends no `Access-Control-Allow-Origin`).
Adding CORS to backend-ot would make the frontend's deployment a backend concern. Same-origin
keeps the API contract as the only coupling between the two (see `contracts/README.md` at the
repo root).
