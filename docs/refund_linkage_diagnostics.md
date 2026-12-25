# Zippto Night Owl — Refund Linkage Diagnostics (`REF_ATTR`)

> **Diagnosis Conclusion:** **Validator Logic Bug** in `scripts/validate_mysql.py` (`REF_ATTR`), **NOT a data-integrity issue**.
> **Database Status:** All 10 tables inside `zippto_night_owl` are **100% intact, accurate, and complete**.
> **Safety Note:** Executed strictly read-only `SELECT` diagnostics. No scripts, CSVs, or MySQL records were modified, and `datatrust360` was never touched.

---

## 1. Exact Location & Root Cause

- **File:** `scripts/validate_mysql.py` (lines `140–152`, inside `validate_database()`)
- **Failing expression (line `145`):**
  ```sql
  SELECT
      COUNT(*),
      SUM(r.customer_id <> d.customer_id OR r.store_id <> d.store_id OR r.city <> d.city),
      SUM(ABS(r.gmv + d.refund_gmv) > 0.001),
      SUM(d.is_refunded <> 1)
  FROM refunds r
  INNER JOIN delivered_orders d ON r.parent_order_id = d.order_id
  ```
- **Why it failed with `10,005` mismatches:**
  - `refunds.gmv` (`r.gmv`) stores the **negative** refund amount (e.g., `-213.43`).
  - `delivered_orders.refund_gmv` (`d.refund_gmv`) **also** stores the **negative** refund amount (`-213.43`), whereas `delivered_orders.refund_abs_gmv` stores the positive magnitude (`213.43`).
  - Line `145` mistakenly **added** `r.gmv + d.refund_gmv`, yielding `2 * r.gmv` (`-213.43 + (-213.43) = -426.86`) instead of checking whether `r.gmv` equals `d.refund_gmv` (`r.gmv <> d.refund_gmv`, or `ABS(r.gmv - d.refund_gmv) > 0.001`) or checking `r.gmv + d.refund_abs_gmv = 0`.
  - Because every refund row has `r.gmv <= -24.55`, `ABS(2 * r.gmv) > 0.001` evaluated to **True (`1`)** for all **10,005** joined pairs!

### What Fields `REF_ATTR` Compares (`scripts/validate_mysql.py`, lines `143–152`)

| Component in `REF_ATTR` | Comparison Expression | Intended Meaning | Actual Result |
|---|---|---|---|
| `customer_id`, `store_id`, `city` | `r.customer_id <> d.customer_id OR r.store_id <> d.store_id OR r.city <> d.city` | Refund customer, store, and city must match parent delivered order | **0** mismatches |
| Refund amount (`amt_mism`) | `ABS(r.gmv + d.refund_gmv) > 0.001` *(BUGGY)* | Intended to verify refund amount matches between `refunds` and `delivered_orders` | **10,005** false mismatches (added two negative values!) |
| Refund flag (`flag_mism`) | `d.is_refunded <> 1` | Parent delivered order must be flagged `is_refunded = 1` | **0** mismatches |

---

## 2. Diagnostic SQL Queries & Mismatch Counts by Field

### Query A — Field-by-Field Mismatch Breakdown (`refunds` ↔ `delivered_orders`)

```sql
SELECT
    COUNT(*) AS joined_pairs,
    SUM(r.customer_id <> d.customer_id) AS customer_id_mismatches,
    SUM(r.store_id <> d.store_id) AS store_id_mismatches,
    SUM(r.city <> d.city) AS city_mismatches,
    SUM(ABS(r.gmv + d.refund_gmv) > 0.001) AS faulty_sum_r_gmv_plus_d_refund_gmv_mismatches,
    SUM(r.gmv <> d.refund_gmv) AS actual_r_gmv_vs_d_refund_gmv_mismatches,
    SUM(r.refund_abs_gmv <> d.refund_abs_gmv) AS actual_abs_amount_mismatches,
    SUM(ABS(r.gmv + d.refund_abs_gmv) > 0.001) AS actual_r_gmv_plus_d_refund_abs_mismatches,
    SUM(d.is_refunded <> 1) AS is_refunded_flag_mismatches,
    SUM(COALESCE(d.refund_order_id, '') <> r.order_id) AS refund_order_id_link_mismatches,
    SUM(ABS((d.gmv + r.gmv) - d.net_gmv) > 0.001) AS net_gmv_formula_mismatches
FROM refunds r
INNER JOIN delivered_orders d ON r.parent_order_id = d.order_id;
```

