-- Migration: 032_byte_order_big_little
-- Byte order is stored as 'big' or 'little', the values the UI and CSV offer. Rows are rewritten to
-- the value they already decode as: only 'little' was ever read as little-endian, so 'big-endian'
-- and 'little-endian' (pinned as big-endian in contracts/modbus/backend-ot.decode-cases.json) both
-- become 'big'. Decoding is unchanged. Rewriting rows moves their updated_at (trigger, migration
-- 029), so edge collectors fetch their poll plan once more.

ALTER TABLE device_points ALTER COLUMN byte_order SET DEFAULT 'big';

UPDATE device_points SET byte_order = 'big' WHERE byte_order IN ('big-endian', 'little-endian');

COMMENT ON COLUMN device_points.byte_order IS 'Byte order within each register: big or little (only little is read as little-endian)';
