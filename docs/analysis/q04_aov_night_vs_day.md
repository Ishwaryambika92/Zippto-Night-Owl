# Zippto Night Owl — Phase 5, Question 4: Average Order Value (Night vs. Day)

> **Database:** `zippto_night_owl` (read-only `SELECT`)
> **SQL File:** `sql/analysis/04_aov_night_vs_day.sql`
> **Result File:** `outputs/sql_results/04_aov_night_vs_day.csv`
> **Post-Launch Window:** `2026-09-28 00:00:00 IST` through `2026-11-22` (`56` days / 8 weeks)
> **Primary Answer:** Night AOV = **`₹475.08`** | Day AOV = **`₹575.30`** (Night is **`₹100.22` / `-17.42%` lower**)

---

## 1. Exact Competition Question & Business Objective

- **Exact wording from `data/raw/questions.md` (line 14):**
  > `4. What is the **average order value** (GMV) of night orders and of day orders since launch?`
- **Business Objective:** Compare average basket size (gross merchandise value per delivered order) between the Night Owl window (`00:00–03:59 IST`) and the Day window (`04:00–23:59 IST`) since night delivery launched on `2026-09-28 00:00 IST`, to understand how night demand translates into revenue per trip before evaluating unit economics (`Q6`, `Q7`).

---

## 2. SQL Query Executed

```sql
WITH post_launch_bands AS (
    SELECT
        CASE
            WHEN HOUR(created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END AS hour_band,
        gmv,
        discount,
        net_gmv
    FROM delivered_orders
    WHERE is_since_launch = 1
)
SELECT
    hour_band,
    COUNT(*) AS delivered_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(AVG(gmv), 2) AS aov_gmv,
    ROUND(AVG(discount), 2) AS avg_discount,
    ROUND(AVG(gmv - discount), 2) AS avg_gmv_after_discount,
    ROUND(AVG(net_gmv), 2) AS avg_net_gmv,
    ROUND(MIN(gmv), 2) AS min_gmv,
    ROUND(MAX(gmv), 2) AS max_gmv,
    ROUND(STDDEV_SAMP(gmv), 2) AS stddev_gmv
FROM post_launch_bands
GROUP BY hour_band
ORDER BY
    CASE
        WHEN hour_band = 'Night (00:00-03:59 IST)' THEN 1
        WHEN hour_band = 'Day (04:00-23:59 IST)' THEN 2
        ELSE 3
    END;
```

- Single-table query on `delivered_orders` (zero joins, zero fan-out risk, zero hardcoded values).
- Active database verified via `SELECT DATABASE()` → `zippto_night_owl`.

---

## 3. Actual Database Output

Saved directly in `outputs/sql_results/04_aov_night_vs_day.csv`:

| `hour_band` | `delivered_orders` | `gross_gmv` (₹) | **`aov_gmv` (₹)** | `avg_discount` (₹) | `avg_gmv_after_discount` (₹) | `avg_net_gmv` (₹) | `min_gmv` (₹) | `max_gmv` (₹) | `stddev_gmv` (₹) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Night (00:00-03:59 IST)** | 29,343 | 13,940,154.26 | **475.08** | 10.84 | 464.24 | 462.16 | 53.51 | 3,368.80 | 225.95 |
| **Day (04:00-23:59 IST)** | 144,383 | 83,063,651.18 | **575.30** | 11.73 | 563.57 | 564.89 | 74.60 | 3,625.27 | 272.45 |

*Overall post-launch weighted AOV (`173,726` orders, `₹97,003,805.44` Gross GMV): **`₹558.37`**.*

---

## 4. Explanation of SQL Clauses

- **`WITH post_launch_bands AS (...)` (CTE):** Filters `delivered_orders` to `is_since_launch = 1` (`2026-09-28 00:00:00 IST` onward) and labels each row `'Night (00:00-03:59 IST)'` or `'Day (04:00-23:59 IST)'` using `HOUR(created_at_ist)`.
- **`CASE ... WHEN ... THEN ... END`:** Uses explicit hour bounds (`0–3` and `4–23`) without a silent `ELSE` bucket so any unexpected or `NULL` timestamp would appear explicitly as `NULL`.
- **`AVG(gmv)`:** Calculates the arithmetic mean gross merchandise value per delivered order inside each band. Because `gmv` has `0` `NULL` values, `AVG(gmv)` equals `SUM(gmv) / COUNT(*)` exactly.
- **`AVG(discount)`, `AVG(gmv - discount)`, `AVG(net_gmv)`:** Provide secondary sensitivity context on average promotional discounts and post-refund retained value (refunds attributed to parent order timestamps inside `delivered_orders`).
- **`MIN()`, `MAX()`, `STDDEV_SAMP()`:** Summarize basket spread and dispersion so we do not rely solely on the mean.
- **`GROUP BY hour_band`:** Aggregates the `173,726` post-launch rows into exactly two groups (Night and Day).
- **`ORDER BY CASE ... END`:** Places the Night band first and the Day band second.

---

## 5. Metric Definitions & Supporting Calculations

- **Primary Metric (per `questions.md` Q4):**
  $$\text{AOV (GMV)} = \frac{\sum \text{gmv}}{\text{Count(Delivered Orders)}}$$
  - **Night:** `₹13,940,154.26 / 29,343` = **`₹475.08`**
  - **Day:** `₹83,063,651.18 / 144,383` = **`₹575.30`**
  - **Difference (Night − Day):** **`-₹100.22`** (`-₹100.2248` unrounded) = **`-17.42%`**
