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
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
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
            energy_cost_per_kwh: number;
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
            power_cost_per_kw: number;
            /**
             * Round Trip Efficiency Pct
             * @default 88
             */
            round_trip_efficiency_pct: number;
        };
        /** CandidateResult */
        CandidateResult: {
            /** Annual Demand Savings */
            annual_demand_savings: number;
            /** Annual Energy Cost Change */
            annual_energy_cost_change: number;
            /** Annual Om Cost */
            annual_om_cost: number;
            /** Average Peak Reduction Kw */
            average_peak_reduction_kw: number;
            /** Capex */
            capex: number;
            /** Cycles Per Year */
            cycles_per_year: number;
            /** Energy Kwh */
            energy_kwh: number;
            /** First Year Net Savings */
            first_year_net_savings: number;
            /** Npv */
            npv: number;
            /** Power Kw */
            power_kw: number;
            /** Simple Payback Years */
            simple_payback_years: number | null;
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
         * @description One day of the best candidate's dispatch (the day of the highest original peak).
         */
        DayProfile: {
            /** Battery Kw */
            battery_kw: number[];
            /** Date */
            date: string;
            /** Original Kw */
            original_kw: number[];
            /** Shaved Kw */
            shaved_kw: number[];
            /** Soc Pct */
            soc_pct: number[];
            /** Times */
            times: string[];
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
            /** Demand Savings */
            demand_savings: number;
            /** Month */
            month: string;
            /** Original Peak Kw */
            original_peak_kw: number;
            /** Shaved Peak Kw */
            shaved_peak_kw: number;
        };
        /**
         * PeakShavingTariff
         * @description The bill a peak-shaving battery changes: a demand charge on each month's highest
         *     15-minute import, and a flat energy price (the battery's losses cost energy).
         */
        PeakShavingTariff: {
            /** Demand Charge Per Kw Month */
            demand_charge_per_kw_month: number;
            /** Energy Price Per Kwh */
            energy_price_per_kwh: number;
            /**
             * Export Price Per Kwh
             * @default 0
             */
            export_price_per_kwh: number;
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
        /** SizingResult */
        SizingResult: {
            /** Best Index */
            best_index: number;
            /** Best Months */
            best_months: components["schemas"]["MonthResult"][];
            best_peak_day: components["schemas"]["DayProfile"] | null;
            /** Candidates */
            candidates: components["schemas"]["CandidateResult"][];
            /** Candidates Suggested */
            candidates_suggested: boolean;
            data_quality: components["schemas"]["DataQuality"];
            /** Notes */
            notes: string[];
            /**
             * Objective
             * @constant
             */
            objective: "peak_shaving";
            /**
             * Ran At
             * Format: date-time
             */
            ran_at: string;
            /** Timezone */
            timezone: string;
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
            /** Load */
            load?: (components["schemas"]["HistorianProfileSource"] | components["schemas"]["ManualProfileSource"]) | null;
            /**
             * Objective
             * @default peak_shaving
             * @constant
             */
            objective: "peak_shaving";
            tariff?: components["schemas"]["PeakShavingTariff"] | null;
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
}
