-- "Collectors" are called "nodes" now: a site's `collectors` list becomes `nodes`, and each BESS
-- and PV's `collector` becomes `node`. Ids, chains (`connected_to`) and feeders are unchanged.
-- Applied to the stored sites and to the shipped default configs (0008), so a reset still gives a
-- valid site. A config already renamed is left alone. storage/seed_data.py applies the same rename
-- to the 0003/0008 files it reads.

UPDATE sites SET config = (config - 'collectors') || jsonb_build_object('nodes', config->'collectors'),
        updated_at = now()
    WHERE config->'collectors' IS NOT NULL;

UPDATE sites SET config = jsonb_set(config, '{bess}', (
        SELECT COALESCE(jsonb_agg(
            CASE WHEN element->'collector' IS NOT NULL
                 THEN (element - 'collector') || jsonb_build_object('node', element->'collector')
                 ELSE element END
            ORDER BY position), '[]'::jsonb)
        FROM jsonb_array_elements(config->'bess') WITH ORDINALITY AS item (element, position)
    )), updated_at = now()
    WHERE jsonb_typeof(config->'bess') = 'array';

UPDATE sites SET config = jsonb_set(config, '{pv}', (
        SELECT COALESCE(jsonb_agg(
            CASE WHEN element->'collector' IS NOT NULL
                 THEN (element - 'collector') || jsonb_build_object('node', element->'collector')
                 ELSE element END
            ORDER BY position), '[]'::jsonb)
        FROM jsonb_array_elements(config->'pv') WITH ORDINALITY AS item (element, position)
    )), updated_at = now()
    WHERE jsonb_typeof(config->'pv') = 'array';

UPDATE default_site_configs
    SET config = (config - 'collectors') || jsonb_build_object('nodes', config->'collectors'),
        updated_at = now()
    WHERE config->'collectors' IS NOT NULL;

UPDATE default_site_configs SET config = jsonb_set(config, '{bess}', (
        SELECT COALESCE(jsonb_agg(
            CASE WHEN element->'collector' IS NOT NULL
                 THEN (element - 'collector') || jsonb_build_object('node', element->'collector')
                 ELSE element END
            ORDER BY position), '[]'::jsonb)
        FROM jsonb_array_elements(config->'bess') WITH ORDINALITY AS item (element, position)
    )), updated_at = now()
    WHERE jsonb_typeof(config->'bess') = 'array';

UPDATE default_site_configs SET config = jsonb_set(config, '{pv}', (
        SELECT COALESCE(jsonb_agg(
            CASE WHEN element->'collector' IS NOT NULL
                 THEN (element - 'collector') || jsonb_build_object('node', element->'collector')
                 ELSE element END
            ORDER BY position), '[]'::jsonb)
        FROM jsonb_array_elements(config->'pv') WITH ORDINALITY AS item (element, position)
    )), updated_at = now()
    WHERE jsonb_typeof(config->'pv') = 'array';
