# optimizer

Planning and optimization for PlusDAS sites: the BESS sizing tool, and, kept separate from it,
the EMS scheduler (`optimizer roadmap.md`; the engine and a backtest on history so far). The sizing plan is
`BESS sizing tool roadmap.md`.

**Owns**
- Sizing studies, in its own Postgres (`sizing_studies`): everything a user entered (load
  source, a tariff version, battery cost and performance, finance, sizes to try) and the last
  run's result. **No seed data:** every input is entered by a user or read from where the user points.
- The tariff library (`tariffs`, `tariff_versions`; `src/optimizer/tariffs/`, `/api/tariffs`):
  rates imported from the Utility Rate Database (the page fetches them from intelli-gateway and
  posts them here) or typed in by hand. Versions are immutable copies; a study pins
  `{tariff_id, version}`, so a run gives the same answer after URDB changes. Refresh or edit adds a
  version only when the content changed. A tariff a study uses can't be deleted (409).
- The bill (`tariffs/bill.py`): per billing month, TOU energy with monthly kWh tiers, TOU and flat
  demand through tiers, fixed and minimum charges, export credit. Savings = bill before − after.
- Typical load profiles (`sizing/typical_profile.py`, shapes in `constants/typical_profiles.py`):
  a study without metered data names a load type, min/max kW and a year; the year is generated
  again on every run (seeded, so the same answer). Hand-made shapes, northern-hemisphere seasons,
  no holidays; the checklist and the result say the load is estimated.
- Typical PV (`sizing/typical_pv.py`, `constants/typical_pv.py`): kWp, latitude/longitude, a
  climate (sunny/average/cloudy), optional tilt/azimuth; computed for the load's slots from the
  sun's position, Haurwitz clear sky on the tilted panel, 15% losses and a seeded per-day weather
  mix (same date, same weather). No local weather or shading; the result says the PV is estimated.
- The sizing engine (`src/optimizer/sizing/`), scenario-based: a study gives a load (required)
  and optionally PV, grid limits (import/export kW, allowed PV waste), a tariff, battery costs and
  sizes to try. Each size runs a year of rule-based dispatch (`dispatch.py`, perfect knowledge)
  and reports limits met, import over the limit, PV wasted, self-consumption (`outcome.py`), and
  money only when its inputs exist (`economics.py`). The headline is the smallest size that meets
  the limits; suggested sizes come from what the limits need. The result explains itself:
  `need` (what the limits ask, from the year without a battery), `candidate_basis` (where the
  sizes came from), `recommended_by`, and per size a `verdict` (`outcome.size_verdict`): in each
  slot still over a limit the battery was at full power or empty/full, so it says which.
- The data preview (`POST /api/sizing/preview`, `sizing/preview.py`): the load and PV a run would
  size against (unsaved inputs too, read with the same code as a run), as totals, months, average
  days per season and day type, and the peak day; the page's "Show my data".
- The EMS scheduling engine (`src/optimizer/scheduling/`, pure functions): a library tariff
  version expanded onto 15-minute slots (`tariff.py`: TOU prices at each period's first tier,
  demand periods per billing month), the rule-based baseline (C0), the economic dispatch LP (C1,
  cvxpy + HiGHS), the plant model, the rolling-horizon closed loop, and the backtest
  (`backtest.py`): every policy on history with a day-ahead persistence forecast, against no
  battery, a perfect forecast and perfect hindsight, each billed in full with `tariffs/bill.py`.
- The backtest API (`POST /api/scheduling/backtest`, `scheduling/service.py`, `schemas/backtest.py`):
  stateless; the load and PV come from the same sources as a sizing study
  (`SizingService.profiles`), the tariff is a `{tariff_id, version}`. The web page "Run optimization"
  (`/optimizer/run`, on a sizing study or inputs entered there) calls it.
