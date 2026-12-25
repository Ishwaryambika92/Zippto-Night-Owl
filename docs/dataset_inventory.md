# Zippto Night Owl — Dataset Inventory (Raw Exploration)

> **Status:** Read-only exploration completed on raw files in `data/raw/`.
> **Important:** No raw files were modified, no rows were deleted, no cleaning was applied, and no assumptions were made about missing values.
> **Reproducible Exploration Script:** `scripts/explore_dataset.py` (Python 3.12.10, Pandas 3.0.6)

---

## 1. Project Context & Source Documentation (`README.md` & `questions.md`)

### From `data/raw/README.md` (Dataset v1.1 — India AI Open, Round 2, Data Analyst Build)
- **Dataset scope:** 16 weeks starting **3 August 2026** (~340k raw order rows in `orders.csv`), including promo codes, delivery fees, promised vs. delivered minutes, and refunds (`REFUNDED` rows with negative GMV).
- **Documented real-world data issues in `orders.csv`:** Duplicate rows, inconsistent city spellings, mixed UTC and IST timestamps (`source_system`), and test orders.
- **Dimension tables:** `customers.csv`, `stores.csv`, `riders.csv`.
- **Experiment table:** `experiment_assignment.csv` assigning customers to `free_delivery` or `control` for the night free-delivery experiment.
- **Cost inputs:** `cost_sheet.json` and `cost_rider_by_hour.csv`.
- **Business questions:** `questions.md` defines 12 analytical questions and core definitions (v1.1 added `README.md` and `questions.md`; data files are unchanged from v1).

### Core Business Definitions (`data/raw/questions.md`)
- **Night:** Orders placed between **00:00 and 04:00 IST**. Everything else is **day**.
- **Since launch:** Orders placed on or after **28 September 2026, 00:00 IST** (night delivery launched in week 9).
- **Cleaned analysis rules (for future phases, not yet applied):** Delivered orders only; duplicates, test orders, and city spellings fixed; timestamps standardized to IST; refunds are separate negative rows linked by `order_id`.

### The 12 Business Questions (`data/raw/questions.md`)
1. How many **delivered orders** are there after cleaning (all 16 weeks)?
2. What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities.
3. What **share of orders** since launch are night orders (%)?
4. What is the **average order value** (GMV) of night orders and of day orders since launch?
5. What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch?
6. What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?
7. Which **city** has the most negative contribution margin per night order?
8. What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more?
9. What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch?
10. How many **duplicate order rows** did you remove?
11. How many **raw rows** have timestamps stamped in UTC?
12. Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift?

---

## 2. File Inventory (`data/raw/`)

All 9 files discovered in `data/raw/`:

| # | File Name | Format | Extension | Size (Bytes) | Size (MB) | Rows | Columns | Role |
|---|---|---|---|---:|---:|---:|---:|---|
| 1 | `orders.csv` | CSV | `.csv` | 36,922,116 | 35.2117 | 340,249 | 15 | Fact table: raw order, cancellation, and refund events |
| 2 | `experiment_assignment.csv` | CSV | `.csv` | 1,260,629 | 1.2022 | 42,000 | 3 | Customer experiment group assignments |
| 3 | `customers.csv` | CSV | `.csv` | 1,172,579 | 1.1183 | 42,000 | 3 | Customer dimension table |
| 4 | `riders.csv` | CSV | `.csv` | 4,094 | 0.0039 | 240 | 2 | Rider dimension table |
| 5 | `stores.csv` | CSV | `.csv` | 628 | 0.0006 | 28 | 3 | Store dimension table (includes `night_enabled`) |
| 6 | `cost_rider_by_hour.csv` | CSV | `.csv` | 208 | 0.0002 | 24 | 2 | Hourly rider cost lookup (hours 0–23) |
| 7 | `cost_sheet.json` | JSON | `.json` | 324 | 0.0003 | — | — | Margin, packaging, and night store cost parameters |
| 8 | `questions.md` | Markdown | `.md` | 1,811 | 0.0017 | — | — | Business definitions and 12 target questions |
| 9 | `README.md` | Markdown | `.md` | 810 | 0.0008 | — | — | Dataset v1.1 overview |

---

## 3. CSV Schemas, Data Types, Missing Values & First 5 Rows

### 3.1 `orders.csv` (`340,249` rows × `15` columns)

