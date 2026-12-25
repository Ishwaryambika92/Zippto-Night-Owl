# Zippto Night Owl — Phase 6: Power BI Data-Model Plan

> **Status:** PLANNING ONLY — **No Power BI visuals, DAX measures, or new database tables have been created yet.**
> **Source Database:** `zippto_night_owl` (`127.0.0.1:3306`, MySQL `8.0.46`, read-only inspection via `zippto_user` using `.env`; **no passwords exposed**).
> **Safety Note:** `datatrust360` was never accessed. All Phase 1–5 SQL, CSV, and documentation artifacts remain untouched.

---

## 1. Project Folder & Artifact Inspection Summary

| Folder | Verified Contents |
|---|---|
| `data/raw/` | Original source CSVs (`orders.csv`, `customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv`), `cost_sheet.json`, `README.md`, `questions.md` |
| `data/cleaned/` | Cleaned datasets (`orders_cleaned_all.csv`, `orders_delivered.csv`, `orders_refunded.csv`, `orders_cancelled.csv`) |
| `data/audit/` | `duplicate_rows_removed.csv` (`3,702`), `test_orders_quarantine.csv` (`917`), `cleaning_audit.csv`, `before_after_report.csv` |
| `sql/analysis/` | All 12 competition SQL files (`01_delivered_orders_count.sql` through `12_night_orders_per_assigned_user_experiment.sql`) |
| `outputs/sql_results/` | All 12 verified query result CSVs (`01_...csv` through `12_...csv`) |
| `docs/analysis/` | `database_data_dictionary.md`, `metric_definitions.md`, `contribution_margin_accounting.md`, and `q01_...md` through `q12_...md` |
| `src/db/connection.py` | Safe `.env`-based PyMySQL loader enforcing `DB_NAME == 'zippto_night_owl'` |

---

## 2. Actual MySQL Database Tables & Row Counts (`zippto_night_owl`)

Verified live via read-only `SELECT COUNT(*)` and `INFORMATION_SCHEMA` inspection:

| # | Table Name | Exact Rows | Primary Key | Date / Time Range | Role in Power BI Model |
|---:|---|---:|---|---|---|
| 1 | `customers` | 42,000 | `customer_id` | `signup_date`: `2025-06-30`–`2026-08-03` | **Import (Dimension)** — canonical city & signup date |
| 2 | `stores` | 28 | `store_id` | — | **Import (Dimension)** — `city` & `night_enabled` (`16` True, `12` False) |
| 3 | `riders` | 240 | `rider_id` | — | **Import (Optional Dimension)** — fleet breakdown by city |
| 4 | `experiment_assignment` | 42,000 | `customer_id` | `assigned_at`: `2026-09-28` | **Import (Dimension)** — `free_delivery` (`21,098`) vs. `control` (`20,902`) |
| 5 | `rider_hourly_cost` | 24 | `hour` | Hours `0`–`23` IST | **Import (Lookup Dimension)** — ₹58 (`0–3`), ₹42 (`4–5, 22–23`), ₹34 (`6–21`) |
| 6 | `business_costs` | 1 | `id` (`1`) | — | **Import (Parameter Table)** — `0.2200` margin, `₹7.00` pkg, `₹2,300.00` night store |
| 7 | `delivered_orders` | **316,981** | `order_id` | `2026-08-03`–`2026-11-22` (`112` days) | **Import (Primary Fact Table)** — all delivered KPIs, SLA, refunds & net GMV |
| 8 | `orders` | 335,647 | `order_id` | `2026-08-03`–`2026-11-23` | **Skip in Main Model** *(overlaps with `delivered_orders`, `refunds`, `cancelled_orders` — avoid double-counting!)* |
| 9 | `refunds` | 10,005 | `order_id` (`UQ: parent_order_id`) | Event: `08-03`–`11-23`; Parent: `08-03`–`11-22` | **Optional Audit Table Only** *(already linked onto `delivered_orders`!)* |
| 10 | `cancelled_orders` | 8,661 | `order_id` | `2026-08-03`–`2026-11-22` | **Optional Secondary Fact** *(only if adding a cancellation-ops tab)* |

*(Physical total across all 10 tables = `755,587` rows; `24` foreign keys verified in `INFORMATION_SCHEMA`.)*

---

## 3. Recommended Star-Schema Tables to Import into Power BI

**Best practice for Power BI:** Use a clean **Star Schema** — **one primary fact table (`delivered_orders`)** surrounded by small, unique **dimension tables**, plus one tiny **store-night calendar bridge/fact table** created inside Power Query (or a SQL view later if approved) to guarantee zero-order store-nights are never dropped.

