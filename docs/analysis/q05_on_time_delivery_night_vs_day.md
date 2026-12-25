# Zippto Night Owl — Phase 5, Question 5: On-Time Delivery % (Night vs. Day)

> **Database:** `zippto_night_owl` (read-only `SELECT`)
> **SQL File:** `sql/analysis/05_on_time_delivery_night_vs_day.sql`
> **Result File:** `outputs/sql_results/05_on_time_delivery_night_vs_day.csv`
> **Post-Launch Window:** `2026-09-28 00:00:00 IST` through `2026-11-22` (`56` days / 8 weeks)
> **Primary Answer:** Night on-time % = **`80.31%`** | Day on-time % = **`66.58%`** (Night is **`+13.73 percentage points` higher**)

---

## 1. Exact Competition Question & Metric Definition

- **Exact wording from `data/raw/questions.md` (line 15):**
  > `5. What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch?`
- **Approved Metric Definitions:**
  - **Universe:** All cleaned post-launch delivered orders (`delivered_orders WHERE is_since_launch = 1`, `created_at_ist >= '2026-09-28 00:00:00 IST'`), **including** orders subsequently refunded (`5,677` refunded deliveries).
  - **Hour bands:** Night = `HOUR(created_at_ist) BETWEEN 0 AND 3` (`00:00–03:59 IST`); Day = `HOUR(created_at_ist) BETWEEN 4 AND 23` (`04:00–23:59 IST`).
  - **On-time rule (inclusive SLA):** `delivered_minutes <= promised_minutes`.
  - **Late rule:** `delivered_minutes > promised_minutes`.
  - **On-time %:** `100.0 * on_time_orders / delivered_orders`.
  - **Percentage-point difference:** `night_on_time_pct - day_on_time_pct` (computed from unrounded rates).

---

## 2. SQL Query Executed

```sql
WITH band_summary AS (
    SELECT
        CASE
            WHEN HOUR(created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END AS hour_band,
        COUNT(*) AS delivered_orders,
        SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) AS on_time_orders,
        SUM(CASE WHEN delivered_minutes > promised_minutes THEN 1 ELSE 0 END) AS late_orders,
        100.0 * SUM(CASE WHEN delivered_minutes <= promised_minutes THEN 1 ELSE 0 END) / COUNT(*) AS on_time_pct_raw,
        100.0 * SUM(CASE WHEN delivered_minutes > promised_minutes THEN 1 ELSE 0 END) / COUNT(*) AS late_pct_raw,
        AVG(promised_minutes) AS avg_promised_minutes,
        AVG(delivered_minutes) AS avg_delivered_minutes
    FROM delivered_orders
    WHERE is_since_launch = 1
    GROUP BY
        CASE
            WHEN HOUR(created_at_ist) BETWEEN 0 AND 3 THEN 'Night (00:00-03:59 IST)'
            WHEN HOUR(created_at_ist) BETWEEN 4 AND 23 THEN 'Day (04:00-23:59 IST)'
        END
),
pp_diff AS (
    SELECT
        MAX(CASE WHEN hour_band = 'Night (00:00-03:59 IST)' THEN on_time_pct_raw END)
        - MAX(CASE WHEN hour_band = 'Day (04:00-23:59 IST)' THEN on_time_pct_raw END) AS night_minus_day_pp_raw
    FROM band_summary
)
SELECT
    b.hour_band,
    b.delivered_orders,
    b.on_time_orders,
    b.late_orders,
    ROUND(b.on_time_pct_raw, 2) AS on_time_pct,
    ROUND(b.late_pct_raw, 2) AS late_pct,
    ROUND(p.night_minus_day_pp_raw, 2) AS night_minus_day_pp,
    ROUND(b.avg_promised_minutes, 2) AS avg_promised_minutes,
    ROUND(b.avg_delivered_minutes, 2) AS avg_delivered_minutes
FROM band_summary b
CROSS JOIN pp_diff p
ORDER BY
    CASE
        WHEN b.hour_band = 'Night (00:00-03:59 IST)' THEN 1
        WHEN b.hour_band = 'Day (04:00-23:59 IST)' THEN 2
        ELSE 3
    END;
```

**SQL Logic Walkthrough:**
- **`band_summary` CTE:** Filters to post-launch delivered orders, classifies hours via `HOUR(created_at_ist)` and `CASE`, and uses conditional `SUM(CASE WHEN ... THEN 1 ELSE 0 END)` to count both on-time and late orders inside each band in a single table scan.
- **`pp_diff` CTE:** Extracts the unrounded Night and Day percentages into one row using `MAX(CASE ...)` and subtracts them (`Night − Day`) without hardcoding any number.
- **`CROSS JOIN`:** Attaches the single-row percentage-point difference onto both output rows (1-row cross-join causes zero fan-out).
- **`ORDER BY CASE ... END`:** Places Night before Day.

---

## 3. Actual Results

Saved directly in `outputs/sql_results/05_on_time_delivery_night_vs_day.csv`:

| `hour_band` | `delivered_orders` | `on_time_orders` | `late_orders` | **`on_time_pct`** | `late_pct` | `night_minus_day_pp` | `avg_promised_minutes` | `avg_delivered_minutes` |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Night (00:00-03:59 IST)** | 29,343 | 23,566 | 5,777 | **80.31%** | 19.69% | **+13.73 pp** | 15.00 | 12.51 |
| **Day (04:00-23:59 IST)** | 144,383 | 96,136 | 48,247 | **66.58%** | 33.42% | **+13.73 pp** | 10.00 | 9.12 |