| Diagnostic Metric | Observed Count | Interpretation |
|---|---:|---|
| `joined_pairs` | **10,005** | All 10,005 refunds joined 1-to-1 to `delivered_orders` |
| `customer_id_mismatches` | **0** | 100% match |
| `store_id_mismatches` | **0** | 100% match |
| `city_mismatches` | **0** | 100% match |
| `faulty_sum_r_gmv_plus_d_refund_gmv_mismatches` | **10,005** | **Sole source of failure** (`-x + -x = -2x`) |
| `actual_r_gmv_vs_d_refund_gmv_mismatches` | **0** | Exact 100% equality (`r.gmv = d.refund_gmv`) |
| `actual_abs_amount_mismatches` | **0** | Exact 100% equality (`r.refund_abs_gmv = d.refund_abs_gmv`) |
| `actual_r_gmv_plus_d_refund_abs_mismatches` | **0** | Exact cancellation (`r.gmv + d.refund_abs_gmv = 0`) |
| `is_refunded_flag_mismatches` | **0** | All 10,005 parents have `is_refunded = 1` |
| `refund_order_id_link_mismatches` | **0** | Bidirectional linkage (`d.refund_order_id = r.order_id`) 100% consistent |
| `net_gmv_formula_mismatches` | **0** | `d.net_gmv = d.gmv + r.gmv` holds on all 10,005 rows |

### Query B — Three-Way Relationship Check (`refunds` ↔ `orders` ↔ `delivered_orders`)

```sql
SELECT
    COUNT(*) AS total_refunds,
    SUM(o_ref.order_id IS NULL) AS missing_in_orders_refund_row,
    SUM(o_par.order_id IS NULL) AS missing_in_orders_parent_row,
    SUM(o_ref.parent_order_id <> r.parent_order_id) AS orders_parent_id_mismatch,
    SUM(o_ref.status <> 'REFUNDED') AS orders_refund_status_mismatch,
    SUM(o_par.status <> 'DELIVERED') AS orders_parent_status_mismatch,
    SUM(o_ref.gmv <> r.gmv) AS orders_vs_refunds_gmv_mismatch,
    SUM(d.order_id IS NULL) AS missing_in_delivered_orders
FROM refunds r
LEFT JOIN orders o_ref ON r.order_id = o_ref.order_id
LEFT JOIN orders o_par ON r.parent_order_id = o_par.order_id
LEFT JOIN delivered_orders d ON r.parent_order_id = d.order_id;
```

- **Observed counts:** `total_refunds = 10,005`; **every mismatch/missing column = `0`**.

### Query C — Unrefunded Delivered Orders & Financial Integrity Check

```sql
SELECT
    COUNT(*) AS total_delivered,
    SUM(is_refunded = 1) AS flagged_refunded,
    SUM(is_refunded = 0) AS flagged_not_refunded,
    SUM(is_refunded = 0 AND (refund_order_id IS NOT NULL OR refund_gmv <> 0 OR refund_abs_gmv <> 0 OR net_gmv <> gmv)) AS unrefunded_anomalies,
    CAST(SUM(gmv) AS DECIMAL(14,2)) AS sum_gmv,
    CAST(SUM(refund_gmv) AS DECIMAL(14,2)) AS sum_refund_gmv,
    CAST(SUM(net_gmv) AS DECIMAL(14,2)) AS sum_net_gmv
FROM delivered_orders;
```

- `total_delivered = 316,981`, `flagged_refunded = 10,005`, `flagged_not_refunded = 306,976`, `unrefunded_anomalies = 0`
- `sum_gmv = 179,631,206.20`, `sum_refund_gmv = -3,374,553.45`, `sum_net_gmv = 176,256,652.75`

---

## 3. Sample Records Flagged by Current `REF_ATTR` (`LIMIT 10`)

```sql
SELECT
    r.order_id AS refund_order_id,
    r.parent_order_id,
    d.order_id AS delivered_order_id,
    d.refund_order_id AS delivered_refund_order_id,
    r.customer_id AS r_customer_id,
    d.customer_id AS d_customer_id,
    r.store_id AS r_store_id,
    d.store_id AS d_store_id,
    r.city AS r_city,
    d.city AS d_city,
    r.gmv AS r_gmv,
    d.gmv AS d_gmv,
    d.refund_gmv AS d_refund_gmv,
    d.refund_abs_gmv AS d_refund_abs_gmv,
    d.net_gmv AS d_net_gmv,
    d.is_refunded AS d_is_refunded,
    (r.gmv + d.refund_gmv) AS buggy_sum_expr
FROM refunds r
INNER JOIN delivered_orders d ON r.parent_order_id = d.order_id
WHERE (r.customer_id <> d.customer_id
       OR r.store_id <> d.store_id
       OR r.city <> d.city
       OR ABS(r.gmv + d.refund_gmv) > 0.001
       OR d.is_refunded <> 1)
ORDER BY r.order_id
LIMIT 10;
```

