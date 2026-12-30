-- Migration: 002_tariffs
-- The tariff library: versioned electricity rates (imported from URDB or entered by hand) that
-- sizing studies bill against. A study's tariff becomes a reference to one version.

CREATE TABLE tariffs (
    id BIGSERIAL CONSTRAINT tariffs_pkey PRIMARY KEY,
    name TEXT NOT NULL CONSTRAINT ck_tariffs_name CHECK (length(name) > 0),
    source TEXT NOT NULL CONSTRAINT ck_tariffs_source CHECK (source IN ('urdb', 'manual')),
    utility TEXT NOT NULL DEFAULT '',
    rate_name TEXT NOT NULL DEFAULT '',
    urdb_label TEXT,
    current_version INTEGER NOT NULL CONSTRAINT ck_tariffs_version CHECK (current_version >= 1),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE tariff_versions (
    tariff_id BIGINT NOT NULL CONSTRAINT fk_tariff_versions_tariff REFERENCES tariffs (id) ON DELETE CASCADE,
    version INTEGER NOT NULL,
    body JSONB NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT tariff_versions_pkey PRIMARY KEY (tariff_id, version)
);

CREATE INDEX idx_tariffs_updated ON tariffs (updated_at DESC);

COMMENT ON TABLE tariffs IS 'Electricity tariffs sizing (and later the EMS scheduler) bills against; no seed data';
COMMENT ON COLUMN tariffs.urdb_label IS 'The URDB rate id of the current version (source urdb); NULL for a manual tariff';
COMMENT ON COLUMN tariffs.current_version IS 'The newest version; older ones are kept so studies that pin them stay reproducible';
COMMENT ON TABLE tariff_versions IS 'Immutable tariff bodies (TariffBody, schemas/tariffs.py), one per version';

-- Studies held their tariff inline (three flat prices) until now; they now point at a library
-- version. The inline tariffs are dropped (the checklist asks for a tariff again) and every
-- stored result with them, since results now carry the tariff they were billed with.
UPDATE sizing_studies SET inputs = inputs - 'tariff', result = NULL;