- **Unrounded percentages:** Night = `80.3122%`, Day = `66.5840%`, Difference = **`+13.7282 pp`** (rounds to **`+13.73 pp`**).
- **Overall post-launch combined on-time % (`119,702 / 173,726`):** **`68.90%`**.

### City-Level Breakdown (Supporting Read-Only Query)

| City | Night Orders | Night On-Time | Night On-Time % | Day Orders | Day On-Time | Day On-Time % | Night − Day (pp)* |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Gurugram** | 5,239 | 4,187 | 79.92% | 25,770 | 17,061 | 66.20% | +13.71 pp |
| **Hyderabad** | 5,061 | 4,053 | 80.08% | 25,581 | 17,091 | 66.81% | +13.27 pp |
| **Bengaluru** | 10,070 | 8,082 | 80.26% | 48,679 | 32,350 | 66.46% | +13.80 pp |
| **Mumbai** | 8,973 | 7,244 | 80.73% | 44,353 | 29,634 | 66.81% | +13.92 pp |

*\*Computed from unrounded city rates (e.g., Gurugram: `79.9198% - 66.2049% = +13.7149 pp`, rounded to `+13.71 pp`).*

---

## 4. Validation & Reconciliation Checks (All Passed)

| Check | Expected | Actual | Status |
|---|---|---|---|
| Active database | `zippto_night_owl` | `zippto_night_owl` | **PASS** |
| Row uniqueness (`COUNT(*)` vs `COUNT(DISTINCT order_id)`) | `173,726` / `173,726` | `173,726` / `173,726` | **PASS** |
| `NULL`s (`delivered_minutes`, `promised_minutes`, `is_on_time`) | `0` | `0` | **PASS** |
| Non-positive delivery / promised minutes (`<= 0`) | `0` | `0` (`delivered`: `4–27` min; `promised`: `10–15` min) | **PASS** |
| `(delivered_minutes <= promised_minutes)` vs. `is_on_time` flag | `0` mismatches | `0` mismatches | **PASS** |
| `HOUR(created_at_ist) BETWEEN 0 AND 3` vs. `is_night` flag | `0` mismatches | `0` mismatches | **PASS** |
| Unexpected / `NULL` `hour_band` categories | `0` (2 bands) | `0` (2 bands) | **PASS** |
| Band orders sum equals post-launch `delivered_orders` | `173,726` | `173,726` (`29,343 + 144,383`) | **PASS** |
| `on_time_orders + late_orders` equals `delivered_orders` | Night `29,343`; Day `144,383` | `23,566 + 5,777 = 29,343`; `96,136 + 48,247 = 144,383` | **PASS** |
| `on_time_pct + late_pct` equals `100.00%` | `100.00%` each | `80.31 + 19.69 = 100.00`; `66.58 + 33.42 = 100.00` | **PASS** |
| Independent cross-check vs. master `orders` (`status = 'DELIVERED'`) | `23,566 / 29,343` (`80.31%`); `96,136 / 144,383` (`66.58%`) | Exact match (`0` delta) | **PASS** |

---

## 5. Business Interpretation

- **Critical SLA Insight — Higher On-Time % Does NOT Mean Faster Delivery:**
  - **100% of Night orders (`29,343 / 29,343`) have a `15`-minute promised SLA**, whereas **100% of Day orders (`144,383 / 144,383`) have a `10`-minute promised SLA**.
  - On average, **Night deliveries actually take `3.39` minutes longer than Day deliveries** (`12.51` min vs. `9.12` min). If Night orders were evaluated against Day's `10`-minute benchmark, only **`28.35%`** (`8,319 / 29,343`) would arrive within `10` minutes.
  - Because the `15`-minute promise gives Night riders a **`50%` wider SLA buffer**, Night meets its promise **`80.31%`** of the time vs. **`66.58%`** during the Day (**`+13.73 pp`**) — and when late, average overshoot is slightly lower at Night (**`2.47` min** vs. **`2.85` min** during the Day).
- **Consistent across all four cities:** Every city shows the same `~13.3–13.9 pp` Night SLA advantage (`79.92%–80.73%` Night vs. `66.20%–66.81%` Day), indicating a uniform policy/operational pattern rather than a single-city outlier.
- **Daytime SLA unaffected by launch:** Pre-launch Day (`143,255` orders) averaged `9.12` min against a `10`-min promise (`66.51%` on-time), essentially identical to post-launch Day (`66.58%`).
- **Late deliveries do not explain refunds:** Refunded delivered orders actually show slightly higher on-time rates than unrefunded ones in both bands (Night: `81.28%` vs. `80.27%`; Day: `67.43%` vs. `66.56%`).

---

## 6. Limitations & Assumptions

1. **Inclusive SLA boundary (`<=` vs. `<`):** **`18,362`** post-launch orders arrived on the exact promised minute (`2,539` Night at `15` min; `15,823` Day at `10` min). Following the approved definition (*"delivered within the promised minutes"*), these count as on-time. Under strict `<`, Night would be `71.66%` and Day `55.62%` (`+16.04 pp`).
2. **Different SLA targets (`15` min vs. `10` min):** Night and Day on-time percentages measure reliability *relative to each band's promise*, not identical delivery speed.
3. **Delivered orders only (including refunded deliveries):** Excludes `cancelled_orders` (`delivered_minutes IS NULL`).
4. **No sub-stage timestamps:** The dataset records total `delivered_minutes` only, without separating dark-store packing time vs. rider travel time.
