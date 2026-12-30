// GENERATED from contracts/openapi/optimizer.openapi.json by scripts/api-types.mjs.
// Do not edit: run `make api-types`. Import it as `@contracts/optimizer`.

export interface paths {
    "/api/healthz": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /**
         * Liveness
         * @description Dependency-free liveness check (the Docker HEALTHCHECK hits it).
         */
        get: operations["healthz_api_healthz_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/scheduling/backtest": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Replay the scheduler on history: each policy's bill against no battery and hindsight */
        post: operations["backtest_api_scheduling_backtest_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/scheduling/formulation": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** The dispatch LP one re-plan of a backtest solved, written out with its numbers */
        post: operations["formulation_api_scheduling_formulation_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sizing/preview": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** The load and PV a run would size against, summarised (no study needed) */
        post: operations["preview_profiles_api_sizing_preview_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sizing/studies": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List sizing studies */
        get: operations["list_studies_api_sizing_studies_get"];
        put?: never;
        /** Create a sizing study */
        post: operations["create_study_api_sizing_studies_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sizing/studies/{study_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** A sizing study */
        get: operations["get_study_api_sizing_studies__study_id__get"];
        /** Replace a study's name and inputs (clears its last result) */
        put: operations["replace_study_api_sizing_studies__study_id__put"];
        post?: never;
        /** Delete a study */
        delete: operations["delete_study_api_sizing_studies__study_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sizing/studies/{study_id}/checklist": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** What the study still needs before it can run */
        get: operations["study_checklist_api_sizing_studies__study_id__checklist_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sizing/studies/{study_id}/formulation": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** The study's last run written out: sizes tried, dispatch rules and selection rule */
        get: operations["study_formulation_api_sizing_studies__study_id__formulation_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/sizing/studies/{study_id}/run": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Run the study: read its profile, size every candidate, store the result */
        post: operations["run_study_api_sizing_studies__study_id__run_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/tariffs": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** List the tariff library */
        get: operations["list_tariffs_api_tariffs_get"];
        put?: never;
        /** Enter a tariff by hand */
        post: operations["create_tariff_api_tariffs_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/tariffs/urdb": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Import a URDB rate (the body intelli-gateway returned) as a new tariff */
        post: operations["import_tariff_api_tariffs_urdb_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/tariffs/{tariff_id}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** A tariff: current body, versions */
        get: operations["get_tariff_api_tariffs__tariff_id__get"];
        /** Edit a tariff: a new version when the body changed (a rename otherwise) */
        put: operations["edit_tariff_api_tariffs__tariff_id__put"];
        post?: never;
        /** Delete a tariff and its versions (409 while a study uses it) */
        delete: operations["delete_tariff_api_tariffs__tariff_id__delete"];
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/tariffs/{tariff_id}/urdb": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /**
         * Refresh from URDB: a new version when the rate (or the rate replacing it) changed
         * @description `name` is ignored here (rename with PUT).
         */
        post: operations["refresh_tariff_api_tariffs__tariff_id__urdb_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/tariffs/{tariff_id}/versions/{version}": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** One version of a tariff */
        get: operations["get_tariff_version_api_tariffs__tariff_id__versions__version__get"];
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
         * BacktestBattery
         * @description One BESS, in the sizing tool's terms. The round trip splits evenly between charge and
         *     discharge.
         */
        BacktestBattery: {
            /** Energy Kwh */
            energy_kwh: number;
            /**
             * Initial Soc Pct
             * @description At the start of the warm-up day; None: midway
             */
            initial_soc_pct?: number | null;
            /**
             * Max Soc Pct
             * @default 95
             */
            max_soc_pct: number;
            /**
             * Min Soc Pct
             * @default 10
             */
            min_soc_pct: number;
            /**
             * Name
             * @default BESS
             */
            name: string;
            /** Power Kw */
            power_kw: number;
            /**
             * Round Trip Efficiency Pct
             * @default 88
             */
            round_trip_efficiency_pct: number;
        };
        /**
         * BacktestCost
         * @description What the dispatch optimised over the replayed days (first tiers; see the notes).
         */
        BacktestCost: {
            /** Degradation */
            degradation: number;
            /** Demand Charge Increase */
            demand_charge_increase: number;
            /** Export Revenue */
            export_revenue: number;
            /** Import Energy */
            import_energy: number;
            /**
             * Objective
             * @description All of the above, the credit subtracted
             */
            objective: number;
            /**
             * Terminal Energy Credit
             * @description Energy left at the end, at its value
             */
            terminal_energy_credit: number;
        };
        /**
         * BacktestLimits
         * @description The connection's limits: import above the limit is reported, export above it curtailed.
         */
        BacktestLimits: {
            /** Export Limit Kw */
            export_limit_kw?: number | null;
            /** Import Limit Kw */
            import_limit_kw?: number | null;
        };
        /**
         * BacktestRequest
         * @description Replay `days` days from `start` (the day before is the forecast's warm-up, so the load and
         *     PV must cover it too). A historian source's own window is replaced by that period.
         */
        BacktestRequest: {
            /** Batteries */
            batteries: components["schemas"]["BacktestBattery"][];
            /**
             * Days
             * @default 7
             */
            days: number;
            /**
             * Degradation Cost Per Kwh
             * @description Per kWh discharged
             * @default 0
             */
            degradation_cost_per_kwh: number;
            /**
             * Horizon Hours
             * @default 48
             */
            horizon_hours: number;
            limits?: components["schemas"]["BacktestLimits"];
            /** Load */
            load: components["schemas"]["HistorianProfileSource"] | components["schemas"]["ManualProfileSource"] | components["schemas"]["TypicalProfileSource"];
            /** Pv */
            pv?: (components["schemas"]["HistorianProfileSource"] | components["schemas"]["ManualProfileSource"] | components["schemas"]["TypicalPvSource"]) | null;
            /**
             * Resolve Every Minutes
             * @default 60
             */
            resolve_every_minutes: number;
            /**
             * Start
             * Format: date-time
             * @description The first replayed moment, on a 15-minute boundary
             */
            start: string;
            tariff: components["schemas"]["TariffRef"];
            /**
             * Timezone
             * @description Billing zone; None: the site's, else UTC
             */
            timezone?: string | null;
        };
        /** BacktestResponse */
        BacktestResponse: {
            /**
             * Capture Pct
             * @description Share of perfect hindsight's savings the forecast-driven LP reaches
             */
            capture_pct: number | null;
            /**
             * Control Loss
             * @description Cost of re-planning over a rolling horizon, $
             */
            control_loss: number;
            /**
             * Forecast Loss
             * @description Cost of the forecast error to the LP, $
             */
            forecast_loss: number;
            /** Load Kw */
            load_kw: number[];
            /** Notes */
            notes: string[];
            /** Pv Kw */
            pv_kw: number[];
            /**
             * Runs
             * @description No battery first, perfect hindsight last
             */
            runs: components["schemas"]["BacktestRun"][];
            /** Slot Count */
            slot_count: number;
            /**
             * Slot Minutes
             * @default 15
             */
            slot_minutes: number;
            /**
             * Start
             * Format: date-time
             */
            start: string;
            tariff: components["schemas"]["TariffRef"];
            /** Tariff Name */
            tariff_name: string;
            /** Timezone */
            timezone: string;
        };
        /** BacktestRun */
        BacktestRun: {
            /**
             * Battery Kw
             * @description Per slot, all batteries: + discharge / - charge
             */
            battery_kw: number[];
            /**
             * Bill Savings
             * @description Against no battery, $
             */
            bill_savings: number;
            /**
             * Bill Total
             * @description The tariff's full bill of the replayed days, $
             */
            bill_total: number;
            cost: components["schemas"]["BacktestCost"];
            /** Discharged Kwh */
            discharged_kwh: number;
            /** Export Kwh */
            export_kwh: number;
            /**
             * Grid Kw
             * @description Per slot: + import / - export
             */
            grid_kw: number[];
            /** Import Kwh */
            import_kwh: number;
            /** Import Over Limit Kwh */
            import_over_limit_kwh: number;
            /** Label */
            label: string;
            /**
             * Name
             * @enum {string}
             */
            name: "no_battery" | "rule_based" | "lp_persistence" | "lp_perfect_forecast" | "perfect_hindsight";
            /** Peak Import Kw */
            peak_import_kw: number;
            /** Pv Curtailed Kwh */
            pv_curtailed_kwh: number;
            /**
             * Soc Pct
             * @description Per slot end, all batteries' energy / capacity
             */
            soc_pct: number[];
            /** Solve Count */
            solve_count: number;
        };
        /** BatteryAssumptions */
        BatteryAssumptions: {
            /**
             * Annual Capacity Fade Pct
             * @default 2
             */
            annual_capacity_fade_pct: number;
            /**
             * Annual Om Pct Of Capex
             * @default 1.5
             */
            annual_om_pct_of_capex: number;
            /** Energy Cost Per Kwh */
            energy_cost_per_kwh?: number | null;
            /**
             * Fixed Cost
             * @default 0
             */
            fixed_cost: number;
            /**
             * Max Soc Pct
             * @default 95
             */
            max_soc_pct: number;
            /**
             * Min Soc Pct
             * @default 10
             */
            min_soc_pct: number;
            /** Power Cost Per Kw */
            power_cost_per_kw?: number | null;
            /**
             * Round Trip Efficiency Pct
             * @default 88
             */
            round_trip_efficiency_pct: number;
        };
        /**
         * CandidateBasis
         * @description Where the sizes tried came from. limits: need.power_kw x power_factors by need.energy_kwh
         *     x energy_factors; peak: the peak x peak_fractions, for durations_h hours each; entered:
         *     every entered power with every entered energy.
         */
        CandidateBasis: {
            /** Durations H */
            durations_h: number[];
            /** Energy Factors */
            energy_factors: number[];
            /** Peak Fractions */
            peak_fractions: number[];
            /** Power Factors */
            power_factors: number[];
            /**
             * Source
             * @enum {string}
             */
            source: "entered" | "limits" | "peak";
        };
        /** CandidateResult */
        CandidateResult: {
            /** Annual Bill After */
            annual_bill_after: number | null;
            /** Annual Demand Savings */
            annual_demand_savings: number | null;
            /** Annual Energy Cost Change */
            annual_energy_cost_change: number | null;
            /** Annual Om Cost */
            annual_om_cost: number | null;
            /** Average Peak Reduction Kw */
            average_peak_reduction_kw: number;
            /** Capex */
            capex: number | null;
            /** Cycles Per Year */
            cycles_per_year: number;
            /** Energy Kwh */
            energy_kwh: number;
            /** First Year Net Savings */
            first_year_net_savings: number | null;
            /** Npv */
            npv: number | null;
            outcome: components["schemas"]["SiteOutcome"];
            /** Power Kw */
            power_kw: number;
            /** Simple Payback Years */
            simple_payback_years: number | null;
            verdict: components["schemas"]["SizeVerdict"] | null;
        };
        /** Checklist */
        Checklist: {
            /** Items */
            items: components["schemas"]["ChecklistItem"][];
            /** Ready */
            ready: boolean;
        };
        /** ChecklistItem */
        ChecklistItem: {
            /** Detail */
            detail: string;
            /** Key */
            key: string;
            /** Label */
            label: string;
            /**
             * Status
             * @enum {string}
             */
            status: "ok" | "missing" | "warning";
        };
        /**
         * ConstraintInstance
         * @description One row of a constraint with every number filled in. `slot` / `battery` say which row
         *     (None: the constraint isn't per slot / per battery).
         */
        ConstraintInstance: {
            /** Battery */
            battery: string | null;
            /** Slot */
            slot: number | null;
            /** Text */
            text: string;
        };
        /** DataQuality */
        DataQuality: {
            /** Days */
            days: number;
            /**
             * End
             * Format: date-time
             */
            end: string;
            /** Import Kwh */
            import_kwh: number;
            /** Mean Kw */
            mean_kw: number;
            /** Missing Pct */
            missing_pct: number;
            /** Missing Slots */
            missing_slots: number;
            /** Peak Kw */
            peak_kw: number;
            /** Pv Missing Pct */
            pv_missing_pct: number | null;
            /** Slots */
            slots: number;
            /**
             * Start
             * Format: date-time
             */
            start: string;
            /** Warnings */
            warnings: string[];
        };
        /**
         * DayProfile
         * @description One day of the featured size's dispatch: the worst day for the import limit, else for PV
         *     curtailment, else the day of the highest import.
         */
        DayProfile: {
            /** Battery Kw */
            battery_kw: number[];
            /** Date */
            date: string;
            /** Original Kw */
            original_kw: number[];
            /** Pv Kw */
            pv_kw: number[] | null;
            /** Reason */
            reason: string;
            /** Shaved Kw */
            shaved_kw: number[];
            /** Soc Pct */
            soc_pct: number[];
            /** Times */
            times: string[];
        };
        /**
         * DemandCharges
         * @description Time-of-use demand: per period, the month's highest 15-minute demand in its hours.
         */
        DemandCharges: {
            /**
             * Periods
             * @description Per period, its tiers ($/kW; tiers by kW)
             */
            periods: components["schemas"]["RateTier"][][];
            schedule: components["schemas"]["TouSchedule"];
            /**
             * Unit
             * @description kW, kVA, hp, ...
             */
            unit?: string | null;
            /** Window Minutes */
            window_minutes?: number | null;
        };
        /** EnergyCharges */
        EnergyCharges: {
            /**
             * Fuel Adjustments Monthly
             * @description $/kWh added in each month
             */
            fuel_adjustments_monthly?: number[] | null;
            /**
             * Periods
             * @description Per period, its tiers ($/kWh; tiers by kWh a month)
             */
            periods: components["schemas"]["RateTier"][][];
            schedule: components["schemas"]["TouSchedule"];
        };
        /** FinanceAssumptions */
        FinanceAssumptions: {
            /**
             * Discount Rate Pct
             * @default 8
             */
            discount_rate_pct: number;
            /**
             * Lifetime Years
             * @default 15
             */
            lifetime_years: number;
        };
        /** FixedCharge */
        FixedCharge: {
            /**
             * Amount
             * @description $ per interval
             */
            amount: number;
            /**
             * Per
             * @enum {string}
             */
            per: "day" | "month" | "year";
        };
        /**
         * FlatDemandCharges
         * @description The month's highest 15-minute demand at any hour, priced by the period its month uses.
         */
        FlatDemandCharges: {
            /**
             * Months
             * @description Period of each month
             */
            months: number[];
            /**
             * Periods
             * @description Per period, its tiers ($/kW)
             */
            periods: components["schemas"]["RateTier"][][];
            /** Unit */
            unit?: string | null;
        };
        /** FormulationConstraint */
        FormulationConstraint: {
            /** Description */
            description: string;
            /** Expression */
            expression: string;
            /** Instances */
            instances: components["schemas"]["ConstraintInstance"][];
            /** Name */
            name: string;
            /** Scope */
            scope: string;
        };
        /**
         * FormulationParameter
         * @description A number the problem is built from (one value: per-slot or per-battery values are in
         *     their own tables).
         */
        FormulationParameter: {
            /** Meaning */
            meaning: string;
            /** Symbol */
            symbol: string;
            /** Unit */
            unit: string;
            /** Value */
            value: number | null;
        };
        /**
         * FormulationRequest
         * @description A backtest's inputs and which of its re-plans to write out (0: the first).
         */
        FormulationRequest: {
            /** Batteries */
            batteries: components["schemas"]["BacktestBattery"][];
            /**
             * Days
             * @default 7
             */
            days: number;
            /**
             * Degradation Cost Per Kwh
             * @description Per kWh discharged
             * @default 0
             */
            degradation_cost_per_kwh: number;
            /**
             * Horizon Hours
             * @default 48
             */
            horizon_hours: number;
            limits?: components["schemas"]["BacktestLimits"];
            /** Load */
            load: components["schemas"]["HistorianProfileSource"] | components["schemas"]["ManualProfileSource"] | components["schemas"]["TypicalProfileSource"];
            /** Pv */
            pv?: (components["schemas"]["HistorianProfileSource"] | components["schemas"]["ManualProfileSource"] | components["schemas"]["TypicalPvSource"]) | null;
            /**
             * Resolve Every Minutes
             * @default 60
             */
            resolve_every_minutes: number;
            /**
             * Solve Index
             * @default 0
             */
            solve_index: number;
            /**
             * Start
             * Format: date-time
             * @description The first replayed moment, on a 15-minute boundary
             */
            start: string;
            tariff: components["schemas"]["TariffRef"];
            /**
             * Timezone
             * @description Billing zone; None: the site's, else UTC
             */
            timezone?: string | null;
        };
        /**
         * FormulationTerm
         * @description One part of the objective: its general form, the same with numbers, what it does and,
         *     when known, its value at the solution.
         */
        FormulationTerm: {
            /** Description */
            description: string;
            /** Expression */
            expression: string;
            /** Name */
            name: string;
            /** Unit */
            unit: string;
            /** Value */
            value: number | null;
            /** With Values */
            with_values: string;
        };
        /**
         * FormulationVariable
         * @description What the solver decides.
         */
        FormulationVariable: {
            /** Count */
            count: number;
            /** Domain */
            domain: string;
            /** Meaning */
            meaning: string;
            /** Symbol */
            symbol: string;
            /** Unit */
            unit: string;
        };
        /** GatewayDemandCharges */
        GatewayDemandCharges: {
            /** Periods */
            periods: components["schemas"]["GatewayRateTier"][][];
            schedule: components["schemas"]["GatewayTouSchedule"];
            /** Unit */
            unit?: string | null;
            /** Window Minutes */
            window_minutes?: number | null;
        };
        /** GatewayEnergyCharges */
        GatewayEnergyCharges: {
            /** Fuel Adjustments Monthly */
            fuel_adjustments_monthly?: number[] | null;
            /** Periods */
            periods: components["schemas"]["GatewayRateTier"][][];
            schedule: components["schemas"]["GatewayTouSchedule"];
        };
        /** GatewayFixedCharge */
        GatewayFixedCharge: {
            /** Amount */
            amount: number;
            /** Per */
            per: string;
        };
        /** GatewayFlatDemandCharges */
        GatewayFlatDemandCharges: {
            /** Months */
            months: number[];
            /** Periods */
            periods: components["schemas"]["GatewayRateTier"][][];
            /** Unit */
            unit?: string | null;
        };
        /** GatewayRateTier */
        GatewayRateTier: {
            /**
             * Adjustment
             * @default 0
             */
            adjustment: number;
            /** Max Units */
            max_units?: number | null;
            /** Rate */
            rate: number;
            /** Sell */
            sell?: number | null;
            /** Unit */
            unit?: string | null;
        };
        /** GatewayTouSchedule */
        GatewayTouSchedule: {
            /** Weekday */
            weekday: number[][];
            /** Weekend */
            weekend: number[][];
        };
        /** GatewayUtilityRate */
        GatewayUtilityRate: {
            /** Comments */
            comments?: string[];
            demand?: components["schemas"]["GatewayDemandCharges"] | null;
            /** End Date */
            end_date?: string | null;
            energy?: components["schemas"]["GatewayEnergyCharges"] | null;
            /**
             * Fetched At
             * Format: date-time
             */
            fetched_at: string;
            fixed_charge?: components["schemas"]["GatewayFixedCharge"] | null;
            flat_demand?: components["schemas"]["GatewayFlatDemandCharges"] | null;
            /** Label */
            label: string;
            minimum_charge?: components["schemas"]["GatewayFixedCharge"] | null;
            /** Name */
            name: string;
            /** Net Metering */
            net_metering?: string | null;
            /** Revised At */
            revised_at?: string | null;
            /** Sector */
            sector?: string | null;
            /** Source Url */
            source_url?: string | null;
            /** Start Date */
            start_date?: string | null;
            /** Supersedes */
            supersedes?: string | null;
            /** Unsupported */
            unsupported?: string[];
            /** Uri */
            uri?: string | null;
            /** Utility */
            utility: string;
        };
        /**
         * GridLimits
         * @description What the grid connection allows. A size meets the limits when import never goes over
         *     import_limit_kw and at most allowed_pv_curtailment_pct of the PV is wasted at the export
         *     limit (export above it is curtailed).
         */
        GridLimits: {
            /**
             * Allowed Pv Curtailment Pct
             * @default 0
             */
            allowed_pv_curtailment_pct: number;
            /** Export Limit Kw */
            export_limit_kw?: number | null;
            /** Import Limit Kw */
            import_limit_kw?: number | null;
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /** HealthResponse */
        HealthResponse: {
            /** Ok */
            ok: boolean;
        };
        /**
         * HistorianComponent
         * @description One backend-ot point (W, kW or MW) added into the profile. sign = -1 subtracts it, e.g.
         *     PV generation from a gross load, or a meter that reads import as negative.
         */
        HistorianComponent: {
            /** Device Id */
            device_id: number;
            /**
             * Label
             * @default
             */
            label: string;
            /** Point Id */
            point_id: number;
            /**
             * Sign
             * @default 1
             * @enum {integer}
             */
            sign: 1 | -1;
        };
        /**
         * HistorianProfileSource
         * @description Read the profile from backend-ot's historian: the sum of the components, as 15-minute
         *     means, over [start, end).
         */
        HistorianProfileSource: {
            /** Components */
            components: components["schemas"]["HistorianComponent"][];
            /**
             * End
             * Format: date-time
             */
            end: string;
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "historian";
            /** Site Id */
            site_id: number;
            /**
             * Start
             * Format: date-time
             */
            start: string;
        };
        /**
         * LpBattery
         * @description One battery's parameters, as the LP uses them.
         */
        LpBattery: {
            /** Charge Efficiency */
            charge_efficiency: number;
            /** Discharge Efficiency */
            discharge_efficiency: number;
            /** Energy Kwh */
            energy_kwh: number;
            /** Initial Soc Kwh */
            initial_soc_kwh: number;
            /** Max Kwh */
            max_kwh: number;
            /** Min Kwh */
            min_kwh: number;
            /** Name */
            name: string;
            /** Power Kw */
            power_kw: number;
        };
        /**
         * LpDemandPeriod
         * @description A demand charge for one billing month: the slots of the horizon it covers, the peak
         *     already set this month before the horizon, and its rate.
         */
        LpDemandPeriod: {
            /** Billing Month */
            billing_month: string;
            /** Charge */
            charge: string;
            /** Month To Date Peak Kw */
            month_to_date_peak_kw: number;
            /** Rate Per Kw */
            rate_per_kw: number;
            /** Slots */
            slots: number[];
            /** Symbol */
            symbol: string;
        };
        /**
         * LpFormulation
         * @description The EMS dispatch LP solved at one re-plan of a backtest's on-site run (persistence
         *     forecast), with the parameters it was given and its solution's objective.
         */
        LpFormulation: {
            /** Batteries */
            batteries: components["schemas"]["LpBattery"][];
            /** Constraints */
            constraints: components["schemas"]["FormulationConstraint"][];
            /** Demand Periods */
            demand_periods: components["schemas"]["LpDemandPeriod"][];
            /** Notes */
            notes: string[];
            /** Objective */
            objective: components["schemas"]["FormulationTerm"][];
            /** Objective Value */
            objective_value: number;
            optimality: components["schemas"]["LpOptimality"];
            /** Parameters */
            parameters: components["schemas"]["FormulationParameter"][];
            /** Resolve Every Minutes */
            resolve_every_minutes: number;
            run_series: components["schemas"]["LpSlotSeries"];
            series: components["schemas"]["LpSlotSeries"];
            /** Slot Count */
            slot_count: number;
            /** Slot Hours */
            slot_hours: number;
            /** Solve Count */
            solve_count: number;
            /** Solve Index */
            solve_index: number;
            /**
             * Solve Start
             * Format: date-time
             */
            solve_start: string;
            /** Solver */
            solver: string;
            /** Summary */
            summary: string[];
            /** Timezone */
            timezone: string;
            /** Variables */
            variables: components["schemas"]["FormulationVariable"][];
        };
        /**
         * LpOptimality
         * @description Whether this re-plan's answer is proven the global minimum of its LP, and whether the LP
         *     is exact here (no battery charges and discharges in the same slot).
         */
        LpOptimality: {
            /** Checks */
            checks: components["schemas"]["OptimalityCheck"][];
            /** Explanation */
            explanation: string[];
            /** Iterations */
            iterations: number | null;
            /** Proven Optimal */
            proven_optimal: boolean;
            /** Relaxation Exact */
            relaxation_exact: boolean;
            /** Simultaneous */
            simultaneous: components["schemas"]["SimultaneousSlot"][];
            /** Solver */
            solver: string;
            /** Solver Objective */
            solver_objective: number;
            /**
             * Status
             * @enum {string}
             */
            status: "optimal" | "optimal_inaccurate";
        };
        /**
         * LpSlotSeries
         * @description The per-slot parameters of the horizon, in slot order (slot t starts at times[t]).
         */
        LpSlotSeries: {
            /** Export Price Per Kwh */
            export_price_per_kwh: number[];
            /** Import Price Per Kwh */
            import_price_per_kwh: number[];
            /** Load Kw */
            load_kw: number[];
            /** Pv Kw */
            pv_kw: number[];
            /** Times */
            times: string[];
        };
        /**
         * ManualProfileSource
         * @description A profile the user entered (e.g. an uploaded CSV of time, kW): net grid import in kW,
         *     resampled to 15-minute means.
         */
        ManualProfileSource: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "manual";
            /** Samples */
            samples: components["schemas"]["ManualSample"][];
        };
        /** ManualSample */
        ManualSample: {
            /** Kw */
            kw: number;
            /**
             * Time
             * Format: date-time
             */
            time: string;
        };
        /** MonthResult */
        MonthResult: {
            /** Bill After */
            bill_after: number | null;
            /** Bill Before */
            bill_before: number | null;
            /** Demand Savings */
            demand_savings: number | null;
            /** Energy Cost After */
            energy_cost_after: number | null;
            /** Energy Cost Before */
            energy_cost_before: number | null;
            /** Import Over Limit Kwh */
            import_over_limit_kwh: number | null;
            /** Month */
            month: string;
            /** Original Peak Kw */
            original_peak_kw: number;
            /** Pv Curtailed Kwh */
            pv_curtailed_kwh: number | null;
            /** Shaved Peak Kw */
            shaved_peak_kw: number;
        };
        /**
         * OptimalityCheck
         * @description One piece of the solver's evidence that its answer is the global minimum.
         */
        OptimalityCheck: {
            /** Limit */
            limit: number;
            /** Meaning */
            meaning: string;
            /** Name */
            name: string;
            /** Passed */
            passed: boolean | null;
            /** Value */
            value: number | null;
        };
        /**
         * PreviewDay
         * @description An average day: 24 hourly means in the study's time zone (hour 0 = midnight).
         */
        PreviewDay: {
            /** Days */
            days: number;
            /** Label */
            label: string;
            /** Load Kw */
            load_kw: number[];
            /** Pv Kw */
            pv_kw: number[] | null;
        };
        /** PreviewMonth */
        PreviewMonth: {
            /** Load Kwh */
            load_kwh: number;
            /** Load Peak Kw */
            load_peak_kw: number;
            /** Month */
            month: string;
            /** Pv Kwh */
            pv_kwh: number | null;
        };
        /**
         * PreviewPeakDay
         * @description The day of the highest load, 15 minutes at a time.
         */
        PreviewPeakDay: {
            /** Date */
            date: string;
            /** Load Kw */
            load_kw: number[];
            /** Pv Kw */
            pv_kw: number[] | null;
            /** Times */
            times: string[];
        };
        /**
         * ProfilePreview
         * @description The load (and PV) a run would size against, summarised: totals, monthly energy and
         *     peaks, average days by season and day type, and the peak day.
         */
        ProfilePreview: {
            /** Days */
            days: number;
            /**
             * End
             * Format: date-time
             */
            end: string;
            /** Load Kwh */
            load_kwh: number;
            /** Load Mean Kw */
            load_mean_kw: number;
            /** Load Missing Pct */
            load_missing_pct: number;
            /** Load Peak Kw */
            load_peak_kw: number;
            /**
             * Load Peak Time
             * Format: date-time
             */
            load_peak_time: string;
            /** Months */
            months: components["schemas"]["PreviewMonth"][];
            /** Notes */
            notes: string[];
            peak_day: components["schemas"]["PreviewPeakDay"];
            /** Pv Kwh */
            pv_kwh: number | null;
            /** Pv Peak Kw */
            pv_peak_kw: number | null;
            /**
             * Start
             * Format: date-time
             */
            start: string;
            /** Timezone */
            timezone: string;
            /** Typical Days */
            typical_days: components["schemas"]["PreviewDay"][];
        };
        /**
         * ProfilePreviewRequest
         * @description The profile part of a study's inputs (saved or not), to see what a run would use.
         */
        ProfilePreviewRequest: {
            /** Load */
            load: components["schemas"]["HistorianProfileSource"] | components["schemas"]["ManualProfileSource"] | components["schemas"]["TypicalProfileSource"];
            /** Pv */
            pv?: (components["schemas"]["HistorianProfileSource"] | components["schemas"]["ManualProfileSource"] | components["schemas"]["TypicalPvSource"]) | null;
            /** Timezone */
            timezone?: string | null;
        };
        /** RateTier */
        RateTier: {
            /**
             * Adjustment
             * @description Added to `rate`, $ per unit
             * @default 0
             */
            adjustment: number;
            /**
             * Max Units
             * @description This tier applies up to this many units; None: no limit
             */
            max_units?: number | null;
            /**
             * Rate
             * @description Price per unit before adjustments, $
             */
            rate: number;
            /**
             * Sell
             * @description Energy only: price paid for exported kWh, $
             */
            sell?: number | null;
            /**
             * Unit
             * @description e.g. kWh, kW
             */
            unit?: string | null;
        };
        /**
         * Shortfall
         * @description Why a size broke a limit: in every slot over the import limit the battery was either at
         *     full power or empty; in every slot that curtailed PV it was either charging at full power or
         *     full. Hours are per year; the worst slot and day are the data's own (UTC time).
         */
        Shortfall: {
            /** Hours Energy */
            hours_energy: number;
            /** Hours Power */
            hours_power: number;
            /**
             * Worst Cause
             * @enum {string}
             */
            worst_cause: "power" | "energy";
            /** Worst Day */
            worst_day: string;
            /** Worst Day Kwh */
            worst_day_kwh: number;
            /** Worst Kw */
            worst_kw: number;
            /**
             * Worst Time
             * Format: date-time
             */
            worst_time: string;
        };
        /**
         * SimultaneousSlot
         * @description A slot where the answer charges and discharges one battery at once.
         */
        SimultaneousSlot: {
            /** Battery */
            battery: string;
            /** Charge Kw */
            charge_kw: number;
            /** Discharge Kw */
            discharge_kw: number;
            /** Slot */
            slot: number;
        };
        /**
         * SiteOutcome
         * @description A year of the site's grid exchange, without a battery or with one size. Energies and hours
         *     are per year (scaled when the data covers less). Limit fields are None without that limit,
         *     PV fields None without PV.
         */
        SiteOutcome: {
            /** Grid Export Kwh */
            grid_export_kwh: number;
            /** Grid Import Kwh */
            grid_import_kwh: number;
            /** Import Over Limit Hours */
            import_over_limit_hours: number | null;
            /** Import Over Limit Kwh */
            import_over_limit_kwh: number | null;
            /** Meets Limits */
            meets_limits: boolean | null;
            /** Peak Import Kw */
            peak_import_kw: number;
            /** Pv Curtailed Kwh */
            pv_curtailed_kwh: number | null;
            /** Pv Curtailed Pct */
            pv_curtailed_pct: number | null;
            /** Pv Kwh */
            pv_kwh: number | null;
            /** Self Consumption Pct */
            self_consumption_pct: number | null;
            /** Worst Import Day */
            worst_import_day: string | null;
        };
        /**
         * SizeCandidates
         * @description The power and energy sizes to try (every pair). Empty = suggested from the profile.
         */
        SizeCandidates: {
            /** Energy Kwh */
            energy_kwh?: number[];
            /** Power Kw */
            power_kw?: number[];
        };
        /**
         * SizeVerdict
         * @description How one size did against the limits, for the results' "why" column. None without limits.
         */
        SizeVerdict: {
            curtailment_shortfall: components["schemas"]["Shortfall"] | null;
            /** Deliverable Kwh */
            deliverable_kwh: number;
            /** Hold Day */
            hold_day: string | null;
            /** Hold Day Kwh */
            hold_day_kwh: number | null;
            /** Hold Peak Kw */
            hold_peak_kw: number | null;
            import_shortfall: components["schemas"]["Shortfall"] | null;
            /** Meets Limits */
            meets_limits: boolean;
            /** Storable Kwh */
            storable_kwh: number;
            /** Store Day */
            store_day: string | null;
            /** Store Day Kwh */
            store_day_kwh: number | null;
            /** Store Peak Kw */
            store_peak_kw: number | null;
        };
        /**
         * SizingCandidateRow
         * @description One size in the search: the decision, and what the selection reads from its year.
         */
        SizingCandidateRow: {
            /** Average Peak Reduction Kw */
            average_peak_reduction_kw: number;
            /** Capex */
            capex: number | null;
            /** Energy Kwh */
            energy_kwh: number;
            /** Index */
            index: number;
            /** Meets Limits */
            meets_limits: boolean | null;
            /** Npv */
            npv: number | null;
            /** Power Kw */
            power_kw: number;
            /** Self Consumption Pct */
            self_consumption_pct: number | null;
        };
        /**
         * SizingFormulation
         * @description The sizing tool's problem as it is: a search over (power, energy) pairs, each simulated
         *     over the year with fixed dispatch rules, and a selection rule over their outcomes. Not an
         *     optimization solver: the 'constraints' are the dispatch rules each slot follows.
         */
        SizingFormulation: {
            /** Candidate Basis */
            candidate_basis: string;
            /** Candidates */
            candidates: components["schemas"]["SizingCandidateRow"][];
            /** Constraints */
            constraints: components["schemas"]["FormulationConstraint"][];
            /** Decision */
            decision: string;
            /**
             * Mode
             * @enum {string}
             */
            mode: "shave_peaks" | "hold_limit" | "hold_limit_pv_first" | "self_consumption";
            /** Notes */
            notes: string[];
            /** Parameters */
            parameters: components["schemas"]["FormulationParameter"][];
            /**
             * Ran At
             * Format: date-time
             */
            ran_at: string;
            /** Selected Index */
            selected_index: number;
            /** Selection */
            selection: components["schemas"]["SizingSelectionStep"][];
            /** Slot Count */
            slot_count: number;
            /** Slot Hours */
            slot_hours: number;
            /** Study Id */
            study_id: number;
            /** Study Name */
            study_name: string;
            /** Summary */
            summary: string[];
            /** Timezone */
            timezone: string;
        };
        /**
         * SizingNeed
         * @description What the limits ask of a battery, from the site's year without one: the largest kW and
         *     the worst day over each limit, and the size the suggestions are built around (power: the
         *     larger kW; energy: the worse day through the battery's losses and usable window, at least
         *     half an hour of the power). None fields: that limit isn't given or never broken.
         */
        SizingNeed: {
            /** Energy Kwh */
            energy_kwh: number;
            /** Import Over Days */
            import_over_days: number | null;
            /** Import Over Kw */
            import_over_kw: number | null;
            /** Import Worst Day */
            import_worst_day: string | null;
            /** Import Worst Day Kwh */
            import_worst_day_kwh: number | null;
            /** Power Kw */
            power_kw: number;
            /** Pv Over Days */
            pv_over_days: number | null;
            /** Pv Over Kw */
            pv_over_kw: number | null;
            /** Pv Worst Day */
            pv_worst_day: string | null;
            /** Pv Worst Day Kwh */
            pv_worst_day_kwh: number | null;
        };
        /** SizingResult */
        SizingResult: {
            /** Annual Bill Before */
            annual_bill_before: number | null;
            /** Annual Fixed Charges */
            annual_fixed_charges: number | null;
            baseline: components["schemas"]["SiteOutcome"];
            /** Best Npv Index */
            best_npv_index: number | null;
            candidate_basis: components["schemas"]["CandidateBasis"];
            /** Candidates */
            candidates: components["schemas"]["CandidateResult"][];
            /** Candidates Suggested */
            candidates_suggested: boolean;
            data_quality: components["schemas"]["DataQuality"];
            featured_day: components["schemas"]["DayProfile"] | null;
            /** Featured Index */
            featured_index: number;
            /** Featured Months */
            featured_months: components["schemas"]["MonthResult"][];
            limits: components["schemas"]["GridLimits"] | null;
            need: components["schemas"]["SizingNeed"] | null;
            /** Notes */
            notes: string[];
            /**
             * Ran At
             * Format: date-time
             */
            ran_at: string;
            /** Recommended By */
            recommended_by: ("capex" | "size") | null;
            /** Recommended Index */
            recommended_index: number | null;
            tariff: components["schemas"]["SizingTariff"] | null;
            /** Timezone */
            timezone: string;
        };
        /**
         * SizingSelectionStep
         * @description One step of how the result's size is chosen, with which candidates it applied to.
         */
        SizingSelectionStep: {
            /** Applies */
            applies: boolean;
            /** Detail */
            detail: string;
            /** Rule */
            rule: string;
        };
        /**
         * SizingTariff
         * @description The tariff version a result was billed with.
         */
        SizingTariff: {
            /** Name */
            name: string;
            /** Rate Name */
            rate_name: string;
            /** Tariff Id */
            tariff_id: number;
            /** Utility */
            utility: string;
            /** Version */
            version: number;
        };
        /** Study */
        Study: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Id */
            id: number;
            inputs: components["schemas"]["StudyInputs"];
            /** Name */
            name: string;
            result: components["schemas"]["SizingResult"] | null;
            /** Site Id */
            site_id: number | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /** StudyInputs */
        StudyInputs: {
            battery?: components["schemas"]["BatteryAssumptions"] | null;
            candidates?: components["schemas"]["SizeCandidates"];
            finance?: components["schemas"]["FinanceAssumptions"] | null;
            grid?: components["schemas"]["GridLimits"] | null;
            /** Load */
            load?: (components["schemas"]["HistorianProfileSource"] | components["schemas"]["ManualProfileSource"] | components["schemas"]["TypicalProfileSource"]) | null;
            /**
             * Objective
             * @default peak_shaving
             * @constant
             */
            objective: "peak_shaving";
            /** Pv */
            pv?: (components["schemas"]["HistorianProfileSource"] | components["schemas"]["ManualProfileSource"] | components["schemas"]["TypicalPvSource"]) | null;
            tariff?: components["schemas"]["TariffRef"] | null;
            /** Timezone */
            timezone?: string | null;
        };
        /** StudySummary */
        StudySummary: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Ran At */
            ran_at: string | null;
            /** Site Id */
            site_id: number | null;
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
        };
        /**
         * StudyWriteRequest
         * @description Create or replace a study. Replacing its inputs clears its last result.
         */
        StudyWriteRequest: {
            inputs?: components["schemas"]["StudyInputs"];
            /** Name */
            name: string;
        };
        /** Tariff */
        Tariff: {
            /** @description The current version's body */
            body: components["schemas"]["TariffBody"];
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Current Version */
            current_version: number;
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Rate Name */
            rate_name: string;
            /**
             * Source
             * @enum {string}
             */
            source: "urdb" | "manual";
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Urdb Label */
            urdb_label: string | null;
            /** Utility */
            utility: string;
            /**
             * Versions
             * @description Newest first
             */
            versions: components["schemas"]["TariffVersionInfo"][];
        };
        /** TariffBody */
        TariffBody: {
            /** Comments */
            comments?: string[];
            demand?: components["schemas"]["DemandCharges"] | null;
            energy?: components["schemas"]["EnergyCharges"] | null;
            /**
             * Export Price Per Kwh
             * @description Paid for exported kWh when the energy tier has no `sell`
             * @default 0
             */
            export_price_per_kwh: number;
            fixed_charge?: components["schemas"]["FixedCharge"] | null;
            flat_demand?: components["schemas"]["FlatDemandCharges"] | null;
            minimum_charge?: components["schemas"]["FixedCharge"] | null;
            /** Net Metering */
            net_metering?: string | null;
            /**
             * Rate Name
             * @default
             */
            rate_name: string;
            /** Sector */
            sector?: string | null;
            /**
             * Unsupported
             * @description Charges of the source rate this body leaves out (URDB field names)
             */
            unsupported?: string[];
            urdb?: components["schemas"]["UrdbOrigin"] | null;
            /**
             * Utility
             * @default
             */
            utility: string;
        };
        /**
         * TariffRef
         * @description A study's tariff: one version of a library tariff.
         */
        TariffRef: {
            /** Tariff Id */
            tariff_id: number;
            /** Version */
            version: number;
        };
        /** TariffSummary */
        TariffSummary: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Current Version */
            current_version: number;
            /** Id */
            id: number;
            /** Name */
            name: string;
            /** Rate Name */
            rate_name: string;
            /**
             * Source
             * @enum {string}
             */
            source: "urdb" | "manual";
            /**
             * Updated At
             * Format: date-time
             */
            updated_at: string;
            /** Urdb Label */
            urdb_label: string | null;
            /** Utility */
            utility: string;
        };
        /** TariffVersion */
        TariffVersion: {
            body: components["schemas"]["TariffBody"];
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Name */
            name: string;
            /** Note */
            note: string;
            /** Tariff Id */
            tariff_id: number;
            /** Version */
            version: number;
        };
        /** TariffVersionInfo */
        TariffVersionInfo: {
            /**
             * Created At
             * Format: date-time
             */
            created_at: string;
            /** Note */
            note: string;
            /** Version */
            version: number;
        };
        /**
         * TariffWriteRequest
         * @description A manual tariff, or a new version of any tariff edited by hand (a body equal to the
         *     current one only renames).
         */
        TariffWriteRequest: {
            body: components["schemas"]["TariffBody"];
            /** Name */
            name: string;
        };
        /** TouSchedule */
        TouSchedule: {
            /**
             * Weekday
             * @description 12 months x 24 hours of period indices
             */
            weekday: number[][];
            /**
             * Weekend
             * @description 12 months x 24 hours of period indices
             */
            weekend: number[][];
        };
        /**
         * TypicalProfileSource
         * @description An estimated profile, for a site without metered data: a year of `load_type`'s typical
         *     shape (sizing/typical_profile.py), scaled so its lowest 15 minutes are min_kw and its highest
         *     max_kw. Only these values are stored; the year is generated again on every run.
         */
        TypicalProfileSource: {
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "typical";
            /**
             * Load Type
             * @enum {string}
             */
            load_type: "office" | "retail" | "warehouse" | "factory_1_shift" | "factory_2_shift" | "factory_3_shift" | "hospital" | "school" | "ev_charging";
            /** Max Kw */
            max_kw: number;
            /** Min Kw */
            min_kw: number;
            /** Year */
            year: number;
        };
        /**
         * TypicalPvSource
         * @description Estimated PV, for a site without PV data: computed for the load's dates from the sun's
         *     position at latitude/longitude, clear-sky sunlight on a panel at tilt_deg facing azimuth_deg
         *     (defaults: tilted at the latitude, at most 35 degrees, facing the equator), the system's
         *     losses and a generic weather mix for `climate` (sizing/typical_pv.py). Rough: no local
         *     weather, no shading.
         */
        TypicalPvSource: {
            /** Azimuth Deg */
            azimuth_deg?: number | null;
            /** Capacity Kwp */
            capacity_kwp: number;
            /**
             * Climate
             * @default average
             * @enum {string}
             */
            climate: "sunny" | "average" | "cloudy";
            /**
             * @description discriminator enum property added by openapi-typescript
             * @enum {string}
             */
            kind: "typical";
            /** Latitude */
            latitude: number;
            /** Longitude */
            longitude: number;
            /** Tilt Deg */
            tilt_deg?: number | null;
        };
        /**
         * UrdbImportRequest
         * @description A rate exactly as intelli-gateway's `GET /api/v1/utility-rates/{label}` returned it.
         *     Without a name, the tariff is named after the utility and rate.
         */
        UrdbImportRequest: {
            /** Name */
            name?: string | null;
            rate: components["schemas"]["GatewayUtilityRate"];
        };
        /**
         * UrdbOrigin
         * @description Where an imported version came from.
         */
        UrdbOrigin: {
            /** End Date */
            end_date?: string | null;
            /**
             * Fetched At
             * Format: date-time
             */
            fetched_at: string;
            /**
             * Label
             * @description The rate's id in URDB
             */
            label: string;
            /**
             * Revised At
             * @description Its latest edit in URDB
             */
            revised_at?: string | null;
            /** Source Url */
            source_url?: string | null;
            /** Start Date */
            start_date?: string | null;
            /** Supersedes */
            supersedes?: string | null;
            /** Uri */
            uri?: string | null;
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
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    healthz_api_healthz_get: {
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
    backtest_api_scheduling_backtest_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["BacktestRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["BacktestResponse"];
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
    formulation_api_scheduling_formulation_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["FormulationRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["LpFormulation"];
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
    preview_profiles_api_sizing_preview_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["ProfilePreviewRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["ProfilePreview"];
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
    list_studies_api_sizing_studies_get: {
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
                    "application/json": components["schemas"]["StudySummary"][];
                };
            };
        };
    };
    create_study_api_sizing_studies_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StudyWriteRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Study"];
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
    get_study_api_sizing_studies__study_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                study_id: number;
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
                    "application/json": components["schemas"]["Study"];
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
    replace_study_api_sizing_studies__study_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                study_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["StudyWriteRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Study"];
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
    delete_study_api_sizing_studies__study_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                study_id: number;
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
    study_checklist_api_sizing_studies__study_id__checklist_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                study_id: number;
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
                    "application/json": components["schemas"]["Checklist"];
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
    study_formulation_api_sizing_studies__study_id__formulation_get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                study_id: number;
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
                    "application/json": components["schemas"]["SizingFormulation"];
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
    run_study_api_sizing_studies__study_id__run_post: {
        parameters: {
            query?: never;
            header?: {
                authorization?: string | null;
            };
            path: {
                study_id: number;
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
                    "application/json": components["schemas"]["Study"];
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
    list_tariffs_api_tariffs_get: {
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
                    "application/json": components["schemas"]["TariffSummary"][];
                };
            };
        };
    };
    create_tariff_api_tariffs_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TariffWriteRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Tariff"];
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
    import_tariff_api_tariffs_urdb_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UrdbImportRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            201: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Tariff"];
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
    get_tariff_api_tariffs__tariff_id__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tariff_id: number;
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
                    "application/json": components["schemas"]["Tariff"];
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
    edit_tariff_api_tariffs__tariff_id__put: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tariff_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["TariffWriteRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Tariff"];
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
    delete_tariff_api_tariffs__tariff_id__delete: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tariff_id: number;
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
    refresh_tariff_api_tariffs__tariff_id__urdb_post: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tariff_id: number;
            };
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["UrdbImportRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["Tariff"];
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
    get_tariff_version_api_tariffs__tariff_id__versions__version__get: {
        parameters: {
            query?: never;
            header?: never;
            path: {
                tariff_id: number;
                version: number;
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
                    "application/json": components["schemas"]["TariffVersion"];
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
