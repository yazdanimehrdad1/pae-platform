-- Migration: 001_sizing_studies
-- BESS sizing studies: what the user entered and the last run's result.

CREATE TABLE sizing_studies (
    id BIGSERIAL CONSTRAINT sizing_studies_pkey PRIMARY KEY,
    name TEXT NOT NULL CONSTRAINT ck_sizing_studies_name CHECK (length(name) > 0),
    site_id INTEGER,
    inputs JSONB NOT NULL,
    result JSONB,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_sizing_studies_updated ON sizing_studies (updated_at DESC);

COMMENT ON TABLE sizing_studies IS 'BESS sizing studies; every input is entered by a user (no seed data)';
COMMENT ON COLUMN sizing_studies.site_id IS 'backend-ot site id of a historian load profile; NULL for a manually entered profile';
COMMENT ON COLUMN sizing_studies.inputs IS 'StudyInputs (schemas/sizing.py): load source, tariff, battery, finance, candidate sizes';
COMMENT ON COLUMN sizing_studies.result IS 'SizingResult of the last run; NULL until run, cleared when the inputs change';
