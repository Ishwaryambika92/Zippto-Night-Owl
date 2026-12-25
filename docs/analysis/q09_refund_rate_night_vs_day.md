# Zippto Night Owl — Phase 5, Question 9: Refund Rate (Night vs. Day)

> **Database:** `zippto_night_owl` (read-only `SELECT`)
> **SQL File:** `sql/analysis/09_refund_rate_night_vs_day.sql`
> **Result File:** `outputs/sql_results/09_refund_rate_night_vs_day.csv`
> **Post-Launch Window:** `2026-09-28 00:00:00 IST` through `2026-11-22` (`56` days / 8 weeks)
> **Primary Answer (Refund Rate by GMV):** Night = **`2.72%`** | Day = **`1.81%`** (Night is **`+0.91 percentage points` higher**, ~**50% higher** relatively)

---

## 1. Exact Competition Question & Approved Definition

- **Exact wording from `data/raw/questions.md` (line 19):**
  > `9. What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch?`
- **Approved Primary Definition (`Refund Rate by GMV`):**
  $$\text{Refund Rate by GMV (\%)} = \frac{\text{ABS(Total Refund GMV)}}{\text{Total Parent Order GMV}} \times 100$$
- **Additional Secondary Metric (Clearly Separated from Primary):**
  $$\text{Refunded Order Share (\%)} = \frac{\text{Count(Parent Orders With a Refund)}}{\text{Count(Parent Delivered Orders)}} \times 100$$
- **Attribution Rules:**
  - Uses `delivered_orders d LEFT JOIN refunds r ON r.parent_order_id = d.order_id` (`refunds.parent_order_id` is `UNIQUE`, guaranteeing zero fan-out and never counting refund rows as new delivered orders).
  - Restricts to post-launch parent orders (`d.is_since_launch = 1`).
  - Attributes every refund strictly to the **parent order's `created_at_ist`** (`00:00–03:59 IST` = Night, `04:00–23:59 IST` = Day), **not** the refund row's own event timestamp (`+6.00h` lag).

---

## 2. SQL Query Executed

```sql
WITH band_summary AS (
    SELECT
        CASE
            WHEN HOUR(d.created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(d.created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END AS hour_band,
        COUNT(*) AS parent_delivered_orders,
        SUM(CASE WHEN r.order_id IS NOT NULL THEN 1 ELSE 0 END) AS refunded_orders,
        100.0 * SUM(CASE WHEN r.order_id IS NOT NULL THEN 1 ELSE 0 END) / COUNT(*) AS refunded_order_pct_raw,
        SUM(d.gmv) AS parent_order_gmv,
        SUM(COALESCE(ABS(r.gmv), 0.00)) AS abs_refund_gmv,
        100.0 * SUM(COALESCE(ABS(r.gmv), 0.00)) / SUM(d.gmv) AS refund_rate_gmv_pct_raw
    FROM delivered_orders d
    LEFT JOIN refunds r
      ON r.parent_order_id = d.order_id
    WHERE d.is_since_launch = 1
    GROUP BY
        CASE
            WHEN HOUR(d.created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(d.created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END
),
pp_diff AS (
    SELECT
        MAX(CASE WHEN hour_band = 'Night (00:00-03:59 IST)' THEN refund_rate_gmv_pct_raw END)
        - MAX(CASE WHEN hour_band = 'Day (04:00-23:59 IST)' THEN refund_rate_gmv_pct_raw END) AS night_minus_day_gmv_pp_raw,
        MAX(CASE WHEN hour_band = 'Night (00:00-03:59 IST)' THEN refunded_order_pct_raw END)
        - MAX(CASE WHEN hour_band = 'Day (04:00-23:59 IST)' THEN refunded_order_pct_raw END) AS night_minus_day_order_pp_raw
    FROM band_summary
)
SELECT
    b.hour_band,
    b.parent_delivered_orders,
    b.refunded_orders,
    ROUND(b.refunded_order_pct_raw, 2) AS refunded_order_pct,
    ROUND(b.parent_order_gmv, 2) AS parent_order_gmv,
    ROUND(b.abs_refund_gmv, 2) AS abs_refund_gmv,
    ROUND(b.refund_rate_gmv_pct_raw, 2) AS refund_rate_gmv_pct,
    ROUND(p.night_minus_day_gmv_pp_raw, 2) AS night_minus_day_gmv_pp,
    ROUND(p.night_minus_day_order_pp_raw, 2) AS night_minus_day_order_pp
FROM band_summary b
CROSS JOIN pp_diff p
ORDER BY
    CASE
        WHEN b.hour_band = 'Night (00:00-03:59 IST)' THEN 1
        WHEN b.hour_band = 'Day (04:00-23:59 IST)' THEN 2
        ELSE 3
    END;
```

---

## 3. Actual Results (`09_refund_rate_night_vs_day.csv`)

