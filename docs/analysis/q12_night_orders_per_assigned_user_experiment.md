# Zippto Night Owl — Phase 5, Question 12: Night Free-Delivery Experiment

> **Database:** `zippto_night_owl` (read-only `SELECT`)
> **SQL File:** `sql/analysis/12_night_orders_per_assigned_user_experiment.sql`
> **Result File:** `outputs/sql_results/12_night_orders_per_assigned_user_experiment.csv`
> **Post-Launch Window:** `2026-09-28 00:00:00 IST` through `2026-11-22` (`56` nights)
> **Direct Q12 Answer:**
> - **`free_delivery` (Treatment):** **`0.7467`** night orders per assigned user (`15,754 / 21,098`)
> - **`control`:** **`0.6501`** night orders per assigned user (`13,589 / 20,902`)
> - **Absolute Difference:** **`+0.0966`** orders/user (`95% CI: [+0.0670, +0.1262]`, `p = 1.64 × 10⁻¹⁰`)
> - **Relative Lift:** **`+14.86%`** (`95% CI: [+10.09%, +19.83%]`)

---

## 1. Exact Competition Question & Approved ITT Definition

- **Exact wording from `data/raw/questions.md` (line 22):**
  > `12. Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift?`
- **Approved Intent-to-Treat (ITT) Definition:**
  - Group membership comes strictly from **`experiment_assignment.experiment_group`** (`free_delivery` vs. `control`), **never** from whether a user paid `₹0` delivery fee.
  - Numerator: total post-launch **night delivered orders** (`delivered_orders`, `is_since_launch = 1`, `HOUR(created_at_ist) BETWEEN 0 AND 3`).
  - Denominator: **all assigned users** in the group — **including users with zero night orders**.
  - **Scope Note:** This is **orders per assigned user**, **not** a session or impression conversion rate (no session/impression telemetry exists in this dataset).

---

## 2. SQL Query Executed

```sql
WITH user_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM delivered_orders
    WHERE is_since_launch = 1
      AND HOUR(created_at_ist) BETWEEN 0 AND 3
    GROUP BY customer_id
),
user_level AS (
    SELECT
        e.customer_id,
        e.experiment_group,
        COALESCE(u.night_order_count, 0) AS night_order_count
    FROM experiment_assignment e
    LEFT JOIN user_night_orders u
      ON e.customer_id = u.customer_id
),
group_stats AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(CASE WHEN night_order_count >= 1 THEN 1 ELSE 0 END) AS users_with_1plus_night_order,
        SUM(CASE WHEN night_order_count = 0 THEN 1 ELSE 0 END) AS zero_night_order_users,
        SUM(night_order_count) AS total_night_delivered_orders,
        AVG(night_order_count) AS rate_raw,
        VAR_SAMP(night_order_count) AS sample_var_orders_per_user,
        STDDEV_SAMP(night_order_count) AS sample_sd_orders_per_user
    FROM user_level
    GROUP BY experiment_group
),
lift_cte AS (
    SELECT
        MAX(CASE WHEN experiment_group = 'free_delivery' THEN rate_raw END) AS treat_rate,
        MAX(CASE WHEN experiment_group = 'control' THEN rate_raw END) AS ctrl_rate
    FROM group_stats
)
SELECT
    g.experiment_group,
    g.assigned_users,
    g.users_with_1plus_night_order,
    g.zero_night_order_users,
    ROUND(100.0 * g.users_with_1plus_night_order / g.assigned_users, 2) AS pct_users_with_1plus_night_order,
    g.total_night_delivered_orders,
    ROUND(g.rate_raw, 4) AS night_orders_per_assigned_user,
    ROUND(l.treat_rate - l.ctrl_rate, 4) AS abs_diff_treat_minus_ctrl,
    ROUND(100.0 * (l.treat_rate - l.ctrl_rate) / l.ctrl_rate, 2) AS relative_lift_pct,
    ROUND(g.sample_var_orders_per_user, 6) AS sample_var_orders_per_user,
    ROUND(g.sample_sd_orders_per_user, 4) AS sample_sd_orders_per_user
FROM group_stats g
CROSS JOIN lift_cte l
ORDER BY
    CASE
        WHEN g.experiment_group = 'free_delivery' THEN 1
        WHEN g.experiment_group = 'control' THEN 2
        ELSE 3
    END;
```

*(Aggregating `delivered_orders` to `customer_id` FIRST inside `user_night_orders` guarantees a strict 1-to-1 `LEFT JOIN` onto `experiment_assignment` — zero fan-out and zero dropped zero-order users.)*

---

## 3. Actual Results (`12_night_orders_per_assigned_user_experiment.csv`)

