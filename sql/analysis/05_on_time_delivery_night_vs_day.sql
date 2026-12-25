-- ============================================================================
-- Zippto Night Owl — Phase 5, Question 5: On-Time Delivery % (Night vs Day)
-- ============================================================================
-- Exact Competition Question (data/raw/questions.md, Q5):
--   "What is the on-time % (delivered within the promised minutes) for night
--    and for day orders since launch?"
-- Source Table:
--   delivered_orders (includes all delivered orders, including refunded ones;
--   standardized IST timestamp: created_at_ist; launch filter: is_since_launch = 1)
-- Metric Definition:
--   Night    = HOUR(created_at_ist) BETWEEN 0 AND 3  (00:00-03:59 IST)
--   Day      = HOUR(created_at_ist) BETWEEN 4 AND 23 (04:00-23:59 IST)
--   On-time  = delivered_minutes <= promised_minutes
--   Late     = delivered_minutes > promised_minutes
-- Safety:
--   Read-only SELECT query; never modifies data or schemas.
-- ============================================================================

WITH band_summary AS (
    SELECT
        CASE
            WHEN HOUR(created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END AS hour_band,
        COUNT(*) AS delivered_orders,
        SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
        SUM(CASE WHEN delivered_minutes > promised_minutes THEN 1 ELSE 0 END) AS late_orders,
        100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*) AS on_time_pct_raw,
        100.0 * SUM(CASE WHEN delivered_minutes > promised_minutes THEN 1 ELSE 0 END) / COUNT(*) AS late_pct_raw,
        AVG(promised_minutes) AS avg_promised_minutes,
        AVG(delivered_minutes) AS avg_delivered_minutes
    FROM delivered_orders
    WHERE is_since_launch = 1
    GROUP BY
        CASE
            WHEN HOUR(created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END
),
pp_diff AS (
    SELECT
        MAX(CASE WHEN hour_band = 'Night (00:00-03:59 IST)' THEN on_time_pct_raw END)
        - MAX(CASE WHEN hour_band = 'Day (04:00-23:59 IST)' THEN on_time_pct_raw END) AS night_minus_day_pp_raw
    FROM band_summary
)
SELECT
    b.hour_band,
    b.delivered_orders,
    b.on_time_orders,
    b.late_orders,
    ROUND(b.on_time_pct_raw, 2) AS on_time_pct,
    ROUND(b.late_pct_raw, 2) AS late_pct,
    ROUND(p.night_minus_day_pp_raw, 2) AS night_minus_day_pp,
    ROUND(b.avg_promised_minutes, 2) AS avg_promised_minutes,
    ROUND(b.avg_delivered_minutes, 2) AS avg_delivered_minutes
FROM band_summary b
CROSS JOIN pp_diff p
ORDER BY
    CASE
        WHEN b.hour_band = 'Night (00:00-03:59 IST)' THEN 1
        WHEN b.hour_band = 'Day (04:00-23:59 IST)' THEN 2
        ELSE 3
    END;
