# Optimizer roadmap: a site EMS that behaves like one in the field

**Bottom line:** build the optimizer the way commercial BESS energy management systems (EMS) are built. That means three layers that run at different speeds.

1. **Forecasts** of load and PV. These stay in intelli-gateway, which already produces 72 h forecasts at 15-minute resolution.
2. **A rolling-horizon economic MPC scheduler.** This is the new `optimizer` service on port 8010. Every 15 minutes it solves a linear program (LP) over the next 24–48 h and publishes a setpoint schedule.
3. **A fast real-time dispatcher.** It runs every 1–5 s, follows the schedule, corrects for forecast error, enforces the export and peak limits, and falls back to a safe state when the schedule or the communication link goes stale.

LSTM and rolling horizon are not competing choices, because they belong to different layers. An LSTM is a candidate **forecaster** for layer 1. Rolling horizon (MPC) is the **control strategy** in layer 2. Each layer has its own path from simple to advanced (§3), and each step must beat the previous one on **dispatch cost**, not only on forecast error.

The first milestone is a deterministic LP MPC running in closed loop against powerflow in the dev stack, in shadow mode first and then writing setpoints. Each milestone after that is scored against a perfect-hindsight benchmark.

---

## 1. What exists today

| Piece | State | Gap for an optimizer |
|---|---|---|
| powerflow | Grid-tied site (BESS, PV, load, POI). HTTP setpoints `PUT /api/assets/bess/{id}/setpoint` (P/Q/mode) and PV curtailment. Clamps values and reports `clamped`/`flags`. Real time at 1 s steps, up to 100×, plus `test_mode` manual stepping. Ramp, SOC and S limits. Comm-loss and fault injection. | Only **24 h** profiles (one day, 2026-06-21). Modbus is **read-only**. No genset, no islanding. Built-in auto-dispatch conflicts with external setpoints (returns 409). |
| intelli-gateway | PV forecast (Open-Meteo + pvlib), 15 min steps, 72 h ahead. Load forecast by similar day (28-day lookback), 72 h ahead. | Point forecasts only, no uncertainty. The load forecast uses no weather or holidays. **The forecast is for real weather, not the simulated profile** (see §4). |
| backend-ot | Reads the historian and site metadata (timezone, capacity). | **No device writes at all.** Phase 8 (operate permission, second factor, audit, rate limits) is not built. **No tariffs** are stored anywhere. |
| docs | SYSTEM_DESIGN.md lists "EMS / optimizer service" as roadmap. Port 8010 is reserved. The analytics report already designs a perfect-hindsight EMS score. | No design yet. |

## 2. Target architecture (how real sites do it)