| `experiment_group` | `assigned_users` (Denom) | `users_with_1plus_night_order` | `zero_night_order_users` | `% Users With 1+ Night Order` | `total_night_delivered_orders` (Num) | **`night_orders_per_assigned_user`** | `abs_diff` | **`relative_lift_pct`** | Sample Variance | Sample SD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`free_delivery`** *(Treatment)* | **21,098** | 4,542 | 16,556 | 21.53% | **15,754** | **`0.7467`** | **+0.0966** | **`+14.86%`** | 2.671868 | 1.6346 |
| **`control`** | **20,902** | 4,426 | 16,476 | 21.18% | **13,589** | **`0.6501`** | **+0.0966** | **`+14.86%`** | 2.125372 | 1.4579 |

- **Unrounded values:** `free_delivery = 0.746706`, `control = 0.650129`, absolute difference = **`+0.096577`**, relative lift = **`+14.8550%`**.

---

## 4. Validation & Reconciliation Checks (All Passed)

| Check | Expected | Actual | Status |
|---|---|---|---|
| Active database | `zippto_night_owl` | `zippto_night_owl` | **PASS** |
| Assigned users sum equals full `experiment_assignment` | `42,000` | `21,098 + 20,902 = 42,000` | **PASS** |
| Night delivered orders sum equals Q3–Q9 | `29,343` | `15,754 + 13,589 = 29,343` | **PASS** |
| Active night users (`1+`) sum equals Q8 | `8,968` | `4,542 + 4,426 = 8,968` | **PASS** |
| Sample Ratio Mismatch (SRM, 50/50 split) | `p > 0.01` | `50.23%` vs. `49.77%`, `χ² = 0.9147`, **`p = 0.3389`** | **PASS** |
| Delivery-fee treatment compliance | `100%` | `free_delivery`: `15,754 / 15,754` paid `₹0.00` (`100%`); `control`: `13,589 / 13,589` paid `₹25.00` (`0%` waived) | **PASS** |

### Randomization Balance Checks (`experiment_assignment` × `customers` × Pre-Launch Orders)

| Covariate | `free_delivery` | `control` | Balance Test | Status |
|---|---:|---:|---|---|
| Bengaluru share | 7,255 (`50.47%`) | 7,119 (`49.53%`) | City `χ² (df=3) = 2.4062`, **`p = 0.4925`** | **BALANCED** |
| Mumbai share | 6,387 (`50.53%`) | 6,254 (`49.47%`) | *(included above)* | **BALANCED** |
| Gurugram share | 3,729 (`49.54%`) | 3,798 (`50.46%`) | *(included above)* | **BALANCED** |
| Hyderabad share | 3,727 (`49.97%`) | 3,731 (`50.03%`) | *(included above)* | **BALANCED** |
| Avg tenure on `2026-09-28` (days) | 253.62 | 256.57 | Closely aligned | **BALANCED** |
| Avg pre-launch delivered orders | 3.4076 | 3.4141 | Welch `t = -0.2186`, **`p = 0.8270`** | **BALANCED** |
| Avg pre-launch GMV (₹) | 1,961.78 | 1,972.91 | Closely aligned | **BALANCED** |

---

## 5. Statistical Analysis (Count-Data Assumptions & Results)

- **Why Welch's two-sample t-test (user-level robust variance) rather than naive Poisson?**
  - User-level night order counts show strong **overdispersion**: `Variance / Mean = 3.578` (`free_delivery`) and `3.269` (`control`), well above Poisson's `= 1` assumption.
  - Because `n = 21,098` and `20,902` per arm, the Central Limit Theorem ensures Welch's two-sample t-test (allowing unequal group variances) and the Delta-method CI for the log rate ratio are valid and conservative against overdispersion.

| Metric Tested | Test / Method | Estimate | 95% Confidence Interval | Test Statistic | p-value | Significant (`α = 0.05`)? |
|---|---|---:|---:|---:|---:|---|
| **Night orders per assigned user (abs diff)** | Welch two-sample t-test (`df = 41,543.1`) | **`+0.0966`** | **`[+0.0670, +0.1262]`** | `t = 6.3914` | **`1.64 × 10⁻¹⁰`** | **YES** |
| **Relative lift (%)** | Delta method on `log(rate_treat / rate_ctrl)` | **`+14.86%`** | **`[+10.09%, +19.83%]`** | — | `< 10⁻⁹` | **YES** |
| **Users with `1+` night order (activation)** | Two-proportion z-test | **`+0.35 pp`** (`21.53%` vs. `21.18%`) | — | `z = 0.8829` | **`0.3773`** | **NO** |

---

## 6. Business Interpretation — High Lift, Negative Profit Impact

1. **Statistically strong order lift (`+14.86%`), driven by *frequency*, NOT *activation*:**
   - The percentage of assigned users trying Night Owl at least once is virtually unchanged (`21.53%` vs. `21.18%`, `p = 0.3773`, **not significant**).
   - Almost the entire `+14.86%` lift comes from **existing night buyers ordering more frequently**: **`3.469`** orders/active user (**`88.11%`** repeat rate) in `free_delivery` vs. **`3.070`** (**`83.26%`** repeat rate) in `control`.
