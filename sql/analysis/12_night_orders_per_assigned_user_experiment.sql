-- ============================================================================
-- Zippto Night Owl — Phase 5, Question 12: Night Free-Delivery Experiment
-- ============================================================================
-- Exact Competition Question (data/raw/questions.md, Q12):
--   "Experiment: how many night orders per assigned user did the free-delivery
--    group and the control group place since launch, and what is the % lift?"
-- Approved ITT (Intent-to-Treat) Definition:
--   - Uses `experiment_assignment` as the authoritative group membership.
--   - Aggregates post-launch night delivered orders (00:00-03:59 IST,
--     is_since_launch = 1) per customer_id FIRST, then LEFT JOINs onto
--     `experiment_assignment` so zero-order users are preserved with ZERO
--     join fan-out.
--   - Night Orders per Assigned User =
--       Total Post-Launch Night Delivered Orders / Total Assigned Users
-- Safety:
--   Read-only SELECT query; never modifies data or schemas.
-- ============================================================================

WITH user_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE is_since_launch = 1
      AND HOUR(created_at_ist) BETWEEN 0 AND 3
    GROUP BY customer_id
),
user_level AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COALESCE(u.night_order_count, 0) AS night_order_count
    FROM experiment_assignment e
    LEFT JOIN user_night_orders u
      ON e.customer_id = u.customer_id
),
group_stats AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(CASE WHEN night_order_count >= 1 THEN 1 ELSE 0 END) AS users_with_1plus_night_order,
        SUM(CASE WHEN night_order_count = 0 THEN 1 ELSE 0 END) AS zero_night_order_users,
        SUM(night_order_count) AS total_night_delivered_orders,
        AVG(night_order_count) AS rate_raw,
        VAR_SAMP(night_order_count) AS sample_var_orders_per_user,
        STDDEV_SAMP(night_order_count) AS sample_sd_orders_per_user
    FROM user_level
    GROUP BY experiment_group
),
lift_cte AS (
    SELECT
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN rate_raw END) AS treat_rate,
        MAX(CASE WHEN experiment_group = 'control' THEN rate_raw END) AS ctrl_rate
    FROM group_stats
)
SELECT
    g.experiment_group,
    g.assigned_users,
    g.users_with_1plus_night_order,
    g.zero_night_order_users,
    ROUND(100.0 * g.users_with_1plus_night_order / g.assigned_users, 2) AS pct_users_with_1plus_night_order,
    g.total_night_delivered_orders,
    ROUND(g.rate_raw, 4) AS night_orders_per_assigned_user,
    ROUND(l.treat_rate - l.ctrl_rate, 4) AS abs_diff_treat_minus_ctrl,
    ROUND(100.0 * (l.treat_rate - l.ctrl_rate) / l.ctrl_rate, 2) AS relative_lift_pct,
    ROUND(g.sample_var_orders_per_user, 6) AS sample_var_orders_per_user,
    ROUND(g.sample_sd_orders_per_user, 4) AS sample_sd_orders_per_user
FROM group_stats g
CROSS JOIN lift_cte l
ORDER BY
    CASE
        WHEN g.experiment_group = 'free_delivery' THEN 1
        WHEN g.experiment_group = 'control' THEN 2
        ELSE 3
    END;
