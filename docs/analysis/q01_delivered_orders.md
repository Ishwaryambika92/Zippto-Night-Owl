# Zippto Night Owl — Phase 5, Question 1: Delivered Orders After Cleaning

> **Database:** `zippto_night_owl` (read-only `SELECT`)
> **SQL File:** `sql/analysis/01_delivered_orders_count.sql`
> **Result File:** `outputs/sql_results/01_delivered_orders_count.csv`
> **Answer:** **`316,981`** delivered orders

---

## 1. Business Question

- **Prompt wording:** How many delivered orders remain after data cleaning?
- **`questions.md` Q1 wording:** *"How many **delivered orders** are there after cleaning (all 16 weeks)?"*

---

## 2. SQL Query Executed

```sql
SELECT
    COUNT(*) AS delivered_orders_after_cleaning
FROM delivered_orders;
```

- Active database verified via `SELECT DATABASE()` → `zippto_night_owl`.
- No hardcoded expected value appears inside the query.
- Query is read-only (`SELECT` only); no database records, schemas, or imports were altered.

---

## 3. Actual Query Result

Saved in `outputs/sql_results/01_delivered_orders_count.csv`:

| `delivered_orders_after_cleaning` |
|---:|
| **`316981`** |

*(Formatted: **316,981** delivered orders spanning all 16 weeks / 112 calendar days, `2026-08-03` through `2026-11-22` IST.)*

---

## 4. Business Interpretation & Reconciliation

Starting from the raw dataset (`data/raw/orders.csv`):

| Reconciliation Step | Rows | Notes |
|---|---:|---|
| Raw `orders.csv` rows with `status = 'DELIVERED'` | 321,328 | Includes duplicates and QA test orders |
| Less: duplicate `DELIVERED` rows removed | −3,477 | Deterministic reconciliation (`data/audit/duplicate_rows_removed.csv`) |
| Less: unique QA test `DELIVERED` orders quarantined | −870 | `is_test = True`, `customer_id = 'C_TEST_QA'`, `gmv = 1.00` (`16` extra test dup copies already counted above, totaling `886` raw test `DELIVERED` rows) |
| **Cleaned `delivered_orders` remaining** | **`316,981`** | **Matches `SELECT COUNT(*) FROM delivered_orders;`** |

Breakdown of the **`316,981`** delivered orders by refund status (verified via read-only MySQL cross-check):

| Segment | Order Count | Share of Delivered Orders |
|---|---:|---:|
| Unrefunded delivered orders (`is_refunded = 0`) | 306,976 | 96.84% |
| Partially refunded delivered orders (`is_refunded = 1, is_full_refund = 0`) | 9,939 | 3.14% |
| Fully refunded delivered orders (`is_full_refund = 1`) | 66 | 0.02% |
| **Total Delivered Orders** | **`316,981`** | **100.00%** |

---

## 5. Why `delivered_orders` Is Used Instead of `orders`

The master `orders` table (`335,647` rows) stores **all unique production events** across three distinct statuses:
- `DELIVERED`: **`316,981`** rows
- `REFUNDED`: **`10,005`** rows (separate negative-GMV ledger entries ending in `-R`)
- `CANCELLED`: **`8,661`** rows (orders that were never delivered; `delivered_minutes IS NULL`)

Querying `SELECT COUNT(*) FROM orders;` without filtering would overstate delivered volume by **`18,666` rows** (`+10,005` refund ledger events that represent financial adjustments to *already counted* delivered orders, plus `+8,661` undelivered cancellations).

Using `delivered_orders` directly:
1. Guarantees **1 row per unique, non-test, physically delivered order** (`PRIMARY KEY (order_id)`, `CHECK (status = 'DELIVERED')`, `CHECK (is_test = 0)`).
2. Matches `SELECT COUNT(*) FROM orders WHERE status = 'DELIVERED';` (`316,981` — cross-checked live in MySQL).
3. Already carries reconciled refund amounts (`refund_gmv`, `net_gmv`), SLA outcomes (`is_on_time`), and parent-order IST timestamps for downstream questions (Q2–Q9, Q12) without risking joins that accidentally double-count `-R` rows.

---

## 6. Why Refunded Deliveries Are Still Counted as Delivered Orders

All **`10,005`** refunded orders (**`9,939`** partial refunds + **`66`** full refunds) remain included in `delivered_orders` for three reasons:
1. **Physical fulfillment actually occurred:** Every refund row links 1-to-1 to a completed `DELIVERED` parent order (`delivered_minutes` is populated on all `10,005` parents; `0` refunds exist on `CANCELLED` orders) and was recorded **`+6.00` hours after delivery**.
2. **Dataset & accounting convention (`questions.md`):** `questions.md` explicitly defines refunds as *"separate negative rows linked by `order_id`."* Financial impact is captured via **net GMV** (`gmv + refund_gmv`) and **refund rate** (`Q9`), not by erasing the historical delivery.
3. **Operational & cost accuracy:** Removing refunded deliveries would artificially suppress delivery volume, distort on-time SLA % (`Q5`), hide rider and packaging costs already incurred on those completed trips (`Q6`, `Q7`), and bias customer order counts (`Q8`, `Q12`).