2. **Economic warning — Free delivery is currently *margin-dilutive* (Variable Contribution Before Fixed Night-Store Costs):**
   - Average Gross GMV (`₹475.54` vs. `₹474.54`) and average discount (`₹10.73` vs. `₹10.97`) are nearly identical across arms, so waiving the `₹25.00` delivery fee (`free_delivery`: `₹0.00` vs. `control`: `₹25.00`) cuts **variable contribution margin per night order** (before `₹2,300`/store-night fixed store costs, using exact unrounded MySQL values from `business_costs` and `rider_hourly_cost`, with zero refund double-subtraction):

   | Variable Contribution Component *(Before Fixed Store Cost)* | `free_delivery` (Treatment) | `control` | Difference (`Treat − Ctrl`) |
   |---|---:|---:|---:|
   | Assigned users | 21,098 | 20,902 | +196 |
   | Night delivered orders | 15,754 | 13,589 | +2,165 |
   | Net GMV (₹) | 7,288,957.20 | 6,272,198.78 | +1,016,758.42 |
   | Discounts (₹) | 168,963.30 | 149,115.64 | +19,847.66 |
   | Delivery fee revenue (₹) | 0.00 | 339,725.00 | -339,725.00 |
   | **Net Revenue (₹)** `0.22*(net_gmv - discount) + fee` | 1,566,398.66 *(1,566,398.6580)* | 1,686,803.29 *(1,686,803.2908)* | -120,404.63 |
   | Rider cost (₹) `₹58.00 / order` | 913,732.00 | 788,162.00 | +125,570.00 |
   | Packaging cost (₹) `₹7.00 / order` | 110,278.00 | 95,123.00 | +15,155.00 |
   | **Total Variable CM (₹)** *(before fixed store cost)* | **542,388.66** *(542,388.6580)* | **803,518.29** *(803,518.2908)* | -261,129.63 *(unadjusted)* |
   | Variable CM per night order (₹) | **34.43** *(34.428631)* | **59.13** *(59.130053)* | -24.70 *(-24.701422)* |
   | **Variable CM per assigned user (₹)** | **25.71** *(25.708060)* | **38.44** *(38.442173)* | **-12.73** *(-12.734112; -33.13%)* |

   - **Exact treatment-arm total impact (sample-size-adjusted to `21,098` treatment users):**
     - Actual Treatment Total Variable CM = **`₹542,388.66`** (`542,388.6580`)
     - Counterfactual Treatment Total Variable CM at Control's per-user rate = `21,098 × ₹38.442173` = **`₹811,052.96`**
     - **Sample-size-adjusted treatment-arm impact** = `21,098 × (-₹12.734112)` = **`-₹268,664.30`**
     - *Why `21,098` is the right denominator/multiplier:* Because the treatment arm contains `196` more assigned users than control (`21,098` vs. `20,902`), comparing raw arm totals conflates the per-user causal effect with arm-size imbalance. Multiplying the per-user effect by `21,098` isolates the actual variable-CM loss incurred by exposing the `21,098` treatment users to free delivery instead of control pricing.
   - **Reconciliation of the previously reported `-₹261,107.35` discrepancy:**
     - **Cause 1 — Unequal group sizes (`+₹7,534.67`):** Subtracting raw arm totals (`542,388.6580 − 803,518.2908 = -₹261,129.63`) included `+196 extra users × ₹38.442173 = +₹7,534.67`. Check: **`-₹268,664.30 + ₹7,534.67 = -₹261,129.63`** (exact).
     - **Cause 2 — Intermediate rounding (`+₹22.28`):** The earlier draft multiplied rounded per-order rates (`15,754 × 34.43 = 542,410.22` and `13,589 × 59.13 = 803,517.57`), yielding `-₹261,107.35` instead of the exact unrounded raw difference **`-₹261,129.63`** (`₹22.28` rounding drift).
   - **Reconciliation vs. Q6 Night Variable CM (before fixed store cost):**
     - `542,388.6580 + 803,518.2908 =` **`1,345,906.9488`** → rounds to **`₹1,345,906.95`**, matching Q6 (`₹3,253,201.95 − ₹1,701,894.00 − ₹205,401.00 = ₹1,345,906.95`) with **`0.00` delta**.
   - **Break-even order lift:** At the current `₹25.00` waiver cost, breaking even on variable CM per assigned user would require a **`+71.75%`** order lift (`59.130053 / 34.428631 − 1`), nearly **5×** the observed `+14.86%` lift.
3. **Recommended Experiment Action:** **Do not roll out blanket free night delivery.** Instead, test targeted offers (e.g., *first-night-order-only* free delivery to solve the activation gap without subsidizing repeat buyers, or free delivery gated above a higher minimum order value such as `₹600+` to lift AOV and cover the `₹25` fee).

### Limitations
- No session/impression telemetry exists (cannot measure click-through or cart abandonment).
- Unobserved user attributes (age, household size, device type) are not in `customers.csv`, so randomization balance could only be checked on `city`, `signup_date`/tenure, and pre-launch orders/GMV.
- No A/A test history or cluster-level (store-level) interference checks are available; user-level randomization may slightly underestimate uncertainty if riders are capacity-constrained during peak night hours.
