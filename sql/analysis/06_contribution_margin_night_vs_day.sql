-- ============================================================================
-- Zippto Night Owl — Phase 5, Question 6: Contribution Margin (Night vs Day)
-- ============================================================================
-- Exact Competition Question (data/raw/questions.md, Q6):
--   "What is the contribution margin per order for night and for day orders
--    since launch (net revenue after discounts, minus rider cost, packaging
--    and night store cost, including store-nights with no orders)?"
-- Approved Primary Formula (Formula 1 — Cost-Sheet-Based Interpretation):
--   Net Revenue = gross_margin_on_goods * (net_gmv - discount) + delivery_fee
--   Contribution Margin = Net Revenue - Rider Cost - Packaging Cost
--                         - Allocated Night Store Cost
-- Cost Parameters:
--   Loaded dynamically from `business_costs` and `rider_hourly_cost`
--   (zero hardcoded cost rates or dates).
-- Zero-Order Store-Night Handling:
--   Uses a complete (night-enabled store x launch date) calendar grid
--   LEFT JOINed to night delivered orders so zero-order store-nights retain
--   their full fixed nightly store cost.
-- Safety:
--   Read-only SELECT query; never modifies data or schemas.
-- ============================================================================

WITH RECURSIVE launch_bounds AS (
    SELECT
        MIN(order_date_ist) AS min_launch_date,
        MAX(order_date_ist) AS max_launch_date
    FROM delivered_orders
    WHERE is_since_launch = 1
),
launch_dates AS (
    SELECT min_launch_date AS night_date, max_launch_date
    FROM launch_bounds
    UNION ALL
    SELECT DATE_ADD(night_date, INTERVAL 1 DAY), max_launch_date
    FROM launch_dates
    WHERE night_date < max_launch_date
),
store_night_grid AS (
    SELECT
        s.store_id,
        d.night_date,
        bc.night_store_cost_per_store_per_night_inr AS store_night_cost
    FROM stores s
    CROSS JOIN launch_dates d
    CROSS JOIN business_costs bc
    WHERE s.night_enabled = 1
),
night_orders_by_store_date AS (
    SELECT
        store_id,
        order_date_ist AS night_date,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE is_since_launch = 1
      AND HOUR(created_at_ist) BETWEEN 0 AND 3
    GROUP BY store_id, order_date_ist
),
night_store_cost_total AS (
    SELECT
        SUM(g.store_night_cost) AS total_night_store_cost
    FROM store_night_grid g
    LEFT JOIN night_orders_by_store_date n
      ON g.store_id = n.store_id
     AND g.night_date = n.night_date
),
band_agg AS (
    SELECT
        CASE
            WHEN HOUR(d.created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(d.created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END AS hour_band,
        COUNT(*) AS delivered_orders,
        SUM(d.gmv) AS gross_gmv,
        SUM(d.refund_gmv) AS refund_gmv,
        SUM(d.net_gmv) AS net_gmv,
        SUM(d.discount) AS discount,
        SUM(d.delivery_fee) AS delivery_fee,
        SUM(bc.gross_margin_on_goods * (d.net_gmv - d.discount) + d.delivery_fee) AS net_revenue,
        SUM(r.rider_cost_per_order) AS rider_cost,
        SUM(bc.packaging_cost_per_order) AS packaging_cost
    FROM delivered_orders d
    INNER JOIN rider_hourly_cost r
      ON HOUR(d.created_at_ist) = r.hour
    CROSS JOIN business_costs bc
    WHERE d.is_since_launch = 1
    GROUP BY
        CASE
            WHEN HOUR(d.created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(d.created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END
),
with_costs AS (
    SELECT
        b.hour_band,
        b.delivered_orders,
        b.gross_gmv,
        b.refund_gmv,
        b.net_gmv,
        b.discount,
        b.delivery_fee,
        b.net_revenue,
        b.rider_cost,
        b.packaging_cost,
        CASE
            WHEN b.hour_band = 'Night (00:00-03:59 IST)' THEN ns.total_night_store_cost
            ELSE 0.00
        END AS night_store_cost
    FROM band_agg b
    CROSS JOIN night_store_cost_total ns
),
with_cm AS (
    SELECT
        hour_band,
        delivered_orders,
        gross_gmv,
        refund_gmv,
        net_gmv,
        discount,
        delivery_fee,
        net_revenue,
        rider_cost,
        packaging_cost,
        night_store_cost,
        (rider_cost + packaging_cost + night_store_cost) AS total_cost,
        (net_revenue - rider_cost - packaging_cost - night_store_cost) AS contribution_margin
    FROM with_costs
),
diff_cte AS (
    SELECT
        MAX(CASE WHEN hour_band = 'Night (00:00-03:59 IST)' THEN contribution_margin / delivered_orders END)
        - MAX(CASE WHEN hour_band = 'Day (04:00-23:59 IST)' THEN contribution_margin / delivered_orders END) AS night_minus_day_cm_per_order
    FROM with_cm
)
SELECT
    w.hour_band,
    w.delivered_orders,
    ROUND(w.gross_gmv, 2) AS gross_gmv,
    ROUND(w.refund_gmv, 2) AS refund_gmv,
    ROUND(w.net_gmv, 2) AS net_gmv,
    ROUND(w.discount, 2) AS discount,
    ROUND(w.delivery_fee, 2) AS delivery_fee,
    ROUND(w.net_revenue, 2) AS net_revenue,
    ROUND(w.rider_cost, 2) AS rider_cost,
    ROUND(w.packaging_cost, 2) AS packaging_cost,
    ROUND(w.night_store_cost, 2) AS night_store_cost,
    ROUND(w.total_cost, 2) AS total_cost,
    ROUND(w.contribution_margin, 2) AS contribution_margin,
    ROUND(w.net_revenue / w.delivered_orders, 2) AS net_rev_per_order,
    ROUND(w.rider_cost / w.delivered_orders, 2) AS rider_cost_per_order,
    ROUND(w.packaging_cost / w.delivered_orders, 2) AS packaging_cost_per_order,
    ROUND(w.night_store_cost / w.delivered_orders, 2) AS store_cost_per_order,
    ROUND(w.contribution_margin / w.delivered_orders, 2) AS cm_per_order,
    ROUND(100.0 * w.contribution_margin / w.net_revenue, 2) AS cm_pct_of_net_revenue,
    ROUND(100.0 * w.contribution_margin / w.net_gmv, 2) AS cm_pct_of_net_gmv,
    ROUND(d.night_minus_day_cm_per_order, 2) AS night_minus_day_cm_per_order
FROM with_cm w
CROSS JOIN diff_cte d
ORDER BY
    CASE
        WHEN w.hour_band = 'Night (00:00-03:59 IST)' THEN 1
        WHEN w.hour_band = 'Day (04:00-23:59 IST)' THEN 2
        ELSE 3
    END;