### Recommended Import List (8 Core Tables)
1. **`delivered_orders`** (`316,981` rows) — Main transactional fact table (`gmv`, `discount`, `delivery_fee`, `refund_gmv`, `refund_abs_gmv`, `net_gmv`, `promised_minutes`, `delivered_minutes`, `is_on_time`, `is_refunded`, `is_full_refund`, `is_night`, `is_since_launch`, `order_date_ist`, `order_hour_ist`, `created_at_ist`).
2. **`customers`** (`42,000` rows) — Customer dimension (`customer_id`, `city`, `signup_date`).
3. **`experiment_assignment`** (`42,000` rows) — Experiment arm dimension (`customer_id`, `experiment_group`, `assigned_at`). *Option:* merge into `customers` in Power Query (1-to-1!) OR keep separate with a single-direction relationship.
4. **`stores`** (`28` rows) — Store dimension (`store_id`, `city`, `night_enabled`).
5. **`rider_hourly_cost`** (`24` rows) — Hour dimension / cost lookup (`hour`, `rider_cost_per_order`).
6. **`business_costs`** (`1` row) — Disconnected parameter table (`gross_margin_on_goods`, `packaging_cost_per_order`, `night_store_cost_per_store_per_night_inr`).
7. **`DimDate`** *(generated in Power Query / DAX, `112` rows: `2026-08-03` to `2026-11-22`)* — Proper calendar dimension for time-intelligence, weekly trends, and launch-period slicing.
8. **`FactStoreNights`** *(generated in Power Query: `16 night_enabled stores × 56 post-launch dates = 896 rows`, fixed cost `₹2,300.00` each)* — Holds fixed night-store overhead independently of `delivered_orders`, guaranteeing zero-order store-nights always contribute `₹2,300.00`!

*(Optional separate table: **`DimHourBand`** — `24` rows extending `rider_hourly_cost` with `hour_band = 'Night (00:00-03:59 IST)'` vs. `'Day (04:00-23:59 IST)'` and `is_night`. Optional secondary table: `riders` (`240` rows) if rider-level charts are desired.)*

---

## 4. Recommended Relationships (All One-to-Many, Single-Direction)

```
DimDate (PK: date) ───────────────────────── 1 : * ──► delivered_orders (FK: order_date_ist)
DimDate (PK: date) ───────────────────────── 1 : * ──► FactStoreNights (FK: night_date)

stores (PK: store_id) ────────────────────── 1 : * ──► delivered_orders (FK: store_id)
stores (PK: store_id) ────────────────────── 1 : * ──► FactStoreNights (FK: store_id)

customers (PK: customer_id) ──────────────── 1 : * ──► delivered_orders (FK: customer_id)
customers (PK: customer_id) ──────────────── 1 : 1 ──  experiment_assignment (PK: customer_id)
   └─► Better option: merge `experiment_group` & `assigned_at` onto `customers`
       in Power Query, OR set `experiment_assignment` ── 1 : * ──► delivered_orders
       (keep filter direction: Experiment -> Delivered Orders so 0-order users survive!)

rider_hourly_cost (PK: hour) ─────────────── 1 : * ──► delivered_orders (FK: order_hour_ist)

business_costs (1 row) ── disconnected (read via DAX MAX / VALUES in measures)
```

| From (One Side) | To (Many Side) | Key Column | Cardinality | Cross-Filter Direction | Why |
|---|---|---|---|---|---|
| `DimDate` | `delivered_orders` | `date → order_date_ist` | `1 : *` | Single (`DimDate → Fact`) | Clean daily/weekly filtering & pre/post launch comparison |
| `DimDate` | `FactStoreNights` | `date → night_date` | `1 : *` | Single (`DimDate → Fact`) | Keeps fixed ₹2,300/night cost aligned with date filters |
| `stores` | `delivered_orders` | `store_id → store_id` | `1 : *` | Single (`stores → Fact`) | City & `night_enabled` slicing across orders |
| `stores` | `FactStoreNights` | `store_id → store_id` | `1 : *` | Single (`stores → Fact`) | City-level fixed store-night cost allocation (`₹515,200/city`) |
| `customers` | `delivered_orders` | `customer_id → customer_id` | `1 : *` | Single (`customers → Fact`) | Customer counts, repeat behavior & zero-order preservation |
| `customers` | `experiment_assignment` | `customer_id → customer_id` | `1 : 1` | Single (`experiment_assignment → customers`, or merge in Power Query) | Ensures filtering `experiment_group` keeps all `21,098` / `20,902` assigned users |
| `rider_hourly_cost` | `delivered_orders` | `hour → order_hour_ist` | `1 : *` | Single (`rider_hourly_cost → Fact`) | Dynamic hourly rider cost & Night/Day hour-band slicing |

