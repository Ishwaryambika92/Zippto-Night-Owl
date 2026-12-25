-- ============================================================================
-- Zippto Night Owl — Phase 5, Question 4: Average Order Value (Night vs Day)
-- ============================================================================
-- Exact Competition Question (data/raw/questions.md, Q4):
--   "What is the average order value (GMV) of night orders and of day orders
--    since launch?"
-- Source Table:
--   delivered_orders (1 row per unique non-test delivered order; zero joins,
--   zero fan-out; refunds already linked via parent-order timestamps).
-- Primary Metric:
--   aov_gmv = AVG(gmv) (= SUM(gmv) / COUNT(*) since gmv has 0 NULLs).
-- Safety:
--   Read-only SELECT query; never modifies data or schemas.
-- ============================================================================

WITH post_launch_bands AS (
    SELECT
        CASE
            WHEN HOUR(created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END AS hour_band,
        gmv,
        discount,
        net_gmv
    FROM delivered_orders
    WHERE is_since_launch = 1
)
SELECT
    hour_band,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(AVG(gmv), 2) AS aov_gmv,
    ROUND(AVG(discount), 2) AS avg_discount,
    ROUND(AVG(gmv - discount), 2) AS avg_gmv_after_discount,
    ROUND(AVG(net_gmv), 2) AS avg_net_gmv,
    ROUND(MIN(gmv), 2) AS min_gmv,
    ROUND(MAX(gmv), 2) AS max_gmv,
    ROUND(STDDEV_SAMP(gmv), 2) AS stddev_gmv
FROM post_launch_bands
GROUP BY hour_band
ORDER BY
    CASE
        WHEN hour_band = 'Night (00:00-03:59 IST)' THEN 1
        WHEN hour_band = 'Day (04:00-23:59 IST)' THEN 2
        ELSE 3
    END;