| Column | Pandas `dtype` | Missing Count | Missing % | Non-Null Count | Unique Non-Null |
|---|---|---:|---:|---:|---:|
| `order_id` | `str` | 0 | 0.0000% | 340,249 | 336,547 |
| `customer_id` | `str` | 0 | 0.0000% | 340,249 | 40,403 |
| `store_id` | `str` | 0 | 0.0000% | 340,249 | 28 |
| `rider_id` | `str` | 0 | 0.0000% | 340,249 | 240 |
| `city` | `str` | 0 | 0.0000% | 340,249 | 13 |
| `created_at` | `str` | 0 | 0.0000% | 340,249 | 333,070 |
| `source_system` | `str` | 0 | 0.0000% | 340,249 | 2 |
| `status` | `str` | 0 | 0.0000% | 340,249 | 3 |
| `gmv` | `float64` | 0 | 0.0000% | 340,249 | 105,242 |
| `discount` | `float64` | 0 | 0.0000% | 340,249 | 5,120 |
| `delivery_fee` | `float64` | 0 | 0.0000% | 340,249 | 3 |
| `promo_code` | `str` | 280,899 | 82.5569% | 59,350 | 2 |
| `promised_minutes` | `int64` | 0 | 0.0000% | 340,249 | 2 |
| `delivered_minutes` | `float64` | 18,921 | 5.5609% | 321,328 | 24 |
| `is_test` | `bool` | 0 | 0.0000% | 340,249 | 2 |

**First 5 rows (`orders.csv`):**

| idx | order_id | customer_id | store_id | rider_id | city | created_at | source_system | status | gmv | discount | delivery_fee | promo_code | promised_minutes | delivered_minutes | is_test |
|---:|---|---|---|---|---|---|---|---|---:|---:|---:|---|---:|---:|---|
| 0 | `O0070731` | `C035633` | `SGUR06` | `RGUR039` | `Gurugram` | `2026-08-24T13:17:47Z` | `legacy_pos` | `DELIVERED` | 675.72 | 0.0 | 15.0 | `NaN` | 10 | 13.0 | `False` |
| 1 | `O0281663` | `C000552` | `SMUM04` | `RMUM037` | `mumbai` | `2026-11-10 18:02:19` | `app` | `DELIVERED` | 491.49 | 0.0 | 15.0 | `NaN` | 10 | 9.0 | `False` |
| 2 | `O0129039` | `C001505` | `SBEN04` | `RBEN045` | `Bengaluru` | `2026-09-22 07:25:16` | `app` | `DELIVERED` | 953.03 | 0.0 | 15.0 | `NaN` | 10 | 10.0 | `False` |
| 3 | `O0012332` | `C028320` | `SBEN02` | `RBEN015` | `bengaluru ` | `2026-08-04 12:01:43` | `app` | `DELIVERED` | 881.92 | 0.0 | 15.0 | `NaN` | 10 | 9.0 | `False` |
| 4 | `O0007271` | `C016718` | `SBEN04` | `RBEN038` | `Bengaluru` | `2026-08-09 14:55:58` | `app` | `DELIVERED` | 668.43 | 0.0 | 15.0 | `NaN` | 10 | 7.0 | `False` |

---

### 3.2 `customers.csv` (`42,000` rows × `3` columns)

| Column | Pandas `dtype` | Missing Count | Missing % | Non-Null Count | Unique Non-Null |
|---|---|---:|---:|---:|---:|
| `customer_id` | `str` | 0 | 0.0% | 42,000 | 42,000 |
| `city` | `str` | 0 | 0.0% | 42,000 | 4 |
| `signup_date` | `str` | 0 | 0.0% | 42,000 | 400 |

**First 5 rows (`customers.csv`):**

| idx | customer_id | city | signup_date |
|---:|---|---|---|
| 0 | `C000000` | `Bengaluru` | `2026-04-28` |
| 1 | `C000001` | `Mumbai` | `2026-02-14` |
| 2 | `C000002` | `Mumbai` | `2026-07-30` |
| 3 | `C000003` | `Mumbai` | `2026-06-20` |
| 4 | `C000004` | `Mumbai` | `2025-09-30` |

---

### 3.3 `experiment_assignment.csv` (`42,000` rows × `3` columns)

