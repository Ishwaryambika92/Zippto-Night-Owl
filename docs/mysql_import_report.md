# Zippto Night Owl — MySQL 8.0 Import & Validation Report (Phase 4)

> **Database:** `zippto_night_owl` (MySQL Community Server `8.0.46`, `InnoDB`, `utf8mb4`)
> **Status:** **COMPLETE — ALL 43 VALIDATION CHECKS PASSED**
> **Import Execution Note:** The database import was performed **once** using `scripts/load_mysql.py`; after fixing a validator-only sign bug in `REF_ATTR`, `scripts/validate_mysql.py` was subsequently run independently in read-only mode without re-importing or modifying any database records.

---

## 1. Executive Summary

Phase 4 successfully loaded all cleaned transactional datasets, dimension tables, experiment assignments, and unit-cost configurations for **Zippto Night Owl** into the dedicated MySQL 8.0 database `zippto_night_owl`:

- **10 relational tables** created safely using `CREATE TABLE IF NOT EXISTS` (`sql/schema.sql`) and populated in strict foreign-key dependency order.
- **755,587 physical rows** imported across all 10 tables (`335,647` production order events in `orders`, plus the logically overlapping status-specific partitions: `316,981` `delivered_orders`, `10,005` `refunds`, and `8,661` `cancelled_orders`; along with `42,000` `customers`, `42,000` `experiment_assignment`, `28` `stores`, `240` `riders`, `24` `rider_hourly_cost`, and `1` `business_costs` row).
- **Initial validator failure diagnosed as non-data bug:** During the initial import run, check `REF_ATTR` failed (`Expected: 0`, `Actual: 10,005`). Read-only SQL diagnostics (`docs/refund_linkage_diagnostics.md`) proved the loaded data was **100% intact** (`0` mismatches on `customer_id`, `store_id`, `city`, refund amount, or `is_refunded`); the failure came solely from a sign-addition bug in `scripts/validate_mysql.py` (`ABS(r.gmv + d.refund_gmv) > 0.001`).
- **Independent re-validation passed 43 / 43 checks:** After correcting only `scripts/validate_mysql.py`, running the validator directly confirmed **43 / 43 PASS**, exact primary-key uniqueness, zero foreign-key orphans, exact `NULL` preservation, 100% refund-parent consistency, and exact financial conservation (`delivered_orders.net_gmv = ₹176,256,652.75`).
- **No profitability or contribution margin calculations** were performed in this phase.

---

## 2. MySQL Environment and Dedicated User Configuration

### 2.1 Server & Client Environment

| Component | Observed Configuration |
|---|---|
| Operating System | Windows (`x86_64`) |
| MySQL Server | Running Windows Service `MySQL` (`StartType: Automatic`), TCP port `3306` (`127.0.0.1`) |
| MySQL Version | **MySQL Community Server `8.0.46`** (`Win64 on x86_64`) |
| Visual Admin Client | **MySQL Workbench `8.0.47` CE** (`MySQL Shell 8.0.46`) |
| Python Environment | Python `3.12.10` (`D:\ISHU\python.exe`) |
| Python DB & Env Packages | `pymysql 1.2.4`, `cryptography 50.0.2`, `python-dotenv 1.2.3`, `pandas 3.0.6` |

### 2.2 Dedicated User & Credential Hygiene

- **Dedicated database account:** `zippto_user` connecting directly to the pre-created `zippto_night_owl` schema (created beforehand via the `root` account / `sql/01_create_database.sql`).
- **Zero-secret configuration:** Connection parameters are loaded via `python-dotenv` (`src/db/connection.py`) from the gitignored `.env` file (`.env.example` provides the template).
- **Safe runtime summary observed** (`DBConfig.safe_summary()`):
  - `host`: `127.0.0.1`
  - `port`: `3306`
  - `user`: `zippto_user`
  - `database`: `zippto_night_owl`
  - `password`: `SET (hidden)` — **no passwords are ever printed, logged, or hardcoded**.
- **Loader adaptation for least privilege:** `scripts/load_mysql.py` skips server-level `CREATE DATABASE` (`sql/01_create_database.sql`) during loading and connects directly to `zippto_night_owl` with `select_database=True`.

