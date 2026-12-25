# Zippto Night Owl — Data Quality & Cleaning Validation Report (Phase 3)

> **Status:** PASSED ALL 17 VALIDATION CHECKS (`V01`–`V17`)
> **Pipeline Entrypoint:** `scripts/run_cleaning.py`
> **Source Integrity:** Verified byte-for-byte via SHA-256 & `mtime` — all 9 files in `data/raw/` are 100% unchanged.
> **Scope Note:** Profitability and contribution margin calculations are intentionally excluded from Phase 3.

---

## 1. Executive Summary

The reproducible Python/Pandas cleaning pipeline processed **340,249 raw order rows** from `data/raw/orders.csv` without modifying any original files in `data/raw/`.

- **3,702** duplicate rows (`1,133` exact pairs + `2,569` non-identical pairs) were deterministically reconciled and logged to `data/audit/duplicate_rows_removed.csv`.
- **917** raw test rows (`900` unique test `order_id`s + `17` duplicate test copies) were quarantined to `data/audit/test_orders_quarantine.csv`.
- **335,647** unique production order events remain in `data/cleaned/orders_cleaned_all.csv`, cleanly partitioned into:
  - **316,981** delivered orders → `data/cleaned/orders_delivered.csv`
  - **10,005** unique refund records → `data/cleaned/orders_refunded.csv`
  - **8,661** unique cancelled orders → `data/cleaned/orders_cancelled.csv`
- **100%** of `-R` refund rows (`10,005 / 10,005`) linked cleanly back to their parent `DELIVERED` order with zero attribute mismatches and zero unexpected rupee loss (`gmv_delta = 0.000000`, `disc_delta = 0.000000`, `fee_delta = 0.000000`, `net_gmv_delta = 0.000000`).

---

## 2. Validation Results (`data/audit/cleaning_audit.csv`)

| Check ID | Category | Validation Rule | Expected | Actual | Status | Details |
|---|---|---|---|---|---|---|
| `V01` | Row Counts | Raw `orders.csv` row count | `340249` | `340249` | **PASS** | Baseline raw input |
| `V02` | Deduplication | Duplicate rows removed | `3702` | `3702` | **PASS** | Exact pairs=`1,133`, Non-identical=`2,569`; non-test=`3,685`, test=`17` |
| `V03` | Test Quarantine | Raw test rows quarantined | `917` | `917` | **PASS** | Unique test `order_id`s=`900`, duplicate test copies=`17` |
| `V04` | Row Counts | Unique production events remaining | `335647` | `335647` | **PASS** | `orders_cleaned_all.csv` |
| `V05` | Status Split | Delivered production orders | `316981` | `316981` | **PASS** | `orders_delivered.csv` |
| `V06` | Status Split | Unique production refund rows | `10005` | `10005` | **PASS** | `orders_refunded.csv` |
| `V07` | Status Split | Unique production cancelled rows | `8661` | `8661` | **PASS** | `orders_cancelled.csv` |
| `V08` | Row Counts | Status tables sum equals `orders_cleaned_all` | `335647` | `335647` | **PASS** | `316,981 + 10,005 + 8,661 = 335,647` |
| `V09` | Uniqueness | Zero duplicate production `order_id`s | `0` | `0` | **PASS** | `orders_cleaned_all["order_id"].is_unique == True` |
| `V10` | Standardization | Zero unmapped or non-canonical cities | `0` | `0` | **PASS** | `['Bengaluru', 'Gurugram', 'Hyderabad', 'Mumbai']` |
| `V11` | Timestamps | Zero invalid (`NaT`) timestamps | `0` | `0` | **PASS** | IST range: `2026-08-03 06:00:31` to `2026-11-23 05:03:47` |
| `V12` | Timestamps | Raw UTC rows (`legacy_pos`) documented | `102224` | `102224` | **PASS** | Retained UTC-origin production rows: `100,118` |
| `V13` | Refund Linkage | Delivered `is_refunded` matches `orders_refunded` | `10005` | `10005` | **PASS** | Full refunds=`66`, Partial refunds=`9,939` |
| `V14` | Missing Values | `delivered_minutes` preserved as `NaN` on non-delivered; `0` missing on delivered | `0` missing delivered / `0` filled non-delivered | `delivered_missing=0, non_delivered_filled=0, promo_discount_mismatch=0` | **PASS** | Missingness preserved strictly without imputation |
| `V15` | Financial Conservation | Zero unexpected loss across GMV, discount, delivery_fee & net_gmv | `< 0.001 delta` | `gmv_delta=0.000000, disc_delta=0.000000, fee_delta=0.000000, net_gmv_delta=0.000000` | **PASS** | Exact rupee conservation across raw, removed, test & clean tables |
| `V16` | Referential Integrity | All production FKs, city matches, dimension PKs & cost tables valid | `0` mismatches | `unmatched_cust=0, unmatched_store=0, unmatched_rider=0, store_city_mismatch=0, rider_city_mismatch=0, cust_city_mismatch=0` | **PASS** | All dimension & cost tables verified |
| `V17` | Source Integrity | All 9 files in `data/raw/` unchanged | `True` | `True` | **PASS** | SHA-256 & `mtime` verified pre/post run |

