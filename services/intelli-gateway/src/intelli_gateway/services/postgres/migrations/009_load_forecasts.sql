-- Migration: 009_load_forecasts
-- Site load forecasts: the point each site's load is read from (chosen by its admin), one run
-- per refresh, and the run's 15-minute intervals (site total only).

CREATE TABLE load_forecast_sources (
    site_id INTEGER CONSTRAINT load_forecast_sources_pkey PRIMARY KEY,
    device_id INTEGER NOT NULL,
    point_id INTEGER NOT NULL,
    updated_by TEXT NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE TABLE load_forecast_runs (
    id BIGSERIAL CONSTRAINT load_forecast_runs_pkey PRIMARY KEY,
    site_id INTEGER NOT NULL,
    method TEXT NOT NULL,
    issued_at TIMESTAMPTZ NOT NULL,
    resolution_minutes INTEGER NOT NULL
        CONSTRAINT ck_load_forecast_runs_resolution CHECK (resolution_minutes > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_load_forecast_runs_site_issued ON load_forecast_runs (site_id, issued_at DESC);

CREATE TABLE load_forecast_intervals (
    run_id BIGINT NOT NULL
        CONSTRAINT fk_load_forecast_intervals_run REFERENCES load_forecast_runs (id) ON DELETE CASCADE,
    site_id INTEGER NOT NULL,
    issued_at TIMESTAMPTZ NOT NULL,
    interval_start TIMESTAMPTZ NOT NULL,
    interval_end TIMESTAMPTZ NOT NULL,
    load_kw DOUBLE PRECISION NOT NULL,
    days_used INTEGER NOT NULL,
    CONSTRAINT ck_load_forecast_intervals_ordered CHECK (interval_end > interval_start),
    CONSTRAINT uq_load_forecast_intervals_run_start UNIQUE (run_id, interval_start)
);

CREATE INDEX idx_load_forecast_intervals_site_start_issued
    ON load_forecast_intervals (site_id, interval_start, issued_at);

COMMENT ON TABLE load_forecast_sources IS 'Per site: the backend-ot point (native or virtual) whose history the load forecast averages';
COMMENT ON COLUMN load_forecast_sources.site_id IS 'backend-ot site id';
COMMENT ON COLUMN load_forecast_sources.device_id IS 'backend-ot device id of the point';
COMMENT ON COLUMN load_forecast_sources.point_id IS 'backend-ot point id: a power point in W, kW or MW';
COMMENT ON COLUMN load_forecast_sources.updated_by IS 'User id of the admin who chose it';
COMMENT ON TABLE load_forecast_runs IS 'One load forecast per site refresh; kept until retention';
COMMENT ON COLUMN load_forecast_runs.method IS 'How it was built (similar_day)';
COMMENT ON TABLE load_forecast_intervals IS 'Intervals of a run: site load, mean over [interval_start, interval_end)';
COMMENT ON COLUMN load_forecast_intervals.load_kw IS 'Mean site load over the interval, kW';
COMMENT ON COLUMN load_forecast_intervals.days_used IS 'How many past days were averaged';
