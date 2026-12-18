# BESS sizing tool roadmap

**Bottom line:** build the BESS sizing tool as its own service in the pae-platform monorepo, separate from the optimizer. Both services need the same inputs (load, PV, tariff, site limits). Those inputs get a single owner each and are shared over the network and through `contracts/`, never as shared code. The sizing engine is a fast time-series dispatch model. The powerflow simulator is not used for sizing; it is used at the end to prove that the chosen size works on the site's network.

---

## 1. Why the simulator is not the sizing engine

- powerflow solves an AC power flow (pandapower) every step, in real time, at up to 100× speed. A sizing study simulates a full year (35,040 steps at 15 min) for each of dozens of power/energy candidates. That is far too slow, and the sizing result does not depend on voltages.
- Sizing is a question of energy balance, dispatch and cost. The engine is an SOC simulation with a dispatch policy, or a linear program per candidate.
- **powerflow's role is validation:** load the chosen size as a site, replay the hard days, and report which checks pass (§5, phase S5).

## 2. Shared inputs and their owners

| Input | Owner | Used by |
|---|---|---|
| Load and PV history (historian) | backend-ot (exists) | sizing, optimizer |
| Prepared year of load and PV: 15 min, gaps filled, data-quality report; PV modelled from historical weather (Open-Meteo archive + pvlib) for sites without PV | intelli-gateway (already has Open-Meteo, pvlib and the backend-ot client) | sizing, optimizer backtests, powerflow year-long profiles |
| Tariff (TOU energy prices, demand-charge windows and tiers, export credit), bill-calculation endpoint, site limits (POI kVA, export/import cap) | **Decision D1** | sizing, optimizer |
| Battery cost catalog (cost per kWh and per kW, round-trip efficiency, usable depth of discharge, degradation, auxiliary load, power-to-energy ratios), finance assumptions (discount rate, lifetime, O&M, incentives), sizing studies and results | sizing's own Postgres | sizing |

**Change to the optimizer roadmap:** its P1 puts tariff and site-limit config in the optimizer's database. With this design they move to the D1 owner, and the optimizer reads them over the API.

## 3. Architecture

```
 backend-ot ──── load/PV history, sites ─────────┐
   (+ tariffs, bill API, site limits if D1 = A)  │
                                                 ▼
 intelli-gateway ── prepared year of load + PV ─► sizing (new service)
                                                 │  cost catalog, studies
                                                 │  dispatch engine + sweep
                                                 │  NPV / payback / cycles
                                                 ▼
                                powerflow ◄── validation of the chosen size
                                (custom site, hard days, pass/fail checks)

 optimizer (separate) reads the same backend-ot / gateway inputs
```

## 4. Information needed per study

- **Objective / value streams:** peak shaving under demand charges, PV self-consumption, backup hours for critical load, energy arbitrage, export-limit compliance.
- **Site:** load profile (ideally 12 months at ≤ 15 min), existing PV or planned PV size, POI/transformer rating, export limit, space, critical load.
- **Tariff:** as in §2.
- **Battery and finance:** as in §2.
- **Outage data** (only if backup is an objective).

## 5. Phases

Each phase is a separate PR that you review, and each ships its web-plusdas UI.

| Phase | Deliverable | Done when |
|---|---|---|
| **S0 Decisions** | Answer §6. Define the tariff model, the prepared-year API and the sizing API. | Design approved |
| **S1 Tariffs** | Tariff and site-limit model in the D1 owner, a `bill` endpoint (net-load series in, bill breakdown out), contract regenerated. UI: tariff editor per site. | Bill for a default site matches a hand calculation |
| **S2 Prepared year** (gateway) | Endpoint returning a 15-min year of load and PV for a site: gaps filled, modelled PV for new sites, data-quality report. | Returns a full year for a dev-stack site |
| **S3 Sizing service** | `new-service sizing`: FastAPI, Postgres, backend-ot layout, constants file, new port. Cost catalog, finance assumptions, studies. Rule-based dispatch per objective, sweep over power × energy, NPV, payback, cycles per year. UI: study inputs, NPV heatmap, typical-day dispatch plot. | Recommends a size for a default site; `make check` green |
| **S4 LP dispatch** | Perfect-foresight annual LP (load and PV known in advance) as the upper bound next to the rule-based result. New dependency (same choice as optimizer roadmap §6.4; decide once for both). | LP result ≥ rule-based on every test site |
| **S5 powerflow validation** | Create a powerflow custom site with the chosen BESS, upload the hard days (peak load, low PV, max export) as 24 h profile scenarios, step them in `test_mode` applying sizing's setpoints with auto-dispatch off. Report pass/fail: POI and transformer loading, bus voltages, SOC limits, export cap, clamped setpoints. | A validation report for the recommended size |

powerflow's current 24 h profiles are enough for S5. Year-long profiles (optimizer roadmap P2) are not a prerequisite.

## 6. Decisions needed

**D1. Where tariffs, the bill endpoint and site limits live**
- **A. backend-ot.** It already owns sites, and both consumers already call it. The bill math is written once. Cost: backend-ot grows beyond polling and the historian.
- **B. A new `site-economics` service.** Clean ownership. Cost: one more service to deploy and secure.
- Recommendation: A.

**D2. Dispatch engine**
- **A. Sizing calls an optimizer endpoint** to dispatch each candidate. One engine. Cost: sizing waits for the optimizer's LP (roadmap P3) and is coupled to it.
- **B. Sizing owns its engine** (rule-based, then perfect-foresight annual LP, as most sizing tools do). Independent. Cost: some duplicated battery-model math.
- Recommendation: B. Sizing and live operation answer different questions.

**D3. Service name:** `sizing`, or a broader `planner` that can later cover PV sizing too.

**D4. First objective** for the target sites: peak shaving, self-consumption, backup or arbitrage. This sets which dispatch rule and tariff fields come first.
