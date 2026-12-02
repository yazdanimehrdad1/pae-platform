-- Migration: 026_site_dashboards_rank
-- A site's ranked dashboards (1 to 5): the ones the Sites page shows, in rank order, when the
-- site's card is expanded. Unranked dashboards show only on the site's own page.

ALTER TABLE site_dashboards ADD COLUMN rank SMALLINT
    CONSTRAINT ck_site_dashboards_rank_range CHECK (rank BETWEEN 1 AND 5);

-- Each rank at most once per site.
CREATE UNIQUE INDEX uq_site_dashboards_site_rank ON site_dashboards (site_id, rank) WHERE rank IS NOT NULL;

COMMENT ON COLUMN site_dashboards.rank IS '1 to 5, unique per site: order on the Sites page (1 first); NULL: not shown there. Set through PUT /api/site-dashboards/site/{site_id}/ranking';
