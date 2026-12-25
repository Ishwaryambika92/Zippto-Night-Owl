# Zippto Night Owl — MySQL Database Data Dictionary (Phase 5)

> **Database:** `zippto_night_owl` (MySQL Community Server `8.0.46`, `InnoDB`, `utf8mb4_0900_ai_ci`)
> **Source Inspection:** Live `INFORMATION_SCHEMA` metadata (`TABLES`, `COLUMNS`, `KEY_COLUMN_USAGE`, `STATISTICS`, `TABLE_CONSTRAINTS`) + verified Phase 4 exact row counts (`755,587` physical rows across `10` tables).
> **Safety Note:** Read-only inspection only. `datatrust360` was never accessed.

---

## 1. Database Overview (All 10 Tables)

| # | Table Name | Exact Rows | Columns | Primary Key | Unique / FKs | Business Purpose |
|---:|---|---:|---:|---|---|---|
| 1 | `customers` | 42,000 | 3 | `customer_id` | 0 FKs | Customer master dimension (canonical home city & registration date). |
| 2 | `stores` | 28 | 3 | `store_id` | 0 FKs | Dark store dimension (`7` stores per city; `16` night-enabled, `12` day-only). |
| 3 | `riders` | 240 | 2 | `rider_id` | 0 FKs | Delivery rider dimension (`60` riders per city). |
| 4 | `experiment_assignment` | 42,000 | 3 | `customer_id` | 1 FK (`→ customers`) | Customer-level A/B arm (`free_delivery` vs. `control`) assigned `2026-09-28`. |
| 5 | `rider_hourly_cost` | 24 | 2 | `hour` | 0 FKs | Variable rider payout per order by IST hour (`0`–`23`). |
| 6 | `business_costs` | 1 | 5 | `id` (`1`) | 0 FKs | Unit-economics parameters from `cost_sheet.json`. |
| 7 | `orders` | 335,647 | 30 | `order_id` | 5 FKs | Master production event ledger (`DELIVERED`, `REFUNDED`, `CANCELLED`). |
| 8 | `delivered_orders` | 316,981 | 34 | `order_id` | 6 FKs | Delivered-only analytical fact table enriched with SLA & linked refund amounts. |
| 9 | `refunds` | 10,005 | 37 | `order_id` | 1 UQ (`parent_order_id`), 7 FKs | Separate negative-GMV refund ledger (`-R` IDs) linked to parent `delivered_orders`. |
| 10 | `cancelled_orders` | 8,661 | 26 | `order_id` | 5 FKs | Isolated cancelled order attempts (`delivered_minutes` preserved as `NULL`). |

*(Constraint totals verified in `INFORMATION_SCHEMA`: `10` Primary Keys, `1` Unique Key, `24` Foreign Keys, and `23` `CHECK` constraints.)*

---

## 2. Relationships Between `orders`, `delivered_orders`, `refunds`, and `cancelled_orders`

Understanding how these four fact tables relate prevents double-counting:

1. **Master Event Ledger vs. Status Partitions (`orders` = union of the three sub-tables):**
   - `orders` (`335,647` rows) contains **every unique production event** after deduplication and test-order quarantine:
     - `316,981` rows with `status = 'DELIVERED'` → mirrored 1-to-1 in `delivered_orders` (`fk_deliv_order`)
     - `10,005` rows with `status = 'REFUNDED'` → mirrored 1-to-1 in `refunds` (`fk_refunds_order`)
     - `8,661` rows with `status = 'CANCELLED'` → mirrored 1-to-1 in `cancelled_orders` (`fk_cancelled_order`)
   - **Golden Rule:** Never `SUM` GMV or row counts across `orders` and `delivered_orders` / `refunds` / `cancelled_orders` together! Use `delivered_orders` for delivered KPIs, `refunds` for refund event timelines, `cancelled_orders` for cancellation analysis, and `orders` for full-funnel status breakdowns.

