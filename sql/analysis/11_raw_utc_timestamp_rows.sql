-- ============================================================================
-- Zippto Night Owl — Phase 5, Question 11: Raw UTC Timestamp Rows
-- ============================================================================
-- Exact Competition Question (data/raw/questions.md, Q11):
--   "How many raw rows have timestamps stamped in UTC?"
--
-- IMPORTANT LIMITATION NOTE:
--   This SQL query inspects ONLY the surviving cleaned production rows in
--   `zippto_night_owl.orders` (335,647 rows). It CANNOT return the full raw
--   UTC count (102,224) because 1,857 duplicate UTC rows and 249 unique QA
--   test UTC rows were removed/quarantined during Phase 3 cleaning.
--   The authoritative evidence for Q11 is the direct inspection of
--   `data/raw/orders.csv` (recorded in outputs/sql_results/11_raw_utc_timestamp_rows.csv).
-- Safety:
--   Read-only SELECT query; never modifies data or schemas.
-- ============================================================================

SELECT
    source_system,
    COUNT(*) AS surviving_cleaned_prod_rows,
    SUM(CASE WHEN is_utc_raw = 1 THEN 1 ELSE 0 END) AS is_utc_raw_count,
    SUM(CASE WHEN created_at_raw LIKE '%Z' THEN 1 ELSE 0 END) AS raw_string_ends_with_z_count
FROM orders
GROUP BY source_system
ORDER BY source_system;
