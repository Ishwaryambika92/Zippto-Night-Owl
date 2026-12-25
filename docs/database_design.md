# Zippto Night Owl — MySQL 8.0 Database Design & Import Plan (Phase 4)

> **Status:** DESIGN PROPOSAL ONLY — **Database creation and data import have NOT been executed yet.**
> **Safety Guarantee:** Existing MySQL databases/tables and `data/raw/` files will never be overwritten or modified.
> **SQL Blueprints:** `sql/01_create_database.sql` and `sql/schema.sql`.

---

## 1. Environment Inspection Results (Task 1)

| Check | Observed Finding | Beginner-Friendly Explanation |
|---|---|---|
| **1. MySQL Server Status** | Windows service `MySQL` is **Running** (`StartType: Automatic`), accepting TCP connections on `127.0.0.1:3306` (`TcpTestSucceeded = True`). | The MySQL background database engine is active and ready to accept connections locally. |
| **2. MySQL Version** | **MySQL Community Server 8.0.46** (`Win64 on x86_64`). Note: `mysql.exe` exists at `C:\Program Files\MySQL\MySQL Workbench 8.0\mysql.exe` (not currently on Windows `PATH`). | MySQL 8.0 supports modern features like enforced `CHECK` constraints, `utf8mb4_0900_ai_ci`, window functions, and recursive CTEs needed for Phase 5–6 analytics. |
| **3. MySQL Workbench** | **Installed** — `MySQL Workbench 8.0 CE` (`8.0.47`) at `C:\Program Files\MySQL\MySQL Workbench 8.0\MySQLWorkbench.exe`, plus `MySQL Shell 8.0.46`. | You can visually inspect tables, diagrams, and queries in MySQL Workbench alongside Python. |
| **4. Python MySQL Packages** | Python `3.12.10` (`D:\ISHU\python.exe`) currently has `cryptography 50.0.2` and `python-dotenv 1.2.3`, but **no MySQL connector package is installed yet** (`mysql.connector`, `pymysql`, `MySQLdb`, `sqlalchemy`, and `mariadb` are all `NOT INSTALLED`). | Before executing Phase 5 loading, we will install a driver (`mysql-connector-python` or `pymysql`; `pymysql` works cleanly with the already-installed `cryptography` package for MySQL 8.0 `caching_sha2_password` auth, or Oracle's `mysql-connector-python`). |
| **5. Existing DB Connections** | Zero DB config/credential files exist inside `d:\ISHU\Zippto-Night-Owl\`. MySQL Workbench stores two existing saved connection profiles (read safely without printing any secrets): `Local instance MySQL` (`localhost:3306`, user `root`, no default schema) and `DataTrust360_BI` (`127.0.0.1:3306`, schema `datatrust360`, user `datatrust360_bi`). | Because an unrelated database (`datatrust360`) exists on the same local MySQL instance, all scripts use `CREATE DATABASE IF NOT EXISTS zippto_night_owl` and `CREATE TABLE IF NOT EXISTS` so nothing existing is touched. |

---

## 2. Database Architecture: `zippto_night_owl` (Task 2)

### 2.1 How the 10 Tables Fit Together (Star + Partitioned Event Model)

1. **Dimension & Reference Tables (6 tables):**
   - `customers` (`42,000` rows from `data/raw/customers.csv`)
   - `stores` (`28` rows from `data/raw/stores.csv`)
   - `riders` (`240` rows from `data/raw/riders.csv`)
   - `experiment_assignment` (`42,000` rows from `data/raw/experiment_assignment.csv`, 1-to-1 FK to `customers`)
   - `rider_hourly_cost` (`24` rows from `data/raw/cost_rider_by_hour.csv`, hours `0`–`23`)
   - `business_costs` (`1` row from `data/raw/cost_sheet.json`)
2. **Master Fact Table (1 table):**
   - `orders` (`335,647` rows from `data/cleaned/orders_cleaned_all.csv`) — holds every deduplicated, non-test production event (`DELIVERED` + `REFUNDED` + `CANCELLED`) with `order_id` as Primary Key.
3. **Status-Partitioned Analytical Tables (3 tables):**
   - `delivered_orders` (`316,981` rows from `data/cleaned/orders_delivered.csv`) — `DELIVERED` orders only, enriched with refund linkage (`refund_order_id`, `refund_gmv`, `net_gmv`, `is_on_time`).
   - `refunds` (`10,005` rows from `data/cleaned/orders_refunded.csv`) — separate negative-GMV refund ledger linked back to `delivered_orders` via `parent_order_id` (`-R` convention), preserving both refund IST timestamps and parent order IST timestamps.
   - `cancelled_orders` (`8,661` rows from `data/cleaned/orders_cancelled.csv`) — isolated cancelled order attempts (`delivered_minutes` preserved as `NULL`).

### 2.2 Entity Relationship Diagram

```
customers (PK: customer_id) ◄── 1:1 ── experiment_assignment (PK/FK: customer_id)
    ▲
    │
stores (PK: store_id) ◄────────┐
riders (PK: rider_id) ◄────────┼── orders (PK: order_id, self-FK: parent_order_id)
rider_hourly_cost (PK: hour) ◄─┘      ▲          ▲                ▲
                                      │          │                │
                         delivered_orders    refunds        cancelled_orders
                         (PK/FK: order_id) (PK/FK: order_id) (PK/FK: order_id)
                                 ▲               │
                                 └── 1:0..1 ─────┘ (FK: parent_order_id, UNIQUE)

business_costs (PK: id=1 — standalone cost_sheet.json parameters)
```

### 2.3 Key Design Decisions & Why (Beginner-Friendly)

1. **No duplicate business records:**
   - Every table enforces an explicit `PRIMARY KEY` (`order_id`, `customer_id`, `store_id`, `rider_id`, `hour`, `id`), making duplicate keys impossible in MySQL.
   - **Important analytical rule:** `delivered_orders`, `refunds`, and `cancelled_orders` are status-specific partitions of `orders` (`316,981 + 10,005 + 8,661 = 335,647`). Analysts query `delivered_orders` for delivered KPIs, `refunds` for refund-event timelines, or `orders` for full-funnel status counts—never `UNION`/`SUM` across both `orders` and the status sub-tables simultaneously.
2. **Exact financial types (`DECIMAL(10, 2)` instead of `FLOAT`/`DOUBLE`):**
   - Schema profiling verified all currency columns (`gmv`, `discount`, `delivery_fee`, `refund_gmv`, `net_gmv`, `rider_cost_per_order`, `packaging_cost_per_order`, `night_store_cost_per_store_per_night_inr`) have at most 2 decimal places (`-3,166.67` to `4,088.40`). Using `DECIMAL(10, 2)` prevents floating-point rounding drift (`0.1 + 0.2 != 0.3`).
   - `gross_margin_on_goods` (`0.22`) uses `DECIMAL(5, 4)` for exact percentage precision.
3. **Preserving missing values accurately (`NULL` instead of `0`):**
   - `delivered_minutes` is `TINYINT UNSIGNED NOT NULL` in `delivered_orders` (0 missing), and `TINYINT UNSIGNED NULL` in `orders`, `refunds`, and `cancelled_orders` (preserving `NULL` on all `10,005` refunds and `8,661` cancellations).
   - `promo_code`, `refund_order_id`, `refund_created_at_ist`, and `parent_*` columns in `orders` are explicitly `NULL`able.
4. **Customer-level experiment integrity:**
   - `experiment_assignment` keeps `customer_id` as `PRIMARY KEY` (`42,000` rows, `free_delivery = 21,098`, `control = 20,902`), ensuring joining onto `delivered_orders` never fans out or duplicates orders.
5. **Original 24-hour rider cost table:**
   - `rider_hourly_cost` stores all 24 rows (`hour 0..23`, `₹58.00` for `0–3`, `₹42.00` for `4–5, 22–23`, `₹34.00` for `6–21`) and acts as a foreign-key lookup (`order_hour_ist -> hour`).
6. **Preserving zero-order store-night costs for later profitability analysis (without computing margin yet):**
   - Why can naive SQL lose zero-order store-nights? If a query only reads `delivered_orders GROUP BY store_id, order_date_ist`, any store-night with zero orders disappears from the `GROUP BY` result—causing fixed nightly store overhead (`₹2,300` per night-enabled store per night since `2026-09-28`) to be undercounted!
   - *(Note from profiling: across the entire 56-night launch period `2026-09-28` to `2026-11-22`, all `16` `night_enabled=1` stores had between `10` and `66` orders on all `896` store-nights, so `0` zero-order store-nights occurred globally, though filtered slices such as single hours or promos can have zero orders.)*
   - **How the schema preserves this cleanly:**
     - `stores` retains **all 28 stores** with `night_enabled` (`16` night-enabled, `12` day-only).
     - `business_costs` preserves `night_store_cost_per_store_per_night_inr` (`2300.00`) verbatim from `cost_sheet.json` alongside `notes`.
     - In Phase 6, SQL generates the complete `(night_enabled_store × night_date)` grid (`stores WHERE night_enabled = 1` cross-joined with the 56 launch-to-end dates) and `LEFT JOIN`s `delivered_orders`, ensuring every store-night's ₹2,300 fixed cost is always counted—even if orders = 0!
7. **No circular foreign keys:**
   - `delivered_orders.refund_order_id` references `orders(order_id)` (already loaded), while `refunds.parent_order_id` references `delivered_orders(order_id)`.
   - Profiling confirmed that because `orders_cleaned_all.csv` is sorted by `created_at_ist` ascending and every refund occurs `+6.00 hours` after its parent `DELIVERED` order, every parent row always precedes its child `REFUNDED` row in `orders_cleaned_all.csv`, making the self-FK `fk_orders_parent` safe even during chunked loading.

---

## 3. Detailed Table Schemas (All 10 Tables)

### 3.1 Dimension & Cost Tables

| Table | Source File | Rows | Primary Key | Foreign Keys | Key Columns & MySQL Types |
|---|---|---:|---|---|---|
| `customers` | `data/raw/customers.csv` | 42,000 | `customer_id` | — | `customer_id VARCHAR(16)`, `city VARCHAR(20)`, `signup_date DATE` |
| `stores` | `data/raw/stores.csv` | 28 | `store_id` | — | `store_id VARCHAR(12)`, `city VARCHAR(20)`, `night_enabled TINYINT(1)` |
| `riders` | `data/raw/riders.csv` | 240 | `rider_id` | — | `rider_id VARCHAR(12)`, `city VARCHAR(20)` |
| `experiment_assignment` | `data/raw/experiment_assignment.csv` | 42,000 | `customer_id` | `customer_id → customers` | `customer_id VARCHAR(16)`, `experiment_group VARCHAR(20)`, `assigned_at DATE` |
| `rider_hourly_cost` | `data/raw/cost_rider_by_hour.csv` | 24 | `hour` | — | `hour TINYINT UNSIGNED`, `rider_cost_per_order DECIMAL(10,2)` |
| `business_costs` | `data/raw/cost_sheet.json` | 1 | `id` (`1`) | — | `id TINYINT UNSIGNED`, `gross_margin_on_goods DECIMAL(5,4)`, `packaging_cost_per_order DECIMAL(10,2)`, `night_store_cost_per_store_per_night_inr DECIMAL(10,2)`, `notes TEXT` |

### 3.2 Fact Tables

| Table | Source File | Rows | Primary Key | Foreign Keys | Extra Analytical / Audit Columns |
|---|---|---:|---|---|---|
| `orders` | `data/cleaned/orders_cleaned_all.csv` | 335,647 | `order_id` | `customer_id`, `store_id`, `rider_id`, `order_hour_ist`, `parent_order_id → orders` | 30 exact columns (`city_raw`, `created_at_raw`, `is_utc_raw`, `created_at_ist`, `is_night`, `is_since_launch`, `parent_*`) |
| `delivered_orders` | `data/cleaned/orders_delivered.csv` | 316,981 | `order_id` | `order_id → orders`, `customer_id`, `store_id`, `rider_id`, `order_hour_ist`, `refund_order_id → orders` | 34 exact columns (`delivered_minutes NOT NULL`, `is_on_time`, `refund_order_id`, `refund_created_at_ist`, `refund_gmv`, `refund_abs_gmv`, `is_refunded`, `is_full_refund`, `net_gmv`) |
| `refunds` | `data/cleaned/orders_refunded.csv` | 10,005 | `order_id` (`UQ: parent_order_id`) | `order_id → orders`, `parent_order_id → delivered_orders`, `customer_id`, `store_id`, `rider_id`, `order_hour_ist`, `parent_order_hour_ist` | 37 exact columns (`delivered_minutes NULL`, `parent_created_at_ist`, `parent_is_night`, `parent_is_since_launch`, `parent_gmv`, `refund_abs_gmv`, `refund_lag_hours`) |
| `cancelled_orders` | `data/cleaned/orders_cancelled.csv` | 8,661 | `order_id` | `order_id → orders`, `customer_id`, `store_id`, `rider_id`, `order_hour_ist` | 26 exact columns (`delivered_minutes NULL`) |

*(See `sql/schema.sql` for every exact column name, nullability rule, `CHECK` constraint, and index definition.)*

---

## 4. Python + Pandas Chunked Import & Validation Plan (Task 3)

When approved in the next phase, the loader (`scripts/load_mysql.py`) will follow this exact safe execution plan:

### Step 1 — Pre-Flight & Secret-Safe Connection
- Install a Python MySQL connector (`mysql-connector-python` or `pymysql` using the already-installed `cryptography` package).
- Read credentials strictly from environment variables or a gitignored `.env` file (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD` — **never hardcoding or printing passwords**).
- Execute `sql/01_create_database.sql` (`CREATE DATABASE IF NOT EXISTS zippto_night_owl`) and `sql/schema.sql` (`CREATE TABLE IF NOT EXISTS ...`).