*(Keep `delivered_orders[city]` hidden in Report View once `stores[city]` is used as the single canonical City slicer to avoid user confusion.)*

---

## 5. Recommended Date & Hour-Band Fields

- **`DimDate` fields:**
  - `date` (`2026-08-03` to `2026-11-22`, `112` days)
  - `week_number` (`Week 1`–`Week 16`, starting `2026-08-03`)
  - `week_start_date`
  - `launch_period` (`'Pre-Launch (Wk 1–8)'` if `< 2026-09-28`, `'Since Launch (Wk 9–16)'` if `>= 2026-09-28`)
  - `is_since_launch` (`0` / `1`)
  - `day_of_week`, `is_weekend`
- **Hour-Band fields (on `rider_hourly_cost` or `delivered_orders`):**
  - `hour` (`0`–`23`, IST)
  - `hour_label` (`00:00`, `01:00`, ..., `23:00`)
  - `hour_band` (`'Night (00:00-03:59 IST)'` for `0–3`; `'Day (04:00-23:59 IST)'` for `4–23`)
  - `hour_band_sort` (`1` for Night, `2` for Day — ensures Night sorts before Day)
  - `is_night` (`1` / `0`)

---

## 6. Required Dashboard KPIs (Mapped to Approved Phase 5 Definitions)

| Area | Required KPI | Approved Source / Formula | Reference Answer (Sanity Target) |
|---|---|---|---|
| **A. Orders** | Delivered Orders | `COUNTROWS(delivered_orders)` | `316,981` (16 wks) / `173,726` (post-launch) |
| | Gross GMV / Net GMV | `SUM(gmv)` / `SUM(net_gmv)` | Post-launch: `₹97.00M` / `₹95.12M` |
| | Discounts & Delivery Fees | `SUM(discount)` / `SUM(delivery_fee)` | Post-launch: `₹2.01M` / `₹2.51M` |
| | Night Share of Orders (%) | Night orders / Post-launch orders | `16.89%` (`29,343 / 173,726`) |
| | Gross AOV | `SUM(gmv) / COUNTROWS(...)` | Night `₹475.08` / Day `₹575.30` |
| | On-Time Delivery (%) | `delivered_minutes <= promised_minutes` | Night `80.31%` / Day `66.58%` |
| | Refund Rate by GMV (%) | `ABS(SUM(refund_gmv)) / SUM(gmv)` | Night `2.72%` / Day `1.81%` |
| **B. Customers** | Total / Night / Repeat Night Customers | `DISTINCTCOUNT(customer_id)` on `customers` / night `>=1` / night `>=2` | `42,000` / `8,968` / `7,687` |
| | Night Repeat Rate (%) | Repeat night customers / Night customers | `85.72%` |
| **C. Experiment** | Assigned Users (`free_delivery` vs. `control`) | `COUNTROWS(experiment_assignment)` (never from `delivered_orders`!) | `21,098` / `20,902` (`42,000`) |
| | Night Orders per Assigned User & % Lift | Post-launch night orders / Assigned users | `0.7467` vs. `0.6501` (`+14.86%`) |
| **D. Unit Economics** *(Formula 1)* | Net Revenue | `0.22 * (net_gmv - discount) + delivery_fee` | Night `₹3.25M` / Day `₹19.74M` |
| | Rider / Packaging / Night Store Fixed Cost | `rider_hourly_cost`, `₹7/ord`, `FactStoreNights` (`₹2,300/store-night`) | Night: `₹1.70M` / `₹0.21M` / `₹2.06M` |
| | Contribution Margin & CM / Order | `Net Rev - Rider - Pkg - Night Store Fixed Cost` | Night **`-₹24.36`/ord** (`-₹714.9K`) / Day **`+₹94.88`/ord** |
| | Worst City (per night order / total) | Sliced by `stores[city]` | Hyderabad **`-₹54.67`/ord** / Gurugram **`-₹280.2K`** |

---

## 7. Data Error & Double-Counting Risks (How the Model Prevents Them)