| `hour_band` | `parent_delivered_orders` | `refunded_orders` *(secondary)* | `refunded_order_pct` *(secondary)* | `parent_order_gmv` (₹) | `abs_refund_gmv` (₹) | **`refund_rate_gmv_pct` (PRIMARY)** | `night_minus_day_gmv_pp` | `night_minus_day_order_pp` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Night (00:00-03:59 IST)** | 29,343 | 1,357 | 4.62% | 13,940,154.26 | 378,998.28 | **`2.72%`** | **+0.91 pp** | +1.63 pp |
| **Day (04:00-23:59 IST)** | 144,383 | 4,320 | 2.99% | 83,063,651.18 | 1,503,782.75 | **`1.81%`** | **+0.91 pp** | +1.63 pp |

- **Unrounded Primary Rates:** Night = `2.7188%` (`378,998.28 / 13,940,154.26`), Day = `1.8104%` (`1,503,782.75 / 83,063,651.18`), Difference = **`+0.9084 pp`** (**`+0.91 pp`**; **1.50×** Day rate).
- **Unrounded Secondary Rates:** Night = `4.6246%` (`1,357 / 29,343`), Day = `2.9920%` (`4,320 / 144,383`), Difference = **`+1.6326 pp`** (**`+1.63 pp`**).
- **Combined Post-Launch Total:** `5,677 / 173,726` orders (**`3.27%`**); `₹1,882,781.03 / ₹97,003,805.44` (**`1.94%`**).

---

## 4. City-Level Refund Rate Breakdown (Supporting Read-Only Query)

| City | Night Orders | Night Refunded | Night Order % | Night Parent GMV (₹) | Night Refund GMV (₹) | **Night Refund Rate (GMV)** | Day Refund Rate (GMV) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Mumbai** | 8,973 | 440 | 4.90% | 4,243,680.65 | 119,528.61 | **2.82%** | 1.83% |
| **Bengaluru** | 10,070 | 466 | 4.63% | 4,806,626.25 | 133,805.16 | **2.78%** | 1.83% |
| **Gurugram** | 5,239 | 241 | 4.60% | 2,469,618.56 | 67,463.41 | **2.73%** | 1.79% |
| **Hyderabad** | 5,061 | 210 | 4.15% | 2,420,228.80 | 58,201.10 | **2.40%** | 1.76% |

*(Every city shows a higher Night refund rate than Day, with Hyderabad lowest in both bands and Mumbai/Bengaluru highest.)*

---

## 5. Validation & Reconciliation Checks (All Passed)

| Check | Expected | Actual | Status |
|---|---|---|---|
| Active database | `zippto_night_owl` | `zippto_night_owl` | **PASS** |
| Parent orders match Q2–Q8 (`29,343 + 144,383`) | `173,726` | `173,726` (`0` duplicates, `0` `NULL` money) | **PASS** |
| `refund_abs_gmv > parent_gmv` exceptions | `0` | **`0`** across all `5,677` post-launch refunds | **PASS** |
| `ABS(refund_gmv) <> refund_abs_gmv` | `0` | `0` | **PASS** |
| `HOUR(created_at_ist)` vs. `is_night` mismatch | `0` | `0` | **PASS** |
| Independent check vs. `delivered_orders` (no join) | Night `1,357` / `378,998.28`; Day `4,320` / `1,503,782.75` | Exact match (`0.00` delta) | **PASS** |
| Reconciliation vs. `data/cleaned/orders_refunded.csv` | Post-launch `5,677` rows / `₹1,882,781.03` (`1,357` / `378,998.28` Night; `4,320` / `1,503,782.75` Day) | Exact match (`0.00` delta) | **PASS** |
| Why parent timestamp attribution is mandatory (`+6h` lag) | — | Misclassification avoided: **`1,459`** post-launch Day orders logged at Night, **`1,357`** Night orders logged at Day, **`33`** pre-launch orders logged post-launch | **VERIFIED** |

---

## 6. Business Interpretation

- **Night orders have a ~50% higher refund rate by GMV (`2.72%` vs. `1.81%`, `+0.91 pp`).**
- **Driven by *frequency*, NOT *severity*:** When an order is refunded, the average share of the parent order refunded is almost identical between Night (**`59.25%`**, `₹279.29` avg; `15` full refunds) and Day (**`60.33%`**, `₹348.10` avg; `21` full refunds). The higher GMV refund rate at Night comes directly from **`4.62%`** of night orders triggering a refund vs. **`2.99%`** during the day (**`1.55×`** more frequent).
- **Consistent across all four cities:** Mumbai (`2.82%`), Bengaluru (`2.78%`), and Gurugram (`2.73%`) all sit ~`+0.94–0.99 pp` above their daytime baselines, while Hyderabad (`2.40%`) sits `+0.64 pp` above its daytime baseline (`1.76%`).
- **Daytime baseline stable post-launch:** Pre-launch Day refund rate (`143,255` orders, `2026-08-03`–`2026-09-27`) was **`1.81%`** (`1.8054%`; `3.02%` of orders), unchanged post-launch (`1.8104%`).
- **Margin connection (Q6):** Under Primary Formula 1, refund GMV reduces net revenue by `22%` (`₹378,998.28 × 0.22 = ₹83,379.62` lost night margin, or `₹2.84 / night order`); under Sensitivity Formula 2 (100% absorption), Night refunds cost `₹12.92 / night order`. Reducing night refund frequency toward the daytime rate (`2.99%` / `1.81%`) is a direct quality and margin lever.