### Step 2 — Guard Against Loading the Same Dataset Twice
- Before inserting into **any** table, query `SELECT COUNT(*) FROM <table>;` inside MySQL.
- If a table already contains rows:
  - By default, **abort safely** (or skip only if verified complete? Even safer: abort loudly unless the user explicitly passes `--reload` to reload `zippto_night_owl` tables cleanly in reverse FK order, never touching any other database).
  - Never blindly append on top of existing rows (`335,647 * 2` cannot happen).

### Step 3 — Strict Dependency Load Order
1. `customers` (`42,000` rows)
2. `stores` (`28` rows)
3. `riders` (`240` rows)
4. `experiment_assignment` (`42,000` rows — depends on `customers`)
5. `rider_hourly_cost` (`24` rows)
6. `business_costs` (`1` row from `cost_sheet.json`)
7. `orders` (`335,647` rows — depends on dims + self-FK where parents precede children)
8. `delivered_orders` (`316,981` rows — depends on `orders` + dims)
9. `refunds` (`10,005` rows — depends on `orders` + `delivered_orders` + dims)
10. `cancelled_orders` (`8,661` rows — depends on `orders` + dims)

### Step 4 — Chunked CSV Reading & Type Conversion
- Small tables (`stores`, `riders`, `rider_hourly_cost`, `business_costs`, `refunds`, `cancelled_orders`) load in single batches.
- Large tables (`customers`, `experiment_assignment`, `orders`, `delivered_orders`) read via `pd.read_csv(..., chunksize=10_000)`:
  - Convert Pandas `NaN`/`NaT` explicitly to Python `None` so MySQL stores genuine SQL `NULL` (not `"nan"` strings or `0`).
  - Convert booleans (`True`/`False`) to `1`/`0` (preserving `None` for nullable `parent_is_night` / `parent_is_since_launch`).
  - Insert each chunk inside an explicit `conn.commit()` transaction using parameterized `executemany()` (`INSERT INTO ... VALUES (%s, ...)`), ensuring SQL-injection safety and atomic rollback if any chunk fails.

