-- Fixed Modbus slots: every stored BESS, PV, load and feeder meter gets `modbus_slot`, its
-- 100-register block in its Modbus group. Until now a device's block was its position in the
-- list, so each one gets exactly that slot here and no address changes. From now on a slot stays
-- put when other assets are removed or reordered. Feeder meters start at slot 1 (the POI meter
-- holds slot 0 of the meter group). An element that already has a slot keeps it.

UPDATE sites SET config = jsonb_set(config, '{bess}', (
        SELECT COALESCE(jsonb_agg(
            CASE WHEN jsonb_typeof(element->'modbus_slot') = 'number' THEN element
                 ELSE element || jsonb_build_object('modbus_slot', position - 1) END
            ORDER BY position), '[]'::jsonb)
        FROM jsonb_array_elements(config->'bess') WITH ORDINALITY AS item (element, position)
    )), updated_at = now()
    WHERE jsonb_typeof(config->'bess') = 'array';

UPDATE sites SET config = jsonb_set(config, '{pv}', (
        SELECT COALESCE(jsonb_agg(
            CASE WHEN jsonb_typeof(element->'modbus_slot') = 'number' THEN element
                 ELSE element || jsonb_build_object('modbus_slot', position - 1) END
            ORDER BY position), '[]'::jsonb)
        FROM jsonb_array_elements(config->'pv') WITH ORDINALITY AS item (element, position)
    )), updated_at = now()
    WHERE jsonb_typeof(config->'pv') = 'array';

UPDATE sites SET config = jsonb_set(config, '{loads}', (
        SELECT COALESCE(jsonb_agg(
            CASE WHEN jsonb_typeof(element->'modbus_slot') = 'number' THEN element
                 ELSE element || jsonb_build_object('modbus_slot', position - 1) END
            ORDER BY position), '[]'::jsonb)
        FROM jsonb_array_elements(config->'loads') WITH ORDINALITY AS item (element, position)
    )), updated_at = now()
    WHERE jsonb_typeof(config->'loads') = 'array';

UPDATE sites SET config = jsonb_set(config, '{meters}', (
        SELECT COALESCE(jsonb_agg(
            CASE WHEN jsonb_typeof(element->'modbus_slot') = 'number' THEN element
                 ELSE element || jsonb_build_object('modbus_slot', position) END
            ORDER BY position), '[]'::jsonb)
        FROM jsonb_array_elements(config->'meters') WITH ORDINALITY AS item (element, position)
    )), updated_at = now()
    WHERE jsonb_typeof(config->'meters') = 'array';
