-- ============================================================================
-- Zippto Night Owl — Phase 4: Database Creation Script
-- ============================================================================
-- Safe, non-destructive initialization:
--   - Does NOT drop or overwrite any existing database (e.g., datatrust360).
--   - Uses utf8mb4 for full Unicode compatibility and InnoDB transaction safety.
-- ============================================================================

CREATE DATABASE IF NOT EXISTS zippto_night_owl
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_0900_ai_ci;
