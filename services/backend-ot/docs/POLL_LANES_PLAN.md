# Plan: poll lanes (one Modbus connection per endpoint)

Status: proposed, 2026-12-13. Nothing is built yet.

## Why

RICU's SEL RTAC (`192.168.168.201:502`) refuses parallel Modbus sessions. The poller opens a
new TCP connection for every read, up to `MODBUS_POLL_WORKERS` (8) at once, so most reads were
refused. Measured on the dev stack:

| | 8 workers (15 min) | 1 worker (5 min) |
|---|---|---|
| Connect failures to .201 | 687 | 0 |
| Polls stored per RTAC device | 8–39 of 42 | 15 of 15 |
| Null values | about half, on multi-range devices | 0 |
| RICU cycle | — | about 3 s (44 reads, a new connection each) |

One worker is not the fix: it is global, so every site would be read one connection at a time,
and a dead device would delay every site behind it. Today sites are also read one after another
(`scheduler/jobs.py`: `for site in cloud_sites: await ...`), so a slow site already delays the
sites after it, and a cycle longer than the interval skips the next run (`max_instances=1`).

## Goal

- Never open more connections to one endpoint (host:port) than it allows; the default is 1.
- Read different endpoints in parallel, across sites.
- Contain a dead or slow endpoint or device to its own lane, and finish every cycle within its
  interval.
- Keep what is stored unchanged: the same values, nulls only for the ranges that failed, and
  nothing stored when every range of a device fails.
- Leave **no dead code** behind (see "Dead code").

Out of scope:
- The edge collector's reader. It has the same per-read connections and needs the same fix at
  edge sites, as its own follow-up in `services/edge-collector`.
- RTAC configuration.
- The live stream. It reads server-sent events, not Modbus.

## Design

### 1. Plan the cycle (pure, no I/O)

New `helpers/modbus/poll_cycle.py`. `build_poll_cycle(sites) -> list[EndpointLane]`, where each
site carries its poll-enabled devices, their NATIVE points and its cloud link.

- **Endpoint.** An aggregator device is read at its site's cloud link, or at the global
  `AGGREGATOR_MODBUS_HOST/PORT` when the site has none. A direct device is read at its own
  host and port. Devices from several sites that share an endpoint share one lane.
- **Lane.** One endpoint, its timeout and an ordered list of device reads. A device read is the
  device plus its scan ranges, already split into chunks of at most
  `MODBUS_MAX_REGISTERS_PER_READ` and shifted for `one_based` addressing.
- **Timeout.** An aggregator lane uses `MODBUS_TIMEOUT_S`. A direct device's lane uses the
  device's own timeout, falling back to the global one, as today.

### 2. Run a lane: one session

New `services/modbus/session.py`: `ModbusSession(host, port, timeout)` holds one
`ModbusTcpClient`.
- `connect()` connects once.
- `read(kind, address, count, unit_id)` reads; the unit id changes per device.
- `close()` closes the connection.

`run_lane(lane, deadline)` runs the whole lane in **one** call on the Modbus thread pool, a
blocking loop over a single client. That keeps the client on one thread. It returns each
device's register map and failed ranges, as `DevicePollResult` does today.

### 3. Failure rules, per lane

| Event | Rule |
|---|---|
| Connect fails | Every device on the lane fails for this cycle. Log one line for the lane, not one per device and range. |
| One read times out or errors | That range fails. If the socket is closed, reconnect, then go on to the next read. |
| Connection lost and reconnect fails | The lane's remaining reads fail for this cycle. |
| Deadline reached | The remaining reads fail (gaps). Deadline = cycle start + `POLL_INTERVAL_SECONDS` − `MODBUS_LANE_DEADLINE_MARGIN_S`. |
| Endpoint fails to connect N cycles in a row | Skip it, retry every K cycles (`MODBUS_DEAD_ENDPOINT_BACKOFF_CYCLES`), and log once when it is skipped and once when it recovers. The state is in memory and resets on success. |

### 4. The poll job

`cron_job_poll_modbus_registers_all_sites`:
1. Loads every cloud-mode site's devices, points and cloud link.
2. Calls `build_poll_cycle`.
3. Runs the lanes with `asyncio.gather`, at most `MODBUS_POLL_WORKERS` lanes at once. The
   setting now means "lanes in parallel".
4. Maps and stores each device's result exactly as today (`map_modbus_data_to_device_points`,
   then `store_readings`).

Sites are then read in parallel. The cycle summary is logged per lane and per site.

### 5. Other connections to the same endpoint

`/health_modbus_client` and the `/healthz/site/{id}` probes also open connections to
aggregators. A process-wide per-endpoint gate, `services/modbus/endpoint_gate.py` (an
`asyncio.Semaphore` per host:port, sized by `MODBUS_SESSIONS_PER_ENDPOINT`, default 1), is held
by every lane and by every probe. A probe waits for the gate up to its timeout, then reports
the endpoint as busy instead of opening a second session.

