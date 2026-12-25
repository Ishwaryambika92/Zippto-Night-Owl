-- ============================================================================
-- Zippto Night Owl — Phase 5, Question 10: Duplicate Order Rows Removed
-- ============================================================================
-- Exact Competition Question (data/raw/questions.md, Q10):
--   "How many duplicate order rows did you remove?"
--
-- IMPORTANT LIMITATION NOTE:
--   Deleted raw duplicate rows (3,702 rows: 3,685 non-test + 17 test) and
--   quarantined test orders (917 raw rows) are NOT stored inside the cleaned
--   MySQL production table `orders`. Therefore, SQL CANNOT recover the full
--   3,702 removed-row count on its own; `data/audit/duplicate_rows_removed.csv`
--   and `data/raw/orders.csv` are the authoritative evidence.
--
-- What this read-only SQL query DOES verify inside `zippto_night_owl`:
--   1. Zero duplicate production order_ids remain after cleaning.
--   2. Cleaned production event total (`335,647`) for reconciliation.
--   3. Non-test production order_ids flagged `had_duplicate_in_raw = 1`
--      (`3,685` — matches the non-test rows in duplicate_rows_removed.csv).
-- Safety:
--   Read-only SELECT query; never modifies data or schemas.
-- ============================================================================

SELECT
    COUNT(*) AS cleaned_prod_events,
    COUNT(DISTINCT order_id) AS distinct_prod_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_prod_order_ids_remaining,
    SUM(CASE WHEN had_duplicate_in_raw = 1 THEN 1 ELSE 0 END) AS prod_order_ids_with_raw_duplicate,
    SUM(CASE WHEN status = 'DELIVERED' THEN 1 ELSE 0 END) AS delivered_rows,
    SUM(CASE WHEN status = 'REFUNDED' THEN 1 ELSE 0 END) AS refunded_rows,
    SUM(CASE WHEN status = 'CANCELLED' THEN 1 ELSE 0 END) AS cancelled_rows
FROM orders;
