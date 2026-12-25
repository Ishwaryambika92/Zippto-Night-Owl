-- ============================================================================
-- Zippto Night Owl — Phase 5, Question 7: Night Contribution Margin by City
-- ============================================================================
-- Exact Competition Question (data/raw/questions.md, Q7):
--   "Which city has the most negative contribution margin per night order?"
-- Approved Primary Formula (Formula 1 — Cost-Sheet-Based Interpretation):
--   Net Revenue = gross_margin_on_goods * (net_gmv - discount) + delivery_fee
--   Contribution Margin = Net Revenue - Rider Cost - Packaging Cost
--                         - Allocated Night Store Cost
-- Note:
--   Ranks cities from lowest to highest TOTAL night contribution margin
--   (`rank_lowest_total_cm`) AND separately ranks lowest to highest
--   contribution margin PER NIGHT ORDER (`rank_lowest_cm_per_order`).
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
        s.city,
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
city_store_costs AS (
    SELECT
        g.city,
        COUNT(DISTINCT g.store_id) AS night_enabled_stores,
        COUNT(*) AS store_nights,
        SUM(COALESCE(n.night_order_count, 0) = 0) AS zero_order_store_nights,
        SUM(g.store_night_cost) AS night_store_cost
    FROM store_night_grid g
    LEFT JOIN night_orders_by_store_date n
      ON g.store_id = n.store_id
     AND g.night_date = n.night_date
    GROUP BY g.city
),
city_night_orders AS (
    SELECT
        d.city,
        COUNT(*) AS night_delivered_orders,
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
      AND HOUR(d.created_at_ist) BETWEEN 0 AND 3
    GROUP BY d.city
),
city_cm AS (
    SELECT
        c.city,
        COALESCE(o.night_delivered_orders, 0) AS night_delivered_orders,
        c.night_enabled_stores,
        c.store_nights,
        c.zero_order_store_nights,
        COALESCE(o.gross_gmv, 0.00) AS gross_gmv,
        COALESCE(o.refund_gmv, 0.00) AS refund_gmv,
        COALESCE(o.net_gmv, 0.00) AS net_gmv,
        COALESCE(o.discount, 0.00) AS discount,
        COALESCE(o.delivery_fee, 0.00) AS delivery_fee,
        COALESCE(o.net_revenue, 0.00) AS net_revenue,
        COALESCE(o.rider_cost, 0.00) AS rider_cost,
        COALESCE(o.packaging_cost, 0.00) AS packaging_cost,
        c.night_store_cost,
        (COALESCE(o.rider_cost, 0.00) + COALESCE(o.packaging_cost, 0.00) + c.night_store_cost) AS total_cost,
        (COALESCE(o.net_revenue, 0.00) - COALESCE(o.rider_cost, 0.00) - COALESCE(o.packaging_cost, 0.00)) AS variable_cm_before_store,
        (COALESCE(o.net_revenue, 0.00) - COALESCE(o.rider_cost, 0.00) - COALESCE(o.packaging_cost, 0.00) - c.night_store_cost) AS total_contribution_margin
    FROM city_store_costs c
    LEFT JOIN city_night_orders o
      ON c.city = o.city
)
SELECT
    RANK() OVER (ORDER BY total_contribution_margin ASC) AS rank_lowest_total_cm,
    RANK() OVER (ORDER BY total_contribution_margin / NULLIF(night_delivered_orders, 0) ASC) AS rank_lowest_cm_per_order,
    city,
    night_delivered_orders,
    night_enabled_stores,
    store_nights,
    zero_order_store_nights,
    ROUND(night_delivered_orders / store_nights, 2) AS orders_per_store_night,
    ROUND(gross_gmv, 2) AS gross_gmv,
    ROUND(refund_gmv, 2) AS refund_gmv,
    ROUND(net_gmv, 2) AS net_gmv,
    ROUND(discount, 2) AS discount,
    ROUND(delivery_fee, 2) AS delivery_fee,
    ROUND(net_revenue, 2) AS net_revenue,
    ROUND(rider_cost, 2) AS rider_cost,
    ROUND(packaging_cost, 2) AS packaging_cost,
    ROUND(night_store_cost, 2) AS night_store_cost,
    ROUND(total_cost, 2) AS total_cost,
    ROUND(variable_cm_before_store, 2) AS variable_cm_before_store,
    ROUND(variable_cm_before_store / NULLIF(night_delivered_orders, 0), 2) AS var_cm_per_order,
    ROUND(night_store_cost / NULLIF(night_delivered_orders, 0), 2) AS store_cost_per_order,
    ROUND(total_contribution_margin, 2) AS total_contribution_margin,
    ROUND(total_contribution_margin / NULLIF(night_delivered_orders, 0), 2) AS cm_per_order,
    ROUND(100.0 * total_contribution_margin / NULLIF(net_revenue, 0), 2) AS cm_pct_of_net_revenue
FROM city_cm
ORDER BY total_contribution_margin ASC;
