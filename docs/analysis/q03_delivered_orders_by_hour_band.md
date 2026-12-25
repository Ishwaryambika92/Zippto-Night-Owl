# Zippto Night Owl — Phase 5, Question 3: Delivered Orders by Hour Band

> **Database:** `zippto_night_owl` (read-only `SELECT`)
> **SQL File:** `sql/analysis/03_delivered_orders_by_hour_band.sql`
> **Result File:** `outputs/sql_results/03_delivered_orders_by_hour_band.csv`
> **Post-Launch Window:** `2026-09-28 00:00:00 IST` through `2026-11-22` (`56` days / 8 weeks)
> **Column Note:** Uses `created_at_ist` (the standardized IST datetime column in `delivered_orders`; the ambiguous raw `created_at` column was dropped during Phase 3 cleaning). Cross-checked: `0` discrepancies between `HOUR(created_at_ist) BETWEEN 0 AND 3` and `is_night = 1`.

---

## 1. Business Question & Objective

- **Objective:** Analyse delivered orders by hour band since the night-delivery launch on September 28, 2026 (`00:00–03:59 IST` Night vs. `04:00–23:59 IST` Day).
- **`questions.md` Q3 wording:** *"What **share of orders** since launch are night orders (%)?"*
- **Direct Q3 Answer:** **`16.89%`** of post-launch delivered orders (`29,343` of `173,726`) were placed in the Night window (`00:00–03:59 IST`).

---

## 2. SQL Query Executed

```sql
WITH hourly_bands AS (
    SELECT
        CASE
            WHEN HOUR(created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END AS hour_band,
        gmv,
        refund_gmv,
        net_gmv
    FROM delivered_orders
    WHERE is_since_launch = 1
)
SELECT
    hour_band,
    COUNT(*) AS delivered_orders,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS share_of_orders_pct,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_gmv), 2) AS refund_gmv,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    ROUND(SUM(gmv) / COUNT(*), 2) AS gross_aov
FROM hourly_bands
GROUP BY hour_band
ORDER BY
    CASE
        WHEN hour_band = 'Night (00:00-03:59 IST)' THEN 1
        WHEN hour_band = 'Day (04:00-23:59 IST)' THEN 2
        ELSE 3
    END;
```

- Read-only `SELECT` query; zero hardcoded values; active database verified as `zippto_night_owl`.

---

## 3. Actual Result Table from MySQL

Saved directly from MySQL query execution in `outputs/sql_results/03_delivered_orders_by_hour_band.csv`:

| `hour_band` | `delivered_orders` | `share_of_orders_pct` | `gross_gmv` (₹) | `refund_gmv` (₹) | `net_gmv` (₹) | `gross_aov` (₹) |
|---|---:|---:|---:|---:|---:|---:|
| **Night (00:00-03:59 IST)** | **29,343** | **16.89%** | **13,940,154.26** | **-378,998.28** | **13,561,155.98** | **475.08** |
| **Day (04:00-23:59 IST)** | **144,383** | **83.11%** | **83,063,651.18** | **-1,503,782.75** | **81,559,868.43** | **575.30** |
| **Total (Post-launch)** | **173,726** | **100.00%** | **97,003,805.44** | **-1,882,781.03** | **95,121,024.41** | — |

---

## 4. Beginner-Friendly SQL Clause Explanations

- **`HOUR(created_at_ist)`:** Extracts just the integer hour (`0`–`23`) from each order's standardized IST timestamp (`created_at_ist`).
- **`CASE ... WHEN ... THEN ... END`:** Acts like an `if / else if` rule inside SQL. Here it labels hours `0–3` as `'Night (00:00-03:59 IST)'` and hours `4–23` as `'Day (04:00-23:59 IST)'`, deliberately avoiding a catch-all `ELSE` so any unexpected or `NULL` hour would surface instead of being hidden inside Day.
- **`GROUP BY hour_band`:** Collapses the `173,726` post-launch rows into two summary buckets — Night and Day — so `COUNT(*)` and `SUM(...)` compute one row per hour band.
- **`SUM(...)` (including window `SUM(COUNT(*)) OVER ()`):**
  - `SUM(gmv)`, `SUM(refund_gmv)`, and `SUM(net_gmv)` total rupees within each hour band.
  - `SUM(COUNT(*)) OVER ()` adds the Night count and Day count *after* grouping (`29,343 + 144,383 = 173,726`) without needing a second query, giving the denominator for `share_of_orders_pct`.
- **`ORDER BY CASE ... END`:** Alphabetical sorting would place `'Day ...'` before `'Night ...'`, so the `CASE` expression assigns sort keys `1` (Night) and `2` (Day) to display the Night band first.

---

## 5. Night vs. Day Comparison