The research converges on a hierarchy. A slower economic planner runs above a fast local layer that absorbs forecast error ([Zaragoza, rolling horizon plus local setpoint adaptation](https://zaguan.unizar.es/record/169398/files/texto_completo.pdf); [PoliMi, deterministic 15 min / 24 h MPC with a faster stochastic layer](https://re.public.polimi.it/bitstream/11311/1043920/1/Resubmission.pdf)). IEEE 2030.7 defines the microgrid controller's "dispatch function" in the same way, as a layer above the device controllers ([IEEE 2030.7](https://standards.ieee.org/ieee/2030.7/5941/), tests in [2030.8](https://standards.ieee.org/ieee/2030.8/6169)).

```
            intelli-gateway                    optimizer (new, :8010)
  weather → PV forecast  ─┐            ┌──────────────────────────────────┐
  history → load forecast ┼─ /api ───► │ L2 Scheduler (economic MPC)      │
                          │            │  every 15 min, 24–48 h, LP/MILP  │
  backend-ot              │            │  tariff · SOC · degradation      │
  measurements, sites ────┘            │        │ schedule (15 min)       │
                                       │        ▼                         │
                                       │ L3 Real-time dispatcher (1–5 s)  │
                                       │  track · correct · export cap ·  │
                                       │  peak cap · watchdog / fallback  │
                                       └────────┬─────────────────────────┘
                                                │ setpoints
                          dev: powerflow HTTP ──┤── field: Modbus/edge (Phase 8)
                                                ▼
                               L4 PCS / BMS (own limits; may clamp the request)
```

Field lessons that the design has to copy:

- **The EMS only requests power.** The PCS, the BMS and the export limit can each be the binding constraint. The dispatcher must read back what was actually delivered, as powerflow's `clamped`/`flags` already do, and never assume the setpoint was met ([Solar Power World, who controls what in a BESS](https://www.solarpowerworldonline.com/2026/08/who-controls-what-in-a-bess-understanding-the-bms-pcs-and-ems/)).
- **Communication loss needs a defined behavior per site:** hold the last setpoint, ramp to zero, or switch to a local rule. There is no universal answer (same source). Use a setpoint time-to-live with a heartbeat, so a stale schedule expires into a safe mode.
- **BMS trips, operator stops, grid disturbances and comm loss are different events** and need different responses (same source). powerflow can already inject all of them.

## 3. The model ladder for each layer

### 3a. Forecasting (stays in intelli-gateway, behind its pluggable source interfaces)

| Step | Model | Why |
|---|---|---|
| F0 | Persistence and the current similar-day | Baseline. It already exists. |
| F1 | Gradient boosting (LightGBM) on lags, calendar, holidays and Open-Meteo temperature/irradiance | Usually as accurate as an LSTM at this scale, and cheaper. XGBoost and LSTM were the best shallow and deep models in a 12-model review ([Springer 2023](https://link.springer.com/article/10.1007/s00607-023-01164-y)). Boosting with lagged history matched an LSTM for PV at 1 h ([Brunel](https://bura.brunel.ac.uk/bitstream/2438/34175/2/FullText.pdf)). |
| F2 | **Probabilistic**: quantile models (P10/P50/P90), calibrated with conformal prediction | Stochastic MPC (L2) and the safety margins in the dispatcher (L3) need uncertainty bands ([conformal calibration on boosting](https://etasr.com/index.php/ETASR/article/download/19588/6951); [quantile forecasts as robust-dispatch uncertainty sets](https://arxiv.org/pdf/2604.16614)) |
| F3 | LSTM / sequence models (LSTM, TFT) | Worth it only if it beats F1/F2 **on dispatch cost**. For household and community loads, the best deep model cut energy cost by about 8% under MILP battery scheduling, and simpler models came close ([arXiv 2501.05000](https://arxiv.org/html/2501.05000v4)). |
| F4 | Intraday correction (nowcast from the last hour of measurements) | Most field error is intraday. This feeds the L2 re-solve every 15 min. |

### 3b. Scheduling and control (optimizer)

| Step | Controller | Notes |
|---|---|---|
| C0 | Rule-based: self-consumption, a peak-shave threshold, TOU charge and discharge windows | Baseline. It is also the **fallback mode** in production. |
| C1 | **Deterministic economic MPC (LP)**, 15 min steps, 24–48 h horizon, re-solved every 15 min, first step applied | The workhorse. EMHASS does exactly this with CVXPY + HiGHS at about 0.1 s per solve ([EMHASS](https://emhass.readthedocs.io/en/stable/lpems.html)). Receding horizon is the standard method ([Hu et al. via review](https://mdpi.com/2227-9717/13/7/2197); [arXiv 2506.22406](https://arxiv.org/pdf/2506.22406)). |
| C2 | MILP extensions: no simultaneous charge and discharge, min run/off times, tiered demand charges, genset unit commitment | Add a binary only when the LP misbehaves or the site needs it ([tiered peak tariff MILP](https://arxiv.org/html/2307.07580)) |
| C3 | Demand charges done right: **month-to-date peak as a state**, plus a rolling reference | A 24 h horizon cannot see a monthly charge, and a naive model ignores the peak already set earlier in the month ([escholarship](https://escholarship.org/content/qt3kg2k8pq/qt3kg2k8pq.pdf)). A 48 h rolling reference cut annual cost by about 2% ([arXiv 2412.10851](https://arxiv.org/pdf/2412.10851)). |
| C4 | Degradation-aware cost: throughput cost ($/kWh = replacement cost / lifetime throughput), then piecewise-linear cycle-depth cost | Keeps the LP linear ([Factoring cycle aging cost](https://ar5iv.arxiv.org/html/1707.04567); [Bansal et al.](https://par.nsf.gov/servlets/purl/10314965)). The weight is a tuning choice, so tune it in backtests ([Applied Energy 2023](https://ideas.repec.org/a/eee/appene/v348y2023ics0306261923008954.html)). |
| C5 | **Stochastic / scenario MPC** on the F2 quantiles | Helps most when forecast errors are large or peaks are costly: 12.9% vs deterministic offshore ([UniPD](https://www.research.unipd.it/retrieve/c931aa9c-08cb-4d07-87b1-4927c8d782dc/1-s2.0-S0306261922003294-main.pdf)). Little value in a residential study ([Springer](https://link.springer.com/article/10.1007/s12667-021-00437-9)). **Prove it per site class in backtests.** |
| C6 | Research track: RL, or a policy imitating the MILP | Mostly simulation evidence. One study found DRL beat scenario MPC by only 1.3% ([arXiv 2409.19568](https://arxiv.org/abs/2409.19568)). A policy distilled from a MILP expert beat MPC and RL baselines at 5 industrial sites ([arXiv 2609.22546](https://arxiv.org/pdf/2609.22546)). Field DRL is still rare ([Chile PV-BESS](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12788681/)). Do this only after C1–C5 and the evaluation harness exist. |

## 4. Making the simulation behave like real life

These are the gaps that would otherwise make results look better than the field:

1. **Forecasts must have realistic error.** Today the gateway forecasts real Open-Meteo weather for the site, while powerflow plays a fixed CSV day, so the two are unrelated. There are two options:
   - **A. Synthetic forecast error:** forecast = simulated truth + an autoregressive error process. Calibrate the error from the gateway's real forecast errors on real sites. It is cheap and repeatable, and severity can be tuned. Its realism depends on the error model.
   - **B. Historical replay:** build powerflow year-long profiles from historical weather and real site load, and replay the forecasts that were available at the time. It is fully realistic but needs historical forecast archives, so check Open-Meteo's historical-forecast data, and more work.
   - Recommendation: start with A, and add B for the final validation.
2. **Year-long profiles.** Monthly demand charges, seasons and weekday patterns need at least 12 months of load and PV profiles in powerflow, not one day.
3. **Simulation clock.** At 100× speed or in `test_mode` stepping, the optimizer must run on **simulation time**, not wall-clock time. powerflow should expose its clock, for example `/api/sim/status`, and the optimizer should take a clock interface: wall clock in the field, powerflow's clock in simulation.
4. **Realistic control loop.** Add Modbus or command latency, setpoint read-back, PCS clamping (already in powerflow), ramp limits, and inaccurate SOC (a measured-vs-true SOC offset). Disable auto-dispatch whenever the optimizer drives a BESS.
5. **Fault scenarios as tests.** Comm loss, BMS trip, breaker open and grid V/Hz events, all injected through powerflow's existing scenarios. Each one has an expected fallback behavior that a test checks.
6. **Tariffs.** Add a per-site model: TOU energy prices, demand-charge windows and tiers, export credit, and the export/import limit. Store it in a database, not files.

## 5. Phased roadmap

Each phase is a separate PR that you review. Every phase ships its web-plusdas UI with it.

| Phase | Deliverable | Done when |
|---|---|---|
| **P0 Decisions** | Answer §6. Define the tariff model, optimizer API and setpoint schedule format. Decide where device writes live. | Design approved |
| **P1 Scaffold + shadow mode** | `new-service optimizer` (FastAPI, Postgres, backend-ot layout, constants file). Tariff and site-limit config in its database. Clock interface. C0 rule-based policy. Reads backend-ot and gateway over the API. **Computes but does not write.** UI: the schedule next to the actuals. | Shows a 48 h plan on the dev stack. `make check` is green. |
| **P2 powerflow realism** (powerflow PR) | Exposed sim clock, year-long profiles, synthetic forecast-error feed (§4.1 A), command latency, measured-vs-true SOC offset. | A deterministic 30-day run at 100× |
| **P3 C1 MPC in closed loop (dev only)** | LP MPC plus the L3 dispatcher writing powerflow HTTP setpoints. Setpoint time-to-live, heartbeat and fallback to C0. | Runs 30 simulated days with no constraint violations. Every fault scenario ends in the expected safe state. |
| **P4 Evaluation harness** | Backtest runner (test_mode stepping). KPIs: bill, peak, cycles, SOC violations, % of perfect hindsight, and **forecast loss vs control loss** (re-optimize with the forecasts available at the time). Matches the existing analytics report design. UI: comparison page. | C0 vs C1 scored on 3 default sites × 12 months |
| **P5 Forecast upgrades** (gateway PRs) | F1 LightGBM, then F2 quantiles + conformal, then F4 intraday. F3 LSTM as a bake-off. | Each one is kept only if it lowers P4 dispatch cost |
| **P6 Economic depth** | C3 demand-charge state, C4 degradation cost, C2 MILP where needed, then C5 stochastic MPC | Each one beats the previous step in P4 |
| **P7 Path to real devices** | Phase 8 security (operate permission, second factor, audit, rate limits). Modbus writes in powerflow. The write path itself (§6). A real site in **shadow mode**, then supervised control (operator approves each schedule), then autonomous. | Signed off per site |
| **P8 Research** | C6 imitation learning or RL against the same harness | Optional |

## 6. Decisions needed from you

1. **Value streams for the first sites.** TOU arbitrage, demand-charge reduction, self-consumption, export-limit compliance, market participation? This sets the objective function.
2. **Site types.** Grid-tied only (powerflow's current scope), or also islanded/genset microgrids? Gensets bring MILP unit commitment and a powerflow extension.
3. **Where the real-time layer (L3) and device writes run.**
   - **A. Cloud:** the optimizer writes through backend-ot or a new command path. One place, simple to operate. It depends on the WAN, and a latency spike or outage triggers the fallback.
   - **B. Edge:** the dispatcher runs on the site box next to edge-mux. The cloud only sends the 15-minute schedule. The site survives WAN loss, as field EMSs do. But edge software runs at every site and is harder to update.
   - Recommendation: B for production, keeping A for dev and cloud-polled sites.
4. **Optimization modelling library** (new dependency, needs your OK):
   - **CVXPY + HiGHS:** compact vector syntax, fast for LP/QP, the choice EMHASS migrated to. Weaker for complex MILP logic.
   - **Pyomo + HiGHS (highspy):** explicit sets and constraints, better for growing MILP (unit commitment, tiers), more verbose and slower to build models ([shift2dc EMS](https://shift2dc.github.io/docs.ems/Introduction/optimization)).
   - HiGHS is the open-source solver in both cases.
5. **Forecast ML dependencies** in intelli-gateway: LightGBM (light) now. PyTorch for LSTM (heavy image) only if P5 justifies it.

## Sources

- [MPC for microgrids, meta-analysis 2016–2025 (MDPI Processes)](https://mdpi.com/2227-9717/13/7/2197)
- [Energy management under uncertainty, IET RPG 2025](https://opus.lib.uts.edu.au/bitstream/10453/191203/2/PUBLISHED%20IET%20Renewable%20Power%20Gen%20paper%20-%202025.pdf)
- [Baseline-improved economic MPC for microgrid dispatch](https://arxiv.org/pdf/2506.22406)
- [Two-layer rolling-horizon EMS (Zaragoza)](https://zaguan.unizar.es/record/169398/files/texto_completo.pdf)
- [Deterministic + stochastic MPC layers (PoliMi)](https://re.public.polimi.it/bitstream/11311/1043920/1/Resubmission.pdf)
- [Stochastic vs deterministic MPC, offshore (UniPD)](https://www.research.unipd.it/retrieve/c931aa9c-08cb-4d07-87b1-4927c8d782dc/1-s2.0-S0306261922003294-main.pdf); [residential counterpoint (Springer)](https://link.springer.com/article/10.1007/s12667-021-00437-9); [Chalmers load forecast error](https://research.chalmers.se/publication/533782/file/533782_Fulltext.pdf)
- [MPC vs DRL comparison (arXiv 2409.19568)](https://arxiv.org/abs/2409.19568); [MILP/MPC/RL under TOU (arXiv 2609.14776)](https://arxiv.org/pdf/2609.14776); [distilled MILP policy (arXiv 2609.22546)](https://arxiv.org/pdf/2609.22546); [Leiden DRL benchmark](https://liacs.leidenuniv.nl/~plaata1/papers/IEEE_benchmarking_deep_RL_battery_dispatch.pdf); [Chile field DRL](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12788681/)
- [Deep learning load forecasting worth it? (arXiv 2501.05000)](https://arxiv.org/html/2501.05000v4); [12-model review (Springer)](https://link.springer.com/article/10.1007/s00607-023-01164-y); [PV LSTM vs boosting (Brunel)](https://bura.brunel.ac.uk/bitstream/2438/34175/2/FullText.pdf)
- [Conformal calibration of boosting (ETASR)](https://etasr.com/index.php/ETASR/article/download/19588/6951); [quantile uncertainty sets for robust dispatch](https://arxiv.org/pdf/2604.16614)
- [Demand-charge EMPC with rolling reference (arXiv 2412.10851)](https://arxiv.org/pdf/2412.10851); [demand charge horizon issue](https://escholarship.org/content/qt3kg2k8pq/qt3kg2k8pq.pdf); [NREL stochastic demand-charge MPC](https://www.nrel.gov/docs/fy21osti/76240.pdf)
- [Cycle aging cost](https://ar5iv.arxiv.org/html/1707.04567); [cycling-aware dispatch (Bansal)](https://par.nsf.gov/servlets/purl/10314965); [aging-aware MPC (Applied Energy 2023)](https://ideas.repec.org/a/eee/appene/v348y2023ics0306261923008954.html)
- [EMHASS LP EMS](https://emhass.readthedocs.io/en/stable/lpems.html); [shift2dc Pyomo/HiGHS EMS](https://shift2dc.github.io/docs.ems/Introduction/optimization); [tiered peak tariff MILP](https://arxiv.org/html/2307.07580)
- [IEEE 2030.7](https://standards.ieee.org/ieee/2030.7/5941/); [IEEE 2030.8](https://standards.ieee.org/ieee/2030.8/6169)
- [BMS/PCS/EMS control boundaries (Solar Power World)](https://www.solarpowerworldonline.com/2026/08/who-controls-what-in-a-bess-understanding-the-bms-pcs-and-ems/)
