-- ============================================================================
-- Zippto Night Owl — Phase 5, Question 8: Night Customer Repeat Rate
-- ============================================================================
-- Exact Competition Question (data/raw/questions.md, Q8):
--   "What is the night repeat rate: of customers with at least one night order
--    since launch, what % placed 2 or more?"
-- Approved Definition:
--   - Night customer        : distinct customer_id with >= 1 post-launch night
--                             delivered order (00:00-03:59 IST, >= 2026-09-28).
--   - Repeat night customer : distinct customer_id with >= 2 post-launch night
--                             delivered orders.
--   - Repeat Rate (%)       = (repeat_night_customers / night_customers) * 100
--   - Includes refunded deliveries (customer physically received the order).
--   - Excludes cancelled orders (delivered_orders table only).
-- Safety:
--   Read-only SELECT query; never modifies data or schemas.
-- ============================================================================

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE is_since_launch = 1
      AND HOUR(created_at_ist) BETWEEN 0 AND 3
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers_1plus,
    SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers_2plus,
    SUM(CASE WHEN night_order_count = 1 THEN 1 ELSE 0 END) AS one_time_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN night_order_count = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS one_time_customer_pct,
    SUM(night_order_count) AS total_night_delivered_orders,
    ROUND(AVG(night_order_count), 2) AS avg_night_orders_per_customer,
    MAX(night_order_count) AS max_night_orders_per_customer
FROM customer_night_orders;
