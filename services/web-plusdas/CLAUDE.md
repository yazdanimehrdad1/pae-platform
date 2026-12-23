# web-plusdas

Owns: the PAE platform UI, a Vite + React 18 + TypeScript single-page app (shadcn/ui, Tailwind 3,
React Query, react-router v6). It is built to static files, served by nginx, and nginx also
proxies `/api/*` to backend-ot on the same origin.
Does NOT own: any API or data (backend-ot owns sites/devices/points/readings/streaming), the
API contract (backend-ot publishes it), or the production reverse proxy in front of it.

## The invariant: this service stays extractable. Read this first
It must stay possible to move this directory into its own repo with
`git subtree split --prefix=services/web-plusdas` in an afternoon. So:
- **It depends only on `contracts/` and its own files.** Never import from, reference, or read
  `services/<other>/` (`../backend-ot/...`, a tsconfig/vite alias into another service, a
  Dockerfile `COPY` from outside). Talk to backend-ot over HTTP, at `/api` only.
- **Nothing outside this directory imports from it.** Scripts and other services never read
  its files (the dev stack's `deploy/compose/` include is the one exception).
- **Everything it needs lives here:** package.json, package-lock.json, tsconfig, eslint config,
  Dockerfile, Makefile, compose.yaml, .env.example. No root package.json and no workspace
  (npm/pnpm/yarn/Turbo/Nx): the root coordinates only through its Makefile and deploy/compose/.
- **Docker build context is this directory.** `contracts/` is NOT in it, so the generated API
  types are committed here (`src/api/generated/`), never read from `../../contracts` at build
  time. `scripts/api-types.mjs` is the one place that knows the contract's path; on extraction,
  only it (or the `@contracts/backend-ot` alias) changes.
- `make check-boundaries` (root) enforces the path rules for *.ts/*.tsx/*.js/package.json/
  tsconfig*.json: a `../` path may leave this service only into `contracts/`.

## Commands
Run from the repo root as `make -C services/web-plusdas <target>` (or `make <target>` here). Same
Makefile on Windows: it runs recipes in Git for Windows' sh. `make help` lists all. **npm only**:
dependencies are pinned in `package-lock.json`; host targets run `npm ci` first when
`node_modules` is missing or stale. Node **24** (`.nvmrc`, `engines`). Ask before adding a dependency.
- Setup: `make install` (`npm ci`).
- Lint: `make lint` (`eslint .`, 0 errors required, pre-commit enforced) · `make lint-fix` /
  `make format` (`eslint --fix`; there is no Prettier).
- Types: `make typecheck` (`tsc -p tsconfig.app.json --noEmit`, blocking; root `make check` runs it).
- Tests: `make test` runs the API-types drift check, then vitest. **Tests live in `tests/`, never in
  `src/`**: `tests/` mirrors `src/` (`src/api/sld.ts` -> `tests/api/sld.test.ts`) and imports the
  code through `@/` (no relative imports into `src/`). Node by default, `// @vitest-environment jsdom`
  for a test that needs a DOM; setup in `tests/setup.ts`. `tests/` is typechecked and linted but not
  shipped (`.dockerignore`). No Docker. `make test-integration` runs `scripts/check_same_origin.mjs`
  against the **running** container (SPA fallback, cache headers, `/config.js`, `/api/healthz` +
  `/api/sites` through the web origin (401 without a session; 200 after logging in as the dev
  stack's demo user, `demo@plusdas.local`, which the gateway creates at startup), plus `/powerflow-api/health` and
  `/intelli-gateway-api/healthz`).
  It needs the dev stack up.
- Layout: `make test-layout` (Playwright, `tests/layout/`, Chromium only) opens every page at phone,
  tablet and laptop widths and fails when the page itself scrolls sideways or content sticks out
  of its box; screenshots land in `test-results/layout/` (gitignored). It needs a running UI
  (`make run`, or `LAYOUT_BASE_URL=http://localhost:5173` for the container) with the dev stack
  up and seeded. It logs in as the dev stack's admin (`admin@plusdas.local`; `LAYOUT_EMAIL` /
  `LAYOUT_PASSWORD` for another account). Not part of `make test` or CI.
- API types: `make api-types` regenerates `src/api/generated/{backend-ot,powerflow,intelli-gateway,optimizer}.ts` after a
  contract changes (`make test` fails until you do). Then fix whatever `make typecheck` reports.
- Dev server: `make run` (Vite on http://localhost:**5174**, `/api` proxied to
  `WEB_PLUSDAS_DEV_API_TARGET`, default `http://localhost:8000` = the dev stack's backend-ot).
- Development normally uses the whole platform from the **repo root** (`make up`, UI on
  http://localhost:5173). Running this service alone is the exception: `make down` at the root
  first. `build`/`rebuild`/`up` refuse while the dev stack runs.
- Standalone container: `make up` / `down` / `logs` / `ps` / `restart` / `clean` (`compose.yaml`,
  project `web-plusdas`, host port `WEB_PLUSDAS_HTTP_PORT`=5173, nginx upstream
  `WEB_PLUSDAS_API_UPSTREAM`, default `http://host.docker.internal:8000`). `down-all` is destructive:
  only when the user asks.
- Checks: the root `test-runner` agent runs lint/tests and reports only failures.

## Layout
Dependencies point one way: `app` → `features` → `api` / `shared` / `components` / `lib`.
`src/mocks` is imported only by features.
- `src/main.tsx`: entry. `src/app/`: the shell. `App.tsx` composes `providers.tsx` (React Query,
  theme, auth, notes sidebar, toasters) and `routes.tsx` (lazy pages, wrapped in an
  `ErrorBoundary` keyed on the path). Also `layout/` (`DashboardLayout`, `AppSidebar`) and
  `NotFoundPage.tsx`. Only `app/` may import across features.
- `src/api/`: the only place that calls the backend. `client.ts` (`request`, `client.get/post/put/
  delete/action`, a failed call throws `ApiError` with FastAPI's `detail` and `status`, `getErrorMessage`
  reads it; React Query never retries a 4xx, `app/queryClient.ts`), one module per resource (`sites.ts`,
  `devices.ts`, `historian.ts`, `modbusStream.ts`, `alarms.ts`, `sld.ts`, `reports.ts`), `sse.ts` (fetch-based server-sent events),
  `types/<resource>.ts` (wire aliases, view models, SSE payloads), `generated/backend-ot.ts`
  (generated, don't edit). Pages use them through React Query. To add or change a call, use the
  `add-api-call` skill.
- `src/features/<feature>/`: page(s) plus their `components/` (dialogs too), `hooks/`, `lib/` (pure
  logic, no React) and `types.ts` (types only that feature uses). A type used by one file stays in that file.
- `src/mocks/`: **all** fake data and fake behavior (empty right now; the rules stay for the next mock).
  `grep -r "@/mocks" src` shows what is still mocked, and `src/mocks/README.md` lists each mock
  with the backend gap it waits on. ESLint blocks `@/mocks` in `src/api` and `src/components`.
- `src/shared/`: what 2+ features use: `components/` (asset tree, spreadsheet grid, theme, severity indicator, time zone toggle and picker, the line-style popover `SeriesStylePopover`), `lib/` (alarm severity, site time, zoned wall time, time zone list, line styles `seriesStyles.ts` (Historian and the optimizer formulation chart),
  number/date formats `format.ts`, the chart palette `chartPalette.ts`, time ranges),
  `contexts/` (auth, notes sidebar), `hooks/`, `config/` (runtime config, device-type icons, every polling interval `polling.ts`).
  It never imports features.
- `src/components/ui/`: shadcn components (generated, keep edits minimal; `components.json`
  hooks alias is `@/shared/hooks`). `src/lib/utils.ts`: shadcn's `cn`.
- `docker/`: `Dockerfile` (node:24 build → nginx 1.30 serve, non-root: `nginxinc/nginx-unprivileged`, uid 101, listens on 8080; only `/config.js` is writable), `nginx/default.conf.template`,
  `config.js.template` + `40-app-config.sh` (writes `/config.js` at container start).
- `docs/`: `same-origin.md` (why no CORS), `backend-gaps.md` (what the mocked pages need from
  backend-ot).

## Runtime config and same-origin (details: `docs/same-origin.md`)
- **No build-time configuration.** No `VITE_*` variables and no `import.meta.env` reads. Runtime
  values come from `window.__APP_CONFIG__`, set by `/config.js` before the bundle loads, and are
  read only through `getRuntimeConfig()` (`src/shared/config/runtime.ts`). To add a value, add it
  there, to `docker/config.js.template` + `40-app-config.sh` (the envsubst list), to
  `public/config.js` (dev default), and to `.env.example`.
- **API calls are same-origin only:** backend-ot at `/api/...` (`client`) and the powerflow
  simulator at `/powerflow-api/...` (`powerflowClient`, forwarded to powerflow's `/api`; the
  Simulation page), and intelli-gateway at `/intelli-gateway-api/...` (`intelliGatewayClient`,
  forwarded to its `/api`; login, the user's data, the PV forecast, AI site profiles), and the optimizer
  at `/optimizer-api/...` (`optimizerClient`, forwarded to its `/api` with the user's access token, which
  it passes on to backend-ot; the Optimizer pages, `features/sizing/`: `/optimizer` with its two tools, BESS sizing at `/optimizer/sizing` (old `/sizing` redirects) and Run optimization at `/optimizer/run`, the EMS backtest on a sizing study or inputs entered there; each result's "Show the formulation" opens `/optimizer/run/formulation` (the request goes as router state) or `/optimizer/sizing/formulation?study=`). Never an absolute URL, never CORS. Never put a trailing slash on an API path
  (backend-ot 307s it).
- **Security headers** (CSP, nosniff, Referrer-Policy, X-Frame-Options) live in
  `docker/nginx/security-headers.conf`, included at the server level and in every location that
  sets its own `add_header` (nginx drops the inherited ones there): a new such location includes
  it too. The CSP allows only same-origin scripts (no inline, no eval), connections and images
  (plus data:/blob:); a new need shows as a CSP violation in the browser console.
- A new **streaming** route needs its own nginx location with `proxy_buffering off` (like
  `/api/modbus-live-stream-raw-registers/`).
- **Upstreams resolve per request** (`resolver ${NGINX_RESOLVER}`, default Docker's
  `127.0.0.11`): every `proxy_pass` goes through a `set $..._upstream` variable, so nginx starts
  even while an upstream is down (that route answers 502 until it's back). With a variable,
  `proxy_pass` doesn't swap URI prefixes, so a prefix change is a `rewrite ... break` (see
  `/powerflow-api/`). A new upstream route follows the same pattern. `127.0.0.11` exists only on
  a user-defined Docker network (compose always makes one); a bare `docker run` on the default
  bridge must pass `-e NGINX_RESOLVER=<dns>` or every proxied route answers 502.

## Contracts (rules: `contracts/README.md`, procedure: root `contracts` skill)
- **Consumes** `contracts/openapi/backend-ot.openapi.json`, `powerflow.openapi.json`,
  `intelli-gateway.openapi.json` and `optimizer.openapi.json` through generated types
  (openapi-typescript, `make api-types`), imported only as `@contracts/<service>`. Wire types in `src/api/types/` are aliases of
  generated schemas (`components['schemas'][...]`), never hand-written. The exceptions are UI view
  models (`Site`, `Device`, ...) and the SSE event payloads, which the contract doesn't describe.
- Option lists for contract enums are `Record<Enum, Label>` (e.g. `DEVICE_TYPE_LABELS`), so an
  enum change in backend-ot fails `make typecheck` here.
- A route that isn't in the contract can't be called: backend-ot adds it first. What the mocked
  pages need is in `docs/backend-gaps.md`.
- Provides no contract (no `contract` target).

## Screen sizes
Mostly used on laptops and tablets; phones must stay organized. Three layouts on Tailwind's
default breakpoints: phone `< md` (768px), tablet `md` to `< xl` (1280px, so 1024 landscape is a
tablet), laptop `xl` and up. A phone turned sideways (height < 500px, width < 1024px) is a phone
too, which `md:` alone can't see: phone-only behaviour that must hold sideways uses
`useBreakpoint()` (`src/shared/hooks/useBreakpoint.tsx`) or the
`[@media(max-height:499px)_and_(max-width:1023px)]:` variant. Otherwise prefer `md:`/`xl:` classes.
- The shell (`DashboardLayout`, `data-shell` attribute): laptop = nav column + Notes column; tablet
  = icon rail + drawers (nav, Notes); phone = `MobileTopBar` + drawers. Side panels inside pages
  follow suit: Historian's Trends panel and Live Data's Asset Tree are drawers below laptop width.
- Editing tools are view-only on phones: wrap them in `HideOnPhone` (optionally with
  `note={EDIT_ON_LARGER_SCREEN}`); grids take `readOnly`.
- Pages fill `main` with `h-full` (never `h-screen` or `calc(100vh - …)`), headers and toolbars
  `flex-wrap`, fixed-width controls `w-full sm:w-…`, wide tables and grids scroll inside their own box.
  Hover-only controls need `[@media(hover:hover)]:` so touch screens still see them.

## Gotchas
- `strict: true` in `tsconfig.app.json` (src and tests). Fields with a server-side default are
  optional in the generated types even though the server always sends them: read them through one
  guard (`devicePointGroups`, `panelsOf`, `isStoredDocument`/`isStoredPrompt`) rather than `!`.
- Login is real: PlusDAS users live in intelli-gateway (`shared/contexts/auth.tsx` = `AuthProvider`, `shared/hooks/useAuth.ts` = the context and `useAuth`, `src/api/me.ts`). The
  session is an HttpOnly cookie (code never sees a token); any 401 sends the user to `/login`. nginx
  checks the session before `/api`, `/powerflow-api` and `/optimizer-api` (`auth_request` to the gateway's
  `/api/v1/auth/introspect`, which answers a 5-minute access token that nginx sends to backend-ot as
  `Authorization: Bearer`, replacing the client's; 10 s cache, no stale answers while the gateway is
  down; the exchange itself is 404 from outside; `/api/healthz` and `/powerflow-api/health` stay open, and so does `/api/edge/`, where
  edge muxes (boxes on site) call backend-ot with their own token, which backend-ot checks; the
  `readyz` checks are 404 here, internal only). Login, logout and password change are rate-limited per
  client address (10 a minute, JSON 429). The client address (`$client_ip`, sent as `X-Real-IP`) is
  the TCP peer, or behind prod's Google load balancer the address it appended to X-Forwarded-For.
  POST/PUT/PATCH/DELETE from another site (Sec-Fetch-Site, else Origin vs Host) get 403 `cross_site`
  (`$cross_site` map). `/api/edge/` is rate-limited per address (10/s, burst 100). The Vite dev
  server (`make run`) forwards `/api` to the dev stack's nginx (5173), so it needs the stack up.
- Roles (intelli-gateway): `super_admin` (accounts, every site), `site_admin` (configures its
  granted sites), `engineer` (works on its granted sites); `isAdminRole()` in `shared/hooks/useAuth.ts`.
  The `User` carries `allSites`/`siteIds` and the two-factor state: an admin without it set up sees
  only `features/settings/MfaSetupRequiredPage.tsx` (DashboardLayout). Login asks for the
  authenticator code when the gateway answers 401 `mfa_required` (`errorCode()` in `api/client.ts`).
  Settings has two-factor sign-in and the logged-in sessions; Users (super admins) has site grants
  and two-factor reset. Audit log (`features/audit/`, admins) merges every service's audit log
  (`auditEventsApi`, the shared `AuditEvent` shape, kept 30 days) newest first
  (`lib/mergeAuditEvents.ts`): backend-ot's site changes (admins: their sites) and
  intelli-gateway's logins and account changes (super admins only).
- The user's data is on the server, not in localStorage: trends (`features/historian/hooks/useSavedTrends.ts`),
  notes (`features/notes/hooks/useNotes.ts`) and preferences (`shared/hooks/usePreference.ts`: time zone
  mode, last site, discrete mode, Live Data configs, the Sites page order `sites.order`). Only per-browser things stay in localStorage
  (theme, sidebar and notes panel collapsed). The first login in a browser imports its old
  localStorage data once (`app/useBrowserDataImport.ts`).
- Accounts: super admins manage them on the Users page (`features/users/`, `usersApi`); everyone changes
  their own password in Settings. No self-signup.
- AI Site Profiles (`features/site-profiles/`, `siteProfilesApi`, admins only): what intelli-gateway's AI
  may see of each site. Review the changes it read from backend-ot and approve them; the first approval
  onboards a site. Reading backend-ot changes nothing for the AI; only an approval does. Approve sends the
  reviewed `fetched_at`, and a 409 means backend-ot was read again: refetch and review.
  Its Knowledge tab (`features/site-profiles/components/knowledge/`, `knowledgeApi`) edits the site's engineer
  knowledge (point guides, documents, device ratings) as a draft; "Review & publish" makes the whole
  draft what the AI uses. Every edit sends `draft_revision` and gets the whole new state back; a 409
  reloads the draft (`useKnowledgeEdit`). "What the AI knows" also lists the approved site functions
  (backend-ot's, labelled for the AI) with "Try it" (`siteProfilesApi.testRunFunction`), which shows
  the result exactly as the AI gets it.
- Site functions in the historian: `siteFunctionsApi.list` drops the ones backend-ot marks
  `user_visible: false` (written only for the AI assistant).
- Times of a site show in the site's time zone (`site.timezone`), or the user's own when they flip
  "My time" (`useDisplayTimeZone`, remembered per browser, one switch for Historian, Alarms and
  Reports). Never format a site's time with the browser's zone directly.
- A site's page (`/sites/:siteId`, `features/site-dashboard/`, `siteDashboardsApi`) shows its
  dashboards: panels on a react-grid-layout grid (24 columns), stored per site in backend-ot. Anyone
  logged in can Edit (drag, resize, add, configure) and Save; a save sends the `version` it was made
  on (409: someone else saved, reload). Panel data are targets that map to the Historian's selection
  ids (`lib/targets.ts`), so the shared `DeviceAssetTree` picks them; readings come from the existing
  endpoints (`hooks/usePanelSeries.ts`). Phones view only, panels stacked in reading order.
  Up to 5 dashboards per site carry a rank ("Rank on Sites page" in the options toolbar shown while editing; picking a
  taken rank swaps, `lib/ranking.ts`); an expanded site card on the Sites page steps through them in
  rank order with arrows (`SiteRankedDashboards.tsx`, passed in by `app/routes.tsx` as `SiteDetail`,
  since features don't import each other).
- Reports render only from the stored snapshot (`run.result`); Export PDF is the browser's print
  dialog. Layout pieces that must not print carry `print:hidden` (sidebar, notes, buttons).
- `.env.development` / `.env.production` may exist locally (untracked, gitignored) from the old
  repo. No code reads them; never read or edit them.
- On Windows, a Node script that calls `process.exit()` after `fetch` can crash (libuv assertion).
  Set `process.exitCode` instead (see `scripts/check_same_origin.mjs`).
- A `.tsx` file exports only components (`react-refresh/only-export-components`, so Fast Refresh
  works): a provider's context and hook go in `shared/hooks/useX.ts` (`useAuth`, `useTheme`,
  `useNotesSidebar`), a helper in the feature's `lib/`. Only shadcn's cva variants are allowed (`eslint.config.js`).