2. **Parent–Child Refund Linkage (`-R` Convention & `+6.00h` Lag):**
   - Every row in `refunds` has an `order_id` ending in `-R` (e.g., `O0000008-R`) and a `NOT NULL` `parent_order_id` (`O0000008`) referencing `delivered_orders(order_id)` via `fk_refunds_parent_delivered` (`UNIQUE` constraint `uq_refunds_parent_order_id` enforces at most 1 refund per delivered order).
   - Conversely, `delivered_orders` carries `refund_order_id` (referencing `orders(order_id)` via `fk_deliv_refund_order`, `NULL` for the `306,976` unrefunded orders and populated for the `10,005` refunded orders), `refund_gmv` (signed negative), `refund_abs_gmv` (positive magnitude), `is_refunded`, `is_full_refund`, and `net_gmv = gmv + refund_gmv`.
   - **Critical Timing Behavior:** In `refunds`, `created_at_ist` is always `parent_created_at_ist + 6.00 hours` (`refund_lag_hours = 6.00`). Consequently, `refunds` preserves **both** the refund timestamp (`created_at_ist`, `is_night`, `is_since_launch`) and the parent delivered order's attributes (`parent_created_at_ist`, `parent_is_night`, `parent_is_since_launch`, `parent_gmv`, `parent_discount`, `parent_delivery_fee`).

---

## 3. Table-by-Table Column, Key & Index Specifications

### 3.1 `customers` (`42,000` rows)
- **Business Purpose:** Master table of registered Zippto customers.

| Column | MySQL Type | Nullable | Key | Business Meaning |
|---|---|---|---|---|
| `customer_id` | `varchar(16)` | NO | `PRI` | Unique customer ID (`C000000`–`C041999`). |
| `city` | `varchar(20)` | NO | `MUL` | Canonical home city (`Bengaluru`, `Gurugram`, `Hyderabad`, `Mumbai`). |
| `signup_date` | `date` | NO | `MUL` | Customer registration date (`2025-06-30` to `2026-08-03`). |

- **Indexes:** `PRIMARY (customer_id)`, `idx_customers_city (city)`, `idx_customers_signup_date (signup_date)`.

---

### 3.2 `stores` (`28` rows)
- **Business Purpose:** Dark store dimension defining which stores operate during the Night Owl window (`00:00–03:59 IST`).

| Column | MySQL Type | Nullable | Key | Business Meaning |
|---|---|---|---|---|
| `store_id` | `varchar(12)` | NO | `PRI` | Unique store ID (`SBEN00`–`SHYD06`; `7` per city). |
| `city` | `varchar(20)` | NO | `MUL` | Store's canonical city. |
| `night_enabled` | `tinyint(1)` | NO | — | `1` (`16` stores: `4` per city) if open at night and incurring nightly fixed store cost; `0` (`12` stores: `3` per city) if day-only. |

- **Indexes:** `PRIMARY (store_id)`, `idx_stores_city_night (city, night_enabled)`.

---

### 3.3 `riders` (`240` rows)
- **Business Purpose:** Delivery rider dimension table (`60` riders per city).

| Column | MySQL Type | Nullable | Key | Business Meaning |
|---|---|---|---|---|
| `rider_id` | `varchar(12)` | NO | `PRI` | Unique rider ID (`RBEN000`–`RHYD059`). |
| `city` | `varchar(20)` | NO | `MUL` | Rider's canonical city. |

- **Indexes:** `PRIMARY (rider_id)`, `idx_riders_city (city)`.

---

### 3.4 `experiment_assignment` (`42,000` rows)
- **Business Purpose:** Customer-level A/B test assignment for the night free-delivery experiment (1-to-1 with `customers`).