| Column | Pandas `dtype` | Missing Count | Missing % | Non-Null Count | Unique Non-Null |
|---|---|---:|---:|---:|---:|
| `customer_id` | `str` | 0 | 0.0% | 42,000 | 42,000 |
| `experiment_group` | `str` | 0 | 0.0% | 42,000 | 2 |
| `assigned_at` | `str` | 0 | 0.0% | 42,000 | 1 |

**First 5 rows (`experiment_assignment.csv`):**

| idx | customer_id | experiment_group | assigned_at |
|---:|---|---|---|
| 0 | `C000000` | `control` | `2026-09-28` |
| 1 | `C000001` | `free_delivery` | `2026-09-28` |
| 2 | `C000002` | `free_delivery` | `2026-09-28` |
| 3 | `C000003` | `free_delivery` | `2026-09-28` |
| 4 | `C000004` | `control` | `2026-09-28` |

---

### 3.4 `riders.csv` (`240` rows × `2` columns)

| Column | Pandas `dtype` | Missing Count | Missing % | Non-Null Count | Unique Non-Null |
|---|---|---:|---:|---:|---:|
| `rider_id` | `str` | 0 | 0.0% | 240 | 240 |
| `city` | `str` | 0 | 0.0% | 240 | 4 |

**First 5 rows (`riders.csv`):**

| idx | rider_id | city |
|---:|---|---|
| 0 | `RBEN000` | `Bengaluru` |
| 1 | `RBEN001` | `Bengaluru` |
| 2 | `RBEN002` | `Bengaluru` |
| 3 | `RBEN003` | `Bengaluru` |
| 4 | `RBEN004` | `Bengaluru` |

---

### 3.5 `stores.csv` (`28` rows × `3` columns)

| Column | Pandas `dtype` | Missing Count | Missing % | Non-Null Count | Unique Non-Null |
|---|---|---:|---:|---:|---:|
| `store_id` | `str` | 0 | 0.0% | 28 | 28 |
| `city` | `str` | 0 | 0.0% | 28 | 4 |
| `night_enabled` | `bool` | 0 | 0.0% | 28 | 2 |

**First 5 rows (`stores.csv`):**

| idx | store_id | city | night_enabled |
|---:|---|---|---|
| 0 | `SBEN00` | `Bengaluru` | `True` |
| 1 | `SBEN01` | `Bengaluru` | `True` |
| 2 | `SBEN02` | `Bengaluru` | `True` |
| 3 | `SBEN03` | `Bengaluru` | `True` |
| 4 | `SBEN04` | `Bengaluru` | `False` |

*(Across all 28 rows: each of the 4 cities has 7 stores — 4 with `night_enabled=True` and 3 with `night_enabled=False`, totaling 16 night-enabled stores and 12 day-only stores.)*

---

### 3.6 `cost_rider_by_hour.csv` (`24` rows × `2` columns)

| Column | Pandas `dtype` | Missing Count | Missing % | Non-Null Count | Unique Non-Null |
|---|---|---:|---:|---:|---:|
| `hour` | `int64` | 0 | 0.0% | 24 | 24 |
| `rider_cost_per_order` | `float64` | 0 | 0.0% | 24 | 3 |

**First 5 rows (`cost_rider_by_hour.csv`):**

| idx | hour | rider_cost_per_order |
|---:|---:|---:|
| 0 | 0 | 58.0 |
| 1 | 1 | 58.0 |
| 2 | 2 | 58.0 |
| 3 | 3 | 58.0 |
| 4 | 4 | 42.0 |

---

## 4. Detailed Findings from Exploratory Checks (Tasks 8–14)

### 4.1 Duplicate Order IDs & Refund Linking (`orders.csv` — Task 8)
- **Total rows:** `340,249`
- **Unique `order_id` values:** `336,547`
- **Extra rows (`total - nunique`):** `3,702`
- **Repeated `order_id` count:** `3,702` unique `order_id`s appear **2 times** each (`7,404` total rows involved; none appear 3+ times).
- **Status breakdown of the `3,702` repeated `order_id`s:**
  - `DELIVERED + DELIVERED`: `3,477` unique `order_id`s
  - `REFUNDED + REFUNDED`: `123` unique `order_id`s
  - `CANCELLED + CANCELLED`: `102` unique `order_id`s