---

## 3. Before-and-After Audit Summary (`data/audit/before_after_report.csv`)

| Metric | Before (Raw) | After (Cleaned) | Delta | Explanation |
|---|---:|---:|---:|---|
| **Total order rows** | 340,249 | 335,647 | -4,602 | Removed `3,702` duplicate rows (`3,685` non-test + `17` test) and `900` unique test orders |
| **Unique `order_id`s** | 336,547 | 335,647 | -900 | Separated `900` unique test orders (`from 917 raw test rows`) into quarantine |
| **Duplicate order rows** | 3,702 | 0 | -3,702 | Quarantined in `data/audit/duplicate_rows_removed.csv` |
| **Test order rows (`is_test=True`)** | 917 | 0 | -917 | Quarantined in `data/audit/test_orders_quarantine.csv` (`900` primary + `17` dup copies) |
| **`DELIVERED` rows** | 321,328 | 316,981 | -4,347 | `3,477` duplicate rows + `870` unique test orders separated |
| **`REFUNDED` rows** | 10,128 | 10,005 | -123 | `123` duplicate refund rows removed; all `10,005` linked to parent delivered orders |
| **`CANCELLED` rows** | 8,793 | 8,661 | -132 | `102` duplicate cancelled rows + `30` unique test cancelled orders separated |
| **Distinct `city` strings** | 13 | 4 | -9 | Standardized to `Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad` |
| **UTC-formatted rows (`legacy_pos`)** | 102,224 | 0 | -102,224 | Converted all UTC rows to IST; preserved `is_utc_raw` (`102,224` raw / `100,118` clean prod) |
| **Unparseable timestamps (`NaT`)** | 0 | 0 | 0 | Zero invalid timestamps before or after conversion |
| **Missing `delivered_minutes`** | 18,921 | 18,666 | -255 | Preserved as `NaN` on `CANCELLED` (`8,661`) + `REFUNDED` (`10,005`); `0` missing in `orders_delivered.csv` |
| **Missing `promo_code`** | 280,899 | 277,075 | -3,824 | Preserved as `NaN` strictly where `discount == 0.0` |
| **Positive GMV sum (INR)** | 186,503,838.40 | 184,475,817.77 | -2,028,020.63 | Clean Delivered GMV (`179,631,206.20`) + Clean Cancelled GMV (`4,844,611.57`) |
| **Negative GMV / Refunds sum (INR)** | -3,414,789.14 | -3,374,553.45 | +40,235.69 | Difference equals `123` duplicate refund rows removed |
| **Delivered Net GMV (INR)** | N/A (unlinked) | **176,256,652.75** | N/A | Delivered GMV (`179,631,206.20`) + Linked Refund GMV (`-3,374,553.45`) |

