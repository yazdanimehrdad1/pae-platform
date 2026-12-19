// GENERATED from contracts/openapi/powerflow.openapi.json by scripts/api-types.mjs.
// Do not edit: run `make api-types`. Import it as `@contracts/powerflow`.

export interface paths {
    "/api/assets": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** All assets, static parameters */
        get: operations["list_assets_api_assets_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/assets/bess/{asset_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Bess */
        get: operations["get_bess_api_assets_bess__asset_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/assets/bess/{asset_id}/battery": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set a BESS's SOC now and/or its round-trip efficiency
         * @description Partial update: omitted fields keep their value. `soc_pct` sets the SOC at once (clamped to the battery's band). `round_trip_efficiency_pct` holds until the next activate or reset, which return every BESS to 100 %; null = the site config's efficiency. Works in any run state, also while auto dispatch drives the BESS.
         */
        put: operations["put_bess_battery_api_assets_bess__asset_id__battery_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/assets/bess/{asset_id}/setpoint": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set a BESS's P/Q/mode (+P discharge, −P charge)
         * @description Partial update: omitted fields keep their value. Invalid values → 422; out-of-range values are clamped to the static limits (P ratings, S circle) and reported in `flags`. SOC and ramp limits apply every step and show up in the measurements' `limit_flags`.
         */
        put: operations["put_bess_setpoint_api_assets_bess__asset_id__setpoint_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/assets/load/{asset_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Load */
        get: operations["get_load_api_assets_load__asset_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/assets/pv/{asset_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Pv */
        get: operations["get_pv_api_assets_pv__asset_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/assets/pv/{asset_id}/setpoint": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set a PV's curtailment (kW or %) and Q or power factor
         * @description Partial update: omitted fields keep their value. Invalid values → 422; out-of-range values are clamped to the static limits (P ratings, S circle) and reported in `flags`. SOC and ramp limits apply every step and show up in the measurements' `limit_flags`.
         */
        put: operations["put_pv_setpoint_api_assets_pv__asset_id__setpoint_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/config": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The active site config
         * @description To change it: PUT /api/sites/{name}, then POST /api/sites/{name}/activate.
         */
        get: operations["get_config_api_config_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/devices": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Every device's standard points, from the latest snapshot
         * @description The active site laid out by the PAE point standard (the Modbus server's devices), each point with its engineering value in SI units, standard enum/bit codes and their labels. `served: no` points are null (Modbus reads 0 there).
         */
        get: operations["list_devices_api_devices_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/devices/{kind}/{asset_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One device's standard points, from the latest snapshot */
        get: operations["get_device_api_devices__kind___asset_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/devices/{kind}/{asset_id}/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Standard points of one device over the in-memory history
         * @description Resolved from each historic snapshot (oldest first). Points derived from a setpoint are null: setpoints aren't recorded in history.
         */
        get: operations["device_history_api_devices__kind___asset_id__history_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Liveness */
        get: operations["health_api_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/measurements/history": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Snapshots from the in-memory ring buffer, as rows of point values */
        get: operations["history_api_measurements_history_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/measurements/latest": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The full latest snapshot
         * @description POI, every bus, every transformer, every asset (commanded vs actual), losses and the convergence flag. `step_id` increases by one per sim tick, so a poller can spot missed steps and backfill from /measurements/history.
         */
        get: operations["latest_api_measurements_latest_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/measurements/poi": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The POI meter */
        get: operations["poi_api_measurements_poi_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/modbus/registers": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Register layout of the Modbus server for the active site
         * @description One aggregator device (one port, one unit id); each device owns a 100-register chunk. `powerflow_server` says whether a point is served (yes / calc) or always reads 0 (no).
         */
        get: operations["modbus_registers_api_modbus_registers_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/points": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Protocol-neutral point lists */
        get: operations["list_points_api_points_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/points/{name}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Read one point by name, e.g. bess.bess1.soc_pct */
        get: operations["read_point_api_points__name__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/profiles": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Profile scenarios */
        get: operations["list_profiles_api_profiles_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/profiles/{folder}/{scenario}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** A profile scenario's CSV */
        get: operations["get_profile_api_profiles__folder___scenario__get"];
        /**
         * Create or replace a profile scenario (CSV body)
         * @description Validated before it's written. Active-site assets using the scenario pick it up on the next step, even while running (their configured scale/loop still apply).
         */
        put: operations["put_profile_api_profiles__folder___scenario__put"];
        post?: never;
        /** Delete a profile scenario (409 while any stored site uses it) */
        delete: operations["delete_profile_api_profiles__folder___scenario__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/schemas": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Stored JSON Schemas */
        get: operations["list_schemas_api_schemas_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/schemas/{name}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One JSON Schema (site-config) */
        get: operations["get_schema_api_schemas__name__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/auto-dispatch": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Auto dispatch now: on or off, its settings and each BESS's phase */
        get: operations["get_auto_dispatch_api_sim_auto_dispatch_get"];
        /**
         * Turn auto dispatch on or off, or change its settings
         * @description On: each included BESS discharges at power_pct % of its rating down to its window's low edge, rests (rest_s), charges up to the high edge, rests, and repeats, with optional power noise, an extra ramp limit, a start direction and a fixed Q. `defaults` apply to every BESS and `bess` overrides them per BESS id (a field left out falls back). Setpoint writes to a driven BESS are 409 meanwhile (an alarm reset still goes); an excluded one takes them. Off, or excluded: the BESS goes back to idle. Works in any run state; a reset turns it off.
         */
        put: operations["put_auto_dispatch_api_sim_auto_dispatch_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/conditions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The injected conditions now */
        get: operations["get_conditions_api_sim_conditions_get"];
        put?: never;
        /**
         * Apply one condition change now
         * @description Open/close a breaker, fault or clear an asset (a cleared fault latches until an alarm_reset, unless it was injected with auto_restore), reset an asset's alarms, lose or restore comms, or set the grid voltage/frequency. Works in any run state; the next step applies it.
         */
        post: operations["apply_condition_api_sim_conditions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/conditions/clear": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Clear every injected condition
         * @description Stops the event scenario and returns to the site config's breaker positions, with no faults (latched ones included), comm loss or grid events.
         */
        post: operations["clear_conditions_api_sim_conditions_clear_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/event-scenario/start": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Play or schedule a stored event scenario of the active site
         * @description Its step 1 is the next engine step, or `at_step`. Several scenarios can be scheduled or playing at once; where they change the same thing, the later change wins.
         */
        post: operations["start_scenario_api_sim_event_scenario_start_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/event-scenario/stop": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Stop one event scenario run, or all (their conditions stay) */
        post: operations["stop_scenario_api_sim_event_scenario_stop_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/fault-causes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The fault causes per asset type and the points they drive
         * @description Faults trip the inverter and latch when cleared (until an alarm reset) unless injected with auto_restore; warnings derate it and clear at once.
         */
        get: operations["get_fault_causes_api_sim_fault_causes_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/pause": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Pause */
        post: operations["pause_api_sim_pause_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/random-events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Random events now: on or off, what they draw from and the day's plan */
        get: operations["get_random_events_api_sim_random_events_get"];
        /**
         * Turn random events on or off
         * @description On: every sim day, `events_per_day` of the site's event scenarios start at random times (seeded by the site's seed and the day). A scenario still running at its time is skipped. Turning it on again plans afresh from the next step; activate and reset turn it off. Works in any run state.
         */
        put: operations["put_random_events_api_sim_random_events_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/reset": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Stop and return to the initial state */
        post: operations["reset_api_sim_reset_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/run-preset": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The run preset in effect; null = manual */
        get: operations["get_run_preset_api_sim_run_preset_get"];
        /**
         * Apply a run preset, or go back to manual
         * @description A preset: each BESS jumps to a random SOC in its range at its round-trip efficiency, then auto dispatch starts fresh with its settings. null: manual (nothing in the run changes). Changing auto dispatch or a battery by hand also returns to manual; activate and reset do too. Works in any run state.
         */
        put: operations["put_run_preset_api_sim_run_preset_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/run-presets": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The run presets, in the order to offer */
        get: operations["list_run_presets_api_sim_run_presets_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/speed": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set the speed factor
         * @description Sim seconds per wall-clock second (0 < speed ≤ 100), until reset or the site is reloaded (then simulation.speed applies). A running loop re-anchors.
         */
        put: operations["set_speed_api_sim_speed_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/start": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Start or resume real-time (now, or scheduled)
         * @description No body (or no `at`) starts now. A start replaces a pending schedule; POST /sim/stop cancels one.
         */
        post: operations["start_api_sim_start_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Engine state and counters */
        get: operations["status_api_sim_status_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/step": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Advance N steps at once (test mode only)
         * @description Only with `simulation.test_mode: true` and while not running; otherwise 409. Returns the last step's snapshot.
         */
        post: operations["step_api_sim_step_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sim/stop": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Stop (state kept) */
        post: operations["stop_api_sim_stop_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Stored sites */
        get: operations["list_sites_api_sites_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{name}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get Site */
        get: operations["get_site_api_sites__name__get"];
        /**
         * Create or replace a stored site
         * @description Validated (schema, references, profile scenarios exist) before it's written. Every BESS, PV, load and feeder meter is stored with its `modbus_slot` (one left out gets the lowest free slot). Saving the active site reloads it and restarts its protocol interfaces, so the simulation must be stopped (409 otherwise). Event scenarios an edit makes stale don't block it: see POST /api/sites/{name}/check.
         */
        put: operations["put_site_api_sites__name__put"];
        post?: never;
        /** Delete a site */
        delete: operations["delete_site_api_sites__name__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{name}/activate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Load a stored site (only while stopped)
         * @description Rebuilds the network, resets the simulation, restarts the protocol interfaces the site enables (e.g. Modbus) and records the site as the one to load at startup. The engine stays stopped: POST /api/sim/start.
         */
        post: operations["activate_site_api_sites__name__activate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{name}/asset-defaults": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Starting values for an asset added to a site
         * @description One BESS, PV, load, collector and feeder meter ready to add to the stored site: a free id and Modbus slot, the first collector, transformers matched to the grid voltage, reference ratings. A null item can't be added (its Modbus group is full, or no transformer is left to meter).
         */
        get: operations["get_asset_defaults_api_sites__name__asset_defaults_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{name}/check": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Check an edited site before saving it
         * @description Validates the config as PUT /api/sites/{name} would (422 if it can't be saved) without saving it, and lists the site's event scenarios the edit would make stale. A name with no stored site is a new site (no scenarios).
         */
        post: operations["check_site_api_sites__name__check_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{name}/default-config": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * A default site's shipped config
         * @description The config the default site shipped with (404 for a custom site). Saving it with PUT /api/sites/{name} resets the site; its event scenarios are left as they are.
         */
        get: operations["get_default_config_api_sites__name__default_config_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{name}/duplicate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Copy a site under a new name
         * @description Stores a copy of the site's config as a new custom site (409 if the name is taken). Its event scenarios are not copied.
         */
        post: operations["duplicate_site_api_sites__name__duplicate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{site}/event-scenarios": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The site's event scenarios
         * @description Each is re-checked against the site as stored now (`valid`, `problems`). The default sites come with built-in scenarios (category `default`).
         */
        get: operations["list_event_scenarios_api_sites__site__event_scenarios_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{site}/event-scenarios/{name}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One scenario */
        get: operations["get_event_scenario_api_sites__site__event_scenarios__name__get"];
        /**
         * Create or replace a scenario
         * @description Every event's change and expected point is validated against the site's stored config. Built-in (default) scenarios are read-only (409): save a copy instead.
         */
        put: operations["put_event_scenario_api_sites__site__event_scenarios__name__put"];
        post?: never;
        /**
         * Delete a scenario
         * @description Built-in (default) scenarios can't be deleted (409).
         */
        delete: operations["delete_event_scenario_api_sites__site__event_scenarios__name__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/version": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Versions */
        get: operations["get_version_api_version_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /**
         * Access
         * @enum {string}
         */
        Access: "R" | "RW";
        /**
         * ActiveConditions
         * @description The true conditions (what's injected now), whatever comm loss hides.
         */
        ActiveConditions: {
            /** Breakers */
            breakers: components["schemas"]["BreakerStatus"][];
            /** Comm Loss */
            comm_loss: components["schemas"]["CommLossStatus"][];
            /** Faults */
            faults: components["schemas"]["FaultStatus"][];
            /**
             * Grid Hz
             * @description Injected frequency; null = nominal.
             */
            grid_hz: number | null;
            /**
             * Grid Vm Pu
             * @description Injected source voltage; null = grid.vm_pu.
             */
            grid_vm_pu: number | null;
        };
        /** AlarmResetChange */
        AlarmResetChange: {
            /**
             * Asset Id
             * @description A BESS or PV id.
             */
            asset_id: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "alarm_reset";
        };
        /**
         * AssetDefaults
         * @description One ready-to-add item of each kind for this site. A null item can't be added now: its
         *     Modbus group is full, or (meter) every BESS/PV/load transformer already has a meter.
         */
        AssetDefaults: {
            bess: components["schemas"]["BessConfig"] | null;
            collector: components["schemas"]["CollectorConfig"];
            /** @description Starting values for a line the user adds: a collector's feeder or the POI line. */
            line: components["schemas"]["LineConfig"];
            load: components["schemas"]["LoadConfig"] | null;
            meter: components["schemas"]["MeterConfig"] | null;
            modbus_layout: components["schemas"]["ModbusLayout"];
            pv: components["schemas"]["PvConfig"] | null;
        };
        /** AssetFaultChange */
        AssetFaultChange: {
            /**
             * Active
             * @description false clears the asset (every cause): warnings go, faults latch until an alarm_reset.
             * @default true
             */
            active: boolean;
            /**
             * Asset Id
             * @description A BESS or PV id.
             */
            asset_id: string;
            /**
             * Auto Restore
             * @description A fault clears itself 2-10 min of sim time after injection (no latch).
             * @default false
             */
            auto_restore: boolean;
            /**
             * @description A cause from GET /sim/fault-causes for the asset's type (ignored on clear).
             * @default trip
             */
            cause: components["schemas"]["FaultCause"];
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "asset_fault";
        };
        /**
         * AssetsResponse
         * @description Every asset with its static parameters (as configured).
         */
        AssetsResponse: {
            /** Bess */
            bess: components["schemas"]["BessConfig"][];
            /** Loads */
            loads: components["schemas"]["LoadConfig"][];
            /** Meters */
            meters: components["schemas"]["MeterConfig"][];
            /** Pv */
            pv: components["schemas"]["PvConfig"][];
        };
        /** AutoDispatchBess */
        AutoDispatchBess: {
            /** Asset Id */
            asset_id: string;
            /** Charge Pct */
            charge_pct: number | null;
            /** @description Where it goes (after the rest, if resting); null while excluded. */
            direction: components["schemas"]["AutoDispatchDirection"] | null;
            /**
             * Discharge Pct
             * @description Resolved; null while excluded.
             */
            discharge_pct: number | null;
            /** Included */
            included: boolean;
            /** P Noise Std Pct */
            p_noise_std_pct: number | null;
            /** @description null while excluded. */
            phase: components["schemas"]["AutoDispatchPhase"] | null;
            /** Q Kvar */
            q_kvar: number | null;
            /** Ramp Kw Per S */
            ramp_kw_per_s: number | null;
            /**
             * Rest Remaining S
             * @description Sim seconds left while resting.
             */
            rest_remaining_s: number | null;
            /** Rest S */
            rest_s: number | null;
            /** Soc High Pct */
            soc_high_pct: number | null;
            /**
             * Soc Low Pct
             * @description The window it cycles in; null while excluded.
             */
            soc_low_pct: number | null;
            /** Soc Max Pct */
            soc_max_pct: number;
            /**
             * Soc Min Pct
             * @description The battery's band.
             */
            soc_min_pct: number;
            /** Soc Pct */
            soc_pct: number;
        };
        /**
         * AutoDispatchBessSettings
         * @description Settings for auto dispatch: as the site-wide defaults, or one BESS's overrides. Every field
         *     is optional; an omitted one falls back (override → defaults → built-in).
         */
        AutoDispatchBessSettings: {
            /**
             * Charge Pct
             * @description % of the charge rating to charge at; default the request's power_pct.
             */
            charge_pct?: number | null;
            /**
             * Discharge Pct
             * @description % of the discharge rating to discharge at; default the request's power_pct.
             */
            discharge_pct?: number | null;
            /**
             * Included
             * @description false: auto dispatch leaves the BESS alone, and it takes setpoints as usual. Default true.
             */
            included?: boolean | null;
            /**
             * P Noise Std Pct
             * @description Gaussian noise on the target P, std in % of it (seeded per step); default 0.
             */
            p_noise_std_pct?: number | null;
            /**
             * Q Kvar
             * @description Q held while cycling; default 0.
             */
            q_kvar?: number | null;
            /**
             * Ramp Kw Per S
             * @description Max change of the command per sim second (the inverter's ramp still applies); default none.
             */
            ramp_kw_per_s?: number | null;
            /**
             * Rest S
             * @description Idle at an edge for this long (sim s) before turning; default 0.
             */
            rest_s?: number | null;
            /**
             * Soc High Pct
             * @description Window high edge; default the battery's soc_max_pct.
             */
            soc_high_pct?: number | null;
            /**
             * Soc Low Pct
             * @description Window low edge; default the battery's soc_min_pct.
             */
            soc_low_pct?: number | null;
            /** @description Default: discharge from above the middle of the window, else charge. */
            start_direction?: components["schemas"]["AutoDispatchDirection"] | null;
        };
        /**
         * AutoDispatchDirection
         * @enum {string}
         */
        AutoDispatchDirection: "charge" | "discharge";
        /**
         * AutoDispatchPhase
         * @enum {string}
         */
        AutoDispatchPhase: "charging" | "discharging" | "resting";
        /** AutoDispatchReport */
        AutoDispatchReport: {
            /**
             * Bess
             * @description Every BESS while on; empty while off.
             */
            bess: components["schemas"]["AutoDispatchBess"][];
            /**
             * Bess Overrides
             * @description As sent; empty while off.
             */
            bess_overrides: {
                [key: string]: components["schemas"]["AutoDispatchBessSettings"];
            };
            /** @description As sent; empty while off. */
            defaults: components["schemas"]["AutoDispatchBessSettings"];
            /** Enabled */
            enabled: boolean;
            /**
             * Power Pct
             * @description % of each BESS's rating; null while off.
             */
            power_pct: number | null;
        };
        /** AutoDispatchRequest */
        AutoDispatchRequest: {
            /**
             * Bess
             * @description Per BESS id: what differs from the defaults.
             */
            bess?: {
                [key: string]: components["schemas"]["AutoDispatchBessSettings"];
            };
            /** @description For every BESS. */
            defaults?: components["schemas"]["AutoDispatchBessSettings"];
            /** Enabled */
            enabled: boolean;
            /**
             * Power Pct
             * @description % of each BESS's discharge/charge rating to drive it at, where neither `defaults` nor its override sets discharge_pct / charge_pct.
             * @default 50
             */
            power_pct: number;
        };
        /** BatteryConfig */
        BatteryConfig: {
            /**
             * Aux Load Kw
             * @description Auxiliary load, drawn from the LV bus (not the cells).
             * @default 0
             */
            aux_load_kw: number;
            /** Capacity Kwh */
            capacity_kwh: number;
            efficiency?: components["schemas"]["EfficiencyConfig"];
            /**
             * Soc Initial Pct
             * @default 50
             */
            soc_initial_pct: number;
            /**
             * Soc Max Pct
             * @default 95
             */
            soc_max_pct: number;
            /**
             * Soc Min Pct
             * @default 5
             */
            soc_min_pct: number;
        };
        /** BessAssetResponse */
        BessAssetResponse: {
            /** @description SOC and the efficiency in effect. */
            battery: components["schemas"]["BessBatteryState"];
            config: components["schemas"]["BessConfig"];
            /** @description null before the first step. */
            measurement: components["schemas"]["BessMeasurement"] | null;
            setpoint: components["schemas"]["BessSetpointState"];
        };
        /**
         * BessBatteryRequest
         * @description A partial update: a field left out keeps its value.
         */
        BessBatteryRequest: {
            /**
             * Round Trip Efficiency Pct
             * @description Round-trip efficiency, split evenly over charge and discharge. null: the site config's efficiency.
             */
            round_trip_efficiency_pct?: number | null;
            /**
             * Soc Pct
             * @description Set the SOC now (one shot), clamped to the battery's soc_min..soc_max.
             */
            soc_pct?: number | null;
        };
        /** BessBatteryState */
        BessBatteryState: {
            /** Asset Id */
            asset_id: string;
            /**
             * Eta Charge
             * @description In effect.
             */
            eta_charge: number;
            /**
             * Eta Discharge
             * @description In effect.
             */
            eta_discharge: number;
            /**
             * Round Trip Efficiency Pct
             * @description The override; null = the site config's efficiency.
             */
            round_trip_efficiency_pct: number | null;
            /** Soc Pct */
            soc_pct: number;
        };
        /** BessConfig */
        BessConfig: {
            battery: components["schemas"]["BatteryConfig"];
            /** @description Breaker on the HV side of the step-up transformer. */
            breaker?: components["schemas"]["BreakerConfig"];
            /**
             * Collector
             * @default mv1
             */
            collector: string;
            /** Id */
            id: string;
            inverter: components["schemas"]["BessInverterConfig"];
            /**
             * Modbus Slot
             * @description The device's 100-register block in its Modbus group (address = group base + 100 x slot). Fixed once assigned, so removing or reordering assets never moves another device. Omitted: the lowest free slot, written into the stored site.
             */
            modbus_slot?: number | null;
            /** Name */
            name?: string | null;
            transformer: components["schemas"]["TransformerConfig"];
        };
        /** BessInverterConfig */
        BessInverterConfig: {
            /** P Charge Max Kw */
            p_charge_max_kw: number;
            /** P Discharge Max Kw */
            p_discharge_max_kw: number;
            /** @default p */
            priority: components["schemas"]["Priority"];
            /**
             * Ramp Kw Per S
             * @description null = unlimited.
             */
            ramp_kw_per_s?: number | null;
            /** S Rated Kva */
            s_rated_kva: number;
            /**
             * V Lv Kv
             * @default 0.69
             */
            v_lv_kv: number;
        };
        /**
         * BessMeasurement
         * @description Generator convention: P > 0 discharging.
         */
        BessMeasurement: {
            /** Alarm Flag Names */
            alarm_flag_names: string[];
            /** Alarm Flags */
            alarm_flags: number;
            /** Aux P Kw */
            aux_p_kw: number;
            /**
             * Breaker State
             * @description Its breaker: 0 OPEN, 1 CLOSED.
             * @default 1
             */
            breaker_state: number;
            /**
             * Breaker State Name
             * @default CLOSED
             */
            breaker_state_name: string;
            energy?: components["schemas"]["EnergyTotals"];
            /** Energy Available Charge Kwh */
            energy_available_charge_kwh: number;
            /** Energy Available Discharge Kwh */
            energy_available_discharge_kwh: number;
            /**
             * Energy Charged Kwh
             * @default 0
             */
            energy_charged_kwh: number;
            /**
             * Energy Discharged Kwh
             * @default 0
             */
            energy_discharged_kwh: number;
            /**
             * Fault Causes
             * @description Injected causes whose bits are set (active and latched), in catalog order.
             */
            fault_causes?: components["schemas"]["FaultCause"][];
            /** Id */
            id: string;
            /** Limit Flag Names */
            limit_flag_names: string[];
            /** Limit Flags */
            limit_flags: number;
            /** Operating State */
            operating_state: number;
            /** Operating State Name */
            operating_state_name: string;
            /** P Available Charge Kw */
            p_available_charge_kw: number;
            /** P Available Discharge Kw */
            p_available_discharge_kw: number;
            /** P Cmd Kw */
            p_cmd_kw: number;
            /** P Kw */
            p_kw: number;
            /** Q Cmd Kvar */
            q_cmd_kvar: number;
            /** Q Kvar */
            q_kvar: number;
            /** S Kva */
            s_kva: number;
            /** Soc Pct */
            soc_pct: number;
            /** Status */
            status: number;
            /** Status Name */
            status_name: string;
            /** V Lv Kv */
            v_lv_kv: number;
            /** V Lv Pu */
            v_lv_pu: number;
        };
        /**
         * BessMode
         * @enum {string}
         */
        BessMode: "idle" | "pq" | "offline";
        /**
         * BessSetpointRequest
         * @description A partial BESS setpoint: omitted fields keep their current value.
         */
        BessSetpointRequest: {
            /**
             * Alarm Reset
             * @description true: alarm reset (AlmRst = 1), clears latched faults.
             */
            alarm_reset?: boolean | null;
            mode?: components["schemas"]["BessMode"] | null;
            /**
             * P Kw
             * @description + discharge, − charge (kW).
             */
            p_kw?: number | null;
            /**
             * Q Kvar
             * @description + injecting vars (kvar).
             */
            q_kvar?: number | null;
        };
        /** BessSetpointState */
        BessSetpointState: {
            mode: components["schemas"]["BessMode"];
            /** P Kw */
            p_kw: number;
            /** Q Kvar */
            q_kvar: number;
        };
        /** BreakerChange */
        BreakerChange: {
            /**
             * Breaker
             * @description An asset id (BESS, PV or load), or "poi".
             */
            breaker: string;
            /** Closed */
            closed: boolean;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "breaker";
        };
        /**
         * BreakerConfig
         * @description An asset's (or the POI's) connection breaker. `closed` is its position at start and
         *     reset; it can be switched at runtime (POST /api/sim/conditions, event scenarios).
         */
        BreakerConfig: {
            /**
             * Closed
             * @description Initial position (true = closed).
             * @default true
             */
            closed: boolean;
        };
        /** BreakerStatus */
        BreakerStatus: {
            /** Closed */
            closed: boolean;
            /**
             * Id
             * @description The asset id, or "poi".
             */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "poi" | "bess" | "pv" | "load";
        };
        /** BusMeasurement */
        BusMeasurement: {
            /** Angle Deg */
            angle_deg: number;
            /** Name */
            name: string;
            /**
             * V Kv
             * @description Line-to-line voltage (kV).
             */
            v_kv: number;
            /** V Pu */
            v_pu: number;
            /** Vn Kv */
            vn_kv: number;
        };
        /**
         * CollectorConfig
         * @description An MV collector bus, hanging from the POI bus or from another collector (a chain): by its
         *     feeder line, or without one by a closed switch.
         */
        CollectorConfig: {
            /**
             * Connected To
             * @description "poi", or the id of the collector this one hangs from. Collectors form a tree: every chain ends at the POI (no loops).
             * @default poi
             */
            connected_to: string;
            feeder?: components["schemas"]["LineConfig"] | null;
            /** Id */
            id: string;
        };
        /** CommLossChange */
        CommLossChange: {
            /**
             * Active
             * @description false restores communication.
             * @default true
             */
            active: boolean;
            /**
             * Id
             * @description The asset or feeder meter id (none for poi_meter).
             */
            id?: string | null;
            target: components["schemas"]["CommTarget"];
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "comm_loss";
        };
        /** CommLossStatus */
        CommLossStatus: {
            /** Id */
            id: string | null;
            /**
             * Since Step
             * @description The step whose values stay published.
             */
            since_step: number;
            target: components["schemas"]["CommTarget"];
        };
        /**
         * CommTarget
         * @enum {string}
         */
        CommTarget: "asset" | "meter" | "poi_meter";
        /** ConditionsReport */
        ConditionsReport: {
            /** Breakers */
            breakers: components["schemas"]["BreakerStatus"][];
            /** Comm Loss */
            comm_loss: components["schemas"]["CommLossStatus"][];
            /** Faults */
            faults: components["schemas"]["FaultStatus"][];
            /**
             * Grid Hz
             * @description Injected frequency; null = nominal.
             */
            grid_hz: number | null;
            /**
             * Grid Vm Pu
             * @description Injected source voltage; null = grid.vm_pu.
             */
            grid_vm_pu: number | null;
            /** @description The most recently started or scheduled run (see `scenarios` for all). */
            scenario: components["schemas"]["ScenarioStatus"] | null;
            /**
             * Scenarios
             * @description Every scheduled, playing or finished run, in start order (they can overlap), until stopped or cleared.
             */
            scenarios: components["schemas"]["ScenarioStatus"][];
        };
        /**
         * DataType
         * @enum {string}
         */
        DataType: "float32" | "uint16" | "uint32" | "uint64" | "enum16" | "bitfield16";
        /** DeviceHistory */
        DeviceHistory: {
            /**
             * Asset Id
             * @description The Modbus device id (site, met, meter, or the asset id).
             */
            asset_id: string;
            /**
             * Base
             * @description First Modbus register of the device's 100-register chunk.
             */
            base: number;
            kind: components["schemas"]["DeviceKind"];
            /** Points */
            points: components["schemas"]["HistoryPoint"][];
            /** Samples */
            samples: components["schemas"]["DeviceSample"][];
        };
        /**
         * DeviceKind
         * @enum {string}
         */
        DeviceKind: "site" | "met_station" | "bess" | "pv" | "load" | "poi_meter" | "feeder_meter";
        /** DeviceReadings */
        DeviceReadings: {
            /**
             * Asset Id
             * @description The Modbus device id (site, met, meter, or the asset id).
             */
            asset_id: string;
            /**
             * Base
             * @description First Modbus register of the device's 100-register chunk.
             */
            base: number;
            kind: components["schemas"]["DeviceKind"];
            /** Points */
            points: components["schemas"]["PointReading"][];
        };
        /** DeviceSample */
        DeviceSample: {
            /** Converged */
            converged: boolean;
            /**
             * Sim Time
             * Format: date-time
             */
            sim_time: string;
            /** Step Id */
            step_id: number;
            /**
             * Values
             * @description One per requested point, in order.
             */
            values: (number | null)[];
        };
        /** DevicesSnapshot */
        DevicesSnapshot: {
            /** Converged */
            converged: boolean;
            /** Devices */
            devices: components["schemas"]["DeviceReadings"][];
            /**
             * Sim Time
             * Format: date-time
             */
            sim_time: string;
            /** Step Id */
            step_id: number;
        };
        /**
         * EfficiencyConfig
         * @description Either charge + discharge efficiencies, or a round-trip efficiency split evenly.
         */
        EfficiencyConfig: {
            /** Charge */
            charge?: number | null;
            /** Discharge */
            discharge?: number | null;
            /** Round Trip */
            round_trip?: number | null;
        };
        /**
         * EnergyTotals
         * @description Energy through one device since the simulation started (reset), integrated every converged
         *     step over its real length (core/energy.py). In the device's own sign convention:
         *     Wh, varh, VAh.
         */
        EnergyTotals: {
            /** Day */
            day?: string | null;
            /**
             * Vah Negative
             * @description Apparent energy while P < 0.
             * @default 0
             */
            vah_negative: number;
            /**
             * Vah Positive
             * @description Apparent energy while P >= 0.
             * @default 0
             */
            vah_positive: number;
            /**
             * Varh Negative
             * @default 0
             */
            varh_negative: number;
            /**
             * Varh Positive
             * @default 0
             */
            varh_positive: number;
            /**
             * Varh Q1
             * @description |Q| energy in quadrant 1 (P >= 0, Q >= 0).
             * @default 0
             */
            varh_q1: number;
            /**
             * Varh Q2
             * @description Quadrant 2 (P < 0, Q >= 0).
             * @default 0
             */
            varh_q2: number;
            /**
             * Varh Q3
             * @description Quadrant 3 (P < 0, Q < 0).
             * @default 0
             */
            varh_q3: number;
            /**
             * Varh Q4
             * @description Quadrant 4 (P >= 0, Q < 0).
             * @default 0
             */
            varh_q4: number;
            /**
             * Wh Negative
             * @default 0
             */
            wh_negative: number;
            /**
             * Wh Positive
             * @default 0
             */
            wh_positive: number;
            /**
             * Wh Positive Today
             * @description Since the sim day began (UTC).
             * @default 0
             */
            wh_positive_today: number;
        };
        /** EngineStatus */
        EngineStatus: {
            /** History Count */
            history_count: number;
            /** History Size */
            history_size: number;
            /** Last Converged */
            last_converged: boolean | null;
            /** Last Step Duration Ms */
            last_step_duration_ms: number | null;
            /** Nonconverged Count */
            nonconverged_count: number;
            /** Overrun Count */
            overrun_count: number;
            /**
             * Scenario
             * @description The event scenario playing (or finished).
             */
            scenario: string | null;
            /**
             * Scheduled Start
             * @description When a SCHEDULED run starts.
             */
            scheduled_start: string | null;
            /**
             * Sim Time
             * Format: date-time
             */
            sim_time: string;
            /**
             * Speed
             * @description Sim seconds per wall-clock second.
             */
            speed: number;
            /**
             * Start Step
             * @description The step a fresh run or a reset starts from.
             */
            start_step: number;
            /**
             * Start Time
             * Format: date-time
             * @description The sim time of step 0 (resolved for "now").
             */
            start_time: string;
            state: components["schemas"]["RunState"];
            /** Step Id */
            step_id: number;
            /** Step S */
            step_s: number;
            /** Test Mode */
            test_mode: boolean;
        };
        /** ErrorResponse */
        ErrorResponse: {
            /** Detail */
            detail: string;
        };
        /** EventScenario */
        EventScenario: {
            /**
             * Description
             * @description What the scenario does.
             */
            description?: string | null;
            /** Events */
            events: components["schemas"]["ScenarioEvent"][];
            /**
             * Expected Points
             * @description The impacted points and the values they should read, checked by step.
             */
            expected_points?: components["schemas"]["ExpectedPoint"][];
            /**
             * Schema Version
             * @default 1
             * @constant
             */
            schema_version: 1;
        };
        /**
         * EventScenarioCategory
         * @enum {string}
         */
        EventScenarioCategory: "default" | "custom";
        /** EventScenarioSummary */
        EventScenarioSummary: {
            /** @description `default`: a built-in scenario (read-only, synced from powerflow at start); `custom`: saved through the API. */
            category: components["schemas"]["EventScenarioCategory"];
            /**
             * Description
             * @description What the scenario does.
             */
            description: string | null;
            /** Event Count */
            event_count: number;
            /** Expected Points */
            expected_points: components["schemas"]["ExpectedPoint"][];
            /** Name */
            name: string;
            /** Problems */
            problems: string[];
            /**
             * Valid
             * @description Whether every event and expected point applies to the site as stored now.
             */
            valid: boolean;
        };
        /**
         * ExpectedPoint
         * @description What one point-standard point (a Modbus register) should read while the scenario plays:
         *     `equals` (a number, or for an enum point its symbol, e.g. "FAULT") and/or bits of a bitfield
         *     point that must be set or clear, on every step from `from_step` to `to_step`.
         */
        ExpectedPoint: {
            /**
             * Bits Clear
             * @description Bit labels that must be clear.
             */
            bits_clear?: string[];
            /**
             * Bits Set
             * @description Bit labels that must be set.
             */
            bits_set?: string[];
            /**
             * Device
             * @description Device label: "<kind>.<id>", e.g. "bess.bess1", "pv.pv1", "load.load1", "feeder_meter.m_bess1", "poi_meter.meter", "site.site".
             */
            device: string;
            /**
             * Equals
             * @description A number (SI units), or an enum symbol of the point.
             */
            equals?: number | string | null;
            /**
             * From Step
             * @description Steps after the start, counted like StepTrigger.
             */
            from_step: number;
            /** Note */
            note?: string | null;
            /**
             * Point
             * @description Standard point name, e.g. "InvSt", "Alrm", "W".
             */
            point: string;
            /**
             * To Step
             * @description Inclusive; null = only from_step.
             */
            to_step?: number | null;
            /**
             * Tolerance
             * @description For a numeric `equals`.
             * @default 0
             */
            tolerance: number;
        };
        /**
         * FaultCause
         * @enum {string}
         */
        FaultCause: "trip" | "over_temperature" | "under_temperature" | "ground_fault" | "dc_overvoltage" | "dc_undervoltage" | "over_charge_current" | "over_discharge_current" | "contactor_error" | "door_open" | "emergency_stop" | "over_temperature_warning" | "fan_error" | "blown_string_fuse";
        /**
         * FaultCauseInfo
         * @description One injectable cause on one asset kind, and the points it drives.
         */
        FaultCauseInfo: {
            /**
             * Alrm
             * @description 701.Alrm bits it sets.
             */
            alrm: string[];
            /**
             * Asset Type
             * @enum {string}
             */
            asset_type: "bess" | "pv";
            cause: components["schemas"]["FaultCause"];
            /**
             * Evt1
             * @description 802.Evt1 bits it sets (BESS).
             */
            evt1: string[];
            /**
             * Fault Code
             * @description PV FltCode while it's the first active fault (0 = none).
             */
            fault_code: number;
            /** Label */
            label: string;
            /**
             * P Available Factor
             * @description Warnings: PV available power is scaled by this.
             */
            p_available_factor: number;
            /**
             * P Max Factor
             * @description Warnings: the P/S rating is scaled by this.
             */
            p_max_factor: number;
            severity: components["schemas"]["Severity"];
        };
        /** FaultStatus */
        FaultStatus: {
            /** Asset Id */
            asset_id: string;
            /** Auto Restore */
            auto_restore: boolean;
            cause: components["schemas"]["FaultCause"];
            /**
             * Latched
             * @description Cleared, but held until an alarm_reset.
             */
            latched: boolean;
            /**
             * Restore Sim Time
             * @description Auto-restore: the sim time it clears.
             */
            restore_sim_time: string | null;
            /**
             * Restore Step
             * @description Auto-restore: gone before this step.
             */
            restore_step: number | null;
            severity: components["schemas"]["Severity"];
            /**
             * Since Step
             * @description The step it was injected at.
             */
            since_step: number;
        };
        /**
         * GridConfig
         * @description The utility feeder: an ideal source behind its short-circuit impedance.
         */
        GridConfig: {
            /**
             * Sc Mva
             * @description Short-circuit power at the POI.
             * @default 100
             */
            sc_mva: number;
            /**
             * Va Degree
             * @description Source voltage angle (deg).
             * @default 0
             */
            va_degree: number;
            /**
             * Vm Pu
             * @description Source voltage (pu).
             * @default 1
             */
            vm_pu: number;
            /**
             * Vn Kv
             * @description Nominal voltage, line-to-line (kV).
             * @default 12.47
             */
            vn_kv: number;
            /**
             * X R
             * @description Source impedance X/R ratio.
             * @default 5
             */
            x_r: number;
        };
        /** GridFrequencyChange */
        GridFrequencyChange: {
            /**
             * Hz
             * @description Grid frequency; null restores nominal.
             */
            hz: number | null;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "grid_frequency";
        };
        /** GridVoltageChange */
        GridVoltageChange: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "grid_voltage";
            /**
             * Vm Pu
             * @description Source voltage (pu); null restores grid.vm_pu.
             */
            vm_pu: number | null;
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /** HealthResponse */
        HealthResponse: {
            /**
             * Interface Errors
             * @description Interfaces the active site enables that failed to start, with the reason.
             */
            interface_errors: {
                [key: string]: string;
            };
            /**
             * Interfaces
             * @description Protocol interfaces running now (http, modbus).
             */
            interfaces: string[];
            /** Ok */
            ok: boolean;
            state: components["schemas"]["RunState"];
        };
        /**
         * HistoryFormat
         * @enum {string}
         */
        HistoryFormat: "json" | "csv";
        /** HistoryPoint */
        HistoryPoint: {
            /** Label */
            label: string;
            /** Point */
            point: string;
            /** Unit */
            unit: string;
        };
        /** HistoryResponse */
        HistoryResponse: {
            /** Count */
            count: number;
            /** Fields */
            fields: string[];
            /**
             * Rows
             * @description One row per snapshot: sim_time, step_id and the requested fields.
             */
            rows: {
                [key: string]: number | string;
            }[];
        };
        /** HttpInterfaceConfig */
        HttpInterfaceConfig: {
            /**
             * Enabled
             * @default true
             * @constant
             */
            enabled: true;
        };
        /** InterfaceToggle */
        InterfaceToggle: {
            /**
             * Enabled
             * @default false
             */
            enabled: boolean;
        };
        /** InterfacesConfig */
        InterfacesConfig: {
            dnp3?: components["schemas"]["InterfaceToggle"];
            http?: components["schemas"]["HttpInterfaceConfig"];
            modbus?: components["schemas"]["ModbusInterfaceConfig"];
        };
        JsonValue: unknown;
        /** LineConfig */
        LineConfig: {
            /**
             * C Nf Per Km
             * @default 0
             */
            c_nf_per_km: number;
            /** Length Km */
            length_km: number;
            /**
             * Max I Ka
             * @default 1
             */
            max_i_ka: number;
            /** R Ohm Per Km */
            r_ohm_per_km: number;
            /** X Ohm Per Km */
            x_ohm_per_km: number;
        };
        /** LoadAssetResponse */
        LoadAssetResponse: {
            config: components["schemas"]["LoadConfig"];
            measurement: components["schemas"]["LoadMeasurement"] | null;
        };
        /** LoadConfig */
        LoadConfig: {
            /** @description Breaker feeding the load (on its transformer's HV side, if it has one). */
            breaker?: components["schemas"]["BreakerConfig"];
            /**
             * Bus
             * @description "poi" or a collector id.
             * @default poi
             */
            bus: string;
            /** Id */
            id: string;
            /**
             * Modbus Slot
             * @description The device's 100-register block in its Modbus group (address = group base + 100 x slot). Fixed once assigned, so removing or reordering assets never moves another device. Omitted: the lowest free slot, written into the stored site.
             */
            modbus_slot?: number | null;
            /** Name */
            name?: string | null;
            noise?: components["schemas"]["NoiseConfig"] | null;
            profile: components["schemas"]["ProfileRef"];
            /** @description Optional transformer; its LV side feeds the load. */
            transformer?: components["schemas"]["TransformerConfig"] | null;
        };
        /**
         * LoadMeasurement
         * @description Load convention: P > 0 consuming.
         */
        LoadMeasurement: {
            /** Alarm Flag Names */
            alarm_flag_names: string[];
            /** Alarm Flags */
            alarm_flags: number;
            /**
             * Breaker State
             * @description Its breaker: 0 OPEN, 1 CLOSED.
             * @default 1
             */
            breaker_state: number;
            /**
             * Breaker State Name
             * @default CLOSED
             */
            breaker_state_name: string;
            energy?: components["schemas"]["EnergyTotals"];
            /**
             * Energy Consumed Kwh
             * @default 0
             */
            energy_consumed_kwh: number;
            /** Id */
            id: string;
            /** P Kw */
            p_kw: number;
            /** Pf */
            pf: number;
            /** Q Kvar */
            q_kvar: number;
            /** S Kva */
            s_kva: number;
            /** Supply State */
            supply_state: number;
            /** Supply State Name */
            supply_state_name: string;
            /** V Pu */
            v_pu: number;
        };
        /**
         * MeterConfig
         * @description A feeder meter on the HV side of an asset's transformer (between the MV bus and the
         *     transformer), so it reads P/Q after the transformer losses. Positive = toward the MV bus.
         */
        MeterConfig: {
            /** Id */
            id: string;
            /**
             * Modbus Slot
             * @description The device's 100-register block in its Modbus group (address = group base + 100 x slot). Fixed once assigned, so removing or reordering assets never moves another device. Omitted: the lowest free slot, written into the stored site. Slot 0 is the POI meter's.
             */
            modbus_slot?: number | null;
            /** Name */
            name?: string | null;
            /**
             * Transformer
             * @description The BESS, PV or load (with a transformer) whose transformer is metered.
             */
            transformer: string;
        };
        /**
         * MeterMeasurement
         * @description A feeder meter on the HV side of an asset's transformer. Positive P/Q = toward the MV
         *     bus (after the transformer losses).
         */
        MeterMeasurement: {
            energy?: components["schemas"]["EnergyTotals"];
            /**
             * Energy Export Kwh
             * @description Energy toward the MV bus.
             * @default 0
             */
            energy_export_kwh: number;
            /**
             * Energy Import Kwh
             * @default 0
             */
            energy_import_kwh: number;
            /**
             * I A
             * @description Current on the transformer's HV side.
             */
            i_a: number;
            /** Id */
            id: string;
            /** Meter State */
            meter_state: number;
            /** Meter State Name */
            meter_state_name: string;
            /** P Kw */
            p_kw: number;
            /**
             * Pf
             * @description |P|/S signed with Q (positive = vars toward the MV bus).
             */
            pf: number;
            /** Q Kvar */
            q_kvar: number;
            /** S Kva */
            s_kva: number;
            /**
             * Transformer
             * @description The asset whose transformer is metered.
             */
            transformer: string;
            /**
             * V Kv
             * @description MV bus voltage, line-to-line.
             */
            v_kv: number;
            /** V Pu */
            v_pu: number;
        };
        /** ModbusDevice */
        ModbusDevice: {
            /** Asset Id */
            asset_id: string;
            /** Base */
            base: number;
            kind: components["schemas"]["DeviceKind"];
            /** Registers */
            registers: components["schemas"]["ModbusRegister"][];
        };
        /** ModbusGroupLayout */
        ModbusGroupLayout: {
            /**
             * Base
             * @description The group's first register address.
             */
            base: number;
            /**
             * First Slot
             * @description The lowest slot a device of this group may take.
             */
            first_slot: number;
            /**
             * Slots
             * @description Slots in the group: 0 to slots - 1 (from first_slot).
             */
            slots: number;
        };
        /**
         * ModbusInterfaceConfig
         * @description The Modbus TCP server: one read-only aggregator laid out by the PAE point standard (see
         *     GET /api/modbus/registers). Started or stopped when the site is activated or saved.
         */
        ModbusInterfaceConfig: {
            /**
             * Enabled
             * @default false
             */
            enabled: boolean;
        };
        /**
         * ModbusLayout
         * @description Where a BESS, PV, load or feeder meter sits on Modbus: group base + slot ×
         *     registers_per_device.
         */
        ModbusLayout: {
            bess: components["schemas"]["ModbusGroupLayout"];
            loads: components["schemas"]["ModbusGroupLayout"];
            /** @description Feeder meters (the POI meter holds slot 0). */
            meters: components["schemas"]["ModbusGroupLayout"];
            pv: components["schemas"]["ModbusGroupLayout"];
            /** Registers Per Device */
            registers_per_device: number;
        };
        /** ModbusRegister */
        ModbusRegister: {
            /**
             * Address
             * @description Zero-based register address (holding and input alike).
             */
            address: number;
            /** Data Type */
            data_type: string;
            /**
             * Point
             * @description Point name from the PAE point standard.
             */
            point: string;
            powerflow_server: components["schemas"]["ServerSupport"];
            /**
             * Scale
             * @description Engineering value = raw × scale.
             */
            scale: number;
            /** Unit */
            unit: string;
        };
        /**
         * ModbusRegistersResponse
         * @description The Modbus server's register layout for the active site.
         */
        ModbusRegistersResponse: {
            /** Devices */
            devices: components["schemas"]["ModbusDevice"][];
            /**
             * Enabled
             * @description Whether the active site enables interfaces.modbus.
             */
            enabled: boolean;
            /**
             * Error
             * @description Why it failed to start, if it did.
             */
            error: string | null;
            /**
             * Port
             * @description The port the server listens on (inside the container).
             */
            port: number;
            /**
             * Running
             * @description Whether the Modbus server is actually serving now.
             */
            running: boolean;
            /** Unit Id */
            unit_id: number;
        };
        /** NoiseConfig */
        NoiseConfig: {
            /**
             * P Std Pct
             * @default 0
             */
            p_std_pct: number;
            /**
             * Q Std Pct
             * @default 0
             */
            q_std_pct: number;
        };
        /** PlannedEvent */
        PlannedEvent: {
            /** Scenario */
            scenario: string;
            /**
             * Sim Time
             * Format: date-time
             */
            sim_time: string;
            /**
             * Step
             * @description The engine step it starts at (its step 1).
             */
            step: number;
        };
        /** PoiConfig */
        PoiConfig: {
            /** @description The POI breaker. Open = the whole site is de-energised (no islanding). */
            breaker?: components["schemas"]["BreakerConfig"];
            /** @description Optional POI line/cable between the POI and the grid. */
            line?: components["schemas"]["LineConfig"] | null;
        };
        /**
         * PoiMeasurement
         * @description The POI meter. Positive P/Q = export to the utility.
         */
        PoiMeasurement: {
            /** Alarm Flag Names */
            alarm_flag_names: string[];
            /** Alarm Flags */
            alarm_flags: number;
            /** Angle Deg */
            angle_deg: number;
            /**
             * Breaker State
             * @description The POI breaker: 0 OPEN, 1 CLOSED.
             * @default 1
             */
            breaker_state: number;
            /**
             * Breaker State Name
             * @default CLOSED
             */
            breaker_state_name: string;
            energy?: components["schemas"]["EnergyTotals"];
            /**
             * Energy Export Kwh
             * @default 0
             */
            energy_export_kwh: number;
            /**
             * Energy Import Kwh
             * @default 0
             */
            energy_import_kwh: number;
            /**
             * Hz
             * @description Grid frequency (0 while de-energised).
             * @default 0
             */
            hz: number;
            /** I A */
            i_a: number;
            /** Meter State */
            meter_state: number;
            /** Meter State Name */
            meter_state_name: string;
            /** P Kw */
            p_kw: number;
            /**
             * P Loss Total Kw
             * @description Site losses: transformers + collector feeders.
             */
            p_loss_total_kw: number;
            /**
             * Pf
             * @description |P|/S signed with Q (positive = exporting vars).
             */
            pf: number;
            /** Q Kvar */
            q_kvar: number;
            /** Q Loss Total Kvar */
            q_loss_total_kvar: number;
            /** S Kva */
            s_kva: number;
            /** V Kv */
            v_kv: number;
            /** V Pu */
            v_pu: number;
        };
        /** PoiResponse */
        PoiResponse: {
            /** Converged */
            converged: boolean;
            poi: components["schemas"]["PoiMeasurement"];
            /**
             * Sim Time
             * Format: date-time
             */
            sim_time: string;
            /** Step Id */
            step_id: number;
        };
        /** PointDef */
        PointDef: {
            access: components["schemas"]["Access"];
            /** Bit Flags */
            bit_flags?: {
                [key: string]: string;
            } | null;
            data_type: components["schemas"]["DataType"];
            /** Description */
            description: string;
            /** Enum Values */
            enum_values?: {
                [key: string]: string;
            } | null;
            /** Name */
            name: string;
            /** Scale Hint */
            scale_hint?: number | null;
            source: components["schemas"]["PointSource"];
            /** Unit */
            unit: string;
        };
        /** PointReading */
        PointReading: {
            /** Data Type */
            data_type: string;
            /** Label */
            label: string;
            /**
             * Point
             * @description Standard point name (SunSpec where one exists).
             */
            point: string;
            /** @description yes / calc: simulated; no: not served (null). */
            served: components["schemas"]["ServerSupport"];
            /**
             * Text
             * @description Enum: the code's label. Bitfield: the set bits' labels.
             */
            text?: string | null;
            /**
             * Unit
             * @description SI unit, no prefix (W, var, V, A, Hz, Wh, %, ...).
             */
            unit: string;
            /**
             * Value
             * @description Engineering value; null when not served.
             */
            value: number | null;
        };
        /**
         * PointSource
         * @description Where a point's value comes from.
         * @enum {string}
         */
        PointSource: "measurement" | "setpoint" | "nameplate" | "simulation";
        /** PointValueResponse */
        PointValueResponse: {
            /** Name */
            name: string;
            /** Unit */
            unit: string;
            /** Value */
            value: number;
        };
        /** PointsResponse */
        PointsResponse: {
            /**
             * Names
             * @description Every point name for the current site config.
             */
            names: string[];
            /**
             * Naming
             * @default <asset_type>.<asset_id>.<point>
             */
            naming: string;
            /** Point Lists */
            point_lists: {
                [key: string]: components["schemas"]["PointDef"][];
            };
        };
        /**
         * Priority
         * @description Which of P and Q is kept when a setpoint exceeds the apparent power rating.
         * @enum {string}
         */
        Priority: "p" | "q";
        /**
         * ProfileFolder
         * @enum {string}
         */
        ProfileFolder: "load" | "pv";
        /** ProfileRef */
        ProfileRef: {
            /**
             * Loop
             * @description Repeat the profile; else hold the ends.
             * @default true
             */
            loop: boolean;
            /**
             * Scale
             * @description Multiplies every profile value.
             * @default 1
             */
            scale: number;
            /**
             * Scenario
             * @description Profile scenario: a CSV in profiles/<load|pv>/<scenario>.csv.
             */
            scenario: string;
        };
        /** ProfileSaveResult */
        ProfileSaveResult: {
            /** Columns */
            columns: string[];
            /**
             * End
             * Format: date-time
             */
            end: string;
            folder: components["schemas"]["ProfileFolder"];
            /**
             * Reloaded Assets
             * @description Active-site assets now using the new data.
             */
            reloaded_assets: string[];
            /** Rows */
            rows: number;
            /** Scenario */
            scenario: string;
            /**
             * Start
             * Format: date-time
             */
            start: string;
        };
        /** ProfileScenarios */
        ProfileScenarios: {
            /** Load */
            load: string[];
            /** Pv */
            pv: string[];
        };
        /** PvAssetResponse */
        PvAssetResponse: {
            config: components["schemas"]["PvConfig"];
            measurement: components["schemas"]["PvMeasurement"] | null;
            setpoint: components["schemas"]["PvSetpointState"];
        };
        /** PvAvailabilityConfig */
        PvAvailabilityConfig: {
            /**
             * Loop
             * @description Repeat the profile; else hold the ends.
             * @default true
             */
            loop: boolean;
            /**
             * Scale
             * @description Multiplies every profile value.
             * @default 1
             */
            scale: number;
            /**
             * Scenario
             * @description Profile scenario: a CSV in profiles/<load|pv>/<scenario>.csv.
             */
            scenario: string;
            /** @default ac_kw */
            source: components["schemas"]["PvAvailabilitySource"];
        };
        /**
         * PvAvailabilitySource
         * @enum {string}
         */
        PvAvailabilitySource: "ac_kw" | "irradiance";
        /** PvConfig */
        PvConfig: {
            availability: components["schemas"]["PvAvailabilityConfig"];
            /** @description Breaker on the HV side of the step-up transformer. */
            breaker?: components["schemas"]["BreakerConfig"];
            /**
             * Collector
             * @default mv1
             */
            collector: string;
            /** Dc Kwp */
            dc_kwp: number;
            /** Id */
            id: string;
            inverter: components["schemas"]["PvInverterConfig"];
            /**
             * Loss Factor
             * @description Fraction lost before AC.
             * @default 0
             */
            loss_factor: number;
            /**
             * Modbus Slot
             * @description The device's 100-register block in its Modbus group (address = group base + 100 x slot). Fixed once assigned, so removing or reordering assets never moves another device. Omitted: the lowest free slot, written into the stored site.
             */
            modbus_slot?: number | null;
            /** Name */
            name?: string | null;
            transformer: components["schemas"]["TransformerConfig"];
        };
        /** PvInverterConfig */
        PvInverterConfig: {
            /** P Max Kw */
            p_max_kw: number;
            /** @default p */
            priority: components["schemas"]["Priority"];
            /** S Rated Kva */
            s_rated_kva: number;
            /**
             * V Lv Kv
             * @default 0.69
             */
            v_lv_kv: number;
        };
        /** PvMeasurement */
        PvMeasurement: {
            /** Alarm Flag Names */
            alarm_flag_names: string[];
            /** Alarm Flags */
            alarm_flags: number;
            /**
             * Breaker State
             * @description Its breaker: 0 OPEN, 1 CLOSED.
             * @default 1
             */
            breaker_state: number;
            /**
             * Breaker State Name
             * @default CLOSED
             */
            breaker_state_name: string;
            /** Curtailment Kw */
            curtailment_kw: number;
            energy?: components["schemas"]["EnergyTotals"];
            /**
             * Energy Produced Kwh
             * @default 0
             */
            energy_produced_kwh: number;
            /**
             * Energy Produced Today Kwh
             * @default 0
             */
            energy_produced_today_kwh: number;
            /**
             * Fault Causes
             * @description Injected causes whose bits are set (active and latched), in catalog order.
             */
            fault_causes?: components["schemas"]["FaultCause"][];
            /** Id */
            id: string;
            /** Inverter State */
            inverter_state: number;
            /** Inverter State Name */
            inverter_state_name: string;
            /** Irradiance Wm2 */
            irradiance_wm2: number;
            /** Limit Flag Names */
            limit_flag_names: string[];
            /** Limit Flags */
            limit_flags: number;
            /** P Available Kw */
            p_available_kw: number;
            /** P Kw */
            p_kw: number;
            /** P Limit Active Kw */
            p_limit_active_kw: number;
            /** Pf */
            pf: number;
            /** Q Kvar */
            q_kvar: number;
            /** S Kva */
            s_kva: number;
            /** Status */
            status: number;
            /** Status Name */
            status_name: string;
            /** V Lv Kv */
            v_lv_kv: number;
            /** V Lv Pu */
            v_lv_pu: number;
        };
        /**
         * PvSetpointRequest
         * @description A partial PV setpoint: at most one of p_limit_kw / p_limit_pct and one of q_kvar / pf.
         *     Omitted fields keep their current value.
         */
        PvSetpointRequest: {
            /**
             * Alarm Reset
             * @description true: alarm reset (AlmRst = 1), clears latched faults.
             */
            alarm_reset?: boolean | null;
            /**
             * P Limit Kw
             * @description Curtailment limit (kW).
             */
            p_limit_kw?: number | null;
            /**
             * P Limit Pct
             * @description Curtailment limit (% of p_max_kw).
             */
            p_limit_pct?: number | null;
            /**
             * Pf
             * @description Power factor; + injecting vars, − absorbing; |pf| ≥ 0.8. Selects PF mode.
             */
            pf?: number | null;
            /**
             * Q Kvar
             * @description Q setpoint; selects Q mode.
             */
            q_kvar?: number | null;
        };
        /** PvSetpointState */
        PvSetpointState: {
            /** P Limit Kw */
            p_limit_kw: number;
            /** P Limit Pct */
            p_limit_pct: number;
            /** Pf */
            pf: number;
            /** Q Kvar */
            q_kvar: number;
            /**
             * Q Mode
             * @description "q" or "pf".
             */
            q_mode: string;
        };
        /** RandomEventsReport */
        RandomEventsReport: {
            /** Enabled */
            enabled: boolean;
            /** Events Per Day */
            events_per_day: number | null;
            /**
             * Scenarios
             * @description The scenarios drawn from.
             */
            scenarios: string[];
            /**
             * Skipped
             * @description Events skipped: their scenario was still running.
             */
            skipped: number;
            /**
             * Started
             * @description Events started since random events were turned on.
             */
            started: number;
            /**
             * Upcoming
             * @description Planned for the current sim day, in order.
             */
            upcoming: components["schemas"]["PlannedEvent"][];
        };
        /** RandomEventsRequest */
        RandomEventsRequest: {
            /** Enabled */
            enabled: boolean;
            /**
             * Events Per Day
             * @default 3
             */
            events_per_day: number;
            /**
             * Scenarios
             * @description Draw from these event scenarios of the active site; null = every valid one.
             */
            scenarios?: string[] | null;
        };
        /** RunPreset */
        RunPreset: {
            /** @description % of the charge rating. */
            charge_pct: components["schemas"]["Span"];
            /** Description */
            description: string;
            /** @description % of the discharge rating. */
            discharge_pct: components["schemas"]["Span"];
            /** @description The SOC each BESS jumps to. */
            initial_soc_pct: components["schemas"]["Span"];
            /** Label */
            label: string;
            /** Name */
            name: string;
            /** @description Power noise std, % of the target. */
            p_noise_std_pct: components["schemas"]["Span"];
            /** @description null: no extra ramp limit. */
            ramp_kw_per_s?: components["schemas"]["Span"] | null;
            /** @description Rest at each edge, sim s. */
            rest_s: components["schemas"]["Span"];
            round_trip_efficiency_pct: components["schemas"]["Span"];
            /** @description Window high edge (its min above soc_low_pct's max). */
            soc_high_pct: components["schemas"]["Span"];
            /** @description Window low edge. */
            soc_low_pct: components["schemas"]["Span"];
        };
        /** RunPresetRequest */
        RunPresetRequest: {
            /**
             * Name
             * @description The preset to apply now (fresh draws each time); null = manual (nothing changes, the run is left as it is).
             */
            name: string | null;
        };
        /** RunPresetStatus */
        RunPresetStatus: {
            /**
             * Name
             * @description The preset applied last; null = manual (none applied, or auto dispatch or a battery was changed by hand since).
             */
            name: string | null;
        };
        /**
         * RunState
         * @enum {string}
         */
        RunState: "stopped" | "running" | "paused" | "scheduled";
        /** ScenarioEvent */
        ScenarioEvent: {
            /** At */
            at: components["schemas"]["StepTrigger"] | components["schemas"]["TimeTrigger"];
            /** Change */
            change: components["schemas"]["BreakerChange"] | components["schemas"]["AssetFaultChange"] | components["schemas"]["AlarmResetChange"] | components["schemas"]["CommLossChange"] | components["schemas"]["GridVoltageChange"] | components["schemas"]["GridFrequencyChange"];
            /** Label */
            label?: string | null;
        };
        /** ScenarioStatus */
        ScenarioStatus: {
            /**
             * Current Step
             * @description The scenario's own step now (counted like its triggers and expected points); null while scheduled.
             */
            current_step: number | null;
            /** Finished */
            finished: boolean;
            /** Fired */
            fired: number;
            /**
             * Length
             * @description The scenario step of its last event.
             */
            length: number;
            /**
             * Missed
             * @description sim_time events already in the past at start.
             */
            missed: number;
            /** Name */
            name: string;
            /**
             * Next Step
             * @description The engine step the next event fires before.
             */
            next_step: number | null;
            /**
             * Start Step
             * @description The engine step that is the scenario's step 1.
             */
            start_step: number;
            /**
             * Started Step
             * @description The engine step just before the scenario's step 1.
             */
            started_step: number;
            /**
             * State
             * @description scheduled: its step 1 is still ahead; playing: events pending; finished.
             * @enum {string}
             */
            state: "scheduled" | "playing" | "finished";
            /**
             * Total
             * @description Events in the scenario.
             */
            total: number;
        };
        /**
         * ServerSupport
         * @description The `powerflow_server` column: can the powerflow Modbus server fill this point?
         * @enum {string}
         */
        ServerSupport: "yes" | "calc" | "no";
        /** SetpointResult */
        SetpointResult: {
            /** Accepted */
            accepted: components["schemas"]["BessSetpointState"] | components["schemas"]["PvSetpointState"];
            /**
             * Alarms Reset
             * @description alarm_reset: the latched faults it cleared.
             */
            alarms_reset?: components["schemas"]["FaultCause"][] | null;
            /** Asset Id */
            asset_id: string;
            /** Asset Type */
            asset_type: string;
            /** Clamped */
            clamped: boolean;
            /**
             * Flags
             * @description Static limits that clamped the request.
             */
            flags: string[];
            /** Requested */
            requested: {
                [key: string]: boolean | number | string | null;
            };
        };
        /**
         * Severity
         * @enum {string}
         */
        Severity: "fault" | "warning";
        /** SimulationConfig */
        SimulationConfig: {
            /**
             * Autostart
             * @description Start the real-time loop at startup.
             * @default true
             */
            autostart: boolean;
            /**
             * History Size
             * @description Snapshots kept in the history buffer.
             * @default 3600
             */
            history_size: number;
            /**
             * Seed
             * @description Seed for the load noise.
             * @default 0
             */
            seed: number;
            /**
             * Speed
             * @description Sim seconds per wall-clock second (e.g. 10 = ten times faster than real time). Each step still covers step_s of sim time. Changeable at runtime (PUT /sim/speed).
             * @default 1
             */
            speed: number;
            /**
             * Start Step
             * @description The step a fresh run (or reset) starts from: the first step computed is start_step + 1, at sim time start_time + (start_step + 1)·step_s.
             * @default 0
             */
            start_step: number;
            /**
             * Start Time
             * @description Sim clock origin: a timezone-aware ISO 8601 time, or "now" (the wall clock when the run starts fresh or is reset, to the second). Sim time then advances at `speed` × wall-clock.
             * @default 2026-01-01T00:00:00Z
             */
            start_time: string | "now";
            /**
             * Step S
             * @description Simulation step (s).
             * @default 1
             */
            step_s: number;
            /**
             * Test Mode
             * @description Enables POST /sim/step (manual stepping, tests only).
             * @default false
             */
            test_mode: boolean;
        };
        /**
         * SiteCategory
         * @enum {string}
         */
        SiteCategory: "default" | "custom";
        /**
         * SiteConfig
         * @description A grid-connected site: the utility feeder, the POI, MV collectors and N BESS/PV/loads.
         */
        SiteConfig: {
            /** Bess */
            bess?: components["schemas"]["BessConfig"][];
            /** Collectors */
            collectors?: components["schemas"]["CollectorConfig"][];
            grid?: components["schemas"]["GridConfig"];
            interfaces?: components["schemas"]["InterfacesConfig"];
            /** Loads */
            loads?: components["schemas"]["LoadConfig"][];
            /** Meters */
            meters?: components["schemas"]["MeterConfig"][];
            poi?: components["schemas"]["PoiConfig"];
            /** Pv */
            pv?: components["schemas"]["PvConfig"][];
            /**
             * Schema Version
             * @default 1
             * @constant
             */
            schema_version: 1;
            simulation?: components["schemas"]["SimulationConfig"];
            site?: components["schemas"]["SiteInfo"];
        };
        /** SiteDuplicateRequest */
        SiteDuplicateRequest: {
            /**
             * Name
             * @description The new site's name.
             */
            name: string;
        };
        /** SiteEditCheck */
        SiteEditCheck: {
            /**
             * Stale Event Scenarios
             * @description The site's event scenarios that fit it as stored but not as edited (e.g. they fault a removed BESS). Saving still works; they are listed as invalid until they are fixed or the asset comes back.
             */
            stale_event_scenarios: components["schemas"]["StaleEventScenario"][];
        };
        /** SiteInfo */
        SiteInfo: {
            /**
             * Name
             * @default Site
             */
            name: string;
        };
        /** SiteList */
        SiteList: {
            /**
             * Active
             * @description The site the simulator is running now.
             */
            active: string;
            /** Sites */
            sites: components["schemas"]["StoredSite"][];
            /**
             * Stored Active
             * @description The database's active-site choice (loaded at startup). Differs from `active` only when the ACTIVE_SITE setting overrides it for this run.
             */
            stored_active: string | null;
        };
        /** Snapshot */
        Snapshot: {
            /** Bess */
            bess: components["schemas"]["BessMeasurement"][];
            /** Buses */
            buses: components["schemas"]["BusMeasurement"][];
            /** @description The injected conditions at this step (true state: comm loss freezes the measurements above, not this). */
            conditions?: components["schemas"]["ActiveConditions"] | null;
            /**
             * Converged
             * @description False: the power flow failed this step and the values are the last good ones.
             */
            converged: boolean;
            /** Loads */
            loads: components["schemas"]["LoadMeasurement"][];
            /**
             * Meters
             * @description Feeder meters, in config order.
             */
            meters: components["schemas"]["MeterMeasurement"][];
            poi: components["schemas"]["PoiMeasurement"];
            /** Pv */
            pv: components["schemas"]["PvMeasurement"][];
            /**
             * Sim Time
             * Format: date-time
             */
            sim_time: string;
            /**
             * Step Id
             * @description Sim tick number; increases by 1 per step (gaps = skipped).
             */
            step_id: number;
            /** Transformers */
            transformers: components["schemas"]["TransformerMeasurement"][];
        };
        /**
         * Span
         * @description A range to draw from, uniformly; min = max for a fixed value.
         */
        Span: {
            /** Max */
            max: number;
            /** Min */
            min: number;
        };
        /** SpeedRequest */
        SpeedRequest: {
            /**
             * Speed
             * @description Sim seconds per wall-clock second.
             */
            speed: number;
        };
        /** StaleEventScenario */
        StaleEventScenario: {
            category: components["schemas"]["EventScenarioCategory"];
            /** Name */
            name: string;
            /**
             * Problems
             * @description What no longer fits the edited site.
             */
            problems: string[];
        };
        /** StartRequest */
        StartRequest: {
            /**
             * At
             * @description Start at this wall-clock time (state SCHEDULED until then); omitted or past = now.
             */
            at?: string | null;
        };
        /** StartScenarioRequest */
        StartScenarioRequest: {
            /**
             * At Step
             * @description The engine step that is the scenario's step 1 (after the current step); null = the next step.
             */
            at_step?: number | null;
            /** Name */
            name: string;
        };
        /** StepTrigger */
        StepTrigger: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "step";
            /**
             * Step
             * @description Fires before the Nth step after the scenario starts.
             */
            step: number;
        };
        /** StopScenarioRequest */
        StopScenarioRequest: {
            /**
             * Name
             * @description The run to stop; null = every run.
             */
            name?: string | null;
        };
        /** StoredSite */
        StoredSite: {
            /** @description `default` sites ship with powerflow and can't be deleted (they can be edited); every site created through the API is `custom`. */
            category: components["schemas"]["SiteCategory"];
            /** Name */
            name: string;
        };
        /** TimeTrigger */
        TimeTrigger: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "sim_time";
            /**
             * Sim Time
             * Format: date-time
             * @description Fires before the first step at or after it.
             */
            sim_time: string;
        };
        /** TransformerConfig */
        TransformerConfig: {
            /**
             * I0 Pct
             * @description No-load current (%).
             * @default 0
             */
            i0_pct: number;
            /**
             * No Load Loss Kw
             * @default 0
             */
            no_load_loss_kw: number;
            /** S Rated Kva */
            s_rated_kva: number;
            /** Vn Hv Kv */
            vn_hv_kv: number;
            /** Vn Lv Kv */
            vn_lv_kv: number;
            /**
             * X R
             * @default 7
             */
            x_r: number;
            /**
             * Z Pct
             * @description Short-circuit impedance (%Z).
             */
            z_pct: number;
        };
        /**
         * TransformerMeasurement
         * @description Positive P/Q = flowing toward the grid (LV → HV).
         */
        TransformerMeasurement: {
            /** Loading Pct */
            loading_pct: number;
            /** Name */
            name: string;
            /**
             * P Hv Kw
             * @description P leaving at the HV terminal.
             */
            p_hv_kw: number;
            /** P Loss Kw */
            p_loss_kw: number;
            /**
             * P Lv Kw
             * @description P entering at the LV terminal.
             */
            p_lv_kw: number;
            /** Q Hv Kvar */
            q_hv_kvar: number;
            /** Q Loss Kvar */
            q_loss_kvar: number;
            /** Q Lv Kvar */
            q_lv_kvar: number;
        };
        /** ValidationError */
        ValidationError: {
            /** Context */
            ctx?: Record<string, never>;
            /** Input */
            input?: unknown;
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
        };
        /** VersionResponse */
        VersionResponse: {
            /** Api Version */
            api_version: string;
            /** Pandapower Version */
            pandapower_version: string;
            /** Python Version */
            python_version: string;
            /** Service */
            service: string;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    list_assets_api_assets_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AssetsResponse"];
                };
            };
        };
    };
    get_bess_api_assets_bess__asset_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                asset_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BessAssetResponse"];
                };
            };
            /** @description Unknown asset or point. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    put_bess_battery_api_assets_bess__asset_id__battery_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                asset_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BessBatteryRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BessBatteryState"];
                };
            };
            /** @description Unknown asset or point. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    put_bess_setpoint_api_assets_bess__asset_id__setpoint_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                asset_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BessSetpointRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SetpointResult"];
                };
            };
            /** @description Unknown asset or point. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_load_api_assets_load__asset_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                asset_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LoadAssetResponse"];
                };
            };
            /** @description Unknown asset or point. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_pv_api_assets_pv__asset_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                asset_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PvAssetResponse"];
                };
            };
            /** @description Unknown asset or point. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    put_pv_setpoint_api_assets_pv__asset_id__setpoint_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                asset_id: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PvSetpointRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SetpointResult"];
                };
            };
            /** @description Unknown asset or point. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    get_config_api_config_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteConfig"];
                };
            };
        };
    };
    list_devices_api_devices_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DevicesSnapshot"];
                };
            };
            /** @description No such device or point. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No step has run yet. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_device_api_devices__kind___asset_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                kind: components["schemas"]["DeviceKind"];
                asset_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DevicesSnapshot"];
                };
            };
            /** @description No such device or point. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No step has run yet. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    device_history_api_devices__kind___asset_id__history_get: {
        parameters: {
            query: {
                points: string[];
                from?: string | null;
                to?: string | null;
            };
            header?: never;
            path: {
                kind: components["schemas"]["DeviceKind"];
                asset_id: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeviceHistory"];
                };
            };
            /** @description No such device or point. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description No step has run yet. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    health_api_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
        };
    };
    history_api_measurements_history_get: {
        parameters: {
            query?: {
                /** @description Sim time ≥ from. */
                from?: string | null;
                /** @description Sim time ≤ to. */
                to?: string | null;
                /** @description Comma-separated measurement point names (e.g. `poi.meter.p_kw,bess.bess1.soc_pct`). Default: every measurement point. */
                fields?: string | null;
                format?: components["schemas"]["HistoryFormat"];
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HistoryResponse"];
                    "text/csv": string;
                };
            };
            /** @description Unknown field. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Field is not a measurement point. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    latest_api_measurements_latest_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Snapshot"];
                };
            };
            /** @description No step has run yet. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    poi_api_measurements_poi_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PoiResponse"];
                };
            };
            /** @description No step has run yet. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    modbus_registers_api_modbus_registers_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ModbusRegistersResponse"];
                };
            };
        };
    };
    list_points_api_points_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PointsResponse"];
                };
            };
        };
    };
    read_point_api_points__name__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PointValueResponse"];
                };
            };
            /** @description Unknown asset or point. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    list_profiles_api_profiles_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ProfileScenarios"];
                };
            };
        };
    };
    get_profile_api_profiles__folder___scenario__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                folder: components["schemas"]["ProfileFolder"];
                scenario: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/csv": string;
                };
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    put_profile_api_profiles__folder___scenario__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                folder: components["schemas"]["ProfileFolder"];
                scenario: string;
            };
            cookie?: never;
        };
        /** @description Load: timestamp,p_kw,q_kvar (or timestamp,p_kw,pf). PV: timestamp and p_kw (ac_kw source) and/or ghi_wm2 (irradiance source). Timestamps ISO 8601. */
        requestBody: {
            content: {
                "text/csv": string;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ProfileSaveResult"];
                };
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_profile_api_profiles__folder___scenario__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                folder: components["schemas"]["ProfileFolder"];
                scenario: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_schemas_api_schemas_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": string[];
                };
            };
        };
    };
    get_schema_api_schemas__name__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": {
                        [key: string]: components["schemas"]["JsonValue"];
                    };
                };
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_auto_dispatch_api_sim_auto_dispatch_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AutoDispatchReport"];
                };
            };
        };
    };
    put_auto_dispatch_api_sim_auto_dispatch_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AutoDispatchRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AutoDispatchReport"];
                };
            };
            /** @description An override names no BESS of the active site. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid settings, e.g. an SOC window outside a battery's band. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_conditions_api_sim_conditions_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConditionsReport"];
                };
            };
        };
    };
    apply_condition_api_sim_conditions_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BreakerChange"] | components["schemas"]["AssetFaultChange"] | components["schemas"]["AlarmResetChange"] | components["schemas"]["CommLossChange"] | components["schemas"]["GridVoltageChange"] | components["schemas"]["GridFrequencyChange"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConditionsReport"];
                };
            };
            /** @description No such asset, meter, breaker or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description That event scenario is already scheduled or playing. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The change doesn't apply to this site. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    clear_conditions_api_sim_conditions_clear_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConditionsReport"];
                };
            };
        };
    };
    start_scenario_api_sim_event_scenario_start_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StartScenarioRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConditionsReport"];
                };
            };
            /** @description No such asset, meter, breaker or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description That event scenario is already scheduled or playing. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The change doesn't apply to this site. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    stop_scenario_api_sim_event_scenario_stop_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["StopScenarioRequest"] | null;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ConditionsReport"];
                };
            };
            /** @description No such asset, meter, breaker or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description That event scenario is already scheduled or playing. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description The change doesn't apply to this site. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_fault_causes_api_sim_fault_causes_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["FaultCauseInfo"][];
                };
            };
        };
    };
    pause_api_sim_pause_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngineStatus"];
                };
            };
            /** @description Not allowed in the current state. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_random_events_api_sim_random_events_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RandomEventsReport"];
                };
            };
        };
    };
    put_random_events_api_sim_random_events_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RandomEventsRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RandomEventsReport"];
                };
            };
            /** @description A named event scenario isn't on the site. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A named scenario doesn't fit the running site, or none is left to draw. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    reset_api_sim_reset_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngineStatus"];
                };
            };
        };
    };
    get_run_preset_api_sim_run_preset_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunPresetStatus"];
                };
            };
        };
    };
    put_run_preset_api_sim_run_preset_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["RunPresetRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunPresetStatus"];
                };
            };
            /** @description No such run preset. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Its SOC window doesn't fit a battery. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_run_presets_api_sim_run_presets_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["RunPreset"][];
                };
            };
        };
    };
    set_speed_api_sim_speed_put: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SpeedRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngineStatus"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    start_api_sim_start_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: {
            content: {
                "application/json": components["schemas"]["StartRequest"] | null;
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngineStatus"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    status_api_sim_status_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngineStatus"];
                };
            };
        };
    };
    step_api_sim_step_post: {
        parameters: {
            query?: {
                count?: number;
            };
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Snapshot"];
                };
            };
            /** @description Not allowed in the current state. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    stop_api_sim_stop_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EngineStatus"];
                };
            };
        };
    };
    list_sites_api_sites_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteList"];
                };
            };
        };
    };
    get_site_api_sites__name__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteConfig"];
                };
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    put_site_api_sites__name__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteConfig"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteConfig"];
                };
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_site_api_sites__name__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    activate_site_api_sites__name__activate_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteConfig"];
                };
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_asset_defaults_api_sites__name__asset_defaults_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AssetDefaults"];
                };
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    check_site_api_sites__name__check_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteConfig"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteEditCheck"];
                };
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_default_config_api_sites__name__default_config_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteConfig"];
                };
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    duplicate_site_api_sites__name__duplicate_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                name: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteDuplicateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteConfig"];
                };
            };
            /** @description No such site or scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Not allowed now (running, or in use). */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name or content. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    list_event_scenarios_api_sites__site__event_scenarios_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventScenarioSummary"][];
                };
            };
            /** @description No such site or event scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A built-in scenario is read-only. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name, or an event doesn't fit the site. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_event_scenario_api_sites__site__event_scenarios__name__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site: string;
                name: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventScenario"];
                };
            };
            /** @description No such site or event scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A built-in scenario is read-only. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name, or an event doesn't fit the site. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    put_event_scenario_api_sites__site__event_scenarios__name__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site: string;
                name: string;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["EventScenario"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EventScenario"];
                };
            };
            /** @description No such site or event scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A built-in scenario is read-only. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name, or an event doesn't fit the site. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    delete_event_scenario_api_sites__site__event_scenarios__name__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site: string;
                name: string;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            204: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description No such site or event scenario. */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description A built-in scenario is read-only. */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
            /** @description Invalid name, or an event doesn't fit the site. */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ErrorResponse"];
                };
            };
        };
    };
    get_version_api_version_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["VersionResponse"];
                };
            };
        };
    };
}
