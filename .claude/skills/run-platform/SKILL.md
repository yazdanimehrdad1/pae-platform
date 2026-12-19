---
name: run-platform
description: Run, start, stop, reset, seed or check the PAE platform services locally — the whole dev stack from the repo root (the default for development), or one service on its own. Use for "bring up the stack", "restart everything", "run backend-ot against the mock", "is the backend polling?", "start mock-modbus on its own", "port is already in use", "dev stack is running" errors, or before verifying a change end-to-end.
---

# Run the platform locally

**The repo root takes priority.** Development normally happens with the whole platform, started
from the root. Running a single service on its own is the exception.

| Mode | Command | Behaviour |
|---|---|---|
| **Dev stack** (default): all services on one network | `make up` at the root (or `make up svc=backend-ot` for one service plus its deps) | **Reset:** first stops every platform container (the dev stack *and* any service started on its own), then builds, starts and waits until healthy. Services find each other by compose name (`mock-modbus:502`) |
| **One service alone** (exception) | `make down` at the root first, then `make -C services/<svc> up` | A service's `up` / `up-build` / `build` **refuses** while the dev stack (`pae-dev`) runs. Standalone backend-ot reads Modbus from `host.docker.internal:502`, so a standalone mock-modbus pairs with it |

- Root `make down` stops every platform container in both modes. Data volumes are kept.
- Root `make down-all` (DESTRUCTIVE) also deletes every platform stack's volumes (postgres and
  redis data, including powerflow's stored sites, Modbus maps and profile edits), images
  (built and pulled) and networks; the next `make up` re-pulls, rebuilds and starts from empty
  databases (then `make seed-mock-modbus` / `make seed-2bess-1pv`; powerflow re-seeds its defaults by itself). **Only run it when the user asks for it.**
  Each service also has its own `make -C services/<svc> down-all`.
- Only the platform's own compose projects are touched: `pae-dev` and each service's project.
  Other Docker containers, and the integration-test stacks `backend-ot-test-*` and
  `powerflow-test-*`, never are.
- Root `make up`/`make down` **will stop services the user started on their own**. That's the
  intended rule, but if `docker compose ls` shows standalone stacks you didn't start, tell the
  user before running it.

mock-modbus is **DEV-ONLY**. It's in the dev stack and in its own directory, never in a
production manifest.

## Default host ports (the registry in the root CLAUDE.md)

backend-ot http **8000**, postgres **5435**, redis **6380** · mock-modbus **502** · web-plusdas
http **5173** (the UI; its Vite dev server `make -C services/web-plusdas run` uses 5174) ·
powerflow http **8020**, postgres **5436** · mobile-plusdas Metro **8081** (`make -C
services/mobile-plusdas run`; the app isn't in the dev stack, phones reach backend-ot on
8000 via the host's LAN IP) · intelli-gateway http **8030**, postgres **5437** · optimizer http **8010**, postgres **5438** · edge-mux none (no API). Override them
only when something *outside* the platform holds a port:
- Dev stack: in the root `.env` (copy `.env.example`), or in the shell.
- One service alone: in the shell, e.g. `BACKEND_OT_HTTP_PORT=18000 make -C services/backend-ot up`.
- Variables: `BACKEND_OT_HTTP_PORT`, `BACKEND_OT_POSTGRES_PORT`, `BACKEND_OT_REDIS_PORT`,
  `MOCK_MODBUS_PORT`, `WEB_PLUSDAS_HTTP_PORT`; standalone backend-ot's Modbus target:
  `BACKEND_OT_AGGREGATOR_HOST` / `BACKEND_OT_AGGREGATOR_PORT`; standalone web-plusdas's API
  upstream: `WEB_PLUSDAS_API_UPSTREAM` (default `http://host.docker.internal:8000`).

"Port is already allocated" after a root `make up` means something *outside* the platform holds
it: `docker ps --format "{{.Names}} {{.Ports}}"`. Ask the user before stopping anything that
isn't a platform project; otherwise override the port.

## Procedure — whole platform (default)

1. Docker must be running: `docker info` (on Windows, start Docker Desktop if it fails).
2. `make up` resets and starts everything, then waits until every container is healthy.
3. Seed backend-ot (idempotent; each seed is its own site, they coexist):
   - `make seed-mock-modbus`: the mock-modbus dev site (Alpha Solar Farm). Its devices and points
     are built from mock-modbus's published contract (`contracts/modbus/mock-modbus.devices.json`).
   - `make seed-edge-site`: "Site With Edge Box", the same mock-modbus devices in edge mode, read by
     the dev stack's edge-mux (it pairs the box). Its readings should match Alpha's; the Edge
     mux dialog on Manage Sites shows the box and each device's read state.
   - `make seed-2bess-1pv`: powerflow's 2bess_1pv site as a real site ("Powerflow 2BESS 1PV"): the
     site, 9 devices (plant controller, 2 BESS, PV, load, POI and 3 feeder meters), their demo
     registers (at most 15 per device, the `demo` column of powerflow's point standard) and the SLD, built from `contracts/powerflow/sites.json` and
     `contracts/modbus/powerflow.registers.json`. Its devices read `powerflow:502` directly. It
     then makes 2bess_1pv powerflow's active site and starts it. Reseeding only adds; to apply a
     changed point list, `make seed-2bess-1pv REPLACE=1` deletes the site first (its history, alarms
     and reports too; a new site id) and seeds it fresh. It refuses a site powerflow didn't seed.
4. Check: `make e2e` waits for polling, then checks every seeded mock point reads inside the range
   mock-modbus declares for it (expect `RESULT: AGREE` for all 3 mock devices).
   `make e2e-2bess-1pv` pauses powerflow, waits for a fresh poll, and checks every seeded point
   equals what powerflow serves (expect `RESULT: AGREE` for all 9 devices); it resumes powerflow.
5. Inspect with `make ps`, `make logs svc=backend-ot`, and `curl localhost:<http port>/api/healthz`.
6. Stop with `make down`. The dev stack's data volumes are separate from the standalone stacks'.

## Procedure — one service alone

1. `make down` at the root. Otherwise the service refuses with "the platform dev stack
   (pae-dev) is running".
2. mock-modbus only: `make -C services/mock-modbus up`, then `make -C services/mock-modbus logs`.
3. backend-ot against a standalone mock: start mock-modbus first, then
   `make -C services/backend-ot up-build`, `make -C services/backend-ot seed-db-mock-modbus`, and `make e2e`
   at the root (it reads `localhost:<BACKEND_OT_HTTP_PORT or 8000>`).
4. Stop each with `make -C services/<svc> down`, or all at once with root `make down`.

## Mobile app on a phone (mobile-plusdas, Expo Go)

- `make mobile-dev` starts the dev stack only if backend-ot doesn't answer (it never resets a
  running one). It seeds `2bess_1pv` only if missing, prints the LAN URL and phone checks, then
  starts Metro. The user scans the QR with Expo Go; the app derives backend-ot's URL from the
  Metro host, so there's nothing to type.
- If the phone can't connect, it's the Windows firewall or a 'Public' Wi-Fi profile. `info`
  prints the one-time `New-NetFirewallRule` command for ports 8000 and 8081.

## Without Docker (fast inner loop)

`make test` (all services) needs no containers. `make -C services/mock-modbus run` starts
the simulator on host port 5020. `make -C services/backend-ot run` needs a reachable
postgres + redis (e.g. from its standalone stack) and uses `services/backend-ot/.env`.

## Done when

`make ps` shows every container healthy and `make e2e` prints `RESULT: AGREE`, or the same
check agrees against a standalone backend-ot. Tear down what you started.