| Column | MySQL Type | Nullable | Key | Business Meaning |
|---|---|---|---|---|
| `customer_id` | `varchar(16)` | NO | `PRI` | Customer ID (PK + FK `fk_exp_customer → customers.customer_id`). |
| `experiment_group` | `varchar(20)` | NO | `MUL` | Experiment arm: `'free_delivery'` (`21,098` users) or `'control'` (`20,902` users). |
| `assigned_at` | `date` | NO | — | Assignment date (`2026-09-28` for all `42,000` users). |

- **Indexes:** `PRIMARY (customer_id)`, `idx_exp_group (experiment_group)`.

---

### 3.5 `rider_hourly_cost` (`24` rows)
- **Business Purpose:** Cost lookup mapping each IST hour (`0`–`23`) to variable rider payout per order.

| Column | MySQL Type | Nullable | Key | Business Meaning |
|---|---|---|---|---|
| `hour` | `tinyint unsigned` | NO | `PRI` | Hour of day in IST (`0` through `23`). |
| `rider_cost_per_order` | `decimal(10,2)` | NO | — | Rider payout per order in INR: **`₹58.00`** (`hours 0–3`), **`₹42.00`** (`hours 4–5, 22–23`), **`₹34.00`** (`hours 6–21`). |

- **Indexes:** `PRIMARY (hour)`.

---

### 3.6 `business_costs` (`1` row)
- **Business Purpose:** Stores global margin, packaging, and night store cost rules from `data/raw/cost_sheet.json`.

| Column | MySQL Type | Nullable | Key | Observed Value / Business Meaning |
|---|---|---|---|---|
| `id` | `tinyint unsigned` | NO | `PRI` | Surrogate configuration key (`1`). |
| `gross_margin_on_goods` | `decimal(5,4)` | NO | — | `0.2200` (22% gross margin on goods after discount). |
| `packaging_cost_per_order` | `decimal(10,2)` | NO | — | `7.00` (₹7.00 packaging cost per order). |
| `night_store_cost_per_store_per_night_inr` | `decimal(10,2)` | NO | — | `2300.00` (₹2,300.00 per night-enabled store per night `00:00–04:00 IST` since launch). |
| `notes` | `text` | NO | — | `"Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders."` |

---

### 3.7 `orders` (`335,647` rows)
- **Business Purpose:** Unified, deduplicated, non-test production event table across all statuses (`DELIVERED`, `REFUNDED`, `CANCELLED`).

| Column(s) | MySQL Type | Nullable | Key / Constraint | Business Meaning |
|---|---|---|---|---|
| `order_id` | `varchar(16)` | NO | `PRI` | Unique event ID (`O...` for orders, `O...-R` for refunds). |
| `customer_id`, `store_id`, `rider_id` | `varchar(16)` / `varchar(12)` | NO | `MUL` (FKs) | Foreign keys to `customers`, `stores`, `riders`. |
| `city`, `city_raw` | `varchar(20)` | NO | `MUL` (`city`) | Standardized city (`Bengaluru`, `Gurugram`, `Hyderabad`, `Mumbai`) and pre-cleaning raw string. |
| `source_system`, `status` | `varchar(16)` | NO | `MUL` (`status`) | Source (`app`, `legacy_pos`) and event status (`DELIVERED`, `REFUNDED`, `CANCELLED`). |
| `gmv`, `discount`, `delivery_fee` | `decimal(10,2)` | NO | — | Gross Merchandise Value (positive on orders, negative on refunds), promo discount, and delivery fee charged. |
| `promo_code` | `varchar(16)` | YES | — | `'SAVE15'`, `'NIGHT15'`, or `NULL` when `discount = 0.00` (`277,075` `NULL`s). |
| `promised_minutes`, `delivered_minutes` | `tinyint unsigned` | NO / YES | — | Promised SLA (`10` or `15` min) and actual delivery time (`4`–`27` min on delivered; `NULL` on `18,666` refunded/cancelled rows). |
| `is_test`, `source_row_index` | `tinyint(1)` / `int unsigned` | NO | `CHECK (is_test=0)` | Production flag (`0`) and 0-based raw CSV row lineage. |
| `created_at_raw`, `is_utc_raw` | `varchar(25)` / `tinyint(1)` | NO | — | Original timestamp string and whether raw row came in UTC (`legacy_pos`). |
| `created_at_ist`, `order_date_ist`, `order_hour_ist` | `datetime` / `date` / `tinyint unsigned` | NO | `MUL` (FK `order_hour_ist → rider_hourly_cost`) | Standardized IST timestamp, calendar date, and hour (`0`–`23`). |
| `is_night`, `is_since_launch` | `tinyint(1)` | NO | `MUL` | `1` if `order_hour_ist IN (0,1,2,3)` (`00:00–03:59 IST`); `1` if `created_at_ist >= '2026-09-28 00:00:00'`. |
| `duplicate_sources_seen`, `had_duplicate_in_raw`, `has_promo` | `varchar(24)` / `tinyint(1)` | NO | — | Audit flags recording raw deduplication provenance and promo presence. |
| `parent_order_id`, `parent_created_at_ist`, `parent_is_night`, `parent_is_since_launch` | `varchar(16)` / `datetime` / `tinyint(1)` | YES | `MUL` (FK `parent_order_id → orders`) | Populated only on the `10,005` `REFUNDED` rows; `NULL` on `325,642` `DELIVERED`/`CANCELLED` rows. |

