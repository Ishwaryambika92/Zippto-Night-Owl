# Zippto Night Owl — Data Dictionary (Raw Layer)

> **Scope:** Exact schema and observed values of all raw files in `data/raw/` before any cleaning or transformation.
> **Pandas Version Observed:** `pandas 3.0.6` (note: string columns load as `str` dtype in Pandas 3.0).
> **Missing-Value Policy:** Missing counts and co-occurrences are reported strictly as observed; no imputations or assumptions have been made.

---

## 1. `data/raw/orders.csv` (`340,249` rows × `15` columns)

Fact table containing raw order placements, cancellations, refunds, test orders, and duplicate entries over 16 weeks (`2026-08-03` to `2026-11-23` IST).

| Column Name | Raw Pandas `dtype` | Logical Type | Missing Count (%) | Observed Values / Range / Format | Key / Relationship | Description & Raw Observations |
|---|---|---|---:|---|---|---|
| `order_id` | `str` | String ID | 0 (0.0000%) | 336,547 unique values; prefixes `O` (339,332 rows) and `T` (917 rows); suffix `-R` (10,128 rows) | Quasi-PK (contains duplicates in raw) | Order event identifier. `3,702` IDs appear twice (`7,404` rows). `REFUNDED` rows append `-R` to the matching `DELIVERED` `order_id`. |
| `customer_id` | `str` | String ID | 0 (0.0000%) | 40,403 unique values (`C000000`–`C041999`, plus `C_TEST_QA`) | FK → `customers.customer_id` | Customer identifier. `C_TEST_QA` appears on all `917` `is_test=True` rows and is not in `customers.csv`. |
| `store_id` | `str` | String ID | 0 (0.0000%) | 28 unique values (`SBEN00`–`SHYD06`) | FK → `stores.store_id` | Dark store fulfilling the order. 100% match `stores.csv`. |
| `rider_id` | `str` | String ID | 0 (0.0000%) | 240 unique values (`RBEN000`–`RHYD059`) | FK → `riders.csv` (`rider_id`) | Assigned delivery rider identifier. 100% match `riders.csv`. |
| `city` | `str` | Categorical String | 0 (0.0000%) | 13 raw strings (4 canonical + 9 variants/aliases/casing/trailing-space strings) | Dimension attribute | Raw city string. Contains `'Bengaluru'`, `'Mumbai'`, `'Gurugram'`, `'Hyderabad'`, `'Bombay'`, `'mumbai'`, `'bengaluru '`, `'Bangalore'`, `'BLR'`, `'Gurgaon'`, `'gurugram'`, `'hyderabad '`, `'Hyd'`. |
| `created_at` | `str` | Datetime String | 0 (0.0000%) | Two formats: `YYYY-MM-DD HH:MM:SS` (238,025 rows) and `YYYY-MM-DDTHH:MM:SSZ` (102,224 rows) | Event timestamp | Order creation timestamp. `app` rows are naive IST (`2026-08-03 06:00:31` to `2026-11-23 04:33:26`); `legacy_pos` rows are UTC (`2026-08-03T00:30:34Z` to `2026-11-22T23:33:47Z`). |
| `source_system` | `str` | Categorical String | 0 (0.0000%) | `'app'` (238,025), `'legacy_pos'` (102,224) | System metadata | Originating system. Maps 1-to-1 with `created_at` timestamp format (IST vs. UTC). |
| `status` | `str` | Categorical String | 0 (0.0000%) | `'DELIVERED'` (321,328), `'REFUNDED'` (10,128), `'CANCELLED'` (8,793) | Event status | Raw order status. `REFUNDED` rows are separate negative-GMV ledger rows linked to `DELIVERED` orders via `-R` `order_id` suffix. |
| `gmv` | `float64` | Currency (INR) | 0 (0.0000%) | Positive: `1.00` to `4,088.40` (330,121 rows); Negative: `-3,166.67` to `-24.55` (10,128 rows) | Metric | Gross Merchandise Value. Positive for `DELIVERED` and `CANCELLED`; negative for `REFUNDED`; `1.0` for all `917` `is_test=True` rows. |
| `discount` | `float64` | Currency (INR) | 0 (0.0000%) | `0.0` (280,899 rows) to `75.0` (59,350 rows > 0; median `0.0`, mean `11.35`) | Metric | Promotional discount applied to the order (`0.0` on all `REFUNDED` rows and non-promo rows). |
| `delivery_fee` | `float64` | Currency (INR) | 0 (0.0000%) | Discrete values: `0.0` (26,806 rows), `15.0` (299,102 rows), `25.0` (14,341 rows) | Metric | Delivery fee charged to customer (`0.0` on all `10,128` `REFUNDED` rows, `703` `CANCELLED` rows, and `15,975` `DELIVERED` rows). |
| `promo_code` | `str` | Categorical String | 280,899 (82.5569%) | `'SAVE15'` (53,726), `'NIGHT15'` (5,624), `NaN` (280,899) | Nullable attribute | Promo code used. In raw data, `NaN` co-occurs 100% with `discount == 0.0`. |
| `promised_minutes` | `int64` | Integer Minutes | 0 (0.0000%) | Discrete values: `10` (307,854 rows), `15` (32,395 rows) | SLA metric | Promised delivery duration in minutes. |
| `delivered_minutes` | `float64` | Numeric Minutes | 18,921 (5.5609%) | `4.0` to `27.0` (median `9.0`, mean `9.44`) across 321,328 non-null rows | Nullable metric | Actual delivery time in minutes. Non-null on all `321,328` `DELIVERED` rows; `NaN` on all `8,793` `CANCELLED` and `10,128` `REFUNDED` rows. |
| `is_test` | `bool` | Boolean | 0 (0.0000%) | `False` (339,332), `True` (917) | QA flag | Indicates internal QA/test rows (`order_id` starting with `T`, `customer_id == 'C_TEST_QA'`, `gmv == 1.0`). |

