-- Migration: 029_track_device_and_point_updates
-- An edge collector's poll plan fingerprint is "<count>@<newest updated_at>" over a site's polled devices
-- and their NATIVE points, so every write to either must move updated_at: the API, the CSV import, the seeder
-- and raw SQL alike. A trigger does it in the database instead of trusting each write path.

ALTER TABLE device_points ADD COLUMN updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW();

COMMENT ON COLUMN device_points.updated_at IS 'When the point was last created or changed (set by trigger trg_device_points_updated_at)';

-- clock_timestamp(), not now(): the time of the write itself, not the start of its transaction, so a
-- long transaction can't stamp a time older than a change another transaction already committed.
CREATE FUNCTION set_updated_at() RETURNS trigger AS $$
BEGIN
    NEW.updated_at := clock_timestamp();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

COMMENT ON FUNCTION set_updated_at() IS 'BEFORE UPDATE trigger function: stamps updated_at with the time of the write';

CREATE TRIGGER trg_devices_updated_at
    BEFORE UPDATE ON devices
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

CREATE TRIGGER trg_device_points_updated_at
    BEFORE UPDATE ON device_points
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();