- **Exact vs. partial duplicates:**
  - **Exact full-row duplicates** (all 15 columns identical): `1,133` extra rows (`2,266` rows involved).
  - **Partial duplicates** (same `order_id` and `status`, but differing in other columns): `2,569` pairs (`5,138` rows involved). Across all `3,702` repeated `order_id` pairs, the only columns that ever differ are `city` (in `1,794` pairs), `created_at` (in `1,547` pairs), and `source_system` (in `1,547` pairs). Example (`O0043043`): one row is `app` (`2026-08-21 16:59:37`, IST) and the second is `legacy_pos` (`2026-08-21T11:29:37Z`, UTC — representing the same instant).
  - Note: `17` of the duplicate `order_id`s belong to `is_test == True` rows (`T...`).
- **Refund `order_id` convention:**
  - All `10,128` `REFUNDED` rows have `order_id` ending in `-R` (e.g., `O0306630-R`). Zero `DELIVERED` or `CANCELLED` rows end in `-R`.
  - Removing the `-R` suffix matches `10,128 / 10,128` `REFUNDED` rows back to an existing `DELIVERED` `order_id`.

### 4.2 Unique City Names Across Tables (Task 9)
- **`customers.csv`, `riders.csv`, `stores.csv`:** Clean canonical set of 4 cities:
  - `customers.csv`: `'Bengaluru'` (14,374), `'Mumbai'` (12,641), `'Gurugram'` (7,527), `'Hyderabad'` (7,458).
  - `riders.csv`: `'Bengaluru'` (60), `'Mumbai'` (60), `'Gurugram'` (60), `'Hyderabad'` (60).
  - `stores.csv`: `'Bengaluru'` (7), `'Mumbai'` (7), `'Gurugram'` (7), `'Hyderabad'` (7).
- **`orders.csv`:** Contains **13 unique raw strings** due to casing differences, trailing spaces, and city aliases:

| Raw `city` Value (`repr`) | Row Count | Notes Observed |
|---|---:|---|
| `'Bengaluru'` | 80,300 | Canonical spelling |
| `'Mumbai'` | 72,839 | Canonical spelling |
| `'Gurugram'` | 42,640 | Canonical spelling |
| `'Hyderabad'` | 42,111 | Canonical spelling |
| `'Bombay'` | 15,687 | Alias for Mumbai |
| `'mumbai'` | 15,577 | Lowercase |
| `'bengaluru '` | 11,624 | Lowercase + trailing space |
| `'Bangalore'` | 11,578 | Alias for Bengaluru |
| `'BLR'` | 11,501 | Abbreviation for Bengaluru |
| `'Gurgaon'` | 9,228 | Alias for Gurugram |
| `'gurugram'` | 9,088 | Lowercase |
| `'hyderabad '` | 9,041 | Lowercase + trailing space |
| `'Hyd'` | 9,035 | Abbreviation for Hyderabad |

### 4.3 Timestamp & Date Formats (`orders.csv` & Dimension Tables — Task 10)
- `orders.csv` `created_at` has **2 exact string formats** (0 unparseable rows), aligning 100% with `source_system`:
  - `YYYY-MM-DD HH:MM:SS` (space-separated, timezone-naive): **`238,025`** rows — 100% `source_system == 'app'`. Observed range: `2026-08-03 06:00:31` to `2026-11-23 04:33:26` (IST).
  - `YYYY-MM-DDTHH:MM:SSZ` (ISO-8601 UTC with `T` and `Z`): **`102,224`** rows — 100% `source_system == 'legacy_pos'`. Observed range: `2026-08-03 00:30:34+00:00` to `2026-11-22 23:33:47+00:00` (which corresponds to `2026-08-03 06:00:34 IST` to `2026-11-23 05:03:47 IST`).
- `customers.csv` `signup_date`: all `42,000` rows use `YYYY-MM-DD` (`2025-06-30` to `2026-08-03`).
- `experiment_assignment.csv` `assigned_at`: all `42,000` rows use `YYYY-MM-DD` and equal `'2026-09-28'`.

### 4.4 Positive & Negative GMV Records (`orders.csv` — Task 11)
- **Positive (`gmv > 0`):** `330,121` rows (`DELIVERED` = `321,328`, `CANCELLED` = `8,793`).
  - Min: `1.00`, Median: `510.10`, Mean: `564.96`, Max: `4,088.40`, Sum: `186,503,838.40`.