---

## 2. `data/raw/customers.csv` (`42,000` rows × `3` columns)

Customer master dimension table.

| Column Name | Raw Pandas `dtype` | Logical Type | Missing Count (%) | Observed Values / Range / Format | Key / Relationship | Description |
|---|---|---|---:|---|---|---|
| `customer_id` | `str` | String ID | 0 (0.0%) | 42,000 unique values (`C000000`–`C041999`) | Primary Key | Unique customer identifier. Matches `experiment_assignment.csv` 1-to-1. |
| `city` | `str` | Categorical String | 0 (0.0%) | 4 clean values: `'Bengaluru'` (14,374), `'Mumbai'` (12,641), `'Gurugram'` (7,527), `'Hyderabad'` (7,458) | Dimension attribute | Customer's canonical city. |
| `signup_date` | `str` | Date String (`YYYY-MM-DD`) | 0 (0.0%) | 400 unique dates; min `2025-06-30`, max `2026-08-03` | Date attribute | Date the customer registered. |

---

## 3. `data/raw/experiment_assignment.csv` (`42,000` rows × `3` columns)

Customer-level A/B experiment assignment table for the night free-delivery experiment.

| Column Name | Raw Pandas `dtype` | Logical Type | Missing Count (%) | Observed Values / Range / Format | Key / Relationship | Description |
|---|---|---|---:|---|---|---|
| `customer_id` | `str` | String ID | 0 (0.0%) | 42,000 unique values | PK / FK → `customers.customer_id` | Unique customer identifier (100% overlap with `customers.csv`). |
| `experiment_group` | `str` | Categorical String | 0 (0.0%) | `'free_delivery'` (21,098 / 50.2333%), `'control'` (20,902 / 49.7667%) | Experiment arm | Assigned experiment variant for the night free-delivery test. |
| `assigned_at` | `str` | Date String (`YYYY-MM-DD`) | 0 (0.0%) | Single unique value: `'2026-09-28'` (all 42,000 rows) | Assignment date | Date of experiment assignment (matches night-delivery launch date). |

---

## 4. `data/raw/stores.csv` (`28` rows × `3` columns)

Dark store dimension table with night-operations eligibility.

| Column Name | Raw Pandas `dtype` | Logical Type | Missing Count (%) | Observed Values / Range / Format | Key / Relationship | Description |
|---|---|---|---:|---|---|---|
| `store_id` | `str` | String ID | 0 (0.0%) | 28 unique values (7 per city: `SBEN00`–`SBEN06`, `SMUM00`–`SMUM06`, `SGUR00`–`SGUR06`, `SHYD00`–`SHYD06`) | Primary Key | Unique store identifier. |
| `city` | `str` | Categorical String | 0 (0.0%) | 4 clean values (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`; 7 stores each) | Dimension attribute | Store's canonical city. |
| `night_enabled` | `bool` | Boolean | 0 (0.0%) | `True` (16 stores: 4 per city), `False` (12 stores: 3 per city) | Operational flag | Indicates whether the store operates during the 00:00–04:00 IST night shift and incurs the ₹2,300/night fixed store cost since launch. |

---

## 5. `data/raw/riders.csv` (`240` rows × `2` columns)

Delivery rider dimension table.

| Column Name | Raw Pandas `dtype` | Logical Type | Missing Count (%) | Observed Values / Range / Format | Key / Relationship | Description |
|---|---|---|---:|---|---|---|
| `rider_id` | `str` | String ID | 0 (0.0%) | 240 unique values (`RBEN000`–`RHYD059`) | Primary Key | Unique rider identifier. |
| `city` | `str` | Categorical String | 0 (0.0%) | 4 clean values (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`; 60 riders each) | Dimension attribute | Rider's canonical city. |

---

## 6. `data/raw/cost_rider_by_hour.csv` (`24` rows × `2` columns)

Hourly rider payout lookup table across all 24 hours of the day.

| Column Name | Raw Pandas `dtype` | Logical Type | Missing Count (%) | Observed Values / Range / Format | Key / Relationship | Description |
|---|---|---|---:|---|---|---|
| `hour` | `int64` | Integer Hour (0–23) | 0 (0.0%) | `0` through `23` (24 unique hours) | Primary Key | Hour of day in IST (0 = 00:00–00:59 IST, ..., 23 = 23:00–23:59 IST). |
| `rider_cost_per_order` | `float64` | Currency (INR) | 0 (0.0%) | `58.0` (hours 0–3), `42.0` (hours 4–5, 22–23), `34.0` (hours 6–21) | Cost parameter | Variable rider delivery cost paid per order during that hour. |

---

## 7. `data/raw/cost_sheet.json` (JSON Configuration Object)

Unit-economics parameters and formula notes.

| JSON Key | Raw Type | Value | Description |
|---|---|---|---|
| `gross_margin_on_goods` | `float` | `0.22` | Gross margin rate (22%) earned on `(GMV - discount)`. |
| `packaging_cost_per_order` | `float` | `7.0` | Fixed packaging cost per order in INR (₹7.00). |
| `night_store_cost_per_store_per_night_inr` | `float` | `2300.0` | Fixed nightly store cost in INR (₹2,300.00) per night-enabled store per night (00:00–04:00 IST) since launch. |
| `notes` | `str` | `"Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders."` | Authoritative net revenue formula and fixed night-store cost allocation definition. |
