-- ============================================================================
-- Zippto Night Owl — Phase 5, Question 9: Refund Rate (Night vs Day)
-- ============================================================================
-- Exact Competition Question (data/raw/questions.md, Q9):
--   "What is the refund rate (refunded GMV as % of GMV) for night and for day
--    orders since launch?"
-- Approved Definition:
--   Refund Rate by GMV (%) = ABS(Total Refund GMV) / Total Parent Order GMV * 100
-- Rules:
--   - Uses delivered parent orders (`delivered_orders`) LEFT JOINed to `refunds`
--     on `refunds.parent_order_id = delivered_orders.order_id` (1:0..1 UNIQUE key).
--   - Attributes refunds strictly to the PARENT order's `created_at_ist`,
--     NOT the refund row's event timestamp (+6.00 hour lag).
--   - Night = HOUR(d.created_at_ist) BETWEEN 0 AND 3  (00:00-03:59 IST)
--   - Day   = HOUR(d.created_at_ist) BETWEEN 4 AND 23 (04:00-23:59 IST)
--   - Post-launch only: d.is_since_launch = 1 (>= 2026-09-28 00:00:00 IST)
--   - Does NOT count refund rows as new delivered orders.
-- Safety:
--   Read-only SELECT query; never modifies data or schemas.
-- ============================================================================

WITH band_summary AS (
    SELECT
        CASE
            WHEN HOUR(d.created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(d.created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END AS hour_band,
        COUNT(*) AS parent_delivered_orders,
        SUM(CASE WHEN r.order_id IS NOT NULL THEN 1 ELSE 0 END) AS refunded_orders,
        100.0 * SUM(CASE WHEN r.order_id IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*) AS refunded_order_pct_raw,
        SUM(d.gmv) AS parent_order_gmv,
        SUM(COALESCE(ABS(r.gmv), 0.00)) AS abs_refund_gmv,
        100.0 * SUM(COALESCE(ABS(r.gmv), 0.00)) / SUM(d.gmv) AS refund_rate_gmv_pct_raw
    FROM delivered_orders d
    LEFT JOIN refunds r
      ON r.parent_order_id = d.order_id
    WHERE d.is_since_launch = 1
    GROUP BY
        CASE
            WHEN HOUR(d.created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(d.created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END
),
pp_diff AS (
    SELECT
        MAX(CASE WHEN hour_band = 'Night (00:00-03:59 IST)' THEN refund_rate_gmv_pct_raw END)
        - MAX(CASE WHEN hour_band = 'Day (04:00-23:59 IST)' THEN refund_rate_gmv_pct_raw END) AS night_minus_day_gmv_pp_raw,
        MAX(CASE WHEN hour_band = 'Night (00:00-03:59 IST)' THEN refunded_order_pct_raw END)
        - MAX(CASE WHEN hour_band = 'Day (04:00-23:59 IST)' THEN refunded_order_pct_raw END) AS night_minus_day_order_pp_raw
    FROM band_summary
)
SELECT
    b.hour_band,
    b.parent_delivered_orders,
    b.refunded_orders,
    ROUND(b.refunded_order_pct_raw, 2) AS refunded_order_pct,
    ROUND(b.parent_order_gmv, 2) AS parent_order_gmv,
    ROUND(b.abs_refund_gmv, 2) AS abs_refund_gmv,
    ROUND(b.refund_rate_gmv_pct_raw, 2) AS refund_rate_gmv_pct,
    ROUND(p.night_minus_day_gmv_pp_raw, 2) AS night_minus_day_gmv_pp,
    ROUND(p.night_minus_day_order_pp_raw, 2) AS night_minus_day_order_pp
FROM band_summary b
CROSS JOIN pp_diff p
ORDER BY
    CASE
        WHEN b.hour_band = 'Night (00:00-03:59 IST)' THEN 1
        WHEN b.hour_band = 'Day (04:00-23:59 IST)' THEN 2
        ELSE 3
    END;