The gate is per process. That is enough today: one uvicorn process per deployment, and only
the scheduler leader polls.

### 6. Settings

| Setting | Change |
|---|---|
| `MODBUS_POLL_WORKERS` | Same name, new meaning: lanes in parallel. Update its description in `config.py`, `.env.example` and the README. |
| `MODBUS_SESSIONS_PER_ENDPOINT` | New, default 1. |
| `MODBUS_LANE_DEADLINE_MARGIN_S` | New. |
| `MODBUS_DEAD_ENDPOINT_BACKOFF_CYCLES` | New. |
| `MODBUS_RETRIES` | Decision below. |

## Dead code (required)

Every function, class, setting, export, test and doc line the new path replaces is deleted in
the same change; nothing is kept "just in case". What is expected to go:

- `services/modbus/client.py`:
  - `ModbusClient.read_registers` and `read_registers_async` (a connection per read)
  - whatever of `ModbusClient` and `modbus_client()` only the health check still needs moves to
    the session module, or is removed
- `helpers/modbus/poll_device.py`:
  - `poll_modbus_registers_per_site`, `poll_single_device_modbus` (including its no-op
    `DeviceListItem` rebuild), `_poll_device_scan_ranges`, `_read_scan_range_registers`,
    `read_device_registers` and `_device_request_timeout`
  - the module-level `modbus_client`
  - `get_enabled_devices_to_poll`, if planning absorbs it
  - the file itself, if nothing is left in it
- `helpers/modbus/cloud_link.py` (`route_through_cloud_link`): endpoint resolution moves into
  `build_poll_cycle`. Delete it, and its test, if nothing else uses it.
- Models: `PollingConfig` (`api_models/requests.py`, not in the contract), `PollResult` and
  `DevicePollResult`/`FailedScanRange` (only where replaced), plus their `__init__` exports.
- Tests: the parts of `tests/unit/helpers/modbus/test_poll_device.py`,
  `tests/unit/services/modbus/test_client.py` and `test_cloud_link.py` that test removed code,
  replaced by the new tests rather than left behind.
- Settings and docs: any setting no longer read (`MODBUS_RETRIES`, if the decision drops it),
  removed from `config.py`, `.env.example` and `deploy/cloud/config/*`. Update `README.md`
  (polling section) and backend-ot's `CLAUDE.md` to match.

How it is checked, as part of "done":
1. `make lint` passes: ruff catches unused imports and variables.
2. Every removed or renamed symbol is grepped across `services/backend-ot/` (`src`, `tests`,
   `tools`, `scripts`, docs) and the repo's deploy and compose files: no hits.
3. Every setting in `config.py` is read somewhere.
4. A last look at each touched module for functions with no caller. A tool such as vulture is a
   new dev dependency, so it needs your OK first.

## Tests

- **Unit, `build_poll_cycle`:**
  - grouping by endpoint across sites
  - cloud link vs global aggregator vs direct device
  - two sites on one endpoint share a lane
  - chunking and `one_based` addressing
  - poll-disabled devices and devices without scan ranges are left out
- **Unit, `run_lane`, with a fake session (our wrapper, not pymodbus):**
  - connect failure fails the whole lane
  - a read timeout mid-lane fails only that range and the lane goes on
  - a dropped connection reconnects once
  - the deadline stops the lane and marks the rest failed
  - dead-endpoint backoff skips and then retries
- **Unit, the job:**
  - lanes run in parallel, capped by `MODBUS_POLL_WORKERS`
  - a slow lane does not delay another
  - storage is the same as today: partial failure stores nulls, complete failure stores nothing
- **Unit, the gate:** never more than `MODBUS_SESSIONS_PER_ENDPOINT` holders per endpoint; a
  probe waits, then reports busy.
- **Integration:** `make test-integration` stays green. Modbus reads have no integration test
  until mock-modbus is in `compose.test.yaml`.
- **End to end:**
  - `make e2e` (mock-modbus) passes.
  - On the dev stack with RICU, at the default `MODBUS_POLL_WORKERS`: 0 connect failures to .201
    and every device stored every cycle, with the same 15-minute query as the measurement above.

## Order of work

1. The planner and its tests.
2. The session, `run_lane` and their tests.
3. The gate, then the probes on the gate.
4. The job rewired; remove the old path and its tests (dead code).
5. Settings and docs.
6. Lint, typecheck, unit, integration, `make e2e`, then the RICU live check.

## Decisions for you

1. **`MODBUS_RETRIES` (3 today).** On a shared lane, one dead device costs up to
   3 × `MODBUS_TIMEOUT_S` = 15 s, and that holds up every read behind it. Options:
   - no retry within a cycle (the next cycle is the retry), and remove the setting;
   - keep the setting at a default of 0.
2. **Probes while the lane holds the RTAC's only session:** wait, then report "busy" (the plan
   above); or skip the probe for that endpoint.
3. **Backoff defaults:** N = 3 failed cycles, then retry every K = 5 cycles?