- **Negative (`gmv < 0`):** `10,128` rows (100% `REFUNDED`).
  - Min: `-3,166.67`, Median: `-286.39`, Mean: `-337.16`, Max: `-24.55`, Sum: `-3,414,789.14`.
- **Zero (`gmv == 0`) or Missing (`NaN`):** `0` rows.

### 4.5 Order Status Counts, Test Orders & Missingness Observations (Task 12)

| `status` | Row Count | % of Rows | `is_test = False` | `is_test = True` | `delivered_minutes` Missing? |
|---|---:|---:|---:|---:|---|
| `DELIVERED` | 321,328 | 94.4391% | 320,442 | 886 | 0 missing (321,328 non-null) |
| `REFUNDED` | 10,128 | 2.9766% | 10,128 | 0 | 10,128 missing (all NaN) |
| `CANCELLED` | 8,793 | 2.5843% | 8,762 | 31 | 8,793 missing (all NaN) |
| **Total** | **340,249** | **100.0000%** | **339,332** | **917** | **18,921 missing (5.5609%)** |

- **Test rows (`is_test == True`):** `917` rows total. All `917` have `order_id` starting with `'T'` (non-test rows all start with `'O'`), `customer_id == 'C_TEST_QA'`, and `gmv == 1.0`.
- **Missing values observed (recorded as facts without assumptions):**
  - `promo_code`: `280,899` missing (`82.5569%`); `59,350` non-null (`SAVE15`: `53,726`, `NIGHT15`: `5,624`). Observed co-occurrence: `promo_code.isna()` matches `discount == 0.0` in all `340,249` rows.
  - `delivered_minutes`: `18,921` missing (`5.5609%`). Observed co-occurrence: missing exclusively on `CANCELLED` (`8,793`) + `REFUNDED` (`10,128`) rows.

### 4.6 Experiment Assignment & Referential Coverage (`experiment_assignment.csv` — Task 13)
- **Groups:**
  - `free_delivery`: `21,098` customers (`50.2333%`)
  - `control`: `20,902` customers (`49.7667%`)
- **Total unique `customer_id`:** `42,000` (1-to-1 match with `customers.csv` — 0 extra, 0 missing).
- **Order table foreign-key coverage:**
  - `store_id`: `0` unmatched against `stores.csv` (all 28 stores appear).
  - `rider_id`: `0` unmatched against `riders.csv` (all 240 riders appear).
  - `customer_id`: `40,403` distinct IDs in `orders.csv`; `1` unmatched ID (`'C_TEST_QA'`, appearing on the `917` `is_test == True` rows).

### 4.7 Cost Sheet & Rider Cost Assumptions (`cost_sheet.json` & `cost_rider_by_hour.csv` — Task 14)

**Raw `cost_sheet.json` contents:**
```json
{
 "gross_margin_on_goods": 0.22,
 "packaging_cost_per_order": 7.0,
 "night_store_cost_per_store_per_night_inr": 2300.0,
 "notes": "Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders."
}
```

**Explanation of every cost assumption:**
1. **`gross_margin_on_goods` (`0.22`):** Zippto retains a 22% gross margin on discounted merchandise value (`0.22 * (GMV - discount)`).
2. **Net revenue formula (`notes`):** `Net Revenue = 0.22 * (GMV - discount) + delivery_fee`. Delivery fee collected from the customer is added directly to net revenue alongside the 22% goods margin.
3. **`packaging_cost_per_order` (`7.0`):** Each order incurs a fixed ₹7.00 INR packaging cost.
4. **`night_store_cost_per_store_per_night_inr` (`2300.0`):** Each store with `night_enabled == True` (`16` stores total across the 4 cities) incurs a fixed ₹2,300.00 INR per night (00:00–04:00 IST) starting from the night-delivery launch (`2026-09-28 00:00 IST`). Per `notes` and `questions.md` Q6, this fixed nightly store cost applies to **every night since launch** for all night-enabled stores (even store-nights with zero orders) and is spread across that store-night's orders when expressed per order.
5. **Hourly Rider Cost (`cost_rider_by_hour.csv`):** Rider payout per order depends on the IST hour (`0`–`23`):
   - **Hours `0, 1, 2, 3` (00:00–03:59 IST Night Owl window):** ₹58.00 per order
   - **Hours `4, 5, 22, 23` (early morning / late evening):** ₹42.00 per order
   - **Hours `6`–`21` (06:00–21:59 IST daytime):** ₹34.00 per order