| `refund_order_id` | `parent_order_id` | `delivered_refund_order_id` | `r_customer_id` / `d_customer_id` | `r_store_id` / `d_store_id` | `r_city` / `d_city` | `r_gmv` | `d_gmv` | `d_refund_gmv` | `d_refund_abs_gmv` | `d_net_gmv` | `d_is_refunded` | `buggy_sum_expr` (`r_gmv + d_refund_gmv`) |
|---|---|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| `O0000008-R` | `O0000008` | `O0000008-R` | `C000015` / `C000015` | `SHYD02` / `SHYD02` | `Hyderabad` / `Hyderabad` | -213.43 | 270.16 | -213.43 | 213.43 | 56.73 | 1 | **-426.86** |
| `O0000020-R` | `O0000020` | `O0000020-R` | `C000033` / `C000033` | `SMUM05` / `SMUM05` | `Mumbai` / `Mumbai` | -75.99 | 379.97 | -75.99 | 75.99 | 303.98 | 1 | **-151.98** |
| `O0000077-R` | `O0000077` | `O0000077-R` | `C000176` / `C000176` | `SHYD02` / `SHYD02` | `Hyderabad` / `Hyderabad` | -528.78 | 574.76 | -528.78 | 528.78 | 45.98 | 1 | **-1057.56** |
| `O0000086-R` | `O0000086` | `O0000086-R` | `C000202` / `C000202` | `SBEN05` / `SBEN05` | `Bengaluru` / `Bengaluru` | -419.45 | 566.82 | -419.45 | 419.45 | 147.37 | 1 | **-838.90** |
| `O0000184-R` | `O0000184` | `O0000184-R` | `C000403` / `C000403` | `SBEN04` / `SBEN04` | `Bengaluru` / `Bengaluru` | -168.00 | 289.65 | -168.00 | 168.00 | 121.65 | 1 | **-336.00** |
| `O0000226-R` | `O0000226` | `O0000226-R` | `C000486` / `C000486` | `SBEN02` / `SBEN02` | `Bengaluru` / `Bengaluru` | -222.98 | 301.32 | -222.98 | 222.98 | 78.34 | 1 | **-445.96** |
| `O0000231-R` | `O0000231` | `O0000231-R` | `C000499` / `C000499` | `SBEN05` / `SBEN05` | `Bengaluru` / `Bengaluru` | -458.48 | 487.75 | -458.48 | 458.48 | 29.27 | 1 | **-916.96** |
| `O0000236-R` | `O0000236` | `O0000236-R` | `C000515` / `C000515` | `SHYD00` / `SHYD00` | `Hyderabad` / `Hyderabad` | -140.00 | 399.99 | -140.00 | 140.00 | 259.99 | 1 | **-280.00** |
| `O0000291-R` | `O0000291` | `O0000291-R` | `C000625` / `C000625` | `SGUR03` / `SGUR03` | `Gurugram` / `Gurugram` | -397.23 | 567.47 | -397.23 | 397.23 | 170.24 | 1 | **-794.46** |
| `O0000312-R` | `O0000312` | `O0000312-R` | `C000660` / `C000660` | `SMUM02` / `SMUM02` | `Mumbai` / `Mumbai` | -217.56 | 517.99 | -217.56 | 217.56 | 300.43 | 1 | **-435.12** |

---

## 4. Recommended Correction (Pending User Approval)

In `scripts/validate_mysql.py` (line `145`), change the sign comparison from addition (`r.gmv + d.refund_gmv`) to subtraction/equality (`r.gmv <> d.refund_gmv`), and optionally also validate `r.refund_abs_gmv <> d.refund_abs_gmv` and `COALESCE(d.refund_order_id, '') <> r.order_id`:

```sql
SELECT
    COUNT(*),
    SUM(r.customer_id <> d.customer_id OR r.store_id <> d.store_id OR r.city <> d.city),
    SUM(ABS(r.gmv - d.refund_gmv) > 0.001 OR ABS(r.refund_abs_gmv - d.refund_abs_gmv) > 0.001),
    SUM(d.is_refunded <> 1 OR COALESCE(d.refund_order_id, '') <> r.order_id)
FROM refunds r
INNER JOIN delivered_orders d ON r.parent_order_id = d.order_id
```

Because `load_mysql.py` already loaded all 10 tables intact (`42,000`, `28`, `240`, `42,000`, `24`, `1`, `335,647`, `316,981`, `10,005`, `8,661`), once the validator query fix is approved, we only need to run the **read-only validator (`scripts/validate_mysql.py`)** — **no reimport or database reload is needed**.