### Step 5 — Post-Load SQL Validation Suite (Before Sign-Off)
1. **Row-Count Validation:** Compare MySQL `SELECT COUNT(*)` against exact expected CSV row counts for all 10 tables (`42000`, `28`, `240`, `42000`, `24`, `1`, `335647`, `316981`, `10005`, `8661`).
2. **Primary-Key Validation:** Confirm `COUNT(*) == COUNT(DISTINCT pk_col)` across all 10 tables (and verify `SHOW KEYS` primary keys are active).
3. **NULL Validation:** Verify exact expected `NULL` counts in MySQL match the cleaned CSVs:
   - `orders`: `promo_code IS NULL` = `277,075`, `delivered_minutes IS NULL` = `18,666`, `parent_order_id IS NULL` = `325,642`
   - `delivered_orders`: `delivered_minutes IS NULL` = `0`, `refund_order_id IS NULL` = `306,976`
   - `refunds`: `delivered_minutes IS NULL` = `10,005`, `promo_code IS NULL` = `10,005`
   - `cancelled_orders`: `delivered_minutes IS NULL` = `8,661`, `promo_code IS NULL` = `7,079`
   - Zero unexpected `NULL`s in any `NOT NULL` column.
4. **Financial Sum Reconciliation:** Verify MySQL `SUM(gmv)`, `SUM(discount)`, `SUM(delivery_fee)`, `SUM(refund_gmv)`, and `SUM(net_gmv)` match Phase 3 Python validation totals to the exact paisa (`Delivered Net GMV = 176,256,652.75`).
5. **Foreign-Key & Index Verification:** Verify zero orphaned FKs across all relationships and confirm indexes via `SHOW INDEX`.