- **Indexes:** `PRIMARY (order_id)`, `idx_orders_status_launch_night`, `idx_orders_city_launch`, `idx_orders_customer`, `idx_orders_store_date`, `idx_orders_rider`, `idx_orders_created_ist`, `idx_orders_parent`, `fk_orders_hour`.

---

### 3.8 `delivered_orders` (`316,981` rows)
- **Business Purpose:** Primary analytical table for all delivered-order KPIs (`2026-08-03` to `2026-11-22`), linking each delivered order to its SLA outcome and any subsequent `-R` refund.
- **Shared Columns:** Same base 26 columns as `orders` (`order_id` through `has_promo`), **except `delivered_minutes` is `NOT NULL`** (`0` missing values).
- **Additional Enriched Columns:**

| Column | MySQL Type | Nullable | Key | Business Meaning |
|---|---|---|---|---|
| `is_on_time` | `tinyint(1)` | NO | — | `1` if `delivered_minutes <= promised_minutes`, else `0`. |
| `refund_order_id` | `varchar(16)` | YES | `MUL` (FK `→ orders`) | Linked `-R` refund ID (`10,005` non-null; `306,976` `NULL`). |
| `refund_created_at_ist` | `datetime` | YES | — | IST timestamp when the refund row was logged (`+6h` after `created_at_ist`). |
| `refund_gmv` | `decimal(10,2)` | NO | — | Signed refund amount (`-3166.67` to `0.00`; `0.00` if unrefunded). |
| `refund_abs_gmv` | `decimal(10,2)` | NO | — | Positive magnitude of refund (`0.00` to `3166.67`). |
| `is_refunded` | `tinyint(1)` | NO | `MUL` | `1` for the `10,005` refunded orders, `0` otherwise. |
| `is_full_refund` | `tinyint(1)` | NO | — | `1` for the `66` full refunds (`|refund_abs_gmv - gmv| < 0.02`), `0` for `9,939` partial refunds & unrefunded orders. |
| `net_gmv` | `decimal(10,2)` | NO | — | `gmv + refund_gmv` (`0.00` to `4088.40`; sum = `₹176,256,652.75`). |

- **Indexes:** `PRIMARY (order_id)`, `idx_deliv_launch_night_city (is_since_launch, is_night, city)`, `idx_deliv_store_night_date (store_id, is_since_launch, is_night, order_date_ist)`, `idx_deliv_customer_launch_night (customer_id, is_since_launch, is_night)`, `idx_deliv_created_ist`, `idx_deliv_is_refunded`, `idx_deliv_hour`, `idx_deliv_rider`, `fk_deliv_refund_order`.

---