---

## 3. Database Schema — All 10 Tables

Defined in `sql/schema.sql` using `InnoDB`, `utf8mb4` / `utf8mb4_0900_ai_ci`, exact fixed-point financial decimals (`DECIMAL(10, 2)` and `DECIMAL(5, 4)`), enforced `CHECK` constraints, `PRIMARY KEY`s, `FOREIGN KEY`s, and analytical indexes:

| # | Table Name | Source File | Columns | Primary Key | Foreign Keys | Key Constraints & Purpose |
|---:|---|---|---:|---|---|---|
| 1 | `customers` | `data/raw/customers.csv` | 3 | `customer_id` (`VARCHAR(16)`) | — | 4 canonical cities enforced via `CHECK`; `signup_date DATE`. |
| 2 | `stores` | `data/raw/stores.csv` | 3 | `store_id` (`VARCHAR(12)`) | — | Preserves all 28 stores (`16` `night_enabled=1`, `12` `night_enabled=0`) for downstream store-night cost allocation. |
| 3 | `riders` | `data/raw/riders.csv` | 2 | `rider_id` (`VARCHAR(12)`) | — | Delivery fleet dimension across 4 canonical cities. |
| 4 | `experiment_assignment` | `data/raw/experiment_assignment.csv` | 3 | `customer_id` (`VARCHAR(16)`) | `customer_id → customers` | Customer-level A/B arm (`control` / `free_delivery`), preventing order fan-out. |
| 5 | `rider_hourly_cost` | `data/raw/cost_rider_by_hour.csv` | 2 | `hour` (`TINYINT UNSIGNED`) | — | Preserves original 24-hour rider payout curve (`hour 0..23`: ₹58 / ₹42 / ₹34). |
| 6 | `business_costs` | `data/raw/cost_sheet.json` | 5 | `id` (`TINYINT UNSIGNED`, `1`) | — | Stores `gross_margin_on_goods` (`0.2200`), `packaging_cost_per_order` (`7.00`), `night_store_cost_per_store_per_night_inr` (`2300.00`), and `notes` (`TEXT`). |
| 7 | `orders` | `data/cleaned/orders_cleaned_all.csv` | 30 | `order_id` (`VARCHAR(16)`) | `customer_id`, `store_id`, `rider_id`, `order_hour_ist → rider_hourly_cost`, `parent_order_id → orders` | Master production event ledger (`DELIVERED`, `REFUNDED`, `CANCELLED`); enforces `is_test = 0`; preserves raw lineage (`city_raw`, `created_at_raw`, `is_utc_raw`). |
| 8 | `delivered_orders` | `data/cleaned/orders_delivered.csv` | 34 | `order_id` (`VARCHAR(16)`) | `order_id → orders`, `customer_id`, `store_id`, `rider_id`, `order_hour_ist`, `refund_order_id → orders` | Delivered-only analytical fact table (`delivered_minutes NOT NULL`, `is_on_time`, `refund_gmv`, `refund_abs_gmv`, `is_refunded`, `is_full_refund`, `net_gmv`). |
| 9 | `refunds` | `data/cleaned/orders_refunded.csv` | 37 | `order_id` (`VARCHAR(16)`) + `UNIQUE(parent_order_id)` | `order_id → orders`, `parent_order_id → delivered_orders`, `customer_id`, `store_id`, `rider_id`, `order_hour_ist`, `parent_order_hour_ist` | Separate negative-GMV refund transactions (`gmv < 0`, `delivered_minutes NULL`) preserving both refund and parent IST timestamps (`refund_lag_hours = 6.00`). |
| 10 | `cancelled_orders` | `data/cleaned/orders_cancelled.csv` | 26 | `order_id` (`VARCHAR(16)`) | `order_id → orders`, `customer_id`, `store_id`, `rider_id`, `order_hour_ist` | Isolated cancelled order attempts (`delivered_minutes NULL`), excluded from delivered GMV/SLA metrics. |

---

## 4. Import Process and 10,000-Row Chunk Strategy

Implemented in `scripts/load_mysql.py`:

1. **Configuration & Active Database Guard (`Step 1/5`–`Step 2/5`):**
   - Loads `.env` via `load_db_config()`, refusing any `DB_NAME` other than `zippto_night_owl`.
   - Connects directly to `zippto_night_owl` (`autocommit=False`) and verifies `SELECT DATABASE() == 'zippto_night_owl'`.
2. **Idempotent Schema Initialization (`Step 3/5`):**
   - Executes `sql/schema.sql` statements sequentially (`CREATE TABLE IF NOT EXISTS` only — never `DROP` or `TRUNCATE`).
3. **Pre-Import Duplicate-Load Protection (`Step 4/5`):**
   - Queries `SELECT COUNT(*) FROM <table>` for all 10 tables before inserting a single row. If any table already has rows, the loader aborts immediately without modifying or appending data.
4. **Dependency-Ordered Chunked Streaming (`Step 5/5`):**
   - Imports tables in strict parent-before-child dependency order:
     `customers` → `stores` → `riders` → `experiment_assignment` → `rider_hourly_cost` → `business_costs` → `orders` → `delivered_orders` → `refunds` → `cancelled_orders`.
   - Uses `pd.read_csv(..., chunksize=10_000, dtype=dtype_hints, low_memory=False)` so large files (`orders_cleaned_all.csv` at `335,647` rows and `orders_delivered.csv` at `316,981` rows) stream cleanly in memory (`34` and `32` chunks respectively).
   - Converts Pandas `NaN`/`NaT` explicitly to Python `None` (true SQL `NULL`), booleans to `1`/`0` (preserving `None` for nullable flags), and currency values to `Decimal` strings (`2` decimal places; `4` for `gross_margin_on_goods`).
   - Inserts each chunk via parameterized `cursor.executemany(insert_sql, rows)` (`%s` placeholders — preventing SQL injection) inside an **explicit transaction per table** (`conn.commit()` on completion, `conn.rollback()` on any error so failed tables leave zero partial rows).
   - Note: Because `orders_cleaned_all.csv` is sorted chronologically by `created_at_ist` and every `-R` refund occurs `+6.00` hours after its parent `DELIVERED` order, every parent `order_id` precedes its child refund within the chunk stream, satisfying `fk_orders_parent` cleanly on single-pass insert.

---

## 5. Expected vs. Actual Row Counts

Verified by checks `M01A`–`M10A` in `scripts/validate_mysql.py`:

| Load Order | Table Name | Expected Rows | Actual MySQL Rows | Status |
|---:|---|---:|---:|---|
| 1 | `customers` | 42,000 | **42,000** | **PASS** |
| 2 | `stores` | 28 | **28** | **PASS** |
| 3 | `riders` | 240 | **240** | **PASS** |
| 4 | `experiment_assignment` | 42,000 | **42,000** | **PASS** |
| 5 | `rider_hourly_cost` | 24 | **24** | **PASS** |
| 6 | `business_costs` | 1 | **1** | **PASS** |
| 7 | `orders` | 335,647 | **335,647** | **PASS** |
| 8 | `delivered_orders` | 316,981 | **316,981** | **PASS** |
| 9 | `refunds` | 10,005 | **10,005** | **PASS** |
| 10 | `cancelled_orders` | 8,661 | **8,661** | **PASS** |
| — | **Physical Row Total Across All 10 Tables** | **755,587** | **755,587** | **PASS** |

*Status partition reconciliation (logical overlap with `orders`):* `316,981 (delivered_orders) + 10,005 (refunds) + 8,661 (cancelled_orders) = 335,647 (orders)` — these three status-specific tables overlap logically with the master `orders` table (`335,647 + 335,647 + 84,293 = 755,587` physical rows).

---

## 6. Primary Key and Foreign Key Validation

### 6.1 Primary Key Uniqueness (`M01B`–`M10B`)