| Metric | Night (`00:00–03:59 IST`) | Day (`04:00–23:59 IST`) | Comparison (Night vs. Day) |
|---|---:|---:|---|
| Window length | 4 hrs/day (`224` hrs total; `16.67%` of clock) | 20 hrs/day (`1,120` hrs total; `83.33%` of clock) | Night is `1/5` as many clock hours |
| **Delivered orders** | **29,343** | **144,383** | Day is **4.92×** larger; Night is **20.32%** of Day volume |
| **Order share (%)** | **16.89%** | **83.11%** | Night slightly exceeds its `16.67%` clock-time share |
| **Orders per clock hour** *(avg)* | **131.00 / hr** | **128.91 / hr** | Night runs **1.6% faster** per hour *(across only 16 night-enabled stores vs. 28 daytime stores)* |
| **Gross GMV (₹)** | ₹13,940,154.26 (`14.37%` share) | ₹83,063,651.18 (`85.63%` share) | Lower share than orders due to smaller basket size |
| **Refund GMV (₹)** | -₹378,998.28 | -₹1,503,782.75 | Both bands reflect parent-order timestamp attribution |
| **Net GMV (₹)** | ₹13,561,155.98 (`14.26%` share) | ₹81,559,868.43 (`85.74%` share) | Net GMV per order: `₹462.16` (Night) vs. `₹564.89` (Day) |
| **Gross AOV (`SUM(gmv) / COUNT(*)`)** | **₹475.08** | **₹575.30** | Night Gross AOV is **₹100.22 lower (-17.42%)** |

### Orders per Store-Hour: Fair Operational Comparison

Because only **`16`** night-enabled stores operate during the 4-hour Night window whereas all **`28`** stores operate during the 20-hour Day window, normalizing by **store-hours** gives a fairer operational volume comparison across the **`56`** post-launch days:

| Metric | Night | Day |
|---|---:|---:|
| Delivered orders | 29,343 | 144,383 |
| Stores | 16 | 28 |
| Hours per day | 4 | 20 |
| Average orders per hour | 131.00 | 128.91 |
| Average orders per store-hour | 8.19 | 4.60 |

- **Calculations verified:**
  - Night orders per hour: `29,343 / (56 × 4) = 29,343 / 224 = 131.00`
  - Night orders per store-hour: `29,343 / (56 × 4 × 16) = 29,343 / 3,584 = 8.19` (`8.1872` unrounded)
  - Day orders per hour: `144,383 / (56 × 20) = 144,383 / 1,120 = 128.91`
  - Day orders per store-hour: `144,383 / (56 × 20 × 28) = 144,383 / 31,360 = 4.60` (`4.6041` unrounded)
- **Interpretation:** On average, **Night handles approximately 78% more delivered orders per store-hour than Day** (`+77.83%` using unrounded figures: `(8.1872 - 4.6041) / 4.6041`). This is a **descriptive operational comparison of order density**, **not** proof that night delivery is more profitable or more efficient after considering costs (such as higher rider payouts, fixed night-store overhead, smaller baskets, and refund rates).

---

## 6. Reconciliation Checks (vs. Q2 Post-Launch Totals)

| Reconciliation Check | Expected (Q2 Post-Launch) | Actual (Night + Day Sum) | Delta | Status |
|---|---:|---:|---:|---|
| Hour-band categories & `NULL` check | `2` bands (`Night`, `Day`), `0` `NULL` | `2` bands, `0` `NULL` | `0` | **PASS** |
| `HOUR(created_at_ist)` vs. `is_night` flag | `0` mismatches | `0` mismatches | `0` | **PASS** |
| `delivered_orders` | `173,726` | `173,726` (`29,343 + 144,383`) | `0` | **PASS** |
| `share_of_orders_pct` | `100.00%` | `100.00%` (`16.89 + 83.11`) | `0.00%` | **PASS** |
| `gross_gmv` (₹) | `97,003,805.44` | `97,003,805.44` | `0.00` | **PASS** |
| `refund_gmv` (₹) | `-1,882,781.03` | `-1,882,781.03` | `0.00` | **PASS** |
| `net_gmv` (₹) | `95,121,024.41` | `95,121,024.41` | `0.00` | **PASS** |

---

## 7. Business Interpretation

- **Yes — the Night Owl window contributes meaningful order volume.** In just **4 hours per day** (`16.67%` of the clock) across only **`16` night-enabled stores**, the night window drives **`29,343` delivered orders (`16.89%` of total post-launch volume)** — averaging **`131.00` orders per clock hour**, slightly higher than the 20-hour daytime average (`128.91` orders/hour across all `28` stores).
- **Volume strength is tempered by smaller baskets:** Night orders represent **`16.89%`** of delivered orders, but only **`14.37%`** of Gross GMV and **`14.26%`** of Net GMV, because **Night Gross AOV (`₹475.08`) is `₹100.22` (`-17.42%`) below Day Gross AOV (`₹575.30`)**. Combined with higher fixed night-store and rider costs (`₹58` vs. `₹34–₹42`), this smaller basket size is an important factor to examine in profitability analysis (`Q6`, `Q7`).
- **Scope Clarification:** This analysis measures **completed delivered orders** (`delivered_orders`), **not** app sessions, traffic, carts started, or browse-to-order conversion rates — session/funnel telemetry does not exist in this dataset.
