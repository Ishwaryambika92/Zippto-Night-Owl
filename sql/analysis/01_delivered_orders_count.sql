-- ============================================================================
-- Zippto Night Owl — Phase 5, Question 1: Delivered Orders After Cleaning
-- ============================================================================
-- Business Question:
--   How many delivered orders remain after data cleaning (all 16 weeks)?
-- Source Table:
--   delivered_orders (cleaned, deduplicated, non-test DELIVERED orders only)
-- Safety:
--   Read-only SELECT query; never modifies data or schemas.
-- ============================================================================

SELECT
    COUNT(*) AS delivered_orders_after_cleaning
FROM delivered_orders;