- The formulation pages' data: the problem behind a result, written out with its numbers.
  `POST /api/scheduling/formulation` (`scheduling/formulation.py`): the dispatch LP one re-plan
  of a backtest's on-site run solved (`backtest.replan_problem` replays the run to it), every
  constraint in general form and per slot with values. `GET /api/sizing/studies/{id}/formulation`
  (`sizing/formulation.py`): the sizes tried, the dispatch rules with the featured size's numbers
  and the selection rule (sizing is a search, not a solver problem). Models in
  `schemas/formulation.py`.
- The HTTP API under `/api/sizing`, `/api/tariffs` and `/api/scheduling` (web-plusdas's Sizing
  page, through nginx's `/optimizer-api`).

**Does NOT own**
- Readings or sites: backend-ot does. Sizing reads its historian over HTTP, with the token of the
  user who asked (nginx puts it on `/optimizer-api` requests); this service has no identity.
- Forecasts (intelli-gateway), the network simulation (powerflow), device writes.

## Commands
Run from the repo root as `make -C services/optimizer <target>` (or `make <target>` here).
Same Makefile on Windows (recipes run in Git for Windows' sh). `make help` lists all.
- Setup: `make install` (uv sync → `.venv`). Add deps with `uv add` / `uv add --dev`, after
  asking the user.
- `make lint` (ruff, blocking) · `make format` · `make typecheck` (pyright strict, blocking) ·
  `make test` (pytest, no Docker: in-memory stores and a scripted historian, `tests/doubles/`).
- `make run`: API on the host at http://127.0.0.1:8010/api/healthz. Needs Postgres on
  `DATABASE_URL` (default localhost:5438) and backend-ot on `BACKEND_OT_URL`.
- Development normally uses the whole platform: `make up` at the repo root (it resets every
  platform container; `run-platform` skill). Running this service alone is the exception.
- `make up` / `down` / `logs`: standalone stack (optimizer + its Postgres) on host ports
  `OPTIMIZER_HTTP_PORT` (8010) and `OPTIMIZER_POSTGRES_PORT` (5438). `up`/`build` refuse while
  the root dev stack runs: `make down` there first.

## Contracts
- Provides: `contracts/openapi/optimizer.openapi.json`, generated by `make contract`;
  `make test` fails while it is stale (`tests/test_contract.py`). API changes follow the
  root `contracts` skill; the contract version is `API_VERSION` in `src/optimizer/app.py`.
  Consumer: web-plusdas.
- Consumes: backend-ot's API over the network (`GET /api/sites/{id}`, the readings timeseries),
  read through the partial models in `schemas/backend_ot.py`. Never its code or files.
- Consumes (shape only): intelli-gateway's `UtilityRate`, which the page posts to
  `/api/tariffs/urdb`; mirrored leniently in `schemas/intelli_gateway.py` and checked against
  `contracts/openapi/intelli-gateway.openapi.json` by `tests/test_intelli_gateway_contract.py`.
  **The optimizer never calls the gateway or the internet:** the gateway is the one door to URDB.

## Layout (like backend-ot / intelli-gateway)
`config.py`, `app.py` (factory, error → status mapping), `wiring.py`, `contract.py` · `api/`
(routers, dependencies) · `schemas/` (every model) · `interfaces/` (Protocols) · `services/`
(`backend_ot/client.py`, `postgres/`: engine, migrations, store) · `sizing/` (functions only:
`profile`, `typical_profile`, `typical_pv`, `dispatch`, `outcome`, `economics`, `checklist`, `run`,
plus `service.py`) · `scheduling/` (functions only: `tariff`, `settle`, `rule_based`, `lp`,
`plant`, `receding_horizon`, `backtest`, plus `service.py`) · `tariffs/` (`bill`, `from_gateway`, `service.py`) · `constants/`
(every constant, `SIZING_*` / `TARIFF_*` / `TYPICAL_PROFILE_*` / `TYPICAL_PV_*` / `SCHEDULING_*` / `FORMULATION_*`) · `utils/exceptions.py`. Test doubles live in `tests/doubles/`, never in `src/`.

## Conventions
- Code lives in the `optimizer` package under `src/`; imports are absolute.
- Config only through `src/optimizer/config.py`. Container-network values go in compose
  `environment:`.
- Pydantic models for every request/response; every route declares `response_model`. Study
  inputs refuse unknown fields.
- Schema changes are new SQL files in `services/postgres/migrations/` (applied in order at
  startup). Never edit an applied migration.
- `sizing/run.py` and below are pure (the run time is passed in); the service runs the CPU part
  in a worker thread.

## Gotchas
- **No auth check here:** the optimizer doesn't verify the token, it only passes it to backend-ot
  (which does). Studies themselves are open to anyone who reaches the service, like powerflow:
  only nginx's login check guards `/optimizer-api`. Ownership/roles come with the optimizer work.
- **A run is synchronous** (one request): a year of 15-minute data and 12 sizes takes ~1.5 s to
  size, plus the historian reads (one backend-ot call per point per week).
- **Dispatch is an upper bound** (perfect knowledge). Priorities: hold the month's import target
  (the limit, or the lowest peak with demand charges); with PV, keep a 24 h reserve for that and
  use the rest for PV (cover the load, leave room for PV over the export limit); curtail what's
  left. Without PV the battery cycles only for the target. The result says which in `notes`.
- **PV is aligned onto the load's slots:** coarser PV (hourly) is interpolated; a run refuses PV
  whose readings span under half of the load's dates.
- **Partial months:** demand savings are weighted by how much of each month the data covers, then
  scaled to 12 months; energy cost by days. Under 330 days the result warns.
- **Changing the inputs clears the result** (PUT): a stored result always matches its inputs.
- **Migrations 002/003/004 cleared old tariffs and results:** studies made before the library lost their typed-in
  tariff and result; pick a library tariff and run again. 004 cleared results without the explanation
  fields (need, candidate_basis, verdict): a new required result field needs the same.
- **Not billed:** holidays (billed as weekdays), coincident demand, ratchets, non-kW/kWh units;
  the result's `notes` lists what a tariff left out.
- **Starts full:** the battery starts each run at max SOC; the SOC carries over between months.
- **Scheduling signs:** battery kW is + discharge / - charge; grid import and export are both >= 0.
  Every policy's output goes through `scheduling/settle.py`, so they are costed the same way.
- **The LP is a pure LP** (no binaries). Tiny tie-break costs (`SCHEDULING_*_TIE_BREAK_*`) stop it
  cycling a lossless battery or curtailing PV for nothing. The import limit is soft (a heavy
  penalty, reported as `import_limit_excess_kw`); the export limit is hard (PV is curtailed).
- **cvxpy has no type stubs:** `scheduling/lp.py` alone relaxes pyright's unknown-type rules.
- **The LP is compiled once per shape** (slot count, battery count, which limits are set, demand
  period count) and cached; a solve only sets cvxpy parameters (~8 ms for 192 slots, vs ~41 ms
  rebuilding). A 30-day backtest (`scheduling/backtest.py`, hourly re-solves) takes ~9 s.
- **The formulation mirrors the code:** `scheduling/formulation.py` describes `lp.py`'s
  constraints group by group, and a test fails when their counts differ
  (`compiled_constraint_count`): change the LP and its description together. `sizing/formulation.py`
  mirrors `dispatch.py` and `run._pick` by hand (no such check): keep them in step.
- **Proof of optimality** (`LpFormulation.optimality`): `lp.solve_lp_reported` keeps HiGHS's
  duality gap and infeasibilities (`SolverReport`) and the slots where a battery charged and
  discharged at once; the page passes them at ≤ `FORMULATION_*_LIMIT`. highspy's stub lacks
  `primal_dual_objective_error` (one pyright ignore in `lp.py`).
- **No warm starts** (`SCHEDULING_LP_WARM_START`): the LP often has several equally cheap
  schedules, and warm-starting the cached problem picked one by what was solved before, so the
  same backtest gave different schedules (same bill). Off costs nothing measurable.
- **The backtest's two prices:** the dispatch optimises the first tier of each period (an LP can't
  hold tiers that depend on the month's total), but every run is billed in full with
  `tariffs/bill.py`; the page shows the bill. Energy left at the end is valued at the mean import
  price. The first day is the persistence forecast's warm-up, so the data must cover it too.