### 3.9 `refunds` (`10,005` rows)
- **Business Purpose:** Separate ledger of all `-R` refund events (`gmv < 0`, `delivered_minutes` `NULL`).
- **Shared Columns:** Base 26 columns (`promo_code` and `delivered_minutes` are `NULL` on all `10,005` rows; `discount = 0.00`, `delivery_fee = 0.00`).
- **Parent-Linked Columns (`parent_order_id` is `UNIQUE` & FK `→ delivered_orders`):**

| Column | MySQL Type | Nullable | Business Meaning |
|---|---|---|---|
| `parent_order_id` | `varchar(16)` | NO (`UNI`) | Delivered order ID (`order_id` without `-R`). |
| `parent_created_at_ist`, `parent_order_date_ist`, `parent_order_hour_ist` | `datetime` / `date` / `tinyint unsigned` | NO | Original delivered order timestamp, date (`2026-08-03`–`2026-11-22`), and hour (FK `→ rider_hourly_cost`). |
| `parent_is_night`, `parent_is_since_launch` | `tinyint(1)` | NO | Original delivered order's night flag and post-launch flag (avoids `+6h` lag misclassification). |
| `parent_gmv`, `parent_discount`, `parent_delivery_fee` | `decimal(10,2)` | NO | Original delivered order's GMV, discount, and delivery fee. |
| `refund_abs_gmv`, `refund_lag_hours` | `decimal(10,2)` / `decimal(6,2)` | NO | Positive refunded amount and lag (`6.00` hours across all rows). |

- **Indexes:** `PRIMARY (order_id)`, `uq_refunds_parent_order_id (parent_order_id)`, `idx_refunds_parent_launch_night (parent_is_since_launch, parent_is_night, city)`, `idx_refunds_customer`, `idx_refunds_store_date (store_id, parent_order_date_ist)`, `fk_refunds_hour`, `fk_refunds_parent_hour`, `fk_refunds_rider`.

---

### 3.10 `cancelled_orders` (`8,661` rows)
- **Business Purpose:** Isolated cancelled order attempts (`status = 'CANCELLED'`, `delivered_minutes` preserved as `NULL`), kept out of delivered metrics.
- **Columns:** Base 26 columns (`order_id` through `has_promo`).
- **Indexes:** `PRIMARY (order_id)`, `idx_cancelled_launch_night_city (is_since_launch, is_night, city)`, `idx_cancelled_customer`, `idx_cancelled_store_date`, `fk_cancelled_hour`, `fk_cancelled_rider`.

---

## 4. Relevant Cost & Revenue Fields Reference

| Cost / Revenue Driver | Source Table & Column(s) | Exact Value / Rule |
|---|---|---|
| Order merchandise & promo discount | `delivered_orders.gmv`, `delivered_orders.discount` | `gmv` (`53.51`–`4,088.40`), `discount` (`0.00`–`75.00`; `discount <= gmv` always). |
| Delivery fee charged | `delivered_orders.delivery_fee` | `0.00`, `15.00`, or `25.00` INR. |
| Linked refund amount | `delivered_orders.refund_gmv` / `refund_abs_gmv` | Signed negative / positive magnitude; `net_gmv = gmv + refund_gmv`. |
| Goods gross margin rate | `business_costs.gross_margin_on_goods` | `0.2200` (22% of `(GMV - discount)`). |
| Packaging cost per order | `business_costs.packaging_cost_per_order` | `7.00` INR per order. |
| Variable rider payout | `rider_hourly_cost.rider_cost_per_order` (join on `order_hour_ist = hour`) | `₹58.00` (`0–3`), `₹42.00` (`4–5, 22–23`), `₹34.00` (`6–21`). |
| Fixed night store overhead | `business_costs.night_store_cost_per_store_per_night_inr` + `stores.night_enabled` | `2300.00` INR per `night_enabled = 1` store (`16` stores) per night since launch (`2026-09-28` onward). |