1. **Refunds counted as extra delivered orders:** Prevented by importing **`delivered_orders`** (`316,981` rows) as the main fact table and **NOT** combining it with `orders` (`335,647`) or `refunds` (`10,005`).
2. **Refund `+6.00h` timestamp lag:** Prevented because `delivered_orders` already attributes every refund (`refund_gmv`, `refund_abs_gmv`, `net_gmv`) to the **parent order's `created_at_ist`, `order_date_ist`, `order_hour_ist`, `is_night`, and `is_since_launch`**.
3. **Many-to-many join duplication:** Prevented by using strict **`1 : *` single-direction relationships** from unique-PK dimension tables (`customers`, `stores`, `rider_hourly_cost`, `DimDate`) to `delivered_orders` — never creating direct `* : *` joins between `delivered_orders` and `FactStoreNights` or `orders`.
4. **Dropping zero-order assigned users in Experiment view:** Prevented by counting assigned users from **`experiment_assignment`** (or `customers`), **never** using `DISTINCTCOUNT(delivered_orders[customer_id])`.
5. **Dropping zero-order store-nights in Night Store Fixed Cost:** Prevented by storing the complete `16 × 56 = 896` store-night grid inside **`FactStoreNights`**, completely independent of whether `delivered_orders` has orders on a filtered slice or date.
6. **Preserving IST timestamps:** Power BI's `datetime` columns do **not** apply automatic browser timezone shifts when using MySQL `DATETIME` (`created_at_ist`), which is already naive IST (`Asia/Kolkata`). **Do NOT apply UTC-to-local Power Query conversions** on `created_at_ist` (and hide `created_at_raw` from Report View so analysts cannot accidentally slice on UTC).
7. **Double-counting `orders` vs. status partitions:** Never load `orders` alongside `delivered_orders` into the same report metrics. If a data-quality summary card is needed for Q10 (`3,702` dups removed) and Q11 (`102,224` raw UTC rows), import **`outputs/sql_results/10_...csv` and `11_...csv`** (or a dedicated disconnected audit table) rather than loading `orders`!

---

## 8. MySQL Connector Requirements Check (Step 5)

| Component | Detected Status on Machine | Notes |
|---|---|---|
| **Microsoft Power BI Desktop (x64)** | **Installed** — version `2.160.1233.0` | Ready to connect locally |
| **MySQL Connector/NET** | **Installed** — version `8.0.28` (`MySql.Data.dll` across `v4.5.2`, `v4.8`, `netstandard2.0/2.1`, `net5.0`, `net6.0`) | Required by Power BI Desktop's native **MySQL database** connector |
| **MySQL Server** | **Running** — `8.0.46` on `127.0.0.1:3306` | Accepts TCP connections from `zippto_user` |

*Beginner note & caveat:* You do **not** need to install anything right now. When connecting Power BI Desktop to `127.0.0.1:3306` (`zippto_night_owl`) in the next step, Power BI uses **MySQL Connector/NET 8.0.28**. Because `8.0.28` is slightly older than MySQL Server `8.0.46`, if Power BI displays an authentication/SSL prompt on first connect, we can either adjust the connection option (*Database* auth, unencrypted local connection if prompted), or update Connector/NET — or use verified CSV imports as an instant backup. No software or settings were changed.

---

## 9. Recommended Next Implementation Step

Once you approve this plan:
1. **Option A (Recommended — Fastest & Zero Connector Friction):** Connect **Power BI Desktop → MySQL database** (`127.0.0.1:3306`, database `zippto_night_owl`, user `zippto_user`, **Import mode** — never DirectQuery, so all 317K rows load once in seconds and run blazing fast).
2. Import the **6 core MySQL tables** (`delivered_orders`, `customers`, `stores`, `experiment_assignment`, `rider_hourly_cost`, `business_costs`), create **`DimDate`** and **`FactStoreNights`** in Power Query, configure the **single-direction star-schema relationships**, and **reconcile every DAX measure directly against the verified Q1–Q12 CSV targets** in `outputs/sql_results/`.
3. Build a clean 4-page executive competition dashboard:
   - **Page 1:** Executive Overview (Q1–Q4, Q6 KPI cards + Daily/Weekly Trend)
   - **Page 2:** Night Operations & Quality (Q3 Store-Hour Density, Q5 On-Time vs SLA, Q9 Refund Rate by Frequency vs Severity)
   - **Page 3:** City Unit Economics & Profitability (Q2 Net GMV, Q6 Margin Waterfall, Q7 City Losses & Break-Even)
   - **Page 4:** Customers, Experiment & Data Quality (Q8 Repeat Rate, Q12 Free-Delivery Lift vs Margin Impact, Q10–Q11 Cleaning Audit)