- **Supporting Alternative Basket Measures (Context Only — Not Primary Q4):**
  - Average GMV after discount (`AVG(gmv - discount)`): Night `₹464.24` vs. Day `₹563.57`
  - Average Net GMV after refunds (`AVG(net_gmv)`): Night `₹462.16` vs. Day `₹564.89` (difference: **`-₹102.73` / `-18.19%`**)
  - Median GMV *(computed via `ROW_NUMBER()` check)*: Night **`₹429.37`** vs. Day **`₹519.79`** (difference: **`-₹90.42` / `-17.40%`**)

---

## 6. Reconciliation & Validation Checks

### 6.1 Pre-Checks on `delivered_orders WHERE is_since_launch = 1`
| Check | Result | Status |
|---|---|---|
| Total rows vs. `COUNT(DISTINCT order_id)` | `173,726` vs. `173,726` (0 duplicates) | **PASS** |
| `NULL` values (`created_at_ist`, `order_hour_ist`, `is_night`, `is_since_launch`, `gmv`, `discount`, `net_gmv`) | `0` `NULL`s in every column | **PASS** |
| Non-positive `gmv` (`gmv <= 0`) | `0` rows | **PASS** |
| `HOUR(created_at_ist) BETWEEN 0 AND 3` vs. `is_night = 1` | `0` mismatches | **PASS** |
| Unexpected / `NULL` `hour_band` categories | `0` (exactly 2 bands returned) | **PASS** |

### 6.2 Independent Cross-Check Against Master `orders` Table (`WHERE status = 'DELIVERED' AND is_since_launch = 1`)
| Hour Band | `delivered_orders` (`AVG(gmv)`) | Master `orders` (`AVG(gmv)`) | Master `orders` (`SUM(gmv)/COUNT(*)`) | Delta | Status |
|---|---:|---:|---:|---:|---|
| Night (`00:00–03:59 IST`) | `475.08` (`29,343` rows, `13,940,154.26`) | `475.08` (`29,343` rows, `13,940,154.26`) | `475.08` | `0.00` | **EXACT MATCH** |
| Day (`04:00–23:59 IST`) | `575.30` (`144,383` rows, `83,063,651.18`) | `575.30` (`144,383` rows, `83,063,651.18`) | `575.30` | `0.00` | **EXACT MATCH** |

### 6.3 Cross-Check Against Q2 & Q3
- Sum of orders: `29,343 + 144,383 =` **`173,726`** (exact match to Q2 & Q3).
- Sum of Gross GMV: `13,940,154.26 + 83,063,651.18 =` **`97,003,805.44`** (exact match to Q2 & Q3).
- `aov_gmv` matches Q3's `gross_aov` (`475.08` and `575.30`) exactly.

---

## 7. Business Interpretation

- **Substantially smaller Night baskets:** Night orders average **`₹475.08`**, which is **`₹100.22` (`-17.42%`) lower** than Day orders (`₹575.30`). Because the **median** shows the exact same percentage drop (`₹429.37` vs. `₹519.79`, **`-17.40%`**), this is a **systematic downward shift** across the entire night basket distribution rather than a few daytime whale orders distorting the mean.
- **Pattern holds consistently across every city:** Supporting city-level checks show the gap is uniform everywhere — Hyderabad **`-₹96.93`** (`₹478.21` vs. `₹575.15`), Bengaluru **`-₹97.10`** (`₹477.32` vs. `₹574.42`), Mumbai **`-₹102.14`** (`₹472.94` vs. `₹575.08`), and Gurugram **`-₹106.10`** (`₹471.39` vs. `₹577.50`).
- **No daytime basket cannibalization observed:** Pre-launch Day AOV (`2026-08-03`–`2026-09-27`, `143,255` orders) was **`₹576.79`**, virtually unchanged from post-launch Day AOV (**`₹575.30`**).
- **Economic implication for `Q6`/`Q7`:** At a 22% gross margin on goods, a `₹100.22` smaller gross basket yields roughly **`~₹22` less goods margin per order** before factoring in higher night rider payouts (`₹58` vs. `₹34–₹42`) and fixed night-store overhead (`₹2,300`/store-night). This helps explain why high night order density per store-hour (Q3) does not automatically imply higher profitability.

---

## 8. Limitations & Assumptions

1. **Gross GMV definition:** Per `questions.md` Q4, the headline AOV uses gross `gmv` (`AVG(gmv)`), before promotional discounts and refunds. Both `avg_gmv_after_discount` and `avg_net_gmv` are reported separately for transparency.
2. **Right-skewed distributions:** Both bands are right-skewed (`mean > median` by `~₹45.71` at night and `~₹55.51` during the day), so median GMV is provided alongside the mean.
3. **No item/SKU-level data:** The dataset does not contain item counts, categories, or unit prices, so we cannot determine whether smaller night baskets come from fewer items per order (e.g., single snack/impulse purchases) or lower-priced items.
4. **Delivered orders only (includes refunded deliveries):** Follows the approved universe from Q1 (`316,981` delivered total; `173,726` since launch), excluding `cancelled_orders`.
5. **No pre-launch Night baseline:** Night delivery launched in Week 9 (`2026-09-28`), so `0` pre-launch night delivered orders exist for a before-and-after night comparison.