Every table passed `COUNT(*) == COUNT(DISTINCT pk_col) == expected_rows`:
- `customers.customer_id`: **42,000 / 42,000** unique (**PASS**)
- `stores.store_id`: **28 / 28** unique (**PASS**)
- `riders.rider_id`: **240 / 240** unique (**PASS**)
- `experiment_assignment.customer_id`: **42,000 / 42,000** unique (**PASS**)
- `rider_hourly_cost.hour`: **24 / 24** unique (**PASS**)
- `business_costs.id`: **1 / 1** unique (**PASS**)
- `orders.order_id`: **335,647 / 335,647** unique (**PASS**)
- `delivered_orders.order_id`: **316,981 / 316,981** unique (**PASS**)
- `refunds.order_id`: **10,005 / 10,005** unique (**PASS**)
- `cancelled_orders.order_id`: **8,661 / 8,661** unique (**PASS**)

### 6.2 Foreign Key Orphan Checks (`FK_*`)

All 9 `LEFT JOIN` orphan validation queries returned **0 orphaned rows**:

| Check ID | Relationship Checked | Orphaned Rows | Status |
|---|---|---:|---|
| `FK_EXP_CUST` | `experiment_assignment.customer_id → customers.customer_id` | 0 | **PASS** |
| `FK_ORD_CUST` | `orders.customer_id → customers.customer_id` | 0 | **PASS** |
| `FK_ORD_STORE` | `orders.store_id → stores.store_id` | 0 | **PASS** |
| `FK_ORD_RIDER` | `orders.rider_id → riders.rider_id` | 0 | **PASS** |
| `FK_ORD_HOUR` | `orders.order_hour_ist → rider_hourly_cost.hour` | 0 | **PASS** |
| `FK_DELIV_ORD` | `delivered_orders.order_id → orders.order_id` | 0 | **PASS** |
| `FK_DELIV_REF` | `delivered_orders.refund_order_id → orders.order_id` (non-null) | 0 | **PASS** |
| `FK_REF_PARENT` | `refunds.parent_order_id → delivered_orders.order_id` | 0 | **PASS** |
| `FK_CANC_ORD` | `cancelled_orders.order_id → orders.order_id` | 0 | **PASS** |

---

## 7. NULL Preservation Checks

Genuine missing values were preserved as SQL `NULL` (never imputed with `0` or empty strings) and verified via `NULL_*` checks:

| Check ID | Column & Business Meaning | Expected `NULL`s | Actual `NULL`s | Status |
|---|---|---:|---:|---|
| `NULL_ORD_DM` | `orders.delivered_minutes IS NULL` (`10,005` refunds + `8,661` cancelled) | 18,666 | **18,666** | **PASS** |
| `NULL_ORD_PROMO` | `orders.promo_code IS NULL` (orders with `discount = 0.00`) | 277,075 | **277,075** | **PASS** |
| `NULL_ORD_PARENT` | `orders.parent_order_id IS NULL` (`316,981` delivered + `8,661` cancelled) | 325,642 | **325,642** | **PASS** |
| `NULL_DELIV_DM` | `delivered_orders.delivered_minutes IS NULL` | 0 | **0** | **PASS** |
| `NULL_DELIV_REF` | `delivered_orders.refund_order_id IS NULL` (unrefunded delivered orders) | 306,976 | **306,976** | **PASS** |
| `NULL_REF_DM` | `refunds.delivered_minutes IS NULL` (all refund events) | 10,005 | **10,005** | **PASS** |
| `NULL_CANC_DM` | `cancelled_orders.delivered_minutes IS NULL` (all cancelled orders) | 8,661 | **8,661** | **PASS** |

---

## 8. Refund Linkage and `REF_ATTR` Validator Bug Resolution

### 8.1 Initial Failure & Diagnostic Proof
During the initial post-import validation inside `scripts/load_mysql.py`, check `REF_ATTR` failed (`Expected: 0`, `Actual: 10,005`), while `REF_LINK` passed (`10,005 / 10,005`).

