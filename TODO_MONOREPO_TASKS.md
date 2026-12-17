# Monorepo TODO

Open work on the monorepo itself (tooling, quality, infrastructure). It is not a feature
backlog. Remove an item when it's done; the commit that closes it records the details.

## Known debt (doesn't block feature work)

- **Health and the SLD page still run on mock or partial data** in web-plusdas (login and Notes
  are real now, in intelli-gateway).
  `services/web-plusdas/docs/backend-gaps.md` lists what backend-ot needs to add for each. It's
  backend-ot work first (`add-endpoint` skill, `make contract`), then the UI (`make -C services/web-plusdas api-types`,
  `add-api-call` skill).
## Production deployment

- **CI, CD and production hosting:** status and what is left in `deploy/STATUS.md` (plan: `deploy/PLAN.md`; Stages 0, 1, 2, 3, 5 and 7 are
  done). CI runs on every PR to main and every push to main
  (`.github/workflows/ci.yml`); locally, `make hooks` and `make check`.

## Edge boxes (hybrid acquisition)

Deliberately not decided yet (2026-12-08); a box is updated and supported by hand until then
(`deploy/edge/README.md`):
- **Image pull permission for boxes:** how a box authenticates to Artifact Registry for
  `pae-edge-mux` (today: a manual `docker login` or `docker load`).
- **Remote shell access to boxes** for support.
- **Automatic updates:** the box asking the cloud for its approved image version and pulling it
  (needs the two items above).
- **TLS for the box's calls:** the token travels in a header, so a box must use the HTTPS origin
  (the dev environment is still plain HTTP, `deploy/STATUS.md`).

## Mobile (mobile-plusdas)

The app is bare-bones on purpose (2026-10-06): it only lists sites. The Alarms, Reports and
Assistant tabs say "coming soon". The backend work comes first, then the app:
- **Alarms and push notifications.** Site alarm state in the app, and pushes on faults. backend-ot
  has `notify_mobile` on alarm rules but sends nothing; a push channel (e.g. Expo Push) and
  device registration are backend-ot work. A first version was built and removed on 2026-10-06.
- **Reports** (needs a backend-ot report API) and **Assistant** (the AI agent).
- **Login in the app (the app is broken until then, 2026-12-14).** backend-ot now refuses every
  request without an access token, so the app's direct calls to :8000 get 401 locally too
  (`make mobile-dev`'s own checks pass a dev token; the app doesn't). The app must go through the
  web origin like a browser: log in at `/intelli-gateway-api/v1/auth/login` (HttpOnly cookie, which
  React Native keeps per host; admins also need the TOTP code) and call `/api` there, where nginx
  adds the token. A proper phone login (OAuth Authorization Code + PKCE, refresh tokens) is a
  reason to switch to Keycloak (`services/intelli-gateway/docs/IDENTITY.md`).
- **Release builds over HTTP.** `preview`/production builds block cleartext. Serve backend-ot over
  HTTPS (comes with the gateway), or add a scoped cleartext exception for internal testing.

## Hardening

- **Auth hardening follow-ups (2026-12-14):**
  - web-plusdas still shows some configuration controls (devices, points, cloud links, sites) to
    engineers; backend-ot refuses them (403). Hide them by role as `PointsCsvActions` does.
  - `make test-layout` logs in as the dev admin, who now must set up two-factor sign-in first:
    give it a TOTP secret (or a dedicated layout account) before running it.
  - The AI's tools call backend-ot with the gateway's service token; the gateway limits them to
    the asking user's sites. Passing the user's own token through is the stricter option.
  - TOTP secrets are stored unencrypted in intelli-gateway's Postgres.
  - powerflow's API checks no token: only nginx (and backend-ot's Modbus poller) can reach it in
    the cloud (Docker networks). Verify tokens there once it feeds anything real.
  - The shared demo login on public dev can be locked for 15 minutes by anyone (5 wrong passwords).
- **Before any device writes (Phase 8 of the auth plan, nothing built yet).** Before an edge box
  or backend-ot ever writes setpoints to real equipment:
  - a separate `operate` permission (not part of `configure_site`), granted per site;
  - a fresh second factor for each control command (re-authentication within minutes), not just a
    valid session;
  - optional two-person approval for commands above a threshold;
  - every command recorded in the audit log with the value sent and the device's answer, and
    rate-limited per user and per device;
  - the edge box accepts commands only for its own site, signed or bound to its token, and never
    from the site network.

- **backend-ot:** move to a `src/pae_backend_ot/` package (removing the flat top-level module
  names), and move black → `ruff format`.
- **mock-modbus:** add a type checker (`make typecheck` is a placeholder today).

## Point standard alignment

`services/powerflow/docs/point-standard/` (draft) defines standard Modbus point names, units,
signs and enums per asset class. powerflow's Modbus server serves it (the `powerflow_server`
column says which points); its HTTP point lists don't follow it yet. Align one service at a time,
provider first, with its contract regenerated (the gap table is in that folder's README.md):
- **powerflow:** make Modbus writable (setpoints over the protocol, through `PointRegistry.write`).
  Breakers, faults, comm loss and grid V/Hz events are injectable (Scenarios tab); frequency is
  still nominal plus a wander, not a dynamic model.
- **mock-modbus:** sign BESS power and current, add meter/relay/genset/met devices, and declare
  data_type and access in the contract.
- **backend-ot:** replace the placeholder STANDARDIZED templates with the tier-M points (lookup by
  `qty`), and map SLD roles to `qty`.

## Next service

- **intelli-gateway: engineer knowledge in Postgres.** Site data now comes from backend-ot
  (`services/backend_ot/`, strict models with a drift test against backend-ot's contract; the
  gateway runs on no fake data since 2026-11-07). The knowledge store (point guides, notes,
  manuals, IM scripts) is empty until its Postgres store and an authoring API exist
  (`services/intelli-gateway/docs/KNOWLEDGE_PLAN.md`, step 2).
- **backend-ot point classes in the powerflow seed.** `tests/seed_db/powerflow_seed.py` marks
  every bitfield as an ALARM point, so mode words like `DERMode` show up as active alarms
  (intelli-gateway's agent has to explain them away). Classify mode/status bitfields as BINARY.
