# Zippto Night Owl — Phase 5, Question 8: Night Customer Repeat Rate

> **Database:** `zippto_night_owl` (read-only `SELECT`)
> **SQL File:** `sql/analysis/08_night_customer_repeat_rate.sql`
> **Result File:** `outputs/sql_results/08_night_customer_repeat_rate.csv`
> **Post-Launch Window:** `2026-09-28 00:00:00 IST` through `2026-11-22` (`56` nights)
> **Direct Q8 Answer:** **`85.72%`** (`7,687 / 8,968` night customers placed 2 or more delivered night orders)

---

## 1. Exact Competition Question & Approved Definition

- **Exact wording from `data/raw/questions.md` (line 18):**
  > `8. What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more?`
- **Approved Definition:**
  - **Night customer (`Denominator`):** Distinct `customer_id` with **`>= 1`** post-launch night delivered order (`delivered_orders`, `is_since_launch = 1`, `HOUR(created_at_ist) BETWEEN 0 AND 3`).
  - **Repeat night customer (`Numerator`):** Distinct `customer_id` with **`>= 2`** post-launch night delivered orders.
  - **One-time night customer:** Distinct `customer_id` with **`= 1`** post-launch night delivered order.
  - **Night Repeat Rate (%):**
    $$\text{Night Repeat Rate} = \left(\frac{\text{Repeat Night Customers (}\ge 2\text{)}}{\text{Total Night Customers (}\ge 1\text{)}}\right) \times 100$$
  - **Inclusion/Exclusion Rules:** Original parent-order IST timestamp (`created_at_ist`); **includes** refunded deliveries (customer physically received the order); **excludes** `cancelled_orders`. Counts **distinct customers**, never order rows.

---

## 2. SQL Query Executed

```sql
WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE is_since_launch = 1
      AND HOUR(created_at_ist) BETWEEN 0 AND 3
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers_1plus,
    SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers_2plus,
    SUM(CASE WHEN night_order_count = 1 THEN 1 ELSE 0 END) AS one_time_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS night_repeat_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN night_order_count = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS one_time_customer_pct,
    SUM(night_order_count) AS total_night_delivered_orders,
    ROUND(AVG(night_order_count), 2) AS avg_night_orders_per_customer,
    MAX(night_order_count) AS max_night_orders_per_customer
FROM customer_night_orders;
```

---

## 3. Actual Results (`08_night_customer_repeat_rate.csv`)

| Metric | Value | Notes |
|---|---:|---|
| **Denominator — Night customers (`>= 1` order)** | **`8,968`** | `21.35%` of `42,000` registered customers; `23.86%` of `37,580` post-launch active customers |
| **Numerator — Repeat night customers (`>= 2` orders)** | **`7,687`** | Placed `28,062` of `29,343` night orders (`95.63%` of night volume) |
| **One-time night customers (`= 1` order)** | **`1,281`** | Placed `1,281` of `29,343` night orders (`4.37%` of night volume) |
| **Night Repeat Rate (%)** | **`85.72%`** | Unrounded: `7,687 / 8,968 × 100 = 85.7159%` |
| **One-time Customer Share (%)** | **`14.28%`** | Unrounded: `1,281 / 8,968 × 100 = 14.2841%` |
| **Total Night Delivered Orders** | **`29,343`** | Exact match to Q3–Q7 |
| **Avg Night Orders per Night Customer** | **`3.27`** | Over `56` nights (range: `1` to `11` orders) |

---

## 4. Distribution of Night Orders per Customer

| Night Orders per Customer | Distinct Customers | % of Night Customers | Total Orders in Bucket | % of Night Orders |
|---:|---:|---:|---:|---:|
| 1 | 1,281 | 14.28% | 1,281 | 4.37% |
| 2 | 2,056 | 22.93% | 4,112 | 14.01% |
| 3 | 2,060 | 22.97% | 6,180 | 21.06% |
| 4 | 1,600 | 17.84% | 6,400 | 21.81% |
| 5 | 1,046 | 11.66% | 5,230 | 17.82% |
| 6 | 549 | 6.12% | 3,294 | 11.23% |
| 7 | 233 | 2.60% | 1,631 | 5.56% |
| 8 | 92 | 1.03% | 736 | 2.51% |
| 9 | 38 | 0.42% | 342 | 1.17% |
| 10 | 6 | 0.07% | 60 | 0.20% |
| 11 | 7 | 0.08% | 77 | 0.26% |
| **Total** | **8,968** | **100.00%** | **29,343** | **100.00%** |

