// GENERATED from contracts/openapi/backend-ot.openapi.json by scripts/api-types.mjs.
// Do not edit: run `make api-types`. Import it as `@contracts/backend-ot`.

export interface paths {
    "/api/alarms/active-summary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Active alarms across the sites the caller can access, by severity
         * @description How many alarm events are active (raised, not cleared) right now: HIGH, MEDIUM and LOW totals
         *     over the sites the caller can access, plus those that have any. Cheap enough to poll for an
         *     app-wide indicator.
         */
        get: operations["get_active_summary_api_alarms_active_summary_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/alarms/site/{site_id}/definitions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List a site's alarms (user and profile) */
        get: operations["list_definitions_api_alarms_site__site_id__definitions_get"];
        put?: never;
        /**
         * Create a user alarm
         * @description A threshold (a point against a value or another point, or a bit test; with delay and
         *     deadband), a comms-stale check on a device, or a multi-point condition (ALL/ANY groups, with a
         *     delay). The points or device must be active on this site (400); the name is unique per site
         *     ignoring case (409); at most 20 alarms per site can be enabled (409). An enabled alarm is
         *     evaluated and shown in Active alarms.
         */
        post: operations["create_definition_api_alarms_site__site_id__definitions_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/alarms/site/{site_id}/definitions/{alarm_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update an alarm
         * @description Omitted fields keep their value. A profile alarm (defined in code) accepts only enabled,
         *     notify_mobile and notify_email (400 otherwise). Enabling more than 20 alarms on the site
         *     is 409. Disabling an alarm clears its active event. Changing a user alarm's rule (what it
         *     checks) clears its active event and restarts its delay; the new rule raises again on the next
         *     evaluation if it holds. Sending the same rule again changes nothing.
         */
        put: operations["update_definition_api_alarms_site__site_id__definitions__alarm_id__put"];
        post?: never;
        /**
         * Delete a user alarm
         * @description Permanently delete a user alarm and all its alarm events (its history). Returns the alarm as
         *     it was. Profile alarms can't be deleted (400); disable them instead.
         */
        delete: operations["delete_definition_api_alarms_site__site_id__definitions__alarm_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/alarms/site/{site_id}/events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Alarm events over a time range (history)
         * @description Events that overlap [start_time, end_time]: raised before the end and cleared after the
         *     start, or still active. Newest raise first. A reversed range is 400 (the time-range middleware).
         */
        get: operations["list_events_api_alarms_site__site_id__events_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/alarms/site/{site_id}/snapshot": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The alarms page for now: alarms, active and recent events, recent log
         * @description The site's alarms (user and profile), active events plus those cleared within 6 h, and the
         *     raise/clear log of those 6 h. `now` is server time, so durations don't depend on a browser clock.
         */
        get: operations["get_snapshot_api_alarms_site__site_id__snapshot_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/audit-events": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The audit log, newest first
         * @description Every change request that passed authentication. super_admin sees all of them; an admin
         *     only the events of the sites it can access (403 for another site's `site_id`); engineers
         *     and the service account none (403). Events are kept AUDIT_EVENTS_RETENTION_DAYS (30) days.
         */
        get: operations["list_audit_events_endpoint_api_audit_events_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/cloud-links/site/{site_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get a site's cloud link */
        get: operations["get_cloud_link_endpoint_api_cloud_links_site__site_id__get"];
        /**
         * Create or replace a site's cloud link
         * @description The cloud poller reads this site's aggregator at this address from its next poll.
         *     An 'allow_list' link needs allow_list_risk_accepted=true (422 otherwise).
         */
        put: operations["put_cloud_link_endpoint_api_cloud_links_site__site_id__put"];
        post?: never;
        /**
         * Delete a site's cloud link
         * @description The site goes back to the default aggregator. Returns the deleted link.
         */
        delete: operations["delete_cloud_link_endpoint_api_cloud_links_site__site_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/csv-exports/raw-register-map-csv": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Export Raw Register Map Csv
         * @description Export empty CSV file with register map column headers.
         *
         *     If type is 'modbus', exports an empty CSV file with the following columns:
         *     - register_address
         *     - register_name
         *     - size
         *     - data_type
         *     - scale_factor
         *     - unit
         *
         *     Args:
         *         type: Export type (must be 'modbus' for now)
         *
         *     Returns:
         *         Empty CSV file with column headers only
         */
        get: operations["export_raw_register_map_csv_api_csv_exports_raw_register_map_csv_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-point-readings/heatmap/site/{site_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Hourly averages of a measured point, by local day and hour
         * @description The average of every reading in each local hour of the window (hours without readings are
         *     left out), computed from all stored readings, not plot values. A point not on the site is 404;
         *     a status point (enum, bitfield, bool) or a point computed on read is 400.
         */
        get: operations["get_heatmap_readings_api_device_point_readings_heatmap_site__site_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-point-readings/histogram/site/{site_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * How measured points' readings spread over equal buckets
         * @description Each point's readings in the window counted per bucket (all points share the buckets),
         *     from all stored readings, not plot values; readings outside min..max are counted as below or
         *     above. A point not on the site is 404; a status point or one computed on read is 400.
         */
        get: operations["get_histogram_readings_api_device_point_readings_histogram_site__site_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-point-readings/site/{site_id}/device/{device_id}/latest": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Latest Readings
         * @description Get the latest reading for each requested device point, keyed by device_point_id.
         */
        get: operations["get_latest_readings_api_device_point_readings_site__site_id__device__device_id__latest_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-point-readings/timeseries/site/{site_id}/device/{device_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Timeseries Readings
         * @description Get time-series readings for each requested device point, keyed by device_point_id.
         *     Each entry contains point metadata and a timeseries array sorted newest-first —
         *     the most recent reading is always the first element, for any limit or time window.
         *
         *     Time window — pick one approach:
         *     - time_range: shorthand token (e.g. '1H', '1D', '1W') resolved relative to UTC now
         *     - start_time / end_time: ISO timestamps carrying a UTC offset
         *     - Neither: returns all stored readings up to limit
         *
         *     Timezones: readings are stored in UTC and returned in UTC by default. A timestamp
         *     without an offset is rejected rather than guessed — pass tz=<IANA zone> to read
         *     naive bounds as local wall-clock time and render the response in that zone.
         */
        get: operations["get_timeseries_readings_api_device_point_readings_timeseries_site__site_id__device__device_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/csv-template": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * An empty points CSV (the header row) to fill in and import
         * @description The columns of a device points CSV (NATIVE points only, so no Category), as on the device
         *     page's points table: Name, Poll Kind, Address and Data Type are required; Record, Size (the
         *     data type's), Unit, Scale, Byte Order, Word Order, Class, Severity and Enum / Bit Labels are
         *     optional.
         */
        get: operations["points_csv_template_api_device_points_csv_template_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/site/{site_id}/device/{device_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List a device's points
         * @description Get all registered points for a specific device.
         */
        get: operations["get_points_for_device_api_device_points_site__site_id__device__device_id__get"];
        put?: never;
        post?: never;
        /**
         * Soft- or hard-delete device points
         * @description Delete one or more device points. Returns the deleted points. Soft delete preserves readings; hard delete is permanent.
         *     Points the site profile owns (profile_point_key set) can't be deleted: 409.
         */
        delete: operations["delete_points_api_device_points_site__site_id__device__device_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/site/{site_id}/device/{device_id}/bulk": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Bulk create/update a device's points
         * @description Upsert multiple device points in one call.
         *     Points matched by name: existing names are updated, new names are created.
         *     Scan range recompute runs once at the end.
         *     record_enabled is changed on an existing point only when sent; turning it off is refused (409)
         *     while a standardized link, virtual point or user alarm reads the point.
         */
        put: operations["bulk_upsert_points_api_device_points_site__site_id__device__device_id__bulk_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/site/{site_id}/device/{device_id}/csv": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * A device's NATIVE points as CSV
         * @description The device's active NATIVE points, one row each, in the format the import reads.
         */
        get: operations["export_points_csv_route_api_device_points_site__site_id__device__device_id__csv_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/site/{site_id}/device/{device_id}/csv-import": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Import a device's NATIVE points from CSV (dry run by default)
         * @description Each row is a whole NATIVE point, matched by name: a new name creates a point, an existing
         *     one gets every field from the row (a blank optional cell clears it; a deleted point is
         *     restored). A dry run (the default) returns the plan and every problem of the file; with
         *     dry_run=false a file without problems is applied in one transaction (with delete_missing, the
         *     points not in the file go to the deleted points), and one with problems gets 400 and changes
         *     nothing. The format: GET /device-points/csv-template.
         */
        post: operations["import_points_csv_route_api_device_points_site__site_id__device__device_id__csv_import_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/site/{site_id}/device/{device_id}/deleted": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List a device's soft-deleted points
         * @description Get all soft-deleted points for a specific device, ordered by most recently deleted.
         */
        get: operations["get_deleted_points_for_device_api_device_points_site__site_id__device__device_id__deleted_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/site/{site_id}/device/{device_id}/scan-ranges": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Override and lock a device's scan ranges
         * @description Manually set scan ranges and lock them (auto-recompute disabled until reset).
         */
        put: operations["override_scan_ranges_api_device_points_site__site_id__device__device_id__scan_ranges_put"];
        post?: never;
        /**
         * Reset a device's scan ranges to auto-computed
         * @description Clear the scan ranges lock and recompute from current NATIVE points.
         */
        delete: operations["reset_scan_ranges_api_device_points_site__site_id__device__device_id__scan_ranges_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/site/{site_id}/device/{device_id}/virtual": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Create a virtual point
         * @description Create a VIRTUAL point computed on read from other points' stored readings (any device on the site):
         *     a condition (cases of ALL/ANY groups; the first match sets the state) or a calculation
         *     (sum/avg/min/max/difference/ratio × scale + offset). Inputs must be active, non-virtual
         *     points on this site; bit conditions need a bitfield input.
         */
        post: operations["create_virtual_point_for_device_api_device_points_site__site_id__device__device_id__virtual_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/site/{site_id}/device/{device_id}/virtual/{point_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update a virtual point
         * @description Update a VIRTUAL point's name, unit, class, severity or definition. Omitted fields are kept.
         *     A point the site profile owns (profile_point_key set) is changed in code only: 409.
         */
        put: operations["update_virtual_point_for_device_api_device_points_site__site_id__device__device_id__virtual__point_id__put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/site/{site_id}/device/{device_id}/{point_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Update a device point
         * @description Update a device point. Triggers scan range recompute unless locked.
         *     Turning record_enabled off is refused (409) while a standardized link, virtual point or user
         *     alarm reads the point.
         */
        put: operations["update_point_api_device_points_site__site_id__device__device_id___point_id__put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/site/{site_id}/device/{device_id}/{point_id}/link": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Link a standardized point to a real point
         * @description Make a STANDARDIZED point show the readings of an active NATIVE point on the same device:
         *     reads return the source's stored readings x scale_factor, in unit. Replaces any existing link.
         *     Between power units the scale must convert them (W -> kW: 0.001), else 400.
         */
        put: operations["link_standardized_point_api_device_points_site__site_id__device__device_id___point_id__link_put"];
        post?: never;
        /**
         * Unlink a standardized point
         * @description Unlink a STANDARDIZED point: it is an empty placeholder again (no source, unit or scale).
         */
        delete: operations["unlink_standardized_point_api_device_points_site__site_id__device__device_id___point_id__link_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/device-points/site/{site_id}/device/{device_id}/{point_id}/restore": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Restore a soft-deleted device point
         * @description Restore a soft-deleted device point. Triggers scan range recompute.
         */
        post: operations["restore_point_api_device_points_site__site_id__device__device_id___point_id__restore_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/devices/site/{site_id}/devices": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List all devices at a site */
        get: operations["get_all_devices_endpoint_api_devices_site__site_id__devices_get"];
        put?: never;
        /** Create a device at a site */
        post: operations["create_new_device_api_devices_site__site_id__devices_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/devices/site/{site_id}/devices/{device_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get a device by ID */
        get: operations["get_device_api_devices_site__site_id__devices__device_id__get"];
        /** Update a device */
        put: operations["update_existing_device_api_devices_site__site_id__devices__device_id__put"];
        post?: never;
        /** Soft- or hard-delete a device */
        delete: operations["delete_existing_device_api_devices_site__site_id__devices__device_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/devices/site/{site_id}/devices/{device_id}/pv-array": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get a PV or inverter device's PV array config
         * @description 404 if the device isn't in the site or has no config; 400 if it isn't a PV or INVERTER device.
         */
        get: operations["get_device_pv_array_endpoint_api_devices_site__site_id__devices__device_id__pv_array_get"];
        /**
         * Create or replace a PV or inverter device's PV array config
         * @description Replaces every field (omitted optional fields take their defaults). 404 if the device isn't
         *     in the site; 400 if it isn't a PV or INVERTER device.
         */
        put: operations["put_device_pv_array_endpoint_api_devices_site__site_id__devices__device_id__pv_array_put"];
        post?: never;
        /**
         * Delete a PV or inverter device's PV array config
         * @description Returns the deleted config. 404 if the device isn't in the site or has no config.
         */
        delete: operations["delete_device_pv_array_endpoint_api_devices_site__site_id__devices__device_id__pv_array_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/devices/site/{site_id}/devices/{device_id}/restore": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Restore a soft-deleted device
         * @description Restore a soft-deleted device and all its soft-deleted points under the same device_id.
         */
        post: operations["restore_existing_device_api_devices_site__site_id__devices__device_id__restore_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/edge-muxes": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List the paired edge muxes
         * @description The boxes of the sites the caller can access.
         */
        get: operations["list_edge_muxes_endpoint_api_edge_muxes_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/edge-muxes/site/{site_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get a site's edge mux */
        get: operations["get_edge_mux_endpoint_api_edge_muxes_site__site_id__get"];
        /**
         * Change a site's edge mux settings
         * @description The box picks up a new aggregator address with its next plan check.
         */
        put: operations["update_edge_mux_endpoint_api_edge_muxes_site__site_id__put"];
        /**
         * Pair an edge mux with a site
         * @description The site must be in edge mode. The answer holds the box's token, shown only this once.
         */
        post: operations["pair_edge_mux_endpoint_api_edge_muxes_site__site_id__post"];
        /**
         * Unpair a site's edge mux
         * @description The box's token stops working. Returns the removed pairing.
         */
        delete: operations["unpair_edge_mux_endpoint_api_edge_muxes_site__site_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/edge-muxes/site/{site_id}/poll-plan": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The points a site's edge mux reads
         * @description The poll plan the box is meant to hold now: its devices and NATIVE points. While the box reports
         *     the current fingerprint, this is exactly what it reads.
         */
        get: operations["get_edge_mux_poll_plan_endpoint_api_edge_muxes_site__site_id__poll_plan_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/edge-muxes/site/{site_id}/token": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Replace a site's edge mux token
         * @description The old token stops working at once; the new one is shown only this once.
         */
        post: operations["replace_edge_mux_token_endpoint_api_edge_muxes_site__site_id__token_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/edge/poll-plan": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The box's poll plan
         * @description The devices and NATIVE points the box reads, how to reach and decode them, and the list's
         *     fingerprint. The box keeps it on disk and fetches it again when the fingerprint changes.
         */
        get: operations["get_poll_plan_endpoint_api_edge_poll_plan_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/edge/poll-plan/fingerprint": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The current fingerprint of the box's poll plan
         * @description The cheap check: when the answer differs from the box's, it fetches the plan.
         */
        get: operations["get_fingerprint_endpoint_api_edge_poll_plan_fingerprint_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/edge/readings": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Upload readings taken on site
         * @description Stores the readings of points the plan still lists, and reports the rest as dropped. Sending
         *     the same batches again changes nothing, so the box retries until it gets this answer.
         */
        post: operations["upload_readings_endpoint_api_edge_readings_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/edge/status": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Report how the box reads each device
         * @description Sent every minute, also while no device can be read (then there is nothing to upload). Each
         *     report replaces the last; devices the current plan no longer lists are dropped.
         */
        post: operations["report_status_endpoint_api_edge_status_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/health_modbus_client": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Health Modbus Client
         * @description Connects to the global aggregator and reads one register to confirm end-to-end communication.
         *
         *     It waits up to MODBUS_TIMEOUT_S for a session slot (the poller may hold the only one), then
         *     reports busy instead of opening a second session.
         */
        get: operations["health_modbus_client_api_health_modbus_client_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/healthz": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Health Check
         * @description Liveness: the API process is up. No I/O, and no configuration in the body: nginx serves
         *     this without a login (Docker and deploy health checks use it).
         */
        get: operations["health_check_api_healthz_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/healthz/site/{site_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Site Devices Health
         * @description Check Modbus TCP reachability for every active device in a cloud-mode site.
         *
         *     Each device gets two probes, the aggregator host/port and its own host/port. The
         *     top-level result (and the reachable count) is the path the poller uses: the aggregator
         *     for read_from_aggregator=true, else the device. Each distinct endpoint is probed once, all
         *     concurrently, each through its session gate (busy if the poller holds it past the timeout).
         *     An edge-mode site is 409: its devices are read on site, not from the cloud.
         */
        get: operations["site_devices_health_api_healthz_site__site_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/healthz/site/{site_id}/device/{device_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Device Health
         * @description Check Modbus TCP reachability for a single device, via the aggregator and directly.
         *
         *     An edge-mode site is 409: its devices are read on site, not from the cloud.
         */
        get: operations["device_health_api_healthz_site__site_id__device__device_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/historian-exports/site/{site_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Every reading of the given trends' points over a window, as CSV (zipped when several)
         * @description Each trend becomes one CSV: a timestamp column (in `tz`, default the site's time zone, with
         *     the UTC offset), then one column per point, one row per time any of its points has a reading.
         *     A missing or failed reading is an empty cell. Every stored reading is exported, not plot
         *     values; a computed point's values are computed as the timeseries endpoint does.
         */
        post: operations["export_historian_route_api_historian_exports_site__site_id__post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/modbus-live-stream-raw-registers/sessions": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List Live Stream Sessions
         * @description List the sessions of the sites the caller can access, with their configs and status.
         *
         *     - Omit `status` → all sessions with data in Redis (active + stopped within TTL)
         *     - `?status=active` → only currently polling sessions
         *     - `?status=stopped` → only sessions that have ended but whose data is still in Redis
         */
        get: operations["list_live_stream_sessions_api_modbus_live_stream_raw_registers_sessions_get"];
        put?: never;
        post?: never;
        /**
         * Delete All Live Stream Sessions
         * @description Cancel and delete every session the caller can see (all of them for a caller that sees
         *     every site).
         */
        delete: operations["delete_all_live_stream_sessions_api_modbus_live_stream_raw_registers_sessions_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/modbus-live-stream-raw-registers/stream": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Start Live Stream Raw Registers
         * @description Stream live Modbus raw register reads over Server-Sent Events.
         *
         *     Connects to the target device, polls the specified register range at the given
         *     interval, and emits SSE events until duration expires or the client disconnects.
         *     `host`:`port` must be a device registered on `site_id` (or the aggregator its devices read
         *     through): 403 otherwise, and for a site the caller can't access; 404 for an unknown site.
         *
         *     Events:
         *     - connected: first event, contains session_id for use with the stop/delete endpoints
         *     - poll: one reading per interval with all register values
         *     - error: Modbus or connection error (stream continues unless unrecoverable)
         *     - done: emitted once when the session ends
         */
        post: operations["start_live_stream_raw_registers_api_modbus_live_stream_raw_registers_stream_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/modbus-live-stream-raw-registers/stream/{session_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        post?: never;
        /**
         * Delete Live Stream Raw Registers
         * @description Stop polling and delete all Redis data for this session immediately (a no-op for an
         *     unknown or expired session).
         */
        delete: operations["delete_live_stream_raw_registers_api_modbus_live_stream_raw_registers_stream__session_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/modbus-live-stream-raw-registers/stream/{session_id}/resume": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Resume Live Stream Raw Registers
         * @description Resume a stopped session under the same session_id. History continues accumulating.
         */
        post: operations["resume_live_stream_raw_registers_api_modbus_live_stream_raw_registers_stream__session_id__resume_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/modbus-live-stream-raw-registers/stream/{session_id}/stop": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Stop Live Stream Raw Registers
         * @description Stop polling. Redis data (session params + history) remains accessible until TTL expires.
         */
        post: operations["stop_live_stream_raw_registers_api_modbus_live_stream_raw_registers_stream__session_id__stop_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/modbus-live-stream-register-snapshot/registers": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get Live Stream Register Snapshot
         * @description Return the last 10 decoded register reads for a live stream session.
         *
         *     Snapshots are ordered newest-first. timestamps[j] corresponds to registers[i].values[j].
         *     Returns empty lists if no polls have been recorded yet.
         *     Returns 404 if the session is unknown or its data has expired (TTL elapsed), 403 if it is
         *     a stream of a site the caller can't access.
         */
        get: operations["get_live_stream_register_snapshot_api_modbus_live_stream_register_snapshot_registers_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/readyz": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Readiness Check
         * @description Readiness probe for Kubernetes.
         *
         *     Gates on the hard runtime dependencies — Postgres and Redis — using the
         *     lightweight shared health checks (a `SELECT 1` and a Redis PING). Returns
         *     HTTP 503 if either is unreachable so k8s stops routing traffic to the pod.
         *     Kept intentionally cheap: it runs on every probe interval.
         *
         *     Also 503 while the scheduler isn't running (still waiting for Redis, or it failed to
         *     start): polling, alarms and reports would silently be off. SCHEDULER_ENABLED=false counts
         *     as ready.
         */
        get: operations["readiness_check_api_readyz_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/site/{site_id}/catalog": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * What a report on this site can contain: block kinds, statistics, site functions
         * @description The site's time zone (local days and buckets), the block kinds and point statistics, and the
         *     site functions its profile offers: series ones for charts, numeric fields for KPIs.
         */
        get: operations["get_catalog_api_reports_site__site_id__catalog_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/site/{site_id}/runs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List a site's reports (without their data)
         * @description Newest request first.
         */
        get: operations["list_runs_api_reports_site__site_id__runs_get"];
        put?: never;
        /**
         * Request a report (from a template or an inline definition)
         * @description Queues the report and returns it 'queued'; poll GET .../runs/{run_id} until it is 'succeeded'
         *     (with `result`) or 'failed' (with `error`). The window is resolved now, in the site's time zone,
         *     and may be at most 92 days (400). `window` replaces the definition's window for this report only.
         */
        post: operations["request_run_api_reports_site__site_id__runs_post"];
        /**
         * Delete all of a site's reports
         * @description Every report of the site, queued and generating ones included. Templates stay.
         */
        delete: operations["delete_runs_api_reports_site__site_id__runs_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/site/{site_id}/runs/{run_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get a report, with its data once generated */
        get: operations["get_run_api_reports_site__site_id__runs__run_id__get"];
        put?: never;
        post?: never;
        /** Delete a report */
        delete: operations["delete_run_api_reports_site__site_id__runs__run_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/site/{site_id}/runs/{run_id}/rerun": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Generate a report again (same definition and window, current data)
         * @description Queues a new report; the original stays as it was.
         */
        post: operations["rerun_api_reports_site__site_id__runs__run_id__rerun_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/site/{site_id}/schedules": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List a site's report schedules */
        get: operations["list_schedules_api_reports_site__site_id__schedules_get"];
        put?: never;
        /**
         * Schedule a template's report
         * @description The cadence is on the site's clock. Each occurrence queues the template's current definition,
         *     its window resolved at the occurrence's time (or `window_override`'s). keep_last / keep_days
         *     prune this schedule's own reports. The template must be the site's (400).
         */
        post: operations["create_schedule_api_reports_site__site_id__schedules_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/site/{site_id}/schedules/{schedule_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get a report schedule */
        get: operations["get_schedule_api_reports_site__site_id__schedules__schedule_id__get"];
        /**
         * Update a report schedule
         * @description Omitted fields keep their value; an explicit null clears window_override, keep_last or
         *     keep_days. The next time is worked out again from now.
         */
        put: operations["update_schedule_api_reports_site__site_id__schedules__schedule_id__put"];
        post?: never;
        /**
         * Delete a report schedule
         * @description Returns the schedule as it was. The reports it generated stay.
         */
        delete: operations["delete_schedule_api_reports_site__site_id__schedules__schedule_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/site/{site_id}/templates": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List a site's report templates */
        get: operations["list_templates_api_reports_site__site_id__templates_get"];
        put?: never;
        /**
         * Create a report template
         * @description Every point, device and site function the definition names must be on this site and fit the
         *     block it is in (400, with `errors`); the name is unique per site ignoring case (409).
         */
        post: operations["create_template_api_reports_site__site_id__templates_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/reports/site/{site_id}/templates/{template_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get a report template */
        get: operations["get_template_api_reports_site__site_id__templates__template_id__get"];
        /**
         * Update a report template
         * @description Omitted fields keep their value. A changed definition is checked like on create and bumps the
         *     version; reports already generated keep the definition they were made from.
         */
        put: operations["update_template_api_reports_site__site_id__templates__template_id__put"];
        post?: never;
        /**
         * Delete a report template
         * @description Returns the template as it was. Its generated reports stay, with template_id null.
         */
        delete: operations["delete_template_api_reports_site__site_id__templates__template_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-dashboards/panel-types": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * The panel types a dashboard may hold, with their limits
         * @description Each panel type in the order to offer them: what its targets may be (any series, points,
         *     measured points or status points) and how many, the most items of its other lists, and the
         *     bounds and defaults of its numeric options. Read from the panel models a save is checked
         *     against, so the UI offers only what is accepted.
         */
        get: operations["list_panel_types_api_site_dashboards_panel_types_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-dashboards/site/{site_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List a site's dashboards, in order
         * @description Each with its `problems`: what no longer fits the site (e.g. a deleted point).
         */
        get: operations["list_dashboards_api_site_dashboards_site__site_id__get"];
        put?: never;
        /**
         * Create a dashboard
         * @description Added after the site's other dashboards. Every point, device and site function the
         *     definition names must be on this site and fit its panel (400, with `errors`); the name is
         *     unique per site ignoring case (409).
         */
        post: operations["create_dashboard_api_site_dashboards_site__site_id__post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-dashboards/site/{site_id}/order": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Set the order of a site's dashboards
         * @description `dashboard_ids` must list every dashboard of the site once (400 otherwise).
         */
        put: operations["reorder_dashboards_api_site_dashboards_site__site_id__order_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-dashboards/site/{site_id}/ranking": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        /**
         * Rank a site's dashboards for the Sites page
         * @description The Sites page shows a site's ranked dashboards (at most 5), rank 1 first. `dashboard_ids`
         *     get ranks 1, 2, ... in order; the site's other dashboards lose theirs. A site's first dashboard
         *     gets rank 1 when it is created. Returns the site's dashboards in tab order; versions are
         *     unchanged (404 for a dashboard not on the site, 400 for one named twice).
         */
        put: operations["rank_dashboards_api_site_dashboards_site__site_id__ranking_put"];
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-dashboards/site/{site_id}/{dashboard_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get a dashboard */
        get: operations["get_dashboard_api_site_dashboards_site__site_id___dashboard_id__get"];
        /**
         * Update a dashboard
         * @description Omitted fields keep their value; a definition is checked like on create. `version` must be
         *     the dashboard's current version (409 with `current_version` when someone saved in between);
         *     every save bumps it.
         */
        put: operations["update_dashboard_api_site_dashboards_site__site_id___dashboard_id__put"];
        post?: never;
        /**
         * Delete a dashboard
         * @description Returns the dashboard as it was.
         */
        delete: operations["delete_dashboard_api_site_dashboards_site__site_id___dashboard_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List the endpoints a site's profile declares */
        get: operations["get_site_endpoints_api_site_functions_site__site_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/device/{device_id}/device-inverter-availability": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Inverter availability (%): share of inverter_state samples in mppt or derating */
        get: operations["site_function_device_inverter_availability_api_site_functions_site__site_id__device__device_id__device_inverter_availability_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/device/{device_id}/device-plant-inverter-availability": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Plant inverter availability (%): pooled over the plant controller's inv01..04_mode */
        get: operations["site_function_device_plant_inverter_availability_api_site_functions_site__site_id__device__device_id__device_plant_inverter_availability_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/site-assets-active-power": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** BESS 1 + BESS 2 + PV 1 active power series (kW), with peak and average */
        get: operations["site_function_site_assets_active_power_api_site_functions_site__site_id__site_assets_active_power_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/site-assets-reactive-power": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** BESS 1 + BESS 2 + PV 1 reactive power series (kvar), with peak and average */
        get: operations["site_function_site_assets_reactive_power_api_site_functions_site__site_id__site_assets_reactive_power_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/site-bess1-rolling-round-trip-efficiency": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** BESS 1's round trip efficiency (%) over time, each value over the last lookback_days */
        get: operations["site_function_site_bess1_rolling_round_trip_efficiency_api_site_functions_site__site_id__site_bess1_rolling_round_trip_efficiency_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/site-bess1-round-trip-efficiency": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** BESS 1's round trip efficiency (%), corrected for its change in SoC */
        get: operations["site_function_site_bess1_round_trip_efficiency_api_site_functions_site__site_id__site_bess1_round_trip_efficiency_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/site-bess2-rolling-round-trip-efficiency": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** BESS 2's round trip efficiency (%) over time, each value over the last lookback_days */
        get: operations["site_function_site_bess2_rolling_round_trip_efficiency_api_site_functions_site__site_id__site_bess2_rolling_round_trip_efficiency_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/site-bess2-round-trip-efficiency": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** BESS 2's round trip efficiency (%), corrected for its change in SoC */
        get: operations["site_function_site_bess2_round_trip_efficiency_api_site_functions_site__site_id__site_bess2_round_trip_efficiency_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/site-energy-series": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Cumulative energy (kWh) at each sample, site total then each device, from each device's active_power */
        get: operations["site_function_site_energy_series_api_site_functions_site__site_id__site_energy_series_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/site-energy-summary": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Energy (kWh) per device and in total, integrated from each device's active_power */
        get: operations["site_function_site_energy_summary_api_site_functions_site__site_id__site_energy_summary_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/site-poi-active-power": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The POI meter's active power series (kW), with peak and average */
        get: operations["site_function_site_poi_active_power_api_site_functions_site__site_id__site_poi_active_power_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/site-poi-power": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Point-of-interconnection active power series, with peak and average (kW) */
        get: operations["site_function_site_poi_power_api_site_functions_site__site_id__site_poi_power_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-functions/site/{site_id}/site-poi-reactive-power": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The POI meter's reactive power series (kvar), with peak and average */
        get: operations["site_function_site_poi_reactive_power_api_site_functions_site__site_id__site_poi_reactive_power_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/site-profiles": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * List the registered site profiles and the site holding each
         * @description Profiles held by a site the caller can't access are left out.
         */
        get: operations["get_site_profiles_api_site_profiles_get"];
        put?: never;
        post?: never;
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
        /**
         * List all sites
         * @description The sites the caller can access.
         */
        get: operations["get_all_sites_endpoint_api_sites_get"];
        put?: never;
        /** Create a site */
        post: operations["create_new_site_api_sites_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/comprehensive/{site_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get a site with its devices and their categorized points */
        get: operations["get_comprehensive_site_endpoint_api_sites_comprehensive__site_id__get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{site_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get a site by ID */
        get: operations["get_site_api_sites__site_id__get"];
        /** Update a site */
        put: operations["update_site_endpoint_api_sites__site_id__put"];
        post?: never;
        /** Soft- or hard-delete a site */
        delete: operations["delete_site_endpoint_api_sites__site_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{site_id}/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get the ALARM-class points that are set, per device
         * @description Per device: the ALARM points whose latest reading is non-zero (bitfield points list the
         *     bits that are set), counts per severity, and the points that have never reported (unknown).
         *     A device id that isn't a device of the site is 404.
         */
        get: operations["get_site_health_endpoint_api_sites__site_id__health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{site_id}/pv-arrays": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get the PV array configs of a site's devices
         * @description One entry per active PV or INVERTER device that has a PV array config (orientation,
         *     DC/AC ratings, losses, temperature coefficient). Empty if none is configured; 404 if the
         *     site doesn't exist.
         */
        get: operations["get_site_pv_arrays_endpoint_api_sites__site_id__pv_arrays_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{site_id}/restore": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Restore a soft-deleted site
         * @description Restore a soft-deleted site, all its soft-deleted devices, and their soft-deleted points.
         */
        post: operations["restore_site_endpoint_api_sites__site_id__restore_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{site_id}/sld": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Get a site's single line diagram */
        get: operations["get_site_sld_endpoint_api_sites__site_id__sld_get"];
        /**
         * Create or replace a site's single line diagram
         * @description Omit `revision` to create the site's first diagram; send the revision you read to replace it (409 if it is no longer current).
         */
        put: operations["put_site_sld_endpoint_api_sites__site_id__sld_put"];
        post?: never;
        /**
         * Delete a site's single line diagram
         * @description Returns the deleted diagram.
         */
        delete: operations["delete_site_sld_endpoint_api_sites__site_id__sld_delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sites/{site_id}/sld/values": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Get the live values of a site's SLD elements that are linked to devices
         * @description Per linked element: the latest value of each role (null = not available) and, for bess/pv,
         *     the device health the site profile declares. Poll it to keep the info boxes live.
         */
        get: operations["get_site_sld_values_endpoint_api_sites__site_id__sld_values_get"];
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
         * ActiveAlarmsSummaryResponse
         * @description Active alarms across the caller's sites: what an app-wide indicator (the sidebar bell) shows.
         */
        ActiveAlarmsSummaryResponse: {
            /**
             * High Count
             * @description Active HIGH events across the caller's sites
             */
            high_count: number;
            /**
             * Low Count
             * @description Active LOW events across the caller's sites
             */
            low_count: number;
            /**
             * Medium Count
             * @description Active MEDIUM events across the caller's sites
             */
            medium_count: number;
            /**
             * Sites
             * @description Only sites with at least one active event, by site_id
             */
            sites: components["schemas"]["SiteActiveAlarms"][];
        };
        /**
         * ActivePointAlarm
         * @description An ALARM-class point whose latest reading is set.
         */
        ActivePointAlarm: {
            /**
             * Active Bits
             * @description Bitfield points: the named bits that are 1, in bit order
             */
            active_bits?: string[];
            /** Device Point Id */
            device_point_id: number;
            /**
             * Device Point Name
             * @description The point's name, for display
             */
            device_point_name: string;
            /**
             * Enum Label
             * @description Enum points: the label of the current value
             */
            enum_label?: string | null;
            /**
             * Severity
             * @description The point's severity; null if the point declares none
             */
            severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /**
             * Timestamp
             * Format: date-time
             * @description When the latest reading was stored
             */
            timestamp: string;
            /**
             * Value
             * @description The latest derived value (non-zero)
             */
            value: number;
        };
        /**
         * AlarmDefinitionCreateRequest
         * @description A new USER alarm. (PROFILE alarms come from code, never from this route.)
         */
        AlarmDefinitionCreateRequest: {
            /**
             * Enabled
             * @description Evaluated and shown in Active alarms (at most 20 enabled per site)
             * @default true
             */
            enabled: boolean;
            /**
             * Message
             * @description Shown in the alarm list and event log
             * @default
             */
            message: string;
            /**
             * Name
             * @description Identifier: letters, digits and underscore, not starting with a digit; unique per site ignoring case
             */
            name: string;
            /**
             * Notify Email
             * @default false
             */
            notify_email: boolean;
            /**
             * Notify Mobile
             * @default false
             */
            notify_mobile: boolean;
            /** Rule */
            rule: components["schemas"]["ThresholdAlarm"] | components["schemas"]["CommsStaleAlarm"] | components["schemas"]["ConditionAlarm-Input"];
            /**
             * Severity
             * @enum {string}
             */
            severity: "HIGH" | "MEDIUM" | "LOW";
        };
        /**
         * AlarmDefinitionResponse
         * @description One alarm of a site.
         */
        AlarmDefinitionResponse: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Deleted At */
            deleted_at?: string | null;
            /** Enabled */
            enabled: boolean;
            /** Id */
            id: number;
            /**
             * Kind
             * @enum {string}
             */
            kind: "threshold" | "comms_stale" | "condition" | "profile";
            /** Message */
            message: string;
            /** Name */
            name: string;
            /** Notify Email */
            notify_email: boolean;
            /** Notify Mobile */
            notify_mobile: boolean;
            /**
             * Profile Alarm Key
             * @description PROFILE only: the alarm's key in the site profile
             */
            profile_alarm_key?: string | null;
            /**
             * Rule
             * @description USER only: what the alarm checks
             */
            rule?: (components["schemas"]["ThresholdAlarm"] | components["schemas"]["CommsStaleAlarm"] | components["schemas"]["ConditionAlarm-Output"]) | null;
            /**
             * Severity
             * @enum {string}
             */
            severity: "HIGH" | "MEDIUM" | "LOW";
            /** Site Id */
            site_id: number;
            /**
             * Source
             * @enum {string}
             */
            source: "USER" | "PROFILE";
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * AlarmDefinitionUpdateRequest
         * @description Fields to change; omitted ones keep their value. A PROFILE alarm accepts only
         *     enabled, notify_mobile and notify_email.
         */
        AlarmDefinitionUpdateRequest: {
            /** Enabled */
            enabled?: boolean | null;
            /** Message */
            message?: string | null;
            /** Name */
            name?: string | null;
            /** Notify Email */
            notify_email?: boolean | null;
            /** Notify Mobile */
            notify_mobile?: boolean | null;
            /** Rule */
            rule?: (components["schemas"]["ThresholdAlarm"] | components["schemas"]["CommsStaleAlarm"] | components["schemas"]["ConditionAlarm-Input"]) | null;
            /** Severity */
            severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
        };
        /**
         * AlarmEventResponse
         * @description One raise of an alarm and its clear (cleared_at None while active).
         */
        AlarmEventResponse: {
            /** Cleared At */
            cleared_at?: string | null;
            /** Definition Id */
            definition_id: number;
            /**
             * Device Id
             * @description The device the alarm is about; None for a site-level alarm
             */
            device_id?: number | null;
            /** Id */
            id: number;
            /** Message */
            message: string;
            /**
             * Raised At
             * Format: date-time
             */
            raised_at: string;
            /**
             * Severity
             * @enum {string}
             */
            severity: "HIGH" | "MEDIUM" | "LOW";
            /** Site Id */
            site_id: number;
            /** Value At Raise */
            value_at_raise?: number | null;
        };
        /** AlarmEventRow */
        AlarmEventRow: {
            /** Alarm Name */
            alarm_name: string;
            /** Cleared At */
            cleared_at?: string | null;
            /** Device Id */
            device_id?: number | null;
            /** Device Name */
            device_name?: string | null;
            /**
             * Duration Seconds
             * @description Raise to clear, or to the window end while active
             */
            duration_seconds?: number | null;
            /** Event Id */
            event_id: number;
            /** Message */
            message: string;
            /**
             * Raised At
             * Format: date-time
             */
            raised_at: string;
            /**
             * Severity
             * @enum {string}
             */
            severity: "HIGH" | "MEDIUM" | "LOW";
            /** Value At Raise */
            value_at_raise?: number | null;
        };
        /**
         * AlarmEventsTableBlock
         * @description The alarm events that overlap the window, newest raise first.
         */
        AlarmEventsTableBlock: {
            /**
             * Alarm Ids
             * @description Only these of the site's alarms (alarm definition ids); empty for all
             */
            alarm_ids?: number[];
            /**
             * Id
             * @description Identifier within the report: lower-case letters, digits, underscore
             */
            id: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "alarm_events_table";
            /**
             * Limit
             * @default 200
             */
            limit: number;
            /**
             * Severity
             * @description Only this severity; null for all
             */
            severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /** Title */
            title?: string | null;
        };
        /** AlarmEventsTableResult */
        AlarmEventsTableResult: {
            /** Block Id */
            block_id: string;
            /**
             * Error
             * @description Why the block has no data; null when it resolved
             */
            error?: string | null;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "alarm_events_table";
            /** Rows */
            rows?: components["schemas"]["AlarmEventRow"][];
            /** Title */
            title?: string | null;
            /**
             * Total Count
             * @description Matching events; more than len(rows) when the block's limit cut them
             * @default 0
             */
            total_count: number;
        };
        /**
         * AlarmLogEntry
         * @description One line of the event log: a raise or a clear.
         */
        AlarmLogEntry: {
            /**
             * At
             * Format: date-time
             */
            at: string;
            /** Definition Id */
            definition_id: number;
            /** Device Id */
            device_id?: number | null;
            /** Event Id */
            event_id: number;
            /**
             * Id
             * @description '<event id>:raised' or '<event id>:cleared'
             */
            id: string;
            /**
             * Kind
             * @enum {string}
             */
            kind: "raised" | "cleared";
            /** Message */
            message: string;
            /**
             * Severity
             * @enum {string}
             */
            severity: "HIGH" | "MEDIUM" | "LOW";
        };
        /**
         * AlarmSnapshotResponse
         * @description Everything the alarms page shows for "now".
         */
        AlarmSnapshotResponse: {
            /** Definitions */
            definitions: components["schemas"]["AlarmDefinitionResponse"][];
            /**
             * Events
             * @description Active events plus those cleared within the last 6 h, newest raise first
             */
            events: components["schemas"]["AlarmEventResponse"][];
            /**
             * Log
             * @description Raises and clears within the last 6 h, newest first
             */
            log: components["schemas"]["AlarmLogEntry"][];
            /**
             * Now
             * Format: date-time
             * @description Server time; durations are measured against it
             */
            now: string;
            /** Site Id */
            site_id: number;
        };
        /**
         * AlarmsPanel
         * @description The site's active alarms (and recent events), optionally of one severity or some devices.
         */
        AlarmsPanel: {
            /**
             * Device Ids
             * @description Only these devices; empty for all
             */
            device_ids?: number[];
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /**
             * Severity
             * @description Only this severity; null for all
             */
            severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /**
             * Show Recent
             * @description Also list alarms that cleared recently
             * @default true
             */
            show_recent: boolean;
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "alarms";
        };
        /**
         * AuditEvent
         * @description One change made through the API: the standard audit shape shared with intelli-gateway.
         *     Request bodies and tokens are never recorded.
         */
        AuditEvent: {
            /**
             * Action
             * @description create (POST), update (PUT/PATCH) or delete (DELETE)
             */
            action: string;
            /**
             * Actor
             * @description The token's sub of who did it (a user id, or a service account); null when nobody was logged in
             */
            actor: string | null;
            /**
             * Actor Roles
             * @description The caller's roles at the time; empty when unknown
             */
            actor_roles: string[];
            /**
             * Client Ip
             * @description X-Real-IP (nginx), else the peer address
             */
            client_ip: string | null;
            /**
             * Detail
             * @description The HTTP status answered, e.g. HTTP 404
             */
            detail: string;
            /**
             * Id
             * @description Increasing per service; pass the last one as `before` for the next page
             */
            id: number;
            /**
             * Occurred At
             * Format: date-time
             * @description When the request was answered
             */
            occurred_at: string;
            /**
             * Outcome
             * @description ok (status < 400), refused (4xx) or error (5xx)
             * @enum {string}
             */
            outcome: "ok" | "refused" | "error";
            /**
             * Site Id
             * @description The site the request was about; null when none
             */
            site_id: number | null;
            /**
             * Source
             * @description The service that recorded the event, e.g. backend-ot
             */
            source: string;
            /**
             * Target
             * @description The route template, e.g. /api/devices/site/{site_id}/devices/{device_id}
             */
            target: string;
            /**
             * Target Params
             * @description The route's path parameters
             */
            target_params: {
                [key: string]: string;
            };
        };
        /**
         * AuditEventsPage
         * @description Newest first. `next_before` is set while older events may follow.
         */
        AuditEventsPage: {
            /**
             * Events
             * @description The events of this page, newest first
             */
            events: components["schemas"]["AuditEvent"][];
            /**
             * Next Before
             * @description Pass as `before` for the next, older page; null on the last page
             */
            next_before: number | null;
        };
        /**
         * BarGaugePanel
         * @description Each target's reduced value as a bar between min and max, all on one scale.
         */
        BarGaugePanel: {
            /** Decimals */
            decimals?: number | null;
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /**
             * Max
             * @default 100
             */
            max: number;
            /**
             * Min
             * @default 0
             */
            min: number;
            /**
             * Orientation
             * @default horizontal
             * @enum {string}
             */
            orientation: "horizontal" | "vertical";
            /**
             * Reduce
             * @default last
             * @enum {string}
             */
            reduce: "last" | "min" | "max" | "avg";
            /** Targets */
            targets: (components["schemas"]["PointTarget"] | components["schemas"]["SiteFunctionTarget"] | components["schemas"]["PvForecastTarget"] | components["schemas"]["LoadForecastTarget"])[];
            /** Thresholds */
            thresholds?: components["schemas"]["Threshold"][];
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "bar_gauge";
            /** Unit */
            unit?: string | null;
        };
        /**
         * BessRollingRoundTripEfficiencyResult
         * @description One BESS's round trip efficiency at every whole step in the window, each over the last
         *     lookback_days. The step follows the window: 1 min up to 1 hour, 15 min under a week, else 1 hour.
         */
        BessRollingRoundTripEfficiencyResult: {
            /**
             * Bess
             * @description The BESS device's name
             */
            bess: string;
            /**
             * End Time
             * Format: date-time
             */
            end_time: string;
            /** Lookback Days */
            lookback_days: number;
            /** @description Round trip efficiency (%) at each whole step, oldest first; null where not computed */
            series: components["schemas"]["PointTimeseries"];
            /** Site Id */
            site_id: number;
            /**
             * Start Time
             * Format: date-time
             */
            start_time: string;
            /**
             * Step Minutes
             * @description Minutes between values: 1, 15 or 60, from the window's length
             */
            step_minutes: number;
            /**
             * Values By Status
             * @description How many values had each status; only ok and above_100_percent have a value
             */
            values_by_status: {
                [key: string]: number;
            };
        };
        /**
         * BessRoundTripEfficiencyResult
         * @description One BESS's round trip efficiency over the requested window.
         */
        BessRoundTripEfficiencyResult: {
            /**
             * Bess
             * @description The BESS device's name
             */
            bess: string;
            /**
             * End Time
             * Format: date-time
             */
            end_time: string;
            round_trip: components["schemas"]["RoundTripEfficiencyResult"];
            /** Site Id */
            site_id: number;
            /**
             * Start Time
             * Format: date-time
             */
            start_time: string;
        };
        /**
         * CalendarWindow
         * @description A whole day, week (Monday to Monday) or month in the site's time zone. offset -1 is the
         *     previous one (yesterday, last week, last month); 0 is the current one, up to now.
         */
        CalendarWindow: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "calendar";
            /**
             * Offset
             * @description 0: the current period so far; -1: the previous one; -2: the one before
             * @default -1
             */
            offset: number;
            /**
             * Period
             * @enum {string}
             */
            period: "day" | "week" | "month";
        };
        /**
         * ChartBlock
         * @description A time chart of points and series site functions over the window.
         */
        ChartBlock: {
            /**
             * Id
             * @description Identifier within the report: lower-case letters, digits, underscore
             */
            id: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "chart";
            /**
             * Max Points
             * @description Points per series kept in the stored report (sampled like the historian's charts)
             * @default 500
             */
            max_points: number;
            /** Series */
            series: (components["schemas"]["PointSeries"] | components["schemas"]["SiteFunctionSeries"])[];
            /**
             * Style
             * @default line
             * @enum {string}
             */
            style: "line" | "step" | "bar";
            /** Title */
            title?: string | null;
        };
        /** ChartResult */
        ChartResult: {
            /** Block Id */
            block_id: string;
            /**
             * Error
             * @description Why the block has no data; null when it resolved
             */
            error?: string | null;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "chart";
            /**
             * Series
             * @description Oldest sample first; site function series keep the function's own ids
             */
            series?: components["schemas"]["PointTimeseries"][];
            /**
             * Style
             * @default line
             * @enum {string}
             */
            style: "line" | "step" | "bar";
            /** Title */
            title?: string | null;
        };
        /**
         * CloudLinkResponse
         * @description A site's stored cloud link.
         */
        CloudLinkResponse: {
            /** Aggregator Host */
            aggregator_host: string;
            /** Aggregator Port */
            aggregator_port: number;
            /** Allow List Risk Accepted */
            allow_list_risk_accepted: boolean;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Link Type
             * @enum {string}
             */
            link_type: "vpn" | "allow_list";
            /** Site Id */
            site_id: number;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * CloudLinkUpsertRequest
         * @description Create or replace a site's cloud link.
         */
        CloudLinkUpsertRequest: {
            /**
             * Aggregator Host
             * @description Host or IP the cloud reaches the site's aggregator at
             */
            aggregator_host: string;
            /**
             * Aggregator Port
             * @description Modbus TCP port of the site's aggregator
             * @default 502
             */
            aggregator_port: number;
            /**
             * Allow List Risk Accepted
             * @description The client accepted unencrypted Modbus over the internet; required for 'allow_list'
             * @default false
             */
            allow_list_risk_accepted: boolean;
            /**
             * Link Type
             * @description 'vpn' (Modbus inside a VPN) or 'allow_list' (plain Modbus over the internet)
             * @enum {string}
             */
            link_type: "vpn" | "allow_list";
        };
        /**
         * CommsStaleAlarm
         * @description A device with no successful poll for more than `stale_after_sec`.
         */
        CommsStaleAlarm: {
            /** Device Id */
            device_id: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "comms_stale";
            /** Stale After Sec */
            stale_after_sec: number;
        };
        /**
         * ConditionAlarm
         * @description ALL/ANY groups of comparisons over several points; clears once the group no longer holds (for
         *     clear_delay_sec).
         */
        "ConditionAlarm-Input": {
            /**
             * Clear Delay Sec
             * @description Once active, the group must not hold for this long before the alarm clears (0: at once)
             * @default 0
             */
            clear_delay_sec: number;
            /**
             * Delay Sec
             * @description The group must hold this long before the alarm raises
             * @default 0
             */
            delay_sec: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "condition";
            when: components["schemas"]["VirtualConditionGroup-Input"];
        };
        /**
         * ConditionAlarm
         * @description ALL/ANY groups of comparisons over several points; clears once the group no longer holds (for
         *     clear_delay_sec).
         */
        "ConditionAlarm-Output": {
            /**
             * Clear Delay Sec
             * @description Once active, the group must not hold for this long before the alarm clears (0: at once)
             * @default 0
             */
            clear_delay_sec: number;
            /**
             * Delay Sec
             * @description The group must hold this long before the alarm raises
             * @default 0
             */
            delay_sec: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "condition";
            when: components["schemas"]["VirtualConditionGroup-Output"];
        };
        /**
         * Coordinates
         * @description Coordinates model for site location.
         */
        Coordinates: {
            /**
             * Elevation M
             * @description Elevation above sea level, meters; omit if unknown
             */
            elevation_m?: number | null;
            /**
             * Lat
             * @description Latitude
             */
            lat: number;
            /**
             * Lng
             * @description Longitude
             */
            lng: number;
        };
        /** DailyCadence */
        DailyCadence: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "daily";
            /**
             * Time
             * @description HH:MM on the site's clock (24 h)
             */
            time: string;
        };
        /**
         * DashboardDefinition
         * @description A dashboard: its default time range and its panels, placed on the grid.
         */
        DashboardDefinition: {
            /** Panels */
            panels?: (components["schemas"]["TimeseriesPanel"] | components["schemas"]["StatPanel"] | components["schemas"]["GaugePanel"] | components["schemas"]["LatestTablePanel"] | components["schemas"]["AlarmsPanel"] | components["schemas"]["TextPanel"] | components["schemas"]["HeatmapPanel"] | components["schemas"]["BarGaugePanel"] | components["schemas"]["StateTimelinePanel"] | components["schemas"]["TablePanel"] | components["schemas"]["HistogramPanel"] | components["schemas"]["DataFreshnessPanel"])[];
            /**
             * Schema Version
             * @default 1
             * @constant
             */
            schema_version: 1;
            time?: components["schemas"]["DashboardTime"];
        };
        /**
         * DashboardTime
         * @description The time range the dashboard opens with: the last `range` up to now. Viewers can change it
         *     on the page without saving.
         */
        DashboardTime: {
            /**
             * Range
             * @default 1D
             * @enum {string}
             */
            range: "1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M";
            /**
             * Refresh Seconds
             * @default 60
             * @enum {integer}
             */
            refresh_seconds: 0 | 10 | 30 | 60 | 300 | 900;
        };
        /**
         * DataFreshnessPanel
         * @description When each device was last read (its newest measured reading), marked stale after
         *     `stale_after_seconds`.
         */
        DataFreshnessPanel: {
            /**
             * Device Ids
             * @description Only these devices; empty for all
             */
            device_ids?: number[];
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /**
             * Stale After Seconds
             * @default 60
             */
            stale_after_seconds: number;
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "data_freshness";
        };
        /**
         * DeviceAlarmStatus
         * @description One device's set ALARM points.
         */
        DeviceAlarmStatus: {
            /** Active Alarms */
            active_alarms?: components["schemas"]["ActivePointAlarm"][];
            /** Device Id */
            device_id: number;
            /** Device Name */
            device_name: string;
            /**
             * High Count
             * @default 0
             */
            high_count: number;
            /**
             * Highest Severity
             * @description The highest severity that is set; null if none is
             */
            highest_severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /**
             * Low Count
             * @default 0
             */
            low_count: number;
            /**
             * Medium Count
             * @default 0
             */
            medium_count: number;
            /**
             * Unknown Count
             * @description ALARM points that have never reported a reading
             * @default 0
             */
            unknown_count: number;
        };
        /**
         * DeviceCreateRequest
         * @description Request model for creating a new device.
         */
        DeviceCreateRequest: {
            /**
             * Description
             * @description Optional device description
             */
            description?: string | null;
            /**
             * Host
             * @description Device hostname or IP address
             */
            host: string;
            /**
             * Modbus Address Mode
             * @description zero_based: use addresses as-is; one_based: subtract 1 before sending to pymodbus (for devices whose docs use 1-based numbering)
             * @default zero_based
             * @enum {string}
             */
            modbus_address_mode: "zero_based" | "one_based";
            /**
             * Model
             * @description Device model
             */
            model?: string | null;
            /**
             * Name
             * @description Unique device name/identifier
             */
            name: string;
            /**
             * Poll Enabled
             * @description Whether polling is enabled for this device
             * @default true
             */
            poll_enabled: boolean;
            /**
             * Port
             * @description Device port (default: 502)
             * @default 502
             */
            port: number;
            /**
             * Protocol
             * @description Communication protocol
             * @default Modbus
             * @enum {string}
             */
            protocol: "Modbus" | "DNP";
            /**
             * Read From Aggregator
             * @description Whether to read from edge aggregator
             * @default true
             */
            read_from_aggregator: boolean;
            /** @description Initial scan ranges (optional) */
            scan_ranges?: components["schemas"]["DeviceScanRanges"] | null;
            /**
             * Server Address
             * @description Modbus unit id, 1-255 (default: 1)
             * @default 1
             */
            server_address: number;
            /**
             * Timeout
             * @description Optional timeout (seconds); must be > 0, unset = MODBUS_TIMEOUT_S
             */
            timeout?: number | null;
            /**
             * Type
             * @description Device type. Case-insensitive on input; stored uppercase.
             * @enum {string}
             */
            type: "BESS" | "ES" | "INVERTER" | "PV" | "GENERATOR" | "LOADBANK" | "RELAY" | "IED" | "METER" | "RTAC";
            /**
             * Vendor
             * @description Device vendor
             */
            vendor?: string | null;
        };
        /**
         * DeviceDeleteResponse
         * @description Response model for a deleted device.
         */
        DeviceDeleteResponse: {
            /**
             * Device Id
             * @description Deleted device ID
             */
            device_id: number;
            /**
             * Mode
             * @description soft: device_id preserved and restorable; hard: permanently removed
             * @enum {string}
             */
            mode: "soft" | "hard";
            /**
             * Site Id
             * @description Site ID for the deleted device
             */
            site_id: number;
        };
        /** DeviceEnergy */
        DeviceEnergy: {
            /** Device Id */
            device_id: number;
            /** Device Name */
            device_name: string;
            /** Energy Kwh */
            energy_kwh: number;
            /**
             * Point Id
             * @description The power point that was integrated
             */
            point_id: number;
            /** Sample Count */
            sample_count: number;
        };
        /**
         * DeviceHealth
         * @description A device's health verdict: healthy, unhealthy, or unknown (None, shown as not available).
         *     Decided by the site profile's device health checks.
         */
        DeviceHealth: {
            /**
             * Healthy
             * @description None when it can't be judged, e.g. no readings yet
             */
            healthy: boolean | null;
            /**
             * Reason
             * @description Why it is unhealthy or unknown, for a tooltip
             */
            reason?: string | null;
        };
        /**
         * DeviceHealthStatus
         * @description Reachability of a device. The top-level host/port/reachable/latency_ms/error describe the
         *     path the poller reads through (the aggregator when read_from_aggregator, else the device);
         *     `aggregator` and `device` hold both probes.
         */
        DeviceHealthStatus: {
            /** @description Probe of the site aggregator */
            aggregator: components["schemas"]["ReachabilityProbe"];
            /** @description Probe of the device's own host/port */
            device: components["schemas"]["ReachabilityProbe"];
            /** Device Id */
            device_id: number;
            /** Error */
            error?: string | null;
            /** Host */
            host: string;
            /** Latency Ms */
            latency_ms?: number | null;
            /** Name */
            name: string;
            /** Poll Enabled */
            poll_enabled: boolean;
            /** Port */
            port: number;
            /** Reachable */
            reachable: boolean;
            /** Read From Aggregator */
            read_from_aggregator: boolean;
        };
        /**
         * DevicePointCreateRequest
         * @description Request model for creating a device point directly (Config-free).
         */
        DevicePointCreateRequest: {
            /** Address */
            address?: number | null;
            /** Bitfield Detail */
            bitfield_detail?: {
                [key: string]: string;
            } | null;
            /**
             * Byte Order
             * @default big
             */
            byte_order: string;
            /**
             * Category
             * @default NATIVE
             * @enum {string}
             */
            category: "NATIVE" | "STANDARDIZED" | "VIRTUAL";
            /**
             * Class
             * @description Signal class: ANALOG (metered/continuous), BINARY (state/status/flags), ALARM (warning/fault/error/trip), CONTROL (setpoint/command/config)
             */
            class?: ("ANALOG" | "BINARY" | "ALARM" | "CONTROL") | null;
            /**
             * Data Type
             * @description Register interpretation. Width is encoded in the type (e.g. enum32, bitfield16); `size` must match register_size(data_type).
             * @enum {string}
             */
            data_type: "bool" | "uint16" | "int16" | "uint32" | "int32" | "uint64" | "int64" | "float32" | "float64" | "raw" | "enum16" | "enum32" | "bitfield16" | "bitfield32" | "status_word16" | "status_word32";
            /** Enum Detail */
            enum_detail?: {
                [key: string]: string;
            } | null;
            /** Name */
            name: string;
            /** Poll Kind */
            poll_kind?: ("holding" | "input" | "coils") | null;
            /**
             * Record Enabled
             * @description Whether the poller stores this point's readings. Only NATIVE points can be false. On a bulk upsert of an existing point, leaving it out keeps the current value
             * @default true
             */
            record_enabled: boolean;
            /** Scale Factor */
            scale_factor?: number | null;
            /**
             * Severity
             * @description Severity: HIGH, MEDIUM or LOW
             */
            severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /** Size */
            size: number;
            /** Unit */
            unit?: string | null;
            /**
             * Word Order
             * @default msw_first
             */
            word_order: string;
        };
        /**
         * DevicePointResponse
         * @description Response model for a device point.
         */
        DevicePointResponse: {
            /**
             * Address
             * @description Point address
             */
            address: number;
            /**
             * Bitfield Detail
             * @description Bitfield detail mapping
             */
            bitfield_detail?: {
                [key: string]: string;
            } | null;
            /**
             * Byte Order
             * @description Byte order within each register: big or little
             * @default big
             */
            byte_order: string;
            /**
             * Category
             * @description Point category: NATIVE, STANDARDIZED, or VIRTUAL
             * @default NATIVE
             */
            category: string;
            /**
             * Class
             * @description Signal class: ANALOG (metered/continuous), BINARY (state/status/flags), ALARM (warning/fault/error/trip), CONTROL (setpoint/command/config)
             */
            class?: ("ANALOG" | "BINARY" | "ALARM" | "CONTROL") | null;
            /**
             * Data Type
             * @description Data type
             */
            data_type: string;
            /**
             * Deleted At
             * @description Soft-delete timestamp; null means active
             */
            deleted_at?: string | null;
            /**
             * Device Id
             * @description Device ID
             */
            device_id: number;
            /**
             * Enum Detail
             * @description Enum detail mapping
             */
            enum_detail?: {
                [key: string]: string;
            } | null;
            /**
             * Id
             * @description Primary key
             */
            id: number;
            /**
             * Name
             * @description Point name
             */
            name: string;
            /**
             * Poll Kind
             * @description Register type: holding, input, or coils
             */
            poll_kind?: string | null;
            /**
             * Profile Point Description
             * @description VIRTUAL points owned by the site profile only: what the profile's code computes, in place of a virtual_definition (from the declaration's description)
             */
            profile_point_description?: string | null;
            /**
             * Profile Point Key
             * @description VIRTUAL points owned by the site profile only: the key of the virtual point its profile.py declares. Its values are computed by the profile's code and stored every poll interval; it has no virtual_definition and can't be edited or deleted through the API (409)
             */
            profile_point_key?: string | null;
            /**
             * Record Enabled
             * @description Whether the poller stores this point's readings (NATIVE points only can be false)
             * @default true
             */
            record_enabled: boolean;
            /**
             * Scale Factor
             * @description Scale factor
             */
            scale_factor?: number | null;
            /**
             * Severity
             * @description Severity: HIGH, MEDIUM or LOW
             */
            severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /**
             * Site Id
             * @description Site ID
             */
            site_id: number;
            /**
             * Size
             * @description Point size
             */
            size: number;
            /**
             * Source Point Id
             * @description STANDARDIZED points only: the NATIVE point on the same device whose readings this point shows (times scale_factor, in unit). Set with PUT .../{point_id}/link; null means unlinked
             */
            source_point_id?: number | null;
            /**
             * Unit
             * @description Unit
             */
            unit?: string | null;
            /**
             * Virtual Definition
             * @description VIRTUAL points only: how the value is computed from other points
             */
            virtual_definition?: (components["schemas"]["VirtualConditionDefinition-Output"] | components["schemas"]["VirtualCalculationDefinition"]) | null;
            /**
             * Word Order
             * @description Word order for multi-register types
             * @default msw_first
             */
            word_order: string;
        };
        /**
         * DevicePointUpdateRequest
         * @description Request model for updating a device point.
         */
        DevicePointUpdateRequest: {
            /** Address */
            address?: number | null;
            /** Bitfield Detail */
            bitfield_detail?: {
                [key: string]: string;
            } | null;
            /** Byte Order */
            byte_order?: string | null;
            /**
             * Class
             * @description Signal class: ANALOG (metered/continuous), BINARY (state/status/flags), ALARM (warning/fault/error/trip), CONTROL (setpoint/command/config)
             */
            class?: ("ANALOG" | "BINARY" | "ALARM" | "CONTROL") | null;
            /**
             * Data Type
             * @description Register interpretation. Width is encoded in the type (e.g. enum32, bitfield16); `size` must match register_size(data_type).
             */
            data_type?: ("bool" | "uint16" | "int16" | "uint32" | "int32" | "uint64" | "int64" | "float32" | "float64" | "raw" | "enum16" | "enum32" | "bitfield16" | "bitfield32" | "status_word16" | "status_word32") | null;
            /** Enum Detail */
            enum_detail?: {
                [key: string]: string;
            } | null;
            /** Name */
            name?: string | null;
            /** Poll Kind */
            poll_kind?: ("holding" | "input" | "coils") | null;
            /**
             * Record Enabled
             * @description Whether the poller stores this point's readings. Only NATIVE points can be false; turning it off is refused (409) while a standardized link, virtual point or user alarm reads the point
             */
            record_enabled?: boolean | null;
            /** Scale Factor */
            scale_factor?: number | null;
            /**
             * Severity
             * @description Severity: HIGH, MEDIUM or LOW
             */
            severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /** Size */
            size?: number | null;
            /** Unit */
            unit?: string | null;
            /** Word Order */
            word_order?: string | null;
        };
        /**
         * DevicePointsBulkRequest
         * @description Bulk upsert: create new points and update existing ones (matched by name) in one call.
         */
        DevicePointsBulkRequest: {
            /** Points */
            points: components["schemas"]["DevicePointCreateRequest"][];
        };
        /**
         * DevicePointsCategoryGrouped
         * @description Device points grouped by category.
         */
        DevicePointsCategoryGrouped: {
            /** Native */
            native?: components["schemas"]["DevicePointResponse"][];
            /** Standardized */
            standardized?: components["schemas"]["DevicePointResponse"][];
            /** Virtual */
            virtual?: components["schemas"]["DevicePointResponse"][];
        };
        /**
         * DeviceScanRanges
         * @description Scan ranges categorized by register type.
         */
        DeviceScanRanges: {
            /** Coils */
            coils?: components["schemas"]["RegisterRange"][];
            /** Holding */
            holding?: components["schemas"]["RegisterRange"][];
            /** Input */
            input?: components["schemas"]["RegisterRange"][];
        };
        /**
         * DeviceUpdate
         * @description Request model for updating a device.
         */
        DeviceUpdate: {
            /**
             * Description
             * @description Device description
             */
            description?: string | null;
            /**
             * Host
             * @description Device hostname or IP address
             */
            host?: string | null;
            /**
             * Modbus Address Mode
             * @description zero_based: use addresses as-is; one_based: subtract 1 before sending to pymodbus
             */
            modbus_address_mode?: ("zero_based" | "one_based") | null;
            /**
             * Model
             * @description Device model
             */
            model?: string | null;
            /**
             * Name
             * @description Device name/identifier
             */
            name?: string | null;
            /**
             * Poll Enabled
             * @description Whether polling is enabled for this device
             */
            poll_enabled?: boolean | null;
            /**
             * Port
             * @description Device port
             */
            port?: number | null;
            /**
             * Protocol
             * @description Communication protocol
             */
            protocol?: ("Modbus" | "DNP") | null;
            /**
             * Read From Aggregator
             * @description Whether to read from edge aggregator
             */
            read_from_aggregator?: boolean | null;
            /** @description Updated scan ranges (does not lock) */
            scan_ranges?: components["schemas"]["DeviceScanRanges"] | null;
            /**
             * Server Address
             * @description Modbus unit id, 1-255
             */
            server_address?: number | null;
            /**
             * Timeout
             * @description Optional timeout (seconds); must be > 0, unset = MODBUS_TIMEOUT_S
             */
            timeout?: number | null;
            /**
             * Type
             * @description Device type. Case-insensitive on input; stored uppercase.
             */
            type?: ("BESS" | "ES" | "INVERTER" | "PV" | "GENERATOR" | "LOADBANK" | "RELAY" | "IED" | "METER" | "RTAC") | null;
            /**
             * Vendor
             * @description Device vendor
             */
            vendor?: string | null;
        };
        /**
         * DeviceWithPoints
         * @description Device response with its device points grouped by category.
         */
        DeviceWithPoints: {
            /**
             * Created At
             * Format: date-time
             * @description Timestamp when device was created
             */
            created_at: string;
            /**
             * Deleted At
             * @description Soft-delete timestamp; null means active
             */
            deleted_at?: string | null;
            /**
             * Description
             * @description Device description
             */
            description?: string | null;
            /**
             * Device Id
             * @description Device ID
             */
            device_id: number;
            /**
             * Host
             * @description Device hostname or IP address
             */
            host: string;
            /**
             * Modbus Address Mode
             * @description zero_based or one_based — controls pymodbus address offset
             * @default zero_based
             */
            modbus_address_mode: string;
            /**
             * Model
             * @description Device model
             */
            model?: string | null;
            /**
             * Name
             * @description Device name
             */
            name: string;
            points?: components["schemas"]["DevicePointsCategoryGrouped"];
            /**
             * Poll Enabled
             * @description Whether polling is enabled for this device
             * @default true
             */
            poll_enabled: boolean;
            /**
             * Port
             * @description Device port
             */
            port: number;
            /**
             * Protocol
             * @description Communication protocol
             */
            protocol: string;
            /**
             * Read From Aggregator
             * @description Whether to read from edge aggregator
             * @default true
             */
            read_from_aggregator: boolean;
            /** @description Auto-computed or manually locked scan ranges */
            scan_ranges?: components["schemas"]["DeviceScanRanges"] | null;
            /**
             * Scan Ranges Locked
             * @description Whether scan ranges are locked against auto-recompute
             * @default false
             */
            scan_ranges_locked: boolean;
            /**
             * Server Address
             * @description Server address
             */
            server_address: number;
            /**
             * Site Id
             * @description Site ID (4-digit number)
             */
            site_id: number;
            /**
             * Timeout
             * @description Optional timeout (seconds)
             */
            timeout?: number | null;
            /**
             * Type
             * @description Device type
             */
            type: string;
            /**
             * Updated At
             * Format: date-time
             * @description Timestamp when device was last updated
             */
            updated_at: string;
            /**
             * Vendor
             * @description Device vendor
             */
            vendor?: string | null;
        };
        /**
         * EdgeDeviceBatch
         * @description The readings of one device at one moment, as read on site.
         */
        EdgeDeviceBatch: {
            /** Device Id */
            device_id: number;
            /** Readings */
            readings: components["schemas"]["EdgePointValue"][];
            /**
             * Timestamp
             * Format: date-time
             * @description When the box read the device (its clock, with offset)
             */
            timestamp: string;
        };
        /**
         * EdgeDeviceHealth
         * @description A device's read health as its site's box last reported it.
         */
        EdgeDeviceHealth: {
            /**
             * Checked At
             * Format: date-time
             */
            checked_at: string;
            /** Device Id */
            device_id: number;
            /** Device Name */
            device_name: string;
            /** Error */
            error: string | null;
            /** Last Ok At */
            last_ok_at: string | null;
            /**
             * Reported At
             * Format: date-time
             * @description When backend-ot received the report
             */
            reported_at: string;
            /**
             * State
             * @enum {string}
             */
            state: "ok" | "partial" | "failing";
        };
        /**
         * EdgeDeviceStatus
         * @description How the box last read one device of its plan.
         */
        EdgeDeviceStatus: {
            /**
             * Checked At
             * Format: date-time
             * @description When the box last tried to read it (its clock)
             */
            checked_at: string;
            /** Device Id */
            device_id: number;
            /**
             * Error
             * @description The latest read error, when the state isn't ok
             */
            error?: string | null;
            /**
             * Last Ok At
             * @description When the box last read it completely; null = not since the box started
             */
            last_ok_at?: string | null;
            /**
             * State
             * @description ok = every scan range read; partial = some failed; failing = none read
             * @enum {string}
             */
            state: "ok" | "partial" | "failing";
        };
        /**
         * EdgeFingerprintResponse
         * @description The current fingerprint only: the box's cheap 'is my plan current?' check.
         */
        EdgeFingerprintResponse: {
            /**
             * Fingerprint
             * @description '<count>@<latest>': count = the plan's NATIVE points; latest = the newest updated_at among those points, their devices and the box's pairing, in UTC (e.g. '415@2026-12-08T14:03:22Z'). Computed by backend-ot only: a box keeps it as given and compares it as a string.
             */
            fingerprint: string;
        };
        /**
         * EdgeMuxResponse
         * @description A site's paired box: its settings and what it last reported. The token is never returned.
         */
        EdgeMuxResponse: {
            /** Aggregator Host */
            aggregator_host: string | null;
            /** Aggregator Port */
            aggregator_port: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Current Fingerprint
             * @description The site's plan fingerprint now
             */
            current_fingerprint: string;
            /**
             * Devices
             * @description How the box last read each device of its plan, by device name
             */
            devices?: components["schemas"]["EdgeDeviceHealth"][];
            /**
             * Last Fingerprint
             * @description The plan fingerprint it last reported working with
             */
            last_fingerprint?: string | null;
            /**
             * Last Reading At
             * @description Source time of the newest reading it delivered
             */
            last_reading_at?: string | null;
            /**
             * Last Seen At
             * @description When the box last called the cloud
             */
            last_seen_at?: string | null;
            /**
             * Last Used At
             * @description When the box's token was last accepted (updated at most once a minute)
             */
            last_used_at?: string | null;
            /**
             * Last Used Ip
             * @description The address the box last called from
             */
            last_used_ip?: string | null;
            /** Name */
            name: string;
            /**
             * Queue Depth
             * @description Batches waiting in its queue, as last reported
             */
            queue_depth?: number | null;
            /** Site Id */
            site_id: number;
            /**
             * Software Version
             * @description The edge mux version it last reported
             */
            software_version?: string | null;
            /**
             * Token Prefix
             * @description The token's first characters, to recognise it
             */
            token_prefix: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * EdgeMuxSettings
         * @description Pair a box with a site, or change the pairing's settings.
         */
        EdgeMuxSettings: {
            /**
             * Aggregator Host
             * @description The site aggregator on the site network, for devices that read from the aggregator; null = those devices are read at their own host
             */
            aggregator_host?: string | null;
            /**
             * Aggregator Port
             * @description Modbus TCP port of the site aggregator
             * @default 502
             */
            aggregator_port: number;
            /**
             * Name
             * @description A label for the box, e.g. its serial number
             */
            name: string;
        };
        /**
         * EdgeMuxTokenResponse
         * @description The box's token, shown once: on pairing and on rotation. Only its hash is stored.
         */
        EdgeMuxTokenResponse: {
            mux: components["schemas"]["EdgeMuxResponse"];
            /**
             * Token
             * @description Put this on the box (EDGE_TOKEN); it cannot be shown again
             */
            token: string;
        };
        /**
         * EdgePointValue
         * @description One point's decoded value; null when the box could not read or decode it.
         */
        EdgePointValue: {
            /** Device Point Id */
            device_point_id: number;
            /** Value */
            value: number | null;
        };
        /**
         * EdgePollDevice
         * @description One device to read on site, with the address the box reaches it at.
         */
        EdgePollDevice: {
            /** Device Id */
            device_id: number;
            /**
             * Host
             * @description Where the box reads this device: the site aggregator or the device itself
             */
            host: string;
            /**
             * Modbus Address Mode
             * @description zero_based or one_based (one_based reads address - 1)
             */
            modbus_address_mode: string;
            /** Name */
            name: string;
            /** Points */
            points: components["schemas"]["EdgePollPoint"][];
            /** Port */
            port: number;
            /** @description The register blocks to read; their values make one map */
            scan_ranges: components["schemas"]["DeviceScanRanges"];
            /**
             * Server Address
             * @description Modbus unit id
             */
            server_address: number;
            /**
             * Timeout
             * @description Read timeout in seconds; null = the box's default
             */
            timeout?: number | null;
        };
        /**
         * EdgePollPlan
         * @description Everything the paired box reads, and the fingerprint of this list.
         */
        EdgePollPlan: {
            /**
             * Devices
             * @description Poll-enabled devices with scan ranges and at least one NATIVE point
             */
            devices: components["schemas"]["EdgePollDevice"][];
            /**
             * Fingerprint
             * @description '<count>@<latest>': count = the plan's NATIVE points; latest = the newest updated_at among those points, their devices and the box's pairing, in UTC (e.g. '415@2026-12-08T14:03:22Z'). Computed by backend-ot only: a box keeps it as given and compares it as a string.
             */
            fingerprint: string;
            /** Site Id */
            site_id: number;
        };
        /**
         * EdgePollPoint
         * @description One NATIVE point: where its value is in the device's registers and how to decode it.
         */
        EdgePollPoint: {
            /**
             * Address
             * @description First register, in the device's address mode
             */
            address: number;
            /**
             * Byte Order
             * @description 'little' is little-endian; any other value is big-endian
             */
            byte_order: string;
            /**
             * Data Type
             * @description Decode type, e.g. uint16, int32, float32, bool
             */
            data_type: string;
            /**
             * Device Point Id
             * @description The id a reading of this point is reported under
             */
            device_point_id: number;
            /** Name */
            name: string;
            /**
             * Record Enabled
             * @description false: read but never reported
             */
            record_enabled: boolean;
            /**
             * Scale Factor
             * @description Multiply the decoded number by this (null = 1)
             */
            scale_factor?: number | null;
            /**
             * Size
             * @description Registers the value spans
             */
            size: number;
            /**
             * Word Order
             * @description 'lsw_first' reverses the registers; any other value is msw_first
             */
            word_order: string;
        };
        /**
         * EdgeReadingsResult
         * @description What was stored. Rejected readings are dropped for good: the box doesn't resend them.
         */
        EdgeReadingsResult: {
            /**
             * Fingerprint
             * @description The current fingerprint: when it differs from the box's, fetch the plan
             */
            fingerprint: string;
            /**
             * Latest Timestamp
             * @description Source time of the newest batch stored
             */
            latest_timestamp?: string | null;
            /**
             * Rejected Batches
             * @description Batches dropped whole: their device is no longer in the plan, or their time is in the future
             */
            rejected_batches: number;
            /**
             * Rejected Point Ids
             * @description Points no longer in the plan (deleted, moved or not NATIVE); their readings were dropped
             */
            rejected_point_ids: number[];
            /**
             * Stored
             * @description Readings stored (or already stored by an earlier upload)
             */
            stored: number;
        };
        /**
         * EdgeReadingsUpload
         * @description Batches read with one poll plan, oldest first; the box sends its backlog in several uploads.
         */
        EdgeReadingsUpload: {
            /** Batches */
            batches: components["schemas"]["EdgeDeviceBatch"][];
            /**
             * Fingerprint
             * @description The plan fingerprint these were read with
             */
            fingerprint: string;
            /**
             * Queue Depth
             * @description Batches still waiting in the box's queue after this upload
             */
            queue_depth?: number | null;
        };
        /**
         * EdgeStatusReport
         * @description The box's periodic report: sent even when nothing can be read, which uploads can't show.
         */
        EdgeStatusReport: {
            /** Devices */
            devices: components["schemas"]["EdgeDeviceStatus"][];
            /**
             * Fingerprint
             * @description The plan fingerprint the box holds
             */
            fingerprint: string;
            /**
             * Queue Depth
             * @description Batches waiting in the box's queue
             */
            queue_depth: number;
        };
        /**
         * EdgeStatusResult
         * @description What was kept; devices no longer in the plan are dropped.
         */
        EdgeStatusResult: {
            /**
             * Fingerprint
             * @description The current fingerprint: when it differs from the box's, fetch the plan
             */
            fingerprint: string;
            /**
             * Rejected Device Ids
             * @description Devices not in the current plan; their status was dropped
             */
            rejected_device_ids: number[];
        };
        /** EnergySeriesResult */
        EnergySeriesResult: {
            /**
             * End Time
             * Format: date-time
             */
            end_time: string;
            /**
             * Energy Kwh
             * @description Sum of each device's total over the window, as site-energy-summary gives it
             */
            energy_kwh: number;
            /**
             * Series
             * @description Cumulative kWh since the window start, at the power points' own sample times. The site total first (id 0), one sample per poll cycle across devices; then one series per device, whose id is the power point it was integrated from.
             */
            series: components["schemas"]["PointTimeseries"][];
            /** Site Id */
            site_id: number;
            /**
             * Start Time
             * Format: date-time
             */
            start_time: string;
        };
        /** EnergySummaryResult */
        EnergySummaryResult: {
            /** Devices */
            devices?: components["schemas"]["DeviceEnergy"][];
            /**
             * End Time
             * Format: date-time
             */
            end_time: string;
            /**
             * Energy Kwh
             * @description Sum over devices
             */
            energy_kwh: number;
            /** Site Id */
            site_id: number;
            /**
             * Start Time
             * Format: date-time
             */
            start_time: string;
        };
        /**
         * FixedWindow
         * @description Explicit bounds, with a UTC offset.
         */
        FixedWindow: {
            /**
             * End Time
             * Format: date-time
             */
            end_time: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "fixed";
            /**
             * Start Time
             * Format: date-time
             */
            start_time: string;
        };
        /**
         * GaugePanel
         * @description One target's reduced value on a dial between min and max.
         */
        GaugePanel: {
            /** Decimals */
            decimals?: number | null;
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /**
             * Max
             * @default 100
             */
            max: number;
            /**
             * Min
             * @default 0
             */
            min: number;
            /**
             * Reduce
             * @default last
             * @enum {string}
             */
            reduce: "last" | "min" | "max" | "avg";
            /** Targets */
            targets: (components["schemas"]["PointTarget"] | components["schemas"]["SiteFunctionTarget"] | components["schemas"]["PvForecastTarget"] | components["schemas"]["LoadForecastTarget"])[];
            /** Thresholds */
            thresholds?: components["schemas"]["Threshold"][];
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "gauge";
            /** Unit */
            unit?: string | null;
        };
        /**
         * GridPosition
         * @description Where a panel sits: column x (from 0), row y, width w columns, height h rows; x + w fits the grid.
         */
        GridPosition: {
            /** H */
            h: number;
            /** W */
            w: number;
            /** X */
            x: number;
            /** Y */
            y: number;
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /**
         * HealthResponse
         * @description Response model for the Modbus health check (GET /health_modbus_client).
         */
        HealthResponse: {
            /** Detail */
            detail?: string | null;
            /**
             * Device Id
             * @description Modbus unit/slave ID
             */
            device_id: number;
            /** Host */
            host: string;
            /** Ok */
            ok: boolean;
            /** Port */
            port: number;
        };
        /**
         * HeatmapCell
         * @description The average of one hour's readings, in the requested time zone.
         */
        HeatmapCell: {
            /** Avg */
            avg: number;
            /**
             * Count
             * @description Readings averaged
             */
            count: number;
            /**
             * Day
             * Format: date
             * @description Local date
             */
            day: string;
            /**
             * Hour
             * @description Local hour of day (0-23)
             */
            hour: number;
        };
        /**
         * HeatmapPanel
         * @description One measured analog point's hourly average, day by hour of day, over the time range (computed
         *     by backend-ot from every reading, in the site's time zone).
         */
        HeatmapPanel: {
            /**
             * Color Max
             * @description Value drawn in the darkest colour; null: the highest average
             */
            color_max?: number | null;
            /**
             * Color Min
             * @description Value drawn in the lightest colour; null: the lowest average
             */
            color_min?: number | null;
            /** Decimals */
            decimals?: number | null;
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /** Targets */
            targets: components["schemas"]["PointTarget"][];
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "heatmap";
            /** Unit */
            unit?: string | null;
        };
        /** HeatmapResponse */
        HeatmapResponse: {
            /**
             * Cells
             * @description Hours with readings, oldest first
             */
            cells?: components["schemas"]["HeatmapCell"][];
            /**
             * End Time
             * Format: date-time
             */
            end_time: string;
            /** Point Id */
            point_id: number;
            /** Site Id */
            site_id: number;
            /**
             * Start Time
             * Format: date-time
             */
            start_time: string;
            /**
             * Tz
             * @description The time zone days and hours are in
             */
            tz: string;
        };
        /**
         * HistogramPanel
         * @description How often each measured analog point's readings fall in each of `bins` equal buckets between
         *     min and max (computed by backend-ot from every reading).
         */
        HistogramPanel: {
            /**
             * Bins
             * @default 20
             */
            bins: number;
            /** Decimals */
            decimals?: number | null;
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /**
             * Max
             * @description Upper edge of the last bucket; null: the highest reading
             */
            max?: number | null;
            /**
             * Min
             * @description Lower edge of the first bucket; null: the lowest reading
             */
            min?: number | null;
            /** Targets */
            targets: components["schemas"]["PointTarget"][];
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "histogram";
            /** Unit */
            unit?: string | null;
        };
        /**
         * HistogramPointCounts
         * @description One point's readings per bucket, plus those outside min..max.
         */
        HistogramPointCounts: {
            /**
             * Above
             * @description Readings above max
             * @default 0
             */
            above: number;
            /**
             * Below
             * @description Readings below min
             * @default 0
             */
            below: number;
            /**
             * Counts
             * @description Readings per bucket, lowest bucket first
             */
            counts: number[];
            /** Point Id */
            point_id: number;
            /**
             * Total
             * @description All readings in the window
             */
            total: number;
        };
        /** HistogramResponse */
        HistogramResponse: {
            /** Bin Width */
            bin_width?: number | null;
            /** Bins */
            bins: number;
            /**
             * End Time
             * Format: date-time
             */
            end_time: string;
            /**
             * Max
             * @description Upper edge of the last bucket; null when there are no readings
             */
            max?: number | null;
            /**
             * Min
             * @description Lower edge of the first bucket; null when there are no readings
             */
            min?: number | null;
            /** Points */
            points?: components["schemas"]["HistogramPointCounts"][];
            /** Site Id */
            site_id: number;
            /**
             * Start Time
             * Format: date-time
             */
            start_time: string;
        };
        /**
         * HistorianExportRequest
         * @description What to export from the Historian: the window, and the trends (each one CSV file).
         */
        HistorianExportRequest: {
            /**
             * End Time
             * @description Window end, with a UTC offset
             */
            end_time?: string | null;
            /**
             * Start Time
             * @description Window start, with a UTC offset
             */
            start_time?: string | null;
            /**
             * Time Range
             * @description Relative window ending now. Give it, or both start_time and end_time
             */
            time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
            /**
             * Trends
             * @description One CSV per trend; several come in one zip file
             */
            trends: components["schemas"]["HistorianExportTrend"][];
            /**
             * Tz
             * @description IANA time zone the timestamps are written in; default: the site's
             */
            tz?: string | null;
        };
        /**
         * HistorianExportTrend
         * @description One trend of a Historian export: one CSV file, one column per point.
         */
        HistorianExportTrend: {
            /**
             * Name
             * @description The trend's name; it names its CSV file
             */
            name: string;
            /**
             * Point Ids
             * @description Points of the site, one column each, in this order (a repeated id counts once)
             */
            point_ids: number[];
        };
        /**
         * HourlyCadence
         * @description Every hour, at this minute.
         */
        HourlyCadence: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "hourly";
            /**
             * Minute
             * @default 0
             */
            minute: number;
        };
        /** InverterAvailabilityResult */
        InverterAvailabilityResult: {
            /**
             * Availability Pct
             * @description online / total samples x 100; null if no readings
             */
            availability_pct?: number | null;
            /** Device Id */
            device_id: number;
            /** Device Name */
            device_name: string;
            /**
             * End Time
             * Format: date-time
             */
            end_time: string;
            /** Online Sample Count */
            online_sample_count: number;
            /**
             * Online States
             * @description State codes counted as available
             */
            online_states: number[];
            /** Sample Count */
            sample_count: number;
            /** Site Id */
            site_id: number;
            /**
             * Start Time
             * Format: date-time
             */
            start_time: string;
            /**
             * State Points
             * @description The state points that were evaluated
             */
            state_points: string[];
        };
        /**
         * KpiBlock
         * @description A row of headline numbers.
         */
        KpiBlock: {
            /**
             * Id
             * @description Identifier within the report: lower-case letters, digits, underscore
             */
            id: string;
            /** Items */
            items: (components["schemas"]["PointStatKpi"] | components["schemas"]["SiteFunctionKpi"])[];
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "kpi";
            /** Title */
            title?: string | null;
        };
        /** KpiResult */
        KpiResult: {
            /** Block Id */
            block_id: string;
            /**
             * Error
             * @description Why the block has no data; null when it resolved
             */
            error?: string | null;
            /** Items */
            items?: components["schemas"]["KpiValue"][];
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "kpi";
            /** Title */
            title?: string | null;
        };
        /** KpiValue */
        KpiValue: {
            /**
             * Error
             * @description Why this item has no value (e.g. the function failed)
             */
            error?: string | null;
            /** Label */
            label: string;
            /** Unit */
            unit?: string | null;
            /**
             * Value
             * @description Null when there was nothing to compute it from
             */
            value?: number | null;
        };
        /** LatestMeta */
        LatestMeta: {
            /** Device Id */
            device_id: number;
            /** Point Ids */
            point_ids?: number[] | null;
            /** Site Id */
            site_id: number;
            /** Total Count */
            total_count: number;
        };
        /** LatestResponse */
        LatestResponse: {
            meta: components["schemas"]["LatestMeta"];
            /** Readings */
            readings: {
                [key: string]: components["schemas"]["PointLatest"];
            };
        };
        /**
         * LatestTablePanel
         * @description The latest reading of each point target: name, value, unit and when it was read.
         */
        LatestTablePanel: {
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /**
             * Show Device
             * @default true
             */
            show_device: boolean;
            /**
             * Show Time
             * @default true
             */
            show_time: boolean;
            /** Targets */
            targets: components["schemas"]["PointTarget"][];
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "latest_table";
        };
        /** LiveStreamDeleteAllSessionsResponse */
        LiveStreamDeleteAllSessionsResponse: {
            /** Cancelled Active Sessions */
            cancelled_active_sessions: number;
            /** Deleted Count */
            deleted_count: number;
            /** Deleted Sessions */
            deleted_sessions: string[];
        };
        /** LiveStreamDeleteSessionResponse */
        LiveStreamDeleteSessionResponse: {
            /** Deleted */
            deleted: string;
        };
        /** LiveStreamRawRegistersParams */
        LiveStreamRawRegistersParams: {
            /**
             * Byte Order
             * @default big
             * @enum {string}
             */
            byte_order: "big" | "little";
            /**
             * Duration
             * @description Session length in seconds, max 1 hour
             * @default 3600
             */
            duration: number;
            /** End Address */
            end_address: number;
            /**
             * Host
             * @description Modbus device IP/hostname: a device registered on the site, or its aggregator
             */
            host: string;
            /**
             * Interval
             * @description Seconds between polls
             * @default 1
             */
            interval: number;
            /**
             * Kind
             * @default holding
             * @enum {string}
             */
            kind: "holding" | "input";
            /**
             * Modbus Address Mode
             * @description zero_based: address sent as-is; one_based: subtract 1 before sending to device
             * @default zero_based
             * @enum {string}
             */
            modbus_address_mode: "zero_based" | "one_based";
            /**
             * Port
             * @default 502
             */
            port: number;
            /**
             * Register Configs
             * @description Optional per-address config, e.g. {"1400": {"label": "voltage", "data_type": "float32"}}
             */
            register_configs?: {
                [key: string]: components["schemas"]["LiveStreamRawRegistersRegisterConfig"];
            } | null;
            /**
             * Server Address
             * @description Modbus unit/slave ID
             * @default 1
             */
            server_address: number;
            /**
             * Site Id
             * @description The site whose device is read; host:port must be one of its registered devices
             */
            site_id: number;
            /** Start Address */
            start_address: number;
            /**
             * Word Order
             * @default msw_first
             * @enum {string}
             */
            word_order: "msw_first" | "lsw_first";
        };
        /** LiveStreamRawRegistersRegisterConfig */
        LiveStreamRawRegistersRegisterConfig: {
            /** Byte Order */
            byte_order?: ("big" | "little") | null;
            /**
             * Data Type
             * @default int16
             * @enum {string}
             */
            data_type: "bool" | "uint16" | "int16" | "uint32" | "int32" | "uint64" | "int64" | "float32" | "float64" | "raw";
            /** Label */
            label?: string | null;
            /** Word Order */
            word_order?: ("msw_first" | "lsw_first") | null;
        };
        /** LiveStreamRegisterSnapshotEntry */
        LiveStreamRegisterSnapshotEntry: {
            /** Address */
            address: number;
            /**
             * Data Type
             * @default int16
             */
            data_type: string;
            /**
             * Label
             * @default unknown
             */
            label: string;
            /** Values */
            values: (number | null)[];
        };
        /** LiveStreamRegisterSnapshotResponse */
        LiveStreamRegisterSnapshotResponse: {
            /** Registers */
            registers: components["schemas"]["LiveStreamRegisterSnapshotEntry"][];
            /** Timestamps */
            timestamps: string[];
        };
        /** LiveStreamSessionInfo */
        LiveStreamSessionInfo: {
            /** Duration */
            duration: number;
            /** End Address */
            end_address: number;
            /** Host */
            host: string;
            /** Interval */
            interval: number;
            /**
             * Kind
             * @enum {string}
             */
            kind: "holding" | "input";
            /** Modbus Address Mode */
            modbus_address_mode: string;
            /** Port */
            port: number;
            /** Server Address */
            server_address: number;
            /** Session Id */
            session_id: string;
            /** Site Id */
            site_id: number;
            /** Start Address */
            start_address: number;
            /**
             * Status
             * @enum {string}
             */
            status: "active" | "stopped";
        };
        /** LiveStreamSessionsResponse */
        LiveStreamSessionsResponse: {
            /** Sessions */
            sessions: components["schemas"]["LiveStreamSessionInfo"][];
        };
        /** LiveStreamStopSessionResponse */
        LiveStreamStopSessionResponse: {
            /** Stopped */
            stopped: string;
        };
        /**
         * LivenessResponse
         * @description GET /healthz: the process is up. Served without a login, so it carries no configuration.
         */
        LivenessResponse: {
            /** Detail */
            detail?: string | null;
            /** Ok */
            ok: boolean;
        };
        /**
         * LoadForecastTarget
         * @description The site load forecast from intelli-gateway (site total only).
         */
        LoadForecastTarget: {
            /**
             * Color
             * @description #rrggbb; defaults to the panel's palette
             */
            color?: string | null;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "load_forecast";
            /**
             * Label
             * @description Defaults to the point's or series' name
             */
            label?: string | null;
            /**
             * Variable
             * @description The forecast variable, e.g. load_kw
             */
            variable: string;
        };
        /**
         * Location
         * @description Location model for site address details.
         */
        Location: {
            /**
             * City
             * @description City
             */
            city: string;
            /**
             * State
             * @description State/province
             */
            state: string;
            /**
             * Street
             * @description Street address
             */
            street: string;
            /**
             * Zip Code
             * @description Zip/postal code
             */
            zip_code: number;
        };
        /**
         * MonthlyCadence
         * @description On this day of every month (1 to 28, so every month has it).
         */
        MonthlyCadence: {
            /** Day Of Month */
            day_of_month: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "monthly";
            /**
             * Time
             * @description HH:MM on the site's clock (24 h)
             */
            time: string;
        };
        /**
         * PanelNumberSpec
         * @description A numeric option of a panel type: its bounds (null: unbounded) and default (null: none).
         */
        PanelNumberSpec: {
            /** Default */
            default?: number | null;
            /** Integer */
            integer: boolean;
            /** Maximum */
            maximum?: number | null;
            /** Minimum */
            minimum?: number | null;
        };
        /**
         * PanelTargetsSpec
         * @description What a panel type's targets may be, and how many it takes.
         */
        PanelTargetsSpec: {
            /**
             * Accepts
             * @enum {string}
             */
            accepts: "series" | "point" | "measured_point" | "status_point";
            /** Max Items */
            max_items: number;
            /** Min Items */
            min_items: number;
        };
        /**
         * PanelTypeSpec
         * @description One panel type, read from its panel model: what the UI may offer and backend-ot accepts.
         */
        PanelTypeSpec: {
            /**
             * Max Items
             * @description Most items of its other list options, by option (thresholds, device_ids)
             */
            max_items?: {
                [key: string]: number;
            };
            /**
             * Numbers
             * @description Its numeric options, by option
             */
            numbers?: {
                [key: string]: components["schemas"]["PanelNumberSpec"];
            };
            /** @description null: the panel takes no targets */
            targets: components["schemas"]["PanelTargetsSpec"] | null;
            /**
             * Type
             * @enum {string}
             */
            type: "timeseries" | "stat" | "gauge" | "latest_table" | "alarms" | "text" | "heatmap" | "bar_gauge" | "state_timeline" | "table" | "histogram" | "data_freshness";
        };
        /** PoiPowerResult */
        PoiPowerResult: {
            /**
             * Average Kw
             * @description Mean of the samples in the window; null if no readings
             */
            average_kw?: number | null;
            /**
             * End Time
             * Format: date-time
             */
            end_time: string;
            /**
             * Peak Kw
             * @description Highest POI active power in the window; null if no readings
             */
            peak_kw?: number | null;
            /** @description POI active power samples, oldest first */
            series: components["schemas"]["PointTimeseries"];
            /** Site Id */
            site_id: number;
            /**
             * Start Time
             * Format: date-time
             */
            start_time: string;
        };
        /** PointLatest */
        PointLatest: {
            /** Class */
            class?: ("ANALOG" | "BINARY" | "ALARM" | "CONTROL") | null;
            /** Data Type */
            data_type: string;
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Severity */
            severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /** Time */
            time?: string | null;
            /** Translated Value */
            translated_value?: string | {
                [key: string]: number;
            } | null;
            /** Unit */
            unit?: string | null;
            /** Value */
            value?: number | null;
        };
        /** PointSeries */
        PointSeries: {
            /** Point Id */
            point_id: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            source: "point";
        };
        /**
         * PointStatKpi
         * @description One statistic of one point over the window.
         */
        PointStatKpi: {
            /**
             * Label
             * @description Defaults to '<point> <stat>'
             */
            label?: string | null;
            /** Point Id */
            point_id: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            source: "point_stat";
            /**
             * Stat
             * @enum {string}
             */
            stat: "min" | "max" | "avg" | "first" | "last" | "count";
        };
        /** PointStatsRow */
        PointStatsRow: {
            /**
             * Bucket Start
             * @description Start of the hour/day (UTC); null for the whole window
             */
            bucket_start?: string | null;
            /** Device Id */
            device_id: number;
            /** Device Name */
            device_name: string;
            /** Point Id */
            point_id: number;
            /** Point Name */
            point_name: string;
            /** Unit */
            unit?: string | null;
            /** Values */
            values?: {
                [key: string]: number | null;
            };
        };
        /**
         * PointStatsTableBlock
         * @description A table of statistics per point, for the whole window or per hour/day (site time).
         */
        PointStatsTableBlock: {
            /**
             * Bucket
             * @default none
             * @enum {string}
             */
            bucket: "none" | "hour" | "day";
            /**
             * Id
             * @description Identifier within the report: lower-case letters, digits, underscore
             */
            id: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "point_stats_table";
            /** Point Ids */
            point_ids: number[];
            /** Stats */
            stats?: ("min" | "max" | "avg" | "first" | "last" | "count")[];
            /** Title */
            title?: string | null;
        };
        /** PointStatsTableResult */
        PointStatsTableResult: {
            /** Block Id */
            block_id: string;
            /**
             * Bucket
             * @default none
             * @enum {string}
             */
            bucket: "none" | "hour" | "day";
            /**
             * Error
             * @description Why the block has no data; null when it resolved
             */
            error?: string | null;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "point_stats_table";
            /**
             * Rows
             * @description By point (in the block's order), then bucket
             */
            rows?: components["schemas"]["PointStatsRow"][];
            /** Stats */
            stats?: ("min" | "max" | "avg" | "first" | "last" | "count")[];
            /** Title */
            title?: string | null;
        };
        /**
         * PointTarget
         * @description A point of the site, or one bit of a bitfield/status point.
         */
        PointTarget: {
            /**
             * Bit
             * @description One bit of a bitfield point; null for the whole value
             */
            bit?: number | null;
            /**
             * Color
             * @description #rrggbb; defaults to the panel's palette
             */
            color?: string | null;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "point";
            /**
             * Label
             * @description Defaults to the point's or series' name
             */
            label?: string | null;
            /** Point Id */
            point_id: number;
        };
        /** PointTimeseries */
        PointTimeseries: {
            /** Bit Labels */
            bit_labels?: string[] | null;
            /** Class */
            class?: ("ANALOG" | "BINARY" | "ALARM" | "CONTROL") | null;
            /**
             * Count
             * @default 0
             */
            count: number;
            /** Data Type */
            data_type: string;
            /** Enum Map */
            enum_map?: {
                [key: string]: string;
            } | null;
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Severity */
            severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /** Timeseries */
            timeseries?: components["schemas"]["TimeseriesPoint"][];
            /** Unit */
            unit?: string | null;
        };
        /**
         * PointsCsvChange
         * @description A point the import updates, and which of its CSV columns change.
         */
        PointsCsvChange: {
            /**
             * Fields
             * @description Changed CSV columns; "restored" when it was deleted
             */
            fields: string[];
            /** Name */
            name: string;
        };
        /**
         * PointsCsvImportResult
         * @description What a points CSV import does (dry run) or did (applied).
         */
        PointsCsvImportResult: {
            /**
             * Applied
             * @description False for a dry run (nothing written)
             */
            applied: boolean;
            /**
             * Created
             * @description New point names
             */
            created: string[];
            /**
             * Deleted
             * @description Points soft-deleted by this import (applied only)
             */
            deleted: string[];
            /**
             * Errors
             * @description Problems in the file; an import with any applies nothing
             */
            errors: components["schemas"]["PointsCsvProblem"][];
            /**
             * Missing
             * @description The device's NATIVE points that aren't in the file (deleted with delete_missing)
             */
            missing: string[];
            /** Unchanged */
            unchanged: string[];
            /** Updated */
            updated: components["schemas"]["PointsCsvChange"][];
        };
        /**
         * PointsCsvProblem
         * @description One problem with an imported points CSV.
         */
        PointsCsvProblem: {
            /**
             * Column
             * @description The CSV column, when the problem is one cell
             */
            column?: string | null;
            /**
             * Line
             * @description Line in the file (1 = the header); null for the whole file
             */
            line?: number | null;
            /** Message */
            message: string;
        };
        /**
         * PowerSeriesResult
         * @description A power series summed from SPF points; export positive, import negative.
         */
        PowerSeriesResult: {
            /**
             * Average
             * @description Mean of the values in the window; null if no values
             */
            average?: number | null;
            /**
             * End Time
             * Format: date-time
             */
            end_time: string;
            /**
             * Peak
             * @description Highest value in the window; null if no values
             */
            peak?: number | null;
            /** @description The value at each poll timestamp, oldest first (id 0: computed) */
            series: components["schemas"]["PointTimeseries"];
            /** Site Id */
            site_id: number;
            /**
             * Start Time
             * Format: date-time
             */
            start_time: string;
            /**
             * Unit
             * @description kW or kvar
             */
            unit: string;
        };
        /**
         * PvArrayConfigResponse
         * @description The PV array behind a PV or INVERTER device.
         */
        PvArrayConfigResponse: {
            /**
             * Ac Capacity Kw
             * @description AC limit of the inverter(s) feeding this array, kW
             */
            ac_capacity_kw: number;
            /**
             * Azimuth Deg
             * @description Direction the modules face, degrees clockwise from north (180 = south)
             */
            azimuth_deg: number;
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Dc Capacity Kw
             * @description DC nameplate of the array, kW (kWp)
             */
            dc_capacity_kw: number;
            /** Device Id */
            device_id: number;
            /** Device Name */
            device_name: string;
            /**
             * Device Type
             * @enum {string}
             */
            device_type: "BESS" | "ES" | "INVERTER" | "PV" | "GENERATOR" | "LOADBANK" | "RELAY" | "IED" | "METER" | "RTAC";
            /** Site Id */
            site_id: number;
            /**
             * System Loss Pct
             * @description Lumped system losses, percent
             */
            system_loss_pct: number;
            /**
             * Temp Coefficient Pct Per C
             * @description Module power temperature coefficient, percent per degC
             */
            temp_coefficient_pct_per_c: number;
            /**
             * Tilt Deg
             * @description Module tilt from horizontal, degrees (0 = flat)
             */
            tilt_deg: number;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * PvArrayConfigUpsertRequest
         * @description The PV array behind a PV or INVERTER device: orientation, ratings and losses.
         */
        PvArrayConfigUpsertRequest: {
            /**
             * Ac Capacity Kw
             * @description AC limit of the inverter(s) feeding this array, kW
             */
            ac_capacity_kw: number;
            /**
             * Azimuth Deg
             * @description Direction the modules face, degrees clockwise from north (180 = south)
             */
            azimuth_deg: number;
            /**
             * Dc Capacity Kw
             * @description DC nameplate of the array, kW (kWp)
             */
            dc_capacity_kw: number;
            /**
             * System Loss Pct
             * @description Lumped system losses (soiling, wiring, mismatch, inverter), percent
             * @default 14
             */
            system_loss_pct: number;
            /**
             * Temp Coefficient Pct Per C
             * @description Module power temperature coefficient, percent per degC (negative)
             * @default -0.35
             */
            temp_coefficient_pct_per_c: number;
            /**
             * Tilt Deg
             * @description Module tilt from horizontal, degrees (0 = flat)
             */
            tilt_deg: number;
        };
        /**
         * PvForecastTarget
         * @description A PV forecast series from intelli-gateway: the site's, or one PV device's.
         */
        PvForecastTarget: {
            /**
             * Color
             * @description #rrggbb; defaults to the panel's palette
             */
            color?: string | null;
            /**
             * Device Id
             * @description A PV device; null for the site total or weather
             */
            device_id?: number | null;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "pv_forecast";
            /**
             * Label
             * @description Defaults to the point's or series' name
             */
            label?: string | null;
            /**
             * Variable
             * @description The forecast variable, e.g. pv_ac_kw or ghi
             */
            variable: string;
        };
        /**
         * ReachabilityProbe
         * @description One Modbus TCP connect attempt against a single host:port.
         */
        ReachabilityProbe: {
            /** Error */
            error?: string | null;
            /** Host */
            host: string;
            /** Latency Ms */
            latency_ms?: number | null;
            /** Port */
            port: number;
            /** Reachable */
            reachable: boolean;
        };
        /**
         * RegisterRange
         * @description A single Modbus read window.
         */
        RegisterRange: {
            /** Count */
            count: number;
            /** Start Index */
            start_index: number;
        };
        /**
         * ReportAlarm
         * @description One of the site's live alarms, which an alarm events table may pick.
         */
        ReportAlarm: {
            /** Id */
            id: number;
            /** Message */
            message: string;
            /** Name */
            name: string;
            /**
             * Severity
             * @enum {string}
             */
            severity: "HIGH" | "MEDIUM" | "LOW";
        };
        /** ReportCatalogResponse */
        ReportCatalogResponse: {
            /**
             * Alarms
             * @description The site's live alarms, by name
             */
            alarms?: components["schemas"]["ReportAlarm"][];
            /** Block Kinds */
            block_kinds: ("text" | "kpi" | "chart" | "point_stats_table" | "alarm_events_table")[];
            /**
             * Max Window Days
             * @default 92
             */
            max_window_days: number;
            /** Point Stats */
            point_stats: ("min" | "max" | "avg" | "first" | "last" | "count")[];
            /** Site Functions */
            site_functions?: components["schemas"]["ReportSiteFunction"][];
            /** Site Id */
            site_id: number;
            text_variables?: components["schemas"]["ReportTextVariables"];
            /** Timezone */
            timezone: string;
        };
        /**
         * ReportDefinition
         * @description A report: the window it covers and its blocks, in order.
         */
        ReportDefinition: {
            /** Blocks */
            blocks: (components["schemas"]["TextBlock"] | components["schemas"]["KpiBlock"] | components["schemas"]["ChartBlock"] | components["schemas"]["PointStatsTableBlock"] | components["schemas"]["AlarmEventsTableBlock"])[];
            /**
             * Schema Version
             * @default 1
             * @constant
             */
            schema_version: 1;
            /** Window */
            window: components["schemas"]["RollingWindow"] | components["schemas"]["CalendarWindow"] | components["schemas"]["FixedWindow"];
        };
        /**
         * ReportRunCreateRequest
         * @description Generate a report from a template, or from a definition given inline (an ad-hoc report).
         *     `window` replaces the definition's window for this run only (e.g. a custom time range).
         */
        ReportRunCreateRequest: {
            /** @description Generate from this definition (exactly one of template_id and definition) */
            definition?: components["schemas"]["ReportDefinition"] | null;
            /**
             * Name
             * @description Defaults to the template's name, or 'Custom report'
             */
            name?: string | null;
            /**
             * Template Id
             * @description Generate from this template (exactly one of template_id and definition)
             */
            template_id?: number | null;
            /**
             * Window
             * @description Overrides the definition's window for this run
             */
            window?: (components["schemas"]["RollingWindow"] | components["schemas"]["CalendarWindow"] | components["schemas"]["FixedWindow"]) | null;
        };
        /**
         * ReportRunResponse
         * @description A run with what it was generated from and, once it succeeded, the report itself.
         */
        ReportRunResponse: {
            definition: components["schemas"]["ReportDefinition"];
            /**
             * Error
             * @description Why the run failed; null otherwise
             */
            error?: string | null;
            /** Finished At */
            finished_at?: string | null;
            /** Id */
            id: number;
            /** Name */
            name: string;
            /**
             * Requested At
             * Format: date-time
             */
            requested_at: string;
            /** @description The report; set once the run succeeded */
            result?: components["schemas"]["ReportSnapshot"] | null;
            /**
             * Schedule Id
             * @description The schedule that generated it; null for one requested by hand
             */
            schedule_id?: number | null;
            /** Site Id */
            site_id: number;
            /** Started At */
            started_at?: string | null;
            /**
             * Status
             * @enum {string}
             */
            status: "queued" | "running" | "succeeded" | "failed";
            /**
             * Template Id
             * @description Null for an ad-hoc report, or when its template was deleted
             */
            template_id?: number | null;
            /** Template Version */
            template_version?: number | null;
            /**
             * Trigger
             * @enum {string}
             */
            trigger: "manual" | "schedule";
            /**
             * Window End
             * Format: date-time
             */
            window_end: string;
            /**
             * Window Start
             * Format: date-time
             */
            window_start: string;
        };
        /**
         * ReportRunSummary
         * @description A run without its report data (for lists).
         */
        ReportRunSummary: {
            /**
             * Error
             * @description Why the run failed; null otherwise
             */
            error?: string | null;
            /** Finished At */
            finished_at?: string | null;
            /** Id */
            id: number;
            /** Name */
            name: string;
            /**
             * Requested At
             * Format: date-time
             */
            requested_at: string;
            /**
             * Schedule Id
             * @description The schedule that generated it; null for one requested by hand
             */
            schedule_id?: number | null;
            /** Site Id */
            site_id: number;
            /** Started At */
            started_at?: string | null;
            /**
             * Status
             * @enum {string}
             */
            status: "queued" | "running" | "succeeded" | "failed";
            /**
             * Template Id
             * @description Null for an ad-hoc report, or when its template was deleted
             */
            template_id?: number | null;
            /** Template Version */
            template_version?: number | null;
            /**
             * Trigger
             * @enum {string}
             */
            trigger: "manual" | "schedule";
            /**
             * Window End
             * Format: date-time
             */
            window_end: string;
            /**
             * Window Start
             * Format: date-time
             */
            window_start: string;
        };
        /** ReportRunsDeleteResponse */
        ReportRunsDeleteResponse: {
            /**
             * Deleted
             * @description How many reports were deleted
             */
            deleted: number;
        };
        /** ReportScheduleCreateRequest */
        ReportScheduleCreateRequest: {
            /** Cadence */
            cadence: components["schemas"]["HourlyCadence"] | components["schemas"]["DailyCadence"] | components["schemas"]["WeeklyCadence"] | components["schemas"]["MonthlyCadence"];
            /**
             * Enabled
             * @default true
             */
            enabled: boolean;
            /**
             * Keep Days
             * @description Delete its reports older than this many days; null keeps them
             */
            keep_days?: number | null;
            /**
             * Keep Last
             * @description Keep at most this many of its reports (newest); null keeps all
             */
            keep_last?: number | null;
            /** Template Id */
            template_id: number;
            /**
             * Window Override
             * @description Replaces the template's window for these reports; null keeps it
             */
            window_override?: (components["schemas"]["RollingWindow"] | components["schemas"]["CalendarWindow"] | components["schemas"]["FixedWindow"]) | null;
        };
        /** ReportScheduleResponse */
        ReportScheduleResponse: {
            /** Cadence */
            cadence: components["schemas"]["HourlyCadence"] | components["schemas"]["DailyCadence"] | components["schemas"]["WeeklyCadence"] | components["schemas"]["MonthlyCadence"];
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Enabled */
            enabled: boolean;
            /** Id */
            id: number;
            /** Keep Days */
            keep_days?: number | null;
            /** Keep Last */
            keep_last?: number | null;
            /**
             * Last Run At
             * @description When it last queued a report
             */
            last_run_at?: string | null;
            /**
             * Next Run At
             * @description When it next generates (UTC); null while disabled
             */
            next_run_at?: string | null;
            /** Site Id */
            site_id: number;
            /** Template Id */
            template_id: number;
            /** Template Name */
            template_name: string;
            /**
             * Timezone
             * @description The site's time zone the cadence is in
             */
            timezone: string;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Window Override */
            window_override?: (components["schemas"]["RollingWindow"] | components["schemas"]["CalendarWindow"] | components["schemas"]["FixedWindow"]) | null;
        };
        /**
         * ReportScheduleUpdateRequest
         * @description Omitted fields keep their value; window_override, keep_last and keep_days take an explicit
         *     null to clear them.
         */
        ReportScheduleUpdateRequest: {
            /** Cadence */
            cadence?: (components["schemas"]["HourlyCadence"] | components["schemas"]["DailyCadence"] | components["schemas"]["WeeklyCadence"] | components["schemas"]["MonthlyCadence"]) | null;
            /** Enabled */
            enabled?: boolean | null;
            /** Keep Days */
            keep_days?: number | null;
            /** Keep Last */
            keep_last?: number | null;
            /** Window Override */
            window_override?: (components["schemas"]["RollingWindow"] | components["schemas"]["CalendarWindow"] | components["schemas"]["FixedWindow"]) | null;
        };
        /** ReportSiteFunction */
        ReportSiteFunction: {
            /**
             * Device Types
             * @description Device functions only; empty means every device
             */
            device_types?: ("BESS" | "ES" | "INVERTER" | "PV" | "GENERATOR" | "LOADBANK" | "RELAY" | "IED" | "METER" | "RTAC")[];
            /**
             * Kind
             * @description device functions need a device_id
             * @enum {string}
             */
            kind: "common" | "site" | "device";
            /** Name */
            name: string;
            /**
             * Numeric Fields
             * @description Top-level numeric fields of the result, usable as KPI items
             */
            numeric_fields?: string[];
            /**
             * Output
             * @description series: usable in a chart block
             * @enum {string}
             */
            output: "scalar" | "series";
            /** Summary */
            summary: string;
        };
        /**
         * ReportSnapshot
         * @description A generated report: the definition it was made from, its window and each block's data.
         */
        ReportSnapshot: {
            /**
             * Blocks
             * @description One per definition block, same order
             */
            blocks?: (components["schemas"]["TextResult"] | components["schemas"]["KpiResult"] | components["schemas"]["ChartResult"] | components["schemas"]["PointStatsTableResult"] | components["schemas"]["AlarmEventsTableResult"])[];
            definition: components["schemas"]["ReportDefinition"];
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
            /**
             * Schema Version
             * @default 1
             * @constant
             */
            schema_version: 1;
            /** Site Id */
            site_id: number;
            /** Site Name */
            site_name: string;
            /**
             * Timezone
             * @description The site's time zone when it was generated
             */
            timezone: string;
            /**
             * Window End
             * Format: date-time
             */
            window_end: string;
            /**
             * Window Start
             * Format: date-time
             */
            window_start: string;
        };
        /** ReportTemplateCreateRequest */
        ReportTemplateCreateRequest: {
            definition: components["schemas"]["ReportDefinition"];
            /**
             * Description
             * @default
             */
            description: string;
            /**
             * Name
             * @description Unique per site, ignoring case
             */
            name: string;
        };
        /** ReportTemplateResponse */
        ReportTemplateResponse: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            definition: components["schemas"]["ReportDefinition"];
            /** Description */
            description: string;
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Site Id */
            site_id: number;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /**
             * Version
             * @description Starts at 1; +1 each time the definition changes
             */
            version: number;
        };
        /**
         * ReportTemplateUpdateRequest
         * @description Omitted fields keep their value. Changing the definition bumps the version.
         */
        ReportTemplateUpdateRequest: {
            definition?: components["schemas"]["ReportDefinition"] | null;
            /** Description */
            description?: string | null;
            /** Name */
            name?: string | null;
        };
        /** ReportTextVariable */
        ReportTextVariable: {
            /** Description */
            description: string;
            /** Name */
            name: string;
        };
        /**
         * ReportTextVariables
         * @description What a text block can fill in: {<site variable>}, {device:<id>.<field>}, {point:<id>.<field>}.
         */
        ReportTextVariables: {
            /**
             * Device Fields
             * @description Written {device:<id>.<name>}, e.g. {device:12.name}
             */
            device_fields?: components["schemas"]["ReportTextVariable"][];
            /**
             * Point Fields
             * @description Written {point:<id>.<name>}, e.g. {point:34.max}; statistics cover the report's period
             */
            point_fields?: components["schemas"]["ReportTextVariable"][];
            /**
             * Site
             * @description Written {name}, e.g. {site_name}
             */
            site?: components["schemas"]["ReportTextVariable"][];
        };
        /**
         * RollingWindow
         * @description The `duration` ending when the report runs (e.g. the last 1D).
         */
        RollingWindow: {
            /**
             * Duration
             * @description 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M (30 days) or 3M (90 days)
             * @enum {string}
             */
            duration: "1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M";
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "rolling";
        };
        /**
         * RoundTripEfficiencyResult
         * @description Round trip efficiency of one BESS over a window, and the terms it was computed from.
         */
        RoundTripEfficiencyResult: {
            /**
             * Boundary
             * @enum {string}
             */
            boundary: "dc" | "ac" | "system";
            /**
             * Charged Kwh
             * @description Energy in (E_ch)
             */
            charged_kwh: number;
            /**
             * Discharged Kwh
             * @description Energy out (E_dis)
             */
            discharged_kwh: number;
            /**
             * Method
             * @description closed_cycle when SoC ended where it started; None when not computed
             */
            method: ("closed_cycle" | "soc_corrected") | null;
            /**
             * Round Trip Efficiency Pct
             * @description Set when status is ok or above_100_percent, else None
             */
            round_trip_efficiency_pct: number | null;
            /** Soc End Pct */
            soc_end_pct: number | null;
            /** Soc Start Pct */
            soc_start_pct: number | null;
            /**
             * Status
             * @enum {string}
             */
            status: "ok" | "above_100_percent" | "insufficient_throughput" | "soc_change_too_large" | "missing_soc_data";
            /**
             * Stored Energy Change Kwh
             * @description Delta S = (SoC end - start) / 100 * usable
             */
            stored_energy_change_kwh: number | null;
        };
        /**
         * SiteActiveAlarms
         * @description One site's active alarms (raised, not cleared), by severity.
         */
        SiteActiveAlarms: {
            /** High Count */
            high_count: number;
            /** Low Count */
            low_count: number;
            /** Medium Count */
            medium_count: number;
            /** Site Id */
            site_id: number;
        };
        /**
         * SiteComprehensiveResponse
         * @description Comprehensive site response with devices and their categorized points.
         */
        SiteComprehensiveResponse: {
            /**
             * Capacity
             * @description Site capacity
             */
            capacity: string;
            /**
             * Client Id
             * @description Client identifier
             */
            client_id: string;
            /** @description Geographic coordinates */
            coordinates?: components["schemas"]["Coordinates"] | null;
            /**
             * Created At
             * Format: date-time
             * @description Timestamp when site was created
             */
            created_at: string;
            /**
             * Description
             * @description Site description
             */
            description?: string | null;
            /**
             * Device Count
             * @description Number of devices at this site
             */
            device_count: number;
            /**
             * Devices
             * @description Devices with categorized points
             */
            devices?: components["schemas"]["DeviceWithPoints"][];
            /**
             * Last Update
             * Format: date-time
             * @description Timestamp of last update
             */
            last_update: string;
            /** @description Site location details */
            location?: components["schemas"]["Location"] | null;
            /**
             * Name
             * @description Site name
             */
            name: string;
            /**
             * Operator
             * @description Site operator
             */
            operator: string;
            /**
             * Site Id
             * @description Site ID (4-digit number)
             */
            site_id: number;
            /**
             * Updated At
             * Format: date-time
             * @description Timestamp when site was last updated
             */
            updated_at: string;
        };
        /**
         * SiteCreateRequest
         * @description Request model for creating a new site.
         */
        SiteCreateRequest: {
            /**
             * Acquisition Mode
             * @description Where the site's readings come from: 'cloud' (backend-ot polls the site's Modbus devices) or 'edge' (an edge mux on site pushes them; the cloud poller skips the site)
             * @default cloud
             * @enum {string}
             */
            acquisition_mode: "cloud" | "edge";
            /**
             * Capacity
             * @description Site capacity
             */
            capacity: string;
            /**
             * Client Id
             * @description Client identifier
             */
            client_id: string;
            /** @description Geographic coordinates */
            coordinates?: components["schemas"]["Coordinates"] | null;
            /**
             * Description
             * @description Optional site description
             */
            description?: string | null;
            /** @description Site location details */
            location: components["schemas"]["Location"];
            /**
             * Name
             * @description Site name
             */
            name: string;
            /**
             * Operator
             * @description Site operator
             */
            operator: string;
            /**
             * Profile
             * @description Site profile key selecting the site's endpoints (e.g. 'alpha_solar'); a profile belongs to at most one site. Omit for a site without site-specific code
             */
            profile?: string | null;
            /**
             * Timezone
             * @description IANA time zone of the site (e.g. 'America/Los_Angeles'); local days and report schedules resolve in it. Case-insensitive, US shorthands such as 'PT' accepted; stored canonical. Omit for UTC
             */
            timezone?: string | null;
        };
        /** SiteDashboardCreateRequest */
        SiteDashboardCreateRequest: {
            definition?: components["schemas"]["DashboardDefinition"];
            /**
             * Description
             * @default
             */
            description: string;
            /**
             * Name
             * @description Unique per site, ignoring case
             */
            name: string;
        };
        /**
         * SiteDashboardOrderRequest
         * @description Every dashboard of the site, in the order to show them.
         */
        SiteDashboardOrderRequest: {
            /** Dashboard Ids */
            dashboard_ids: number[];
        };
        /**
         * SiteDashboardRankingRequest
         * @description The site's ranked dashboards, best first: the first gets rank 1, the next 2, and so on.
         *     Dashboards not listed lose their rank (an empty list: none ranked).
         */
        SiteDashboardRankingRequest: {
            /**
             * Dashboard Ids
             * @description At most 5 dashboards of the site, each once
             */
            dashboard_ids: number[];
        };
        /** SiteDashboardResponse */
        SiteDashboardResponse: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            definition: components["schemas"]["DashboardDefinition"];
            /** Description */
            description: string;
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Position */
            position: number;
            /**
             * Problems
             * @description What no longer fits the site (e.g. a deleted point), each prefixed with its panel id; empty when all is well
             */
            problems?: string[];
            /**
             * Rank
             * @description Its place on the Sites page (1 first, unique per site); null: not shown there
             */
            rank: number | null;
            /** Site Id */
            site_id: number;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Version */
            version: number;
        };
        /**
         * SiteDashboardUpdateRequest
         * @description Omitted fields keep their value. `version` is the version being replaced: a save over a
         *     newer one (someone else saved in the meantime) is refused with 409.
         */
        SiteDashboardUpdateRequest: {
            definition?: components["schemas"]["DashboardDefinition"] | null;
            /** Description */
            description?: string | null;
            /** Name */
            name?: string | null;
            /**
             * Version
             * @description The version this edit was made on
             */
            version: number;
        };
        /**
         * SiteDeleteResponse
         * @description Response model for a deleted site.
         */
        SiteDeleteResponse: {
            /**
             * Mode
             * @description soft: site_id preserved and restorable; hard: permanently removed
             * @enum {string}
             */
            mode: "soft" | "hard";
            /**
             * Site Id
             * @description Deleted site ID
             */
            site_id: number;
        };
        /** SiteDevicesHealthResponse */
        SiteDevicesHealthResponse: {
            /** Devices */
            devices: components["schemas"]["DeviceHealthStatus"][];
            /** Reachable */
            reachable: number;
            /** Site Id */
            site_id: number;
            /** Total */
            total: number;
            /** Unreachable */
            unreachable: number;
        };
        /** SiteEndpointInfo */
        SiteEndpointInfo: {
            /**
             * Ai Assistant
             * @description intelli-gateway's AI assistant may use it; endpoints without it are hidden from the AI
             * @default false
             */
            ai_assistant: boolean;
            /**
             * Device Types
             * @description Device endpoints only: the device types it applies to; empty means every device
             */
            device_types?: ("BESS" | "ES" | "INVERTER" | "PV" | "GENERATOR" | "LOADBANK" | "RELAY" | "IED" | "METER" | "RTAC")[];
            /**
             * Kind
             * @description common/site: /site/{site_id}/{name}; device: /site/{site_id}/device/{device_id}/{name}
             * @enum {string}
             */
            kind: "common" | "site" | "device";
            /**
             * Method
             * @constant
             */
            method: "GET";
            /**
             * Name
             * @description Function name, the last URL segment; starts with its kind
             */
            name: string;
            /**
             * Output
             * @description series: the response has a `series` field (one PointTimeseries or a list), chartable next to device points
             * @default scalar
             * @enum {string}
             */
            output: "scalar" | "series";
            /**
             * Parameters
             * @description Query parameters it takes besides the time window (start_time, end_time, time_range, tz) and max_points
             */
            parameters?: components["schemas"]["SiteEndpointParameter"][];
            /** Summary */
            summary: string;
            /**
             * User Visible
             * @description Shown to users (historian and reports); False for an endpoint written only for the AI
             * @default true
             */
            user_visible: boolean;
        };
        /**
         * SiteEndpointParameter
         * @description One extra query parameter of a site function (from its params_model).
         */
        SiteEndpointParameter: {
            /** Default */
            default?: number | string | boolean | null;
            /** Description */
            description?: string | null;
            /** Maximum */
            maximum?: number | null;
            /** Minimum */
            minimum?: number | null;
            /** Name */
            name: string;
            /**
             * Required
             * @default false
             */
            required: boolean;
            /**
             * Type
             * @description JSON schema type: integer, number, string or boolean
             */
            type: string;
        };
        /** SiteEndpointsResponse */
        SiteEndpointsResponse: {
            /**
             * Endpoints
             * @description Endpoints declared in the site's profile.py
             */
            endpoints?: components["schemas"]["SiteEndpointInfo"][];
            /**
             * Profile
             * @description The site's profile key; null if the site has no profile (then no endpoints)
             */
            profile: string | null;
            /** Site Id */
            site_id: number;
        };
        /**
         * SiteFunctionKpi
         * @description One numeric field of a site function's result over the window (e.g. energy_kwh of
         *     site-energy-summary). The report catalog lists each function's numeric fields.
         */
        SiteFunctionKpi: {
            /**
             * Device Id
             * @description Required for a device function, not allowed otherwise
             */
            device_id?: number | null;
            /** Field */
            field: string;
            /** Function */
            function: string;
            /**
             * Label
             * @description Defaults to the field name
             */
            label?: string | null;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            source: "site_function";
        };
        /**
         * SiteFunctionSeries
         * @description Every series a series site function returns (e.g. site-poi-power).
         */
        SiteFunctionSeries: {
            /**
             * Device Id
             * @description Required for a device function, not allowed otherwise
             */
            device_id?: number | null;
            /** Function */
            function: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            source: "site_function";
        };
        /**
         * SiteFunctionTarget
         * @description One series of a series site function the site's profile offers.
         */
        SiteFunctionTarget: {
            /**
             * Color
             * @description #rrggbb; defaults to the panel's palette
             */
            color?: string | null;
            /**
             * Device Id
             * @description Required for a device function, not allowed otherwise
             */
            device_id?: number | null;
            /** Function */
            function: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "site_function";
            /**
             * Label
             * @description Defaults to the point's or series' name
             */
            label?: string | null;
            /**
             * Series Index
             * @description Which of the function's series (0: the first)
             * @default 0
             */
            series_index: number;
        };
        /**
         * SiteHealthResponse
         * @description The site's set ALARM points, per device, rolled up to the site.
         */
        SiteHealthResponse: {
            /**
             * Device Ids Filter
             * @description The devices evaluated; null means all of the site's
             */
            device_ids_filter?: number[] | null;
            /** Devices */
            devices?: components["schemas"]["DeviceAlarmStatus"][];
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
            /**
             * High Count
             * @default 0
             */
            high_count: number;
            /**
             * Highest Severity
             * @description The highest severity that is set; null if none is
             */
            highest_severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /**
             * Low Count
             * @default 0
             */
            low_count: number;
            /**
             * Medium Count
             * @default 0
             */
            medium_count: number;
            /**
             * Severity Filter
             * @description The severities evaluated; null means all (including points without a severity)
             */
            severity_filter?: ("HIGH" | "MEDIUM" | "LOW")[] | null;
            /** Site Id */
            site_id: number;
            /**
             * Unknown Count
             * @description ALARM points that have never reported a reading
             * @default 0
             */
            unknown_count: number;
        };
        /** SiteProfileInfo */
        SiteProfileInfo: {
            /**
             * Key
             * @description The profile key, the value of a site's `profile`
             */
            key: string;
            /**
             * Site Id
             * @description The site holding it (soft-deleted ones included); null if no site has it
             */
            site_id: number | null;
        };
        /**
         * SiteResponse
         * @description Response model for site data.
         */
        SiteResponse: {
            /**
             * Acquisition Mode
             * @description Where the site's readings come from: 'cloud' (backend-ot polls the site) or 'edge' (an edge mux on site pushes them)
             * @default cloud
             * @enum {string}
             */
            acquisition_mode: "cloud" | "edge";
            /**
             * Capacity
             * @description Site capacity
             */
            capacity: string;
            /**
             * Client Id
             * @description Client identifier
             */
            client_id: string;
            /** @description Geographic coordinates */
            coordinates?: components["schemas"]["Coordinates"] | null;
            /**
             * Created At
             * Format: date-time
             * @description Timestamp when site was created
             */
            created_at: string;
            /**
             * Deleted At
             * @description Soft-delete timestamp; null means active
             */
            deleted_at?: string | null;
            /**
             * Description
             * @description Site description
             */
            description?: string | null;
            /**
             * Device Count
             * @description Number of devices at this site
             */
            device_count: number;
            /**
             * Last Update
             * Format: date-time
             * @description Timestamp of last update
             */
            last_update: string;
            /** @description Site location details */
            location?: components["schemas"]["Location"] | null;
            /**
             * Name
             * @description Site name
             */
            name: string;
            /**
             * Operator
             * @description Site operator
             */
            operator: string;
            /**
             * Profile
             * @description Site profile key selecting the site's endpoints, unique per site; null if the site has no site-specific code
             */
            profile?: string | null;
            /**
             * Site Id
             * @description Site ID (4-digit number)
             */
            site_id: number;
            /**
             * Timezone
             * @description IANA time zone of the site (e.g. 'America/Los_Angeles'); local days and report schedules resolve in it
             * @default UTC
             */
            timezone: string;
            /**
             * Updated At
             * Format: date-time
             * @description Timestamp when site was last updated
             */
            updated_at: string;
        };
        /**
         * SiteSld
         * @description A site's single line diagram.
         */
        SiteSld: {
            /**
             * Buses
             * @default []
             */
            buses: components["schemas"]["SldBus"][];
            /**
             * Connections
             * @default []
             */
            connections: components["schemas"]["SldConnection"][];
            /** Nodes */
            nodes: components["schemas"]["SldNode"][];
            /**
             * Schema Version
             * @description Version of this format
             * @constant
             */
            schema_version: 1;
        };
        /**
         * SiteSldResponse
         * @description A site's stored single line diagram.
         */
        SiteSldResponse: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /**
             * Revision
             * @description Increments on every save; send it back to replace this diagram
             */
            revision: number;
            /** Site Id */
            site_id: number;
            sld: components["schemas"]["SiteSld"];
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * SiteSldUpsertRequest
         * @description Create or replace a site's single line diagram.
         */
        SiteSldUpsertRequest: {
            /**
             * Revision
             * @description The revision being replaced, as last read (409 if it is no longer current). Omit to create the site's first diagram
             */
            revision?: number | null;
            /** @description The whole diagram; it replaces the stored one */
            sld: components["schemas"]["SiteSld"];
        };
        /**
         * SiteUpdateRequest
         * @description Request model for updating a site.
         */
        SiteUpdateRequest: {
            /**
             * Acquisition Mode
             * @description Where the site's readings come from: 'cloud' (backend-ot polls the site's Modbus devices) or 'edge' (an edge mux on site pushes them; the cloud poller skips the site). Omit (or null) to keep the current one
             */
            acquisition_mode?: ("cloud" | "edge") | null;
            /**
             * Capacity
             * @description Site capacity
             */
            capacity?: string | null;
            /**
             * Client Id
             * @description Client identifier
             */
            client_id?: string | null;
            /** @description Geographic coordinates */
            coordinates?: components["schemas"]["Coordinates"] | null;
            /**
             * Description
             * @description Site description
             */
            description?: string | null;
            /** @description Site location details */
            location?: components["schemas"]["Location"] | null;
            /**
             * Name
             * @description Site name
             */
            name?: string | null;
            /**
             * Operator
             * @description Site operator
             */
            operator?: string | null;
            /**
             * Profile
             * @description Site profile key selecting the site's endpoints (e.g. 'alpha_solar'); a profile belongs to at most one site. Omit to keep the current one; null removes it
             */
            profile?: string | null;
            /**
             * Timezone
             * @description IANA time zone of the site (e.g. 'America/Los_Angeles'); local days and report schedules resolve in it. Case-insensitive, US shorthands such as 'PT' accepted; stored canonical. Omit (or null) to keep the current one
             */
            timezone?: string | null;
        };
        /**
         * SldBus
         * @description A horizontal bus bar on one row, spanning col_start..col_end.
         */
        SldBus: {
            /**
             * Col End
             * @description Grid column of the bus's right end; greater than col_start
             */
            col_end: number;
            /**
             * Col Start
             * @description Grid column of the bus's left end
             */
            col_start: number;
            /**
             * Id
             * @description Unique within the diagram (nodes and buses)
             */
            id: string;
            /**
             * Name
             * @description Label shown on the bus
             */
            name: string;
            /**
             * Row
             * @description Grid row of the bus
             */
            row: number;
            /**
             * Voltage
             * @description Nominal voltage label, e.g. '34.5 kV'
             */
            voltage?: string | null;
        };
        /**
         * SldConnection
         * @description A conductor between two elements (node or bus), by id.
         */
        SldConnection: {
            /**
             * From Id
             * @description Id of a node or bus
             */
            from_id: string;
            /**
             * To Id
             * @description Id of a node or bus
             */
            to_id: string;
        };
        /**
         * SldDeviceLink
         * @description The backend device an element shows values of, and which of its points fills each role.
         */
        SldDeviceLink: {
            /**
             * Device Id
             * @description A device of this site
             */
            device_id: number;
            /**
             * Points
             * @description Role -> point id of that device. An unmapped role shows as not available
             */
            points?: {
                [key: string]: number;
            };
        };
        /**
         * SldNode
         * @description One element of the diagram, drawn as a box centered on its grid cell.
         */
        SldNode: {
            /**
             * Col
             * @description Grid column of the element's center
             */
            col: number;
            /** @description Linked device for the element's info box; only meter, bess and pv elements take one */
            device?: components["schemas"]["SldDeviceLink"] | null;
            /**
             * Id
             * @description Unique within the diagram (nodes and buses)
             */
            id: string;
            /**
             * Name
             * @description Label shown on the element
             */
            name: string;
            /**
             * Rating
             * @description Rating label, e.g. '5 MVA' or '2 MW / 4 MWh'
             */
            rating?: string | null;
            /**
             * Row
             * @description Grid row of the element's center
             */
            row: number;
            /**
             * Type
             * @description What the element is; picks its icon
             * @enum {string}
             */
            type: "grid" | "poi" | "meter" | "transformer" | "breaker" | "switch" | "pv" | "inverter" | "bess" | "generator" | "wind" | "load" | "plant_controller";
            /**
             * Voltage
             * @description Nominal voltage label, e.g. '34.5 kV'
             */
            voltage?: string | null;
        };
        /**
         * SldNodeValues
         * @description One linked element's info box: a value per role, in display order, and the device health.
         */
        SldNodeValues: {
            /** Device Id */
            device_id: number;
            /** @description Only for element types that show health (bess, pv); null if the site declares no check */
            health?: components["schemas"]["DeviceHealth"] | null;
            /** Node Id */
            node_id: string;
            /**
             * Values
             * @description Every role of the element's type, in display order; null = not available
             */
            values: {
                [key: string]: components["schemas"]["SldValue"] | null;
            };
        };
        /**
         * SldNotFoundDetail
         * @description The 404 detail of the SLD routes: `error` says which thing is missing.
         */
        SldNotFoundDetail: {
            /**
             * Error
             * @description SiteSldNotFoundError: the site exists but has no diagram yet; NotFoundError: no such site
             * @enum {string}
             */
            error: "NotFoundError" | "SiteSldNotFoundError";
            /** Message */
            message: string;
        };
        /** SldNotFoundResponse */
        SldNotFoundResponse: {
            detail: components["schemas"]["SldNotFoundDetail"];
        };
        /**
         * SldValue
         * @description The latest reading of the point filling one role.
         */
        SldValue: {
            /**
             * Label
             * @description The enum label for an enum point, e.g. 'discharging'
             */
            label?: string | null;
            /** Point Id */
            point_id: number;
            /**
             * Time
             * @description When it was read; None if never read
             */
            time?: string | null;
            /**
             * Unit
             * @description Unit of `value`; power roles are converted to kW
             */
            unit?: string | null;
            /**
             * Value
             * @description Scaled value, in `unit`; None if never read
             */
            value?: number | null;
        };
        /**
         * SldValuesResponse
         * @description The live values of every SLD element linked to a device.
         */
        SldValuesResponse: {
            /**
             * Generated At
             * Format: date-time
             */
            generated_at: string;
            /** Nodes */
            nodes: components["schemas"]["SldNodeValues"][];
            /** Site Id */
            site_id: number;
            /**
             * Sld Revision
             * @description The SLD revision these links come from
             */
            sld_revision: number;
        };
        /**
         * StandardizedPointLinkRequest
         * @description Link a STANDARDIZED point to the NATIVE point on its device whose readings it shows.
         */
        StandardizedPointLinkRequest: {
            /**
             * Scale Factor
             * @description Source value x scale_factor = the standardized value; any finite number the user chooses
             * @default 1
             */
            scale_factor: number;
            /**
             * Source Point Id
             * @description An active NATIVE point on the same device, recorded or not (one that isn't recorded shows no readings until its recording is turned on)
             */
            source_point_id: number;
            /**
             * Unit
             * @description Unit of the standardized point's values, any text, e.g. 'kW'
             */
            unit?: string | null;
        };
        /**
         * StatPanel
         * @description One big number per target: its value over the dashboard's time range, reduced.
         */
        StatPanel: {
            /**
             * Decimals
             * @description null: automatic
             */
            decimals?: number | null;
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /**
             * Reduce
             * @default last
             * @enum {string}
             */
            reduce: "last" | "min" | "max" | "avg";
            /**
             * Show Sparkline
             * @default true
             */
            show_sparkline: boolean;
            /** Targets */
            targets: (components["schemas"]["PointTarget"] | components["schemas"]["SiteFunctionTarget"] | components["schemas"]["PvForecastTarget"] | components["schemas"]["LoadForecastTarget"])[];
            /** Thresholds */
            thresholds?: components["schemas"]["Threshold"][];
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "stat";
            /**
             * Unit
             * @description Shown after the number; null: the point's unit
             */
            unit?: string | null;
        };
        /**
         * StateTimelinePanel
         * @description Status points (enum, bool, or one bit of a bitfield) as coloured bands of their named states
         *     over the time range, one lane per target.
         */
        StateTimelinePanel: {
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /**
             * Show Legend
             * @default true
             */
            show_legend: boolean;
            /** Targets */
            targets: components["schemas"]["PointTarget"][];
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "state_timeline";
        };
        /**
         * TablePanel
         * @description Every reading of its points over the time range, one row per time and one column per point
         *     (the newest `max_rows` per point), with a CSV download.
         */
        TablePanel: {
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /**
             * Max Rows
             * @description Most readings per point, the newest
             * @default 10000
             */
            max_rows: number;
            /**
             * Newest First
             * @default true
             */
            newest_first: boolean;
            /** Targets */
            targets: components["schemas"]["PointTarget"][];
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "table";
        };
        /**
         * TextBlock
         * @description A paragraph with variables filled in: the site's ({site_name}, {window_start}, ...), and any
         *     device's or point's on the site ({device:12.name}, {point:34.max}). See reports/text_variables.py.
         */
        TextBlock: {
            /** Body */
            body: string;
            /**
             * Id
             * @description Identifier within the report: lower-case letters, digits, underscore
             */
            id: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "text";
            /** Title */
            title?: string | null;
        };
        /**
         * TextPanel
         * @description Markdown text: notes, instructions, links.
         */
        TextPanel: {
            /**
             * Body
             * @default
             */
            body: string;
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "text";
        };
        /** TextResult */
        TextResult: {
            /** Block Id */
            block_id: string;
            /**
             * Body
             * @default
             */
            body: string;
            /**
             * Error
             * @description Why the block has no data; null when it resolved
             */
            error?: string | null;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "text";
            /** Title */
            title?: string | null;
        };
        /**
         * Threshold
         * @description From `value` up (until the next threshold), the number is drawn in `color`.
         */
        Threshold: {
            /** Color */
            color: string;
            /** Value */
            value: number;
        };
        /**
         * ThresholdAlarm
         * @description One comparison: `point <op> value`, `point <op> other point`, or a bit test.
         */
        ThresholdAlarm: {
            /**
             * Clear Delay Sec
             * @description Once active, the clear test must pass this long before the alarm clears (0: at once)
             * @default 0
             */
            clear_delay_sec: number;
            condition: components["schemas"]["VirtualCondition"];
            /**
             * Deadband
             * @description Clear hysteresis: the value must come back past the limit by this much. For a point-vs-point comparison it applies to the other point's value. Not used by bit tests.
             * @default 0
             */
            deadband: number;
            /**
             * Delay Sec
             * @description The condition must hold this long before the alarm raises
             * @default 0
             */
            delay_sec: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "threshold";
        };
        /** TimeseriesMeta */
        TimeseriesMeta: {
            /** Device Id */
            device_id: number;
            /** End Time */
            end_time?: string | null;
            /** Point Ids */
            point_ids?: number[] | null;
            /** Site Id */
            site_id: number;
            /** Start Time */
            start_time?: string | null;
            /** Total Count */
            total_count: number;
        };
        /**
         * TimeseriesPanel
         * @description A time chart of its targets over the dashboard's time range.
         */
        TimeseriesPanel: {
            grid: components["schemas"]["GridPosition"];
            /**
             * Id
             * @description Identifier within the dashboard: lower-case letters, digits, _ and -
             */
            id: string;
            /**
             * Show Legend
             * @default true
             */
            show_legend: boolean;
            /**
             * Style
             * @default line
             * @enum {string}
             */
            style: "line" | "step";
            /** Targets */
            targets: (components["schemas"]["PointTarget"] | components["schemas"]["SiteFunctionTarget"] | components["schemas"]["PvForecastTarget"] | components["schemas"]["LoadForecastTarget"])[];
            /**
             * Title
             * @default
             */
            title: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            type: "timeseries";
            /**
             * Y Max
             * @description Fixed top of the value axis; null: automatic
             */
            y_max?: number | null;
            /**
             * Y Min
             * @description Fixed bottom of the value axis; null: automatic
             */
            y_min?: number | null;
        };
        /** TimeseriesPoint */
        TimeseriesPoint: {
            /**
             * Time
             * Format: date-time
             */
            time: string;
            /** Translated Value */
            translated_value?: string | {
                [key: string]: number;
            } | null;
            /** Value */
            value?: number | null;
        };
        /** TimeseriesResponse */
        TimeseriesResponse: {
            meta: components["schemas"]["TimeseriesMeta"];
            /** Readings */
            readings: {
                [key: string]: components["schemas"]["PointTimeseries"];
            };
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
        /** VirtualCalculationDefinition */
        VirtualCalculationDefinition: {
            /**
             * Function
             * @description difference = inputs[0] - inputs[1], ratio = inputs[0] / inputs[1]
             * @enum {string}
             */
            function: "sum" | "avg" | "min" | "max" | "difference" | "ratio";
            /**
             * Inputs
             * @description Point IDs
             */
            inputs: number[];
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "calculation";
            /**
             * Offset
             * @default 0
             */
            offset: number;
            /**
             * Scale
             * @description Applied after the function: result * scale + offset
             * @default 1
             */
            scale: number;
        };
        /**
         * VirtualCase
         * @description When ``when`` holds, the point takes ``output``.
         */
        "VirtualCase-Input": {
            /**
             * Label
             * @description State name, stored in enum_detail
             */
            label?: string | null;
            /**
             * Output
             * @description State value this case sets
             */
            output: number;
            when: components["schemas"]["VirtualConditionGroup-Input"];
        };
        /**
         * VirtualCase
         * @description When ``when`` holds, the point takes ``output``.
         */
        "VirtualCase-Output": {
            /**
             * Label
             * @description State name, stored in enum_detail
             */
            label?: string | null;
            /**
             * Output
             * @description State value this case sets
             */
            output: number;
            when: components["schemas"]["VirtualConditionGroup-Output"];
        };
        /**
         * VirtualCondition
         * @description One test on one point: compare it to a value or another point, or test one of its bits.
         * @example {
         *       "operator": ">=",
         *       "point_id": 7,
         *       "type": "condition",
         *       "value": 20
         *     }
         * @example {
         *       "bit": 1,
         *       "operator": "bit_set",
         *       "point_id": 71,
         *       "type": "condition"
         *     }
         */
        VirtualCondition: {
            /**
             * Bit
             * @description Bit test: the bit index (0 = LSB)
             */
            bit?: number | null;
            /**
             * Compare Point Id
             * @description Comparison: another point to compare against, instead of value
             */
            compare_point_id?: number | null;
            /**
             * Operator
             * @description Comparison (>, <, >=, <=, ==, !=) or bit test (bit_set, bit_clear). Enum states compare with == / != on the raw state value.
             */
            operator: (">" | "<" | ">=" | "<=" | "==" | "!=") | ("bit_set" | "bit_clear");
            /**
             * Point Id
             * @description Point the condition reads
             */
            point_id: number;
            /**
             * Type
             * @default condition
             * @constant
             */
            type: "condition";
            /**
             * Value
             * @description Comparison: the constant to compare against
             */
            value?: number | null;
        };
        /** VirtualConditionDefinition */
        "VirtualConditionDefinition-Input": {
            /**
             * Cases
             * @description Checked in order; the first match wins
             */
            cases: components["schemas"]["VirtualCase-Input"][];
            /**
             * Default Label
             * @description State name of default_output
             */
            default_label?: string | null;
            /**
             * Default Output
             * @description Output when no case matches
             * @default 0
             */
            default_output: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "condition";
        };
        /** VirtualConditionDefinition */
        "VirtualConditionDefinition-Output": {
            /**
             * Cases
             * @description Checked in order; the first match wins
             */
            cases: components["schemas"]["VirtualCase-Output"][];
            /**
             * Default Label
             * @description State name of default_output
             */
            default_label?: string | null;
            /**
             * Default Output
             * @description Output when no case matches
             * @default 0
             */
            default_output: number;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "condition";
        };
        /**
         * VirtualConditionGroup
         * @description Conditions and nested groups combined with ALL (and) or ANY (or).
         */
        "VirtualConditionGroup-Input": {
            /** Items */
            items: (components["schemas"]["VirtualCondition"] | components["schemas"]["VirtualConditionGroup-Input"])[];
            /**
             * Match
             * @description all = every item holds, any = at least one
             * @enum {string}
             */
            match: "all" | "any";
            /**
             * Type
             * @default group
             * @constant
             */
            type: "group";
        };
        /**
         * VirtualConditionGroup
         * @description Conditions and nested groups combined with ALL (and) or ANY (or).
         */
        "VirtualConditionGroup-Output": {
            /** Items */
            items: (components["schemas"]["VirtualCondition"] | components["schemas"]["VirtualConditionGroup-Output"])[];
            /**
             * Match
             * @description all = every item holds, any = at least one
             * @enum {string}
             */
            match: "all" | "any";
            /**
             * Type
             * @default group
             * @constant
             */
            type: "group";
        };
        /**
         * VirtualPointCreateRequest
         * @description Create a VIRTUAL point. The server derives data_type/size from the definition's kind
         *     (condition → enum16 with enum_detail from the case labels, calculation → float32).
         */
        VirtualPointCreateRequest: {
            /**
             * Class
             * @description Signal class: ANALOG (metered/continuous), BINARY (state/status/flags), ALARM (warning/fault/error/trip), CONTROL (setpoint/command/config)
             */
            class?: ("ANALOG" | "BINARY" | "ALARM" | "CONTROL") | null;
            /**
             * Definition
             * @description How the value is computed from other points on the site (computed on read, not stored)
             */
            definition: components["schemas"]["VirtualConditionDefinition-Input"] | components["schemas"]["VirtualCalculationDefinition"];
            /** Name */
            name: string;
            /**
             * Severity
             * @description Severity: HIGH, MEDIUM or LOW
             */
            severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /** Unit */
            unit?: string | null;
        };
        /**
         * VirtualPointUpdateRequest
         * @description Update a VIRTUAL point; omitted fields keep their value. A new definition may change the kind.
         */
        VirtualPointUpdateRequest: {
            /**
             * Class
             * @description Signal class: ANALOG (metered/continuous), BINARY (state/status/flags), ALARM (warning/fault/error/trip), CONTROL (setpoint/command/config)
             */
            class?: ("ANALOG" | "BINARY" | "ALARM" | "CONTROL") | null;
            /** Definition */
            definition?: (components["schemas"]["VirtualConditionDefinition-Input"] | components["schemas"]["VirtualCalculationDefinition"]) | null;
            /** Name */
            name?: string | null;
            /**
             * Severity
             * @description Severity: HIGH, MEDIUM or LOW
             */
            severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            /** Unit */
            unit?: string | null;
        };
        /**
         * WeeklyCadence
         * @description On these weekdays (0 = Monday ... 6 = Sunday).
         */
        WeeklyCadence: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "weekly";
            /**
             * Time
             * @description HH:MM on the site's clock (24 h)
             */
            time: string;
            /** Weekdays */
            weekdays: number[];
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
    get_active_summary_api_alarms_active_summary_get: {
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
                    "application/json": components["schemas"]["ActiveAlarmsSummaryResponse"];
                };
            };
        };
    };
    list_definitions_api_alarms_site__site_id__definitions_get: {
        parameters: {
            query?: {
                /** @description Include deleted user alarms and retired profile alarms */
                include_deleted?: boolean;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["AlarmDefinitionResponse"][];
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
    create_definition_api_alarms_site__site_id__definitions_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AlarmDefinitionCreateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AlarmDefinitionResponse"];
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
    update_definition_api_alarms_site__site_id__definitions__alarm_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                alarm_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["AlarmDefinitionUpdateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["AlarmDefinitionResponse"];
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
    delete_definition_api_alarms_site__site_id__definitions__alarm_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                alarm_id: number;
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
                    "application/json": components["schemas"]["AlarmDefinitionResponse"];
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
    list_events_api_alarms_site__site_id__events_get: {
        parameters: {
            query: {
                /** @description Start (ISO, with a UTC offset) */
                start_time: string;
                /** @description End (ISO, with a UTC offset) */
                end_time: string;
                device_id?: number | null;
                severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
                /** @description One alarm's events */
                definition_id?: number | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["AlarmEventResponse"][];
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
    get_snapshot_api_alarms_site__site_id__snapshot_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["AlarmSnapshotResponse"];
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
    list_audit_events_endpoint_api_audit_events_get: {
        parameters: {
            query?: {
                /** @description Only this site's events */
                site_id?: number | null;
                /** @description Only events older than this id (paging) */
                before?: number | null;
                limit?: number;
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
                    "application/json": components["schemas"]["AuditEventsPage"];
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
    get_cloud_link_endpoint_api_cloud_links_site__site_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["CloudLinkResponse"];
                };
            };
            /** @description No such site, or the site has no cloud link (it uses the default aggregator) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    put_cloud_link_endpoint_api_cloud_links_site__site_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CloudLinkUpsertRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CloudLinkResponse"];
                };
            };
            /** @description No such site */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    delete_cloud_link_endpoint_api_cloud_links_site__site_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["CloudLinkResponse"];
                };
            };
            /** @description No such site, or the site has no cloud link (it uses the default aggregator) */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    export_raw_register_map_csv_api_csv_exports_raw_register_map_csv_get: {
        parameters: {
            query: {
                /** @description Export type (e.g., 'modbus') */
                type: string;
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
                    "application/json": unknown;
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
    get_heatmap_readings_api_device_point_readings_heatmap_site__site_id__get: {
        parameters: {
            query: {
                /** @description A measured (stored, non-status) point of the site */
                point_id: number;
                /** @description Start time in ISO format. Must carry a UTC offset unless tz is supplied. Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description End time in ISO format. Must carry a UTC offset unless tz is supplied. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative time window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. Cannot be combined with start_time/end_time. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA time zone the days and hours are in; default: the site's */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["HeatmapResponse"];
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
    get_histogram_readings_api_device_point_readings_histogram_site__site_id__get: {
        parameters: {
            query: {
                /** @description Comma-separated measured points of the site (1 to 4) */
                point_ids: string;
                /** @description Start time in ISO format. Must carry a UTC offset unless tz is supplied. Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description End time in ISO format. Must carry a UTC offset unless tz is supplied. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative time window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. Cannot be combined with start_time/end_time. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description Number of equal buckets */
                bins?: number;
                /** @description Lower edge of the first bucket; default: the lowest reading */
                min?: number | null;
                /** @description Upper edge of the last bucket; default: the highest reading */
                max?: number | null;
                /** @description IANA timezone, e.g. 'America/Los_Angeles', or a US shorthand such as 'PT'/'PDT'. Interprets naive start_time/end_time and renders response timestamps in this zone. An explicit offset on a timestamp takes precedence over this. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["HistogramResponse"];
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
    get_latest_readings_api_device_point_readings_site__site_id__device__device_id__latest_get: {
        parameters: {
            query?: {
                /** @description Comma-separated device_point_ids (e.g. '1,2,3'). If omitted, returns all points for the device. */
                point_ids?: string | null;
                /** @description Translate enum/bitfield values to human-readable form */
                translate?: boolean;
                /** @description IANA timezone, e.g. 'America/Los_Angeles', or a US shorthand such as 'PT'/'PDT'. Interprets naive start_time/end_time and renders response timestamps in this zone. An explicit offset on a timestamp takes precedence over this. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["LatestResponse"];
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
    get_timeseries_readings_api_device_point_readings_timeseries_site__site_id__device__device_id__get: {
        parameters: {
            query?: {
                /** @description Comma-separated device_point_ids (e.g. '1,2,3'). If omitted, returns all points for the device. */
                point_ids?: string | null;
                /** @description Start time in ISO format. Must carry a UTC offset (e.g. '2025-01-18T08:00:00Z' or '2025-01-18T00:00:00-08:00') unless tz is supplied. Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description End time in ISO format. Must carry a UTC offset unless tz is supplied. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative time window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. Cannot be combined with start_time/end_time. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description Maximum readings per point, taking the most recent N (returned newest-first) */
                limit?: number;
                /** @description For a chart: how many plot values a series may use (about the chart's width in pixels). Needs a time window (and overrides `limit` where the route has one). A window up to 24 hours returns every reading at its actual timestamp; a longer one returns plot values: real readings only, each slice's first, last, lowest and highest (enum and bit points: every change). Either way an outage longer than 3 poll intervals gets a gap marker, a sample with no value at the gap's midpoint. */
                max_points?: number | null;
                /** @description Translate enum/bitfield values to human-readable form */
                translate?: boolean;
                /** @description IANA timezone, e.g. 'America/Los_Angeles', or a US shorthand such as 'PT'/'PDT'. Interprets naive start_time/end_time and renders response timestamps in this zone. An explicit offset on a timestamp takes precedence over this. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["TimeseriesResponse"];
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
    points_csv_template_api_device_points_csv_template_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description The CSV file */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/csv": string;
                };
            };
        };
    };
    get_points_for_device_api_device_points_site__site_id__device__device_id__get: {
        parameters: {
            query?: {
                /** @description Filter points by category */
                category?: ("NATIVE" | "STANDARDIZED" | "VIRTUAL") | null;
                /** @description Include soft-deleted points */
                include_deleted?: boolean;
                /** @description Filter points by signal class: ANALOG, BINARY, ALARM or CONTROL */
                class?: ("ANALOG" | "BINARY" | "ALARM" | "CONTROL") | null;
                /** @description Filter points by severity: HIGH, MEDIUM or LOW */
                severity?: ("HIGH" | "MEDIUM" | "LOW") | null;
            };
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["DevicePointResponse"][];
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
    delete_points_api_device_points_site__site_id__device__device_id__delete: {
        parameters: {
            query: {
                /** @description Point IDs to delete, e.g. ?point_ids=1&point_ids=2 */
                point_ids: number[];
                /** @description soft=preserve readings, hard=cascade delete */
                mode?: "soft" | "hard";
                /** @description Required for mode=hard */
                confirm?: boolean;
            };
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["DevicePointResponse"][];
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
    bulk_upsert_points_api_device_points_site__site_id__device__device_id__bulk_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DevicePointsBulkRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DevicePointResponse"][];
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
    export_points_csv_route_api_device_points_site__site_id__device__device_id__csv_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description The CSV file */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "text/csv": string;
                };
            };
            /** @description No such device */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    import_points_csv_route_api_device_points_site__site_id__device__device_id__csv_import_post: {
        parameters: {
            query?: {
                /** @description Only report what the import would do */
                dry_run?: boolean;
                /** @description Soft-delete the device's NATIVE points that aren't in the file */
                delete_missing?: boolean;
            };
            header?: never;
            path: {
                site_id: number;
                device_id: number;
            };
            cookie?: never;
        };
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
                    "application/json": components["schemas"]["PointsCsvImportResult"];
                };
            };
            /** @description The file has problems (detail.errors lists them); nothing was imported */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description No such device */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description A point to delete or stop recording is read by another point or an alarm */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The file is larger than 1 MB */
            413: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    get_deleted_points_for_device_api_device_points_site__site_id__device__device_id__deleted_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["DevicePointResponse"][];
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
    override_scan_ranges_api_device_points_site__site_id__device__device_id__scan_ranges_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DeviceScanRanges"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeviceScanRanges"];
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
    reset_scan_ranges_api_device_points_site__site_id__device__device_id__scan_ranges_delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["DeviceScanRanges"];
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
    create_virtual_point_for_device_api_device_points_site__site_id__device__device_id__virtual_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["VirtualPointCreateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DevicePointResponse"];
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
    update_virtual_point_for_device_api_device_points_site__site_id__device__device_id__virtual__point_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
                point_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["VirtualPointUpdateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DevicePointResponse"];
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
    update_point_api_device_points_site__site_id__device__device_id___point_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
                point_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DevicePointUpdateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DevicePointResponse"];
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
    link_standardized_point_api_device_points_site__site_id__device__device_id___point_id__link_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
                point_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StandardizedPointLinkRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DevicePointResponse"];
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
    unlink_standardized_point_api_device_points_site__site_id__device__device_id___point_id__link_delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
                point_id: number;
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
                    "application/json": components["schemas"]["DevicePointResponse"];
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
    restore_point_api_device_points_site__site_id__device__device_id___point_id__restore_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
                point_id: number;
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
                    "application/json": components["schemas"]["DevicePointResponse"];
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
    get_all_devices_endpoint_api_devices_site__site_id__devices_get: {
        parameters: {
            query?: {
                /** @description Include soft-deleted devices */
                include_deleted?: boolean;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["DeviceWithPoints"][];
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
    create_new_device_api_devices_site__site_id__devices_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DeviceCreateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeviceWithPoints"];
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
    get_device_api_devices_site__site_id__devices__device_id__get: {
        parameters: {
            query?: {
                /** @description Return the device even if soft-deleted */
                include_deleted?: boolean;
            };
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["DeviceWithPoints"];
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
    update_existing_device_api_devices_site__site_id__devices__device_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["DeviceUpdate"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["DeviceWithPoints"];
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
    delete_existing_device_api_devices_site__site_id__devices__device_id__delete: {
        parameters: {
            query?: {
                /** @description soft: preserves device_id — restorable via /restore. hard: permanent deletion, requires confirm=true. */
                mode?: "soft" | "hard";
                /** @description Must be true to execute a hard delete */
                confirm?: boolean;
            };
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["DeviceDeleteResponse"];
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
    get_device_pv_array_endpoint_api_devices_site__site_id__devices__device_id__pv_array_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["PvArrayConfigResponse"];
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
    put_device_pv_array_endpoint_api_devices_site__site_id__devices__device_id__pv_array_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["PvArrayConfigUpsertRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PvArrayConfigResponse"];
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
    delete_device_pv_array_endpoint_api_devices_site__site_id__devices__device_id__pv_array_delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["PvArrayConfigResponse"];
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
    restore_existing_device_api_devices_site__site_id__devices__device_id__restore_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["DeviceWithPoints"];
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
    list_edge_muxes_endpoint_api_edge_muxes_get: {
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
                    "application/json": components["schemas"]["EdgeMuxResponse"][];
                };
            };
        };
    };
    get_edge_mux_endpoint_api_edge_muxes_site__site_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["EdgeMuxResponse"];
                };
            };
            /** @description No such site, or the site has no edge mux */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    update_edge_mux_endpoint_api_edge_muxes_site__site_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["EdgeMuxSettings"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EdgeMuxResponse"];
                };
            };
            /** @description No such site, or the site has no edge mux */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    pair_edge_mux_endpoint_api_edge_muxes_site__site_id__post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["EdgeMuxSettings"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EdgeMuxTokenResponse"];
                };
            };
            /** @description No such site */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The site is not in edge mode, or already has an edge mux */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    unpair_edge_mux_endpoint_api_edge_muxes_site__site_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["EdgeMuxResponse"];
                };
            };
            /** @description No such site, or the site has no edge mux */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    get_edge_mux_poll_plan_endpoint_api_edge_muxes_site__site_id__poll_plan_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["EdgePollPlan"];
                };
            };
            /** @description No such site, or the site has no edge mux */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    replace_edge_mux_token_endpoint_api_edge_muxes_site__site_id__token_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["EdgeMuxTokenResponse"];
                };
            };
            /** @description No such site, or the site has no edge mux */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    get_poll_plan_endpoint_api_edge_poll_plan_get: {
        parameters: {
            query?: never;
            header?: {
                /** @description The edge mux's version */
                "X-Edge-Mux-Version"?: string | null;
            };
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
                    "application/json": components["schemas"]["EdgePollPlan"];
                };
            };
            /** @description Missing or unknown token (unpaired, or the token was replaced) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The box's site is not in edge mode */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    get_fingerprint_endpoint_api_edge_poll_plan_fingerprint_get: {
        parameters: {
            query?: never;
            header?: {
                /** @description The edge mux's version */
                "X-Edge-Mux-Version"?: string | null;
                /** @description The fingerprint of the plan the box holds */
                "X-Edge-Plan-Fingerprint"?: string | null;
            };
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
                    "application/json": components["schemas"]["EdgeFingerprintResponse"];
                };
            };
            /** @description Missing or unknown token (unpaired, or the token was replaced) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The box's site is not in edge mode */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    upload_readings_endpoint_api_edge_readings_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The edge mux's version */
                "X-Edge-Mux-Version"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["EdgeReadingsUpload"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EdgeReadingsResult"];
                };
            };
            /** @description Missing or unknown token (unpaired, or the token was replaced) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The box's site is not in edge mode */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    report_status_endpoint_api_edge_status_post: {
        parameters: {
            query?: never;
            header?: {
                /** @description The edge mux's version */
                "X-Edge-Mux-Version"?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["EdgeStatusReport"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["EdgeStatusResult"];
                };
            };
            /** @description Missing or unknown token (unpaired, or the token was replaced) */
            401: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description The box's site is not in edge mode */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    health_modbus_client_api_health_modbus_client_get: {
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
    health_check_api_healthz_get: {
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
                    "application/json": components["schemas"]["LivenessResponse"];
                };
            };
        };
    };
    site_devices_health_api_healthz_site__site_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["SiteDevicesHealthResponse"];
                };
            };
            /** @description The site is in edge mode: its devices are read on site, not from the cloud */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    device_health_api_healthz_site__site_id__device__device_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["DeviceHealthStatus"];
                };
            };
            /** @description The site is in edge mode: its devices are read on site, not from the cloud */
            409: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    export_historian_route_api_historian_exports_site__site_id__post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["HistorianExportRequest"];
            };
        };
        responses: {
            /** @description One trend: its CSV file. Several: a zip file with one CSV per trend */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/zip": string;
                    "text/csv": string;
                };
            };
            /** @description The export has more than 500,000 readings */
            400: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
            };
            /** @description No such site, or a point not on it */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    list_live_stream_sessions_api_modbus_live_stream_raw_registers_sessions_get: {
        parameters: {
            query?: {
                /** @description Filter by status. Omit to return all. */
                status?: ("active" | "stopped") | null;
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
                    "application/json": components["schemas"]["LiveStreamSessionsResponse"];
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
    delete_all_live_stream_sessions_api_modbus_live_stream_raw_registers_sessions_delete: {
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
                    "application/json": components["schemas"]["LiveStreamDeleteAllSessionsResponse"];
                };
            };
        };
    };
    start_live_stream_raw_registers_api_modbus_live_stream_raw_registers_stream_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["LiveStreamRawRegistersParams"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content?: never;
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
    delete_live_stream_raw_registers_api_modbus_live_stream_raw_registers_stream__session_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                session_id: string;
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
                    "application/json": components["schemas"]["LiveStreamDeleteSessionResponse"];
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
    resume_live_stream_raw_registers_api_modbus_live_stream_raw_registers_stream__session_id__resume_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                session_id: string;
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
                content?: never;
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
    stop_live_stream_raw_registers_api_modbus_live_stream_raw_registers_stream__session_id__stop_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                session_id: string;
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
                    "application/json": components["schemas"]["LiveStreamStopSessionResponse"];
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
    get_live_stream_register_snapshot_api_modbus_live_stream_register_snapshot_registers_get: {
        parameters: {
            query: {
                /** @description session_id from the connected SSE event */
                session_id: string;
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
                    "application/json": components["schemas"]["LiveStreamRegisterSnapshotResponse"];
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
    readiness_check_api_readyz_get: {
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
                    "application/json": {
                        [key: string]: unknown;
                    };
                };
            };
        };
    };
    get_catalog_api_reports_site__site_id__catalog_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["ReportCatalogResponse"];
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
    list_runs_api_reports_site__site_id__runs_get: {
        parameters: {
            query?: {
                /** @description Only the reports of this template */
                template_id?: number | null;
                /** @description Only reports in this state */
                status?: ("queued" | "running" | "succeeded" | "failed") | null;
                /** @description Only the reports of this schedule */
                schedule_id?: number | null;
                limit?: number;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["ReportRunSummary"][];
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
    request_run_api_reports_site__site_id__runs_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReportRunCreateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportRunResponse"];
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
    delete_runs_api_reports_site__site_id__runs_delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["ReportRunsDeleteResponse"];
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
    get_run_api_reports_site__site_id__runs__run_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                run_id: number;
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
                    "application/json": components["schemas"]["ReportRunResponse"];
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
    delete_run_api_reports_site__site_id__runs__run_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                run_id: number;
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
                    "application/json": components["schemas"]["ReportRunSummary"];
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
    rerun_api_reports_site__site_id__runs__run_id__rerun_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                run_id: number;
            };
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            202: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportRunResponse"];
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
    list_schedules_api_reports_site__site_id__schedules_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["ReportScheduleResponse"][];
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
    create_schedule_api_reports_site__site_id__schedules_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReportScheduleCreateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportScheduleResponse"];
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
    get_schedule_api_reports_site__site_id__schedules__schedule_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                schedule_id: number;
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
                    "application/json": components["schemas"]["ReportScheduleResponse"];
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
    update_schedule_api_reports_site__site_id__schedules__schedule_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                schedule_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReportScheduleUpdateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportScheduleResponse"];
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
    delete_schedule_api_reports_site__site_id__schedules__schedule_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                schedule_id: number;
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
                    "application/json": components["schemas"]["ReportScheduleResponse"];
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
    list_templates_api_reports_site__site_id__templates_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["ReportTemplateResponse"][];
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
    create_template_api_reports_site__site_id__templates_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReportTemplateCreateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportTemplateResponse"];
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
    get_template_api_reports_site__site_id__templates__template_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                template_id: number;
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
                    "application/json": components["schemas"]["ReportTemplateResponse"];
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
    update_template_api_reports_site__site_id__templates__template_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                template_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ReportTemplateUpdateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ReportTemplateResponse"];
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
    delete_template_api_reports_site__site_id__templates__template_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                template_id: number;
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
                    "application/json": components["schemas"]["ReportTemplateResponse"];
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
    list_panel_types_api_site_dashboards_panel_types_get: {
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
                    "application/json": components["schemas"]["PanelTypeSpec"][];
                };
            };
        };
    };
    list_dashboards_api_site_dashboards_site__site_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["SiteDashboardResponse"][];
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
    create_dashboard_api_site_dashboards_site__site_id__post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteDashboardCreateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteDashboardResponse"];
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
    reorder_dashboards_api_site_dashboards_site__site_id__order_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteDashboardOrderRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteDashboardResponse"][];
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
    rank_dashboards_api_site_dashboards_site__site_id__ranking_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteDashboardRankingRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteDashboardResponse"][];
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
    get_dashboard_api_site_dashboards_site__site_id___dashboard_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                dashboard_id: number;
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
                    "application/json": components["schemas"]["SiteDashboardResponse"];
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
    update_dashboard_api_site_dashboards_site__site_id___dashboard_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                dashboard_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteDashboardUpdateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteDashboardResponse"];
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
    delete_dashboard_api_site_dashboards_site__site_id___dashboard_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
                dashboard_id: number;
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
                    "application/json": components["schemas"]["SiteDashboardResponse"];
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
    get_site_endpoints_api_site_functions_site__site_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["SiteEndpointsResponse"];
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
    site_function_device_inverter_availability_api_site_functions_site__site_id__device__device_id__device_inverter_availability_get: {
        parameters: {
            query?: {
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["InverterAvailabilityResult"];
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
    site_function_device_plant_inverter_availability_api_site_functions_site__site_id__device__device_id__device_plant_inverter_availability_get: {
        parameters: {
            query?: {
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
                device_id: number;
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
                    "application/json": components["schemas"]["InverterAvailabilityResult"];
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
    site_function_site_assets_active_power_api_site_functions_site__site_id__site_assets_active_power_get: {
        parameters: {
            query?: {
                /** @description For a chart: how many plot values a series may use (about the chart's width in pixels). Needs a time window (and overrides `limit` where the route has one). A window up to 24 hours returns every reading at its actual timestamp; a longer one returns plot values: real readings only, each slice's first, last, lowest and highest (enum and bit points: every change). Either way an outage longer than 3 poll intervals gets a gap marker, a sample with no value at the gap's midpoint. */
                max_points?: number | null;
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["PowerSeriesResult"];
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
    site_function_site_assets_reactive_power_api_site_functions_site__site_id__site_assets_reactive_power_get: {
        parameters: {
            query?: {
                /** @description For a chart: how many plot values a series may use (about the chart's width in pixels). Needs a time window (and overrides `limit` where the route has one). A window up to 24 hours returns every reading at its actual timestamp; a longer one returns plot values: real readings only, each slice's first, last, lowest and highest (enum and bit points: every change). Either way an outage longer than 3 poll intervals gets a gap marker, a sample with no value at the gap's midpoint. */
                max_points?: number | null;
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["PowerSeriesResult"];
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
    site_function_site_bess1_rolling_round_trip_efficiency_api_site_functions_site__site_id__site_bess1_rolling_round_trip_efficiency_get: {
        parameters: {
            query?: {
                /** @description For a chart: how many plot values a series may use (about the chart's width in pixels). Needs a time window (and overrides `limit` where the route has one). A window up to 24 hours returns every reading at its actual timestamp; a longer one returns plot values: real readings only, each slice's first, last, lowest and highest (enum and bit points: every change). Either way an outage longer than 3 poll intervals gets a gap marker, a sample with no value at the gap's midpoint. */
                max_points?: number | null;
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
                /** @description Each value is the round trip efficiency over the last N days */
                lookback_days?: number;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["BessRollingRoundTripEfficiencyResult"];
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
    site_function_site_bess1_round_trip_efficiency_api_site_functions_site__site_id__site_bess1_round_trip_efficiency_get: {
        parameters: {
            query?: {
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["BessRoundTripEfficiencyResult"];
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
    site_function_site_bess2_rolling_round_trip_efficiency_api_site_functions_site__site_id__site_bess2_rolling_round_trip_efficiency_get: {
        parameters: {
            query?: {
                /** @description For a chart: how many plot values a series may use (about the chart's width in pixels). Needs a time window (and overrides `limit` where the route has one). A window up to 24 hours returns every reading at its actual timestamp; a longer one returns plot values: real readings only, each slice's first, last, lowest and highest (enum and bit points: every change). Either way an outage longer than 3 poll intervals gets a gap marker, a sample with no value at the gap's midpoint. */
                max_points?: number | null;
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
                /** @description Each value is the round trip efficiency over the last N days */
                lookback_days?: number;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["BessRollingRoundTripEfficiencyResult"];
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
    site_function_site_bess2_round_trip_efficiency_api_site_functions_site__site_id__site_bess2_round_trip_efficiency_get: {
        parameters: {
            query?: {
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["BessRoundTripEfficiencyResult"];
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
    site_function_site_energy_series_api_site_functions_site__site_id__site_energy_series_get: {
        parameters: {
            query?: {
                /** @description For a chart: how many plot values a series may use (about the chart's width in pixels). Needs a time window (and overrides `limit` where the route has one). A window up to 24 hours returns every reading at its actual timestamp; a longer one returns plot values: real readings only, each slice's first, last, lowest and highest (enum and bit points: every change). Either way an outage longer than 3 poll intervals gets a gap marker, a sample with no value at the gap's midpoint. */
                max_points?: number | null;
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["EnergySeriesResult"];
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
    site_function_site_energy_summary_api_site_functions_site__site_id__site_energy_summary_get: {
        parameters: {
            query?: {
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["EnergySummaryResult"];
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
    site_function_site_poi_active_power_api_site_functions_site__site_id__site_poi_active_power_get: {
        parameters: {
            query?: {
                /** @description For a chart: how many plot values a series may use (about the chart's width in pixels). Needs a time window (and overrides `limit` where the route has one). A window up to 24 hours returns every reading at its actual timestamp; a longer one returns plot values: real readings only, each slice's first, last, lowest and highest (enum and bit points: every change). Either way an outage longer than 3 poll intervals gets a gap marker, a sample with no value at the gap's midpoint. */
                max_points?: number | null;
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["PowerSeriesResult"];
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
    site_function_site_poi_power_api_site_functions_site__site_id__site_poi_power_get: {
        parameters: {
            query?: {
                /** @description For a chart: how many plot values a series may use (about the chart's width in pixels). Needs a time window (and overrides `limit` where the route has one). A window up to 24 hours returns every reading at its actual timestamp; a longer one returns plot values: real readings only, each slice's first, last, lowest and highest (enum and bit points: every change). Either way an outage longer than 3 poll intervals gets a gap marker, a sample with no value at the gap's midpoint. */
                max_points?: number | null;
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["PoiPowerResult"];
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
    site_function_site_poi_reactive_power_api_site_functions_site__site_id__site_poi_reactive_power_get: {
        parameters: {
            query?: {
                /** @description For a chart: how many plot values a series may use (about the chart's width in pixels). Needs a time window (and overrides `limit` where the route has one). A window up to 24 hours returns every reading at its actual timestamp; a longer one returns plot values: real readings only, each slice's first, last, lowest and highest (enum and bit points: every change). Either way an outage longer than 3 poll intervals gets a gap marker, a sample with no value at the gap's midpoint. */
                max_points?: number | null;
                /** @description Window start (ISO 8601 with a UTC offset, or naive with tz). Cannot be combined with time_range. */
                start_time?: string | null;
                /** @description Window end; defaults to now. Needs start_time. Cannot be combined with time_range. */
                end_time?: string | null;
                /** @description Relative window ending now: 1H, 6H, 12H, 1D, 2D, 3D, 1W, 1M, 3M. */
                time_range?: ("1H" | "6H" | "12H" | "1D" | "2D" | "3D" | "1W" | "1M" | "3M") | null;
                /** @description IANA timezone (or US shorthand such as 'PT') for naive bounds and for response timestamps. */
                tz?: string | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["PowerSeriesResult"];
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
    get_site_profiles_api_site_profiles_get: {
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
                    "application/json": components["schemas"]["SiteProfileInfo"][];
                };
            };
        };
    };
    get_all_sites_endpoint_api_sites_get: {
        parameters: {
            query?: {
                /** @description Include soft-deleted sites */
                include_deleted?: boolean;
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
                    "application/json": components["schemas"]["SiteResponse"][];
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
    create_new_site_api_sites_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteCreateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteResponse"];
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
    get_comprehensive_site_endpoint_api_sites_comprehensive__site_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["SiteComprehensiveResponse"];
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
    get_site_api_sites__site_id__get: {
        parameters: {
            query?: {
                /** @description Return the site even if soft-deleted */
                include_deleted?: boolean;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["SiteResponse"];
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
    update_site_endpoint_api_sites__site_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteUpdateRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteResponse"];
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
    delete_site_endpoint_api_sites__site_id__delete: {
        parameters: {
            query?: {
                /** @description soft: preserves site_id — restorable via /restore. hard: permanent deletion, requires confirm=true and no active devices. */
                mode?: "soft" | "hard";
                /** @description Must be true to execute a hard delete */
                confirm?: boolean;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["SiteDeleteResponse"];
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
    get_site_health_endpoint_api_sites__site_id__health_get: {
        parameters: {
            query?: {
                /** @description Only evaluate ALARM points of these severities (repeatable); omit for all */
                severity?: ("HIGH" | "MEDIUM" | "LOW")[] | null;
                /** @description Only evaluate these devices of the site (repeatable); omit for all */
                device_ids?: number[] | null;
            };
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["SiteHealthResponse"];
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
    get_site_pv_arrays_endpoint_api_sites__site_id__pv_arrays_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["PvArrayConfigResponse"][];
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
    restore_site_endpoint_api_sites__site_id__restore_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["SiteResponse"];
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
    get_site_sld_endpoint_api_sites__site_id__sld_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["SiteSldResponse"];
                };
            };
            /** @description No such site, or the site has no diagram yet */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SldNotFoundResponse"];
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
    put_site_sld_endpoint_api_sites__site_id__sld_put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SiteSldUpsertRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SiteSldResponse"];
                };
            };
            /** @description No such site, or the site has no diagram yet */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SldNotFoundResponse"];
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
    delete_site_sld_endpoint_api_sites__site_id__sld_delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["SiteSldResponse"];
                };
            };
            /** @description No such site, or the site has no diagram yet */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SldNotFoundResponse"];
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
    get_site_sld_values_endpoint_api_sites__site_id__sld_values_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                site_id: number;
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
                    "application/json": components["schemas"]["SldValuesResponse"];
                };
            };
            /** @description No such site, or the site has no diagram yet */
            404: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["SldNotFoundResponse"];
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
}