---

## 4. Output File Inventory

### Cleaned Datasets (`data/cleaned/`)
- `data/cleaned/orders_cleaned_all.csv` — `335,647` rows × `30` columns (all production events with lineage & parent refund metadata)
- `data/cleaned/orders_delivered.csv` — `316,981` rows × `34` columns (delivered orders enriched with `refund_gmv`, `is_refunded`, `is_full_refund`, `net_gmv`, `is_on_time`)
- `data/cleaned/orders_refunded.csv` — `10,005` rows × `37` columns (refund events preserving both refund IST timestamps and parent-order IST timestamps + `refund_lag_hours = 6.0`)
- `data/cleaned/orders_cancelled.csv` — `8,661` rows × `26` columns (cancelled production orders with `delivered_minutes` preserved as `NaN`)

### Audit & Quarantine Artifacts (`data/audit/`)
- `data/audit/duplicate_rows_removed.csv` — `3,702` rows × `28` columns
- `data/audit/test_orders_quarantine.csv` — `917` rows × `24` columns (`is_duplicate_copy` flags `17` duplicate test copies vs. `900` primary test orders)
- `data/audit/cleaning_audit.csv` — `17` automated checks (all `PASS`)
- `data/audit/before_after_report.csv` — `15`-metric comparison table

### Reference & Cost Tables (`data/raw/`, Untouched & Verified)
All original dimension and cost files remain intact in `data/raw/` (`customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv`, `cost_sheet.json`) and passed 100% FK, PK, and city-consistency validation (`V16`).

---

## 5. Modular Pipeline Code Guide (Beginner-Friendly)

| Module | Purpose | Key Operations Explained Simply |
|---|---|---|
| `src/cleaning/audit_utils.py` | Safe loading & lineage | `snapshot_raw_fingerprints()` records a unique SHA-256 fingerprint for every file in `data/raw/` before and after execution so we have mathematical proof nothing changed. `attach_raw_lineage()` saves original row positions, raw city strings, raw timestamps, and `is_utc_raw`. |
| `src/cleaning/standardize.py` | City & timestamp cleaning | `standardize_cities()` maps all 13 city spellings via `CITY_MAP` and fails immediately if an unknown city ever appears. `normalize_timestamps_to_ist()` parses `app` timestamps as IST untouched, converts `legacy_pos` UTC strings (`+05:30`) to IST, drops the raw `created_at` column to prevent confusion, and computes `is_night` and `is_since_launch`. |
| `src/cleaning/deduplicate.py` | Conflict checks & quarantine | `verify_and_deduplicate_orders()` asserts that every duplicate `order_id` pair matches across all 13 business columns after normalization, then deterministically keeps `app` over `legacy_pos` and logs the `3,702` removed rows. `quarantine_test_orders()` isolates all `917` raw test rows (`is_test == True`). |
| `src/cleaning/reconcile.py` | `-R` refunds & status splits | `reconcile_refunds_and_split_statuses()` strips `"-R"` to link all `10,005` refunds to parent delivered orders, preserves both refund and parent timestamps, validates `0` attribute mismatches, calculates `net_gmv = gmv + refund_gmv` on `orders_delivered.csv`, and separates `DELIVERED`, `REFUNDED`, and `CANCELLED` tables. |
| `src/cleaning/validate.py` | Automated audit & conservation | `run_validations_and_build_reports()` verifies all 17 checks (`V01`–`V17`), including exact rupee-level financial conservation (`0.000000` delta) and SHA-256 raw file immutability, generating `cleaning_audit.csv` and `before_after_report.csv`. |
| `scripts/run_cleaning.py` | Reproducible runner | Runs Steps 1–10 in strict sequence and writes outputs only after all 17 validations pass. |