Read-only SQL diagnostics documented in `docs/refund_linkage_diagnostics.md` established that **the failure was strictly a validator logic bug, not data corruption**:
- Both `refunds.gmv` (`r.gmv`) and `delivered_orders.refund_gmv` (`d.refund_gmv`) store **signed negative** refund values (e.g., `-213.43`), while `delivered_orders.refund_abs_gmv` stores the positive magnitude (`213.43`).
- The original validator query summed two negative values (`ABS(r.gmv + d.refund_gmv) > 0.001`), producing `2 * r.gmv` (e.g., `-213.43 + (-213.43) = -426.86`), which triggered a false mismatch on every single one of the `10,005` refund pairs.
- Read-only field-by-field queries confirmed **0** actual mismatches across all `10,005` joined pairs (`customer_id`: `0`, `store_id`: `0`, `city`: `0`, `r.gmv <> d.refund_gmv`: `0`, `r.refund_abs_gmv <> d.refund_abs_gmv`: `0`, `d.is_refunded <> 1`: `0`, reverse link `d.refund_order_id <> r.order_id`: `0`), and **0** anomalies across a 3-way `refunds ↔ orders ↔ delivered_orders` check or across the `306,976` unrefunded `delivered_orders`.

### 8.2 Corrected `REF_ATTR` Comparison & Independent Re-Validation
With user approval, **only `scripts/validate_mysql.py`** was updated (no re-import or data changes):
- Replaced `ABS(r.gmv + d.refund_gmv) > 0.001` with the corrected signed difference **`ABS(r.gmv - d.refund_gmv) > 0.001`**.
- Added **`ABS(r.refund_abs_gmv - d.refund_abs_gmv) > 0.001`** to confirm positive refund magnitudes match.
- Added **`COALESCE(d.refund_order_id, '') <> r.order_id`** to validate the reverse link from `delivered_orders` back to `refunds`.
- Preserved `r.customer_id <> d.customer_id`, `r.store_id <> d.store_id`, `r.city <> d.city`, and `d.is_refunded <> 1`.
- Computed `total_mismatched_records` using SQL `SUM(... OR ...)` across all mismatch conditions so each record is counted at most once (zero double-counting), alongside checking `condition_sum == 0`.

Running `python scripts/validate_mysql.py` directly against `zippto_night_owl` returned:
- **`REF_LINK`**: Expected `10005`, Actual **`10005`** (**PASS**)
- **`REF_ATTR`**: Expected `0`, Actual **`0`** (**PASS**)

---

## 9. Financial Reconciliation

Verified via checks `FIN_DELIV_GMV`, `FIN_REF_GMV`, `FIN_NET_GMV`, and `FIN_ORDERS_GMV` against Phase 3 cleaned CSV totals (exact match to `₹0.00`):

| Check ID | Table & Expression | Expected (INR) | Actual MySQL (INR) | Status |
|---|---|---:|---:|---|
| `FIN_DELIV_GMV` | `delivered_orders`: `SUM(gmv)` | ₹179,631,206.20 | **₹179,631,206.20** | **PASS** |
| `FIN_REF_GMV` | `delivered_orders`: `SUM(refund_gmv)` | -₹3,374,553.45 | **-₹3,374,553.45** | **PASS** |
| `FIN_NET_GMV` | `delivered_orders`: `SUM(net_gmv)` | **₹176,256,652.75** | **₹176,256,652.75** | **PASS** |
| `FIN_ORDERS_GMV` | `orders`: `SUM(gmv)` (`delivered + cancelled + refunds`) | ₹181,101,264.32 | **₹181,101,264.32** | **PASS** |

*Cross-check:* `₹176,256,652.75` (`delivered_orders.net_gmv`) + `₹4,844,611.57` (`cancelled_orders.gmv`) = `₹181,101,264.32` (`orders.SUM(gmv)`).

---

## 10. Final Validation Summary — All 43 Checks Passed

Command executed independently after fixing `scripts/validate_mysql.py`:
- `python -m py_compile d:\ISHU\Zippto-Night-Owl\scripts\validate_mysql.py` → Exit code `0`
- `python d:\ISHU\Zippto-Night-Owl\scripts\validate_mysql.py` → Exit code `0` (`ALL 43 MYSQL VALIDATION CHECKS PASSED.`)