*Check: Customers with `2–5` night orders (`6,762` users, `75.40%` of night customers) generate `21,922` orders (`74.71%` of night volume); power users with `6+` night orders (`925` users, `10.31%`) generate `6,140` orders (`20.92%`).*

---

## 5. Optional Context: Night vs. Day & City Repeat Behavior

*(Supplementary context only — does not alter the primary Q8 answer of **`85.72%`**.)*

### 5.1 Night vs. Day Repeat Rate Since Launch
| Window | Customers (`>= 1`) | Repeat Customers (`>= 2`) | One-Time Customers (`= 1`) | Repeat Rate (%) | Avg Orders / Customer | Max Orders | Total Delivered Orders |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Night (`00:00–03:59 IST`)** | **8,968** | **7,687** | **1,281** | **85.72%** | 3.27 | 11 | 29,343 |
| Day (`04:00–23:59 IST`) | 36,352 | 29,155 | 7,197 | 80.20% | 3.97 | 25 | 144,383 |

- **Customer overlap (post-launch `37,580` active customers):** **`7,740`** ordered in *both* Night and Day (`86.31%` of night customers), **`1,228`** ordered *only* at Night (`13.69%`), and **`28,612`** ordered *only* during the Day (`7,740 + 1,228 + 28,612 = 37,580`).

### 5.2 Night Repeat Rate by City
| City | Night Customers | Repeat Customers (`>= 2`) | Night Repeat Rate (%) | Night Orders | Avg Orders / Customer |
|---|---:|---:|---:|---:|---:|
| **Mumbai** | 2,736 | 2,352 | 85.96% | 8,973 | 3.28 |
| **Bengaluru** | 3,089 | 2,655 | 85.95% | 10,070 | 3.26 |
| **Gurugram** | 1,583 | 1,359 | 85.85% | 5,239 | 3.31 |
| **Hyderabad** | 1,560 | 1,321 | 84.68% | 5,061 | 3.24 |

---

## 6. Validation Checks (All Passed)

| Check | Expected | Actual | Status |
|---|---|---|---|
| Active database | `zippto_night_owl` | `zippto_night_owl` | **PASS** |
| Eligible registered customers ceiling (`customers`) | `<= 42,000` | `8,968 <= 37,580 <= 42,000` | **PASS** |
| `NULL` or unmatched `customer_id`s | `0` | `0` `NULL`, `0` unmatched | **PASS** |
| `HOUR(created_at_ist)` vs. `is_night` mismatch | `0` | `0` | **PASS** |
| `repeat + one_time == total night customers` | `8,968` | `7,687 + 1,281 = 8,968` | **PASS** |
| `repeat_pct + one_time_pct == 100.00%` | `100.00%` | `85.72% + 14.28% = 100.00%` | **PASS** |
| Sum of bucket orders equals Q3–Q7 night orders | `29,343` | `29,343` | **PASS** |
| Independent cross-check vs. master `orders` (`DELIVERED`) | `7,687 / 8,968 = 85.72%` | Exact match (`0` delta) | **PASS** |

---

## 7. Business Interpretation

- **Very strong night habit / retention:** **`85.72%`** of customers who tried Night Owl at least once returned for a 2nd+ delivered night order — **`+5.52 pp` higher** than the daytime repeat rate (`80.20%`) over the same 56-day period. Repeat users generate **`95.63%`** of all night orders (`28,062 / 29,343`).
- **Low-volume cities have a *reach* problem, NOT a *retention* problem:** Hyderabad (`84.68%` repeat, `3.24` orders/customer) and Gurugram (`85.85%` repeat, `3.31` orders/customer) retain night customers almost identically to Mumbai (`85.96%`) and Bengaluru (`85.95%`). Their smaller night order volume (`5,061` and `5,239` vs. `8,973` and `10,070`) stems directly from having **half as many active night customers** (`1,560` and `1,583` vs. `2,736` and `3,089`).
- **Growth lever implication (connected to Q6/Q7):** Because night retention is already `~86%` and **`28,612`** active daytime customers have *never* tried Night Owl yet, converting existing daytime users to try their first night order — while managing customer-acquisition economics and basket size — is a more targeted growth lever than fixing churn!
