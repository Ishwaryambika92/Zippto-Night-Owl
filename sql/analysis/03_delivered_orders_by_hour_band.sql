-- ============================================================================
-- Zippto Night Owl — Phase 5, Question 3: Delivered Orders by Hour Band
-- ============================================================================
-- Business Question:
--   What share of delivered orders since launch (2026-09-28 00:00 IST onward)
--   are Night orders (00:00-03:59 IST) versus Day orders (04:00-23:59 IST)?
--   Compare volume, Gross GMV, Refund GMV, Net GMV, order share, and Gross AOV.
-- Source Table:
--   delivered_orders (standardized IST timestamp column: created_at_ist)
-- Safety:
--   Read-only SELECT query; never modifies data or schemas.
-- ============================================================================

WITH hourly_bands AS (
    SELECT
        CASE
            WHEN HOUR(created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END AS hour_band,
        gmv,
        refund_gmv,
        net_gmv
    FROM delivered_orders
    WHERE is_since_launch = 1
)
SELECT
    hour_band,
    COUNT(*) AS delivered_orders,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_of_orders_pct,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_gmv), 2) AS refund_gmv,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    ROUND(SUM(gmv) / COUNT(*), 2) AS gross_aov
FROM hourly_bands
GROUP BY hour_band
ORDER BY
    CASE
        WHEN hour_band = 'Night (00:00-03:59 IST)' THEN 1
        WHEN hour_band = 'Day (04:00-23:59 IST)' THEN 2
        ELSE 3
    END;