| Validation Category | Check IDs | Checks Run | Passed | Failed |
|---|---|---:|---:|---:|
| Database Scope | `M00` | 1 | 1 | 0 |
| Row Counts | `M01A`–`M10A` | 10 | 10 | 0 |
| Primary Key Uniqueness | `M01B`–`M10B` | 10 | 10 | 0 |
| Foreign Key Integrity | `FK_EXP_CUST`, `FK_ORD_*`, `FK_DELIV_*`, `FK_REF_PARENT`, `FK_CANC_ORD` | 9 | 9 | 0 |
| NULL Preservation | `NULL_ORD_*`, `NULL_DELIV_*`, `NULL_REF_DM`, `NULL_CANC_DM` | 7 | 7 | 0 |
| Refund Linkage | `REF_LINK`, `REF_ATTR` | 2 | 2 | 0 |
| Financial Totals | `FIN_DELIV_GMV`, `FIN_REF_GMV`, `FIN_NET_GMV`, `FIN_ORDERS_GMV` | 4 | 4 | 0 |
| **Total** | **All Checks** | **43** | **43** | **0** |

---

## 11. Data Safety and Database Isolation

- **Strict isolation from `datatrust360`:** `src/db/connection.py` explicitly lists `datatrust360` (and MySQL system schemas `mysql`, `information_schema`, `performance_schema`, `sys`) in `PROTECTED_DATABASES`, enforces `DB_NAME == 'zippto_night_owl'` at config load, and verifies `SELECT DATABASE() == 'zippto_night_owl'` (`M00` **PASS**) before any SQL execution. `datatrust360` was never queried, modified, dropped, or accessed.
- **Duplicate-load protection:** `check_duplicate_load_protection()` blocks re-importing if any target table already has rows; the database load was executed **once** and never re-run.
- **Non-destructive SQL & immutable source files:** `sql/01_create_database.sql` and `sql/schema.sql` contain only `IF NOT EXISTS` DDL (zero `DROP` or `TRUNCATE` statements). All files inside `data/raw/` and `data/cleaned/` remain unmodified.
- **Credential security:** `.env` is excluded via `.gitignore`, and passwords are never logged or displayed.

---

## 12. Known Limitations and Assumptions

1. **Profitability & contribution margin deferred to analytical phase:** `business_costs` and `rider_hourly_cost` are loaded verbatim without pre-computing per-order net revenue, rider cost, packaging cost, or nightly fixed store overhead (`₹2,300`/night per `night_enabled = 1` store since `2026-09-28 00:00 IST`).
2. **Do not sum across `orders` and status partition tables:** `delivered_orders` (`316,981`), `refunds` (`10,005`), and `cancelled_orders` (`8,661`) are status-specific views of the same `335,647` events stored in `orders`. Downstream SQL queries should query the appropriate table (`delivered_orders` for delivered KPIs, `orders` for full-funnel status counts) without combining them in the same total.
3. **Zero-order store-night calendar handling:** While `stores` retains all 28 stores (`16` night-enabled) and `business_costs` preserves `night_store_cost_per_store_per_night_inr = 2300.00`, Phase 5/6 profitability queries must generate the full `(night_enabled store × launch-to-end date)` grid and `LEFT JOIN delivered_orders` so fixed nightly store costs are counted even for filtered slices or store-nights with zero orders.
4. **Refund timestamp lag (`+6.00` hours):** Because every `-R` refund event occurs `+6.00` hours after its parent delivered order, night-vs-day and since-launch refund attribution in Phase 5/6 must use `delivered_orders` (which attributes `refund_gmv` to the parent order's `is_night` and `is_since_launch` flags) or `refunds.parent_is_night` / `refunds.parent_is_since_launch` rather than raw refund `created_at_ist`.
5. **Single-row `business_costs` key:** `business_costs.id = 1` serves as the relational primary key for the single JSON object in `data/raw/cost_sheet.json` rather than an attribute present in the raw JSON file.
6. **Quarantined records remain outside MySQL:** The `3,702` removed duplicate rows (`data/audit/duplicate_rows_removed.csv`) and `917` raw test rows (`data/audit/test_orders_quarantine.csv`) are intentionally kept in CSV audit storage rather than loaded into `zippto_night_owl` production tables (which enforce `is_test = 0`).
