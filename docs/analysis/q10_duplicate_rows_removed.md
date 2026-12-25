# Zippto Night Owl — Phase 5, Question 10: Duplicate Order Rows Removed

> **Exact Answer:** **`3,702` duplicate order rows removed** (`3,685` non-test production duplicates + `17` QA test duplicates)
> **Authoritative Evidence:** `data/audit/duplicate_rows_removed.csv` and `data/raw/orders.csv` (file-based evidence — deleted raw rows are **not** stored inside the cleaned MySQL database).
> **Supporting SQL Check:** `sql/analysis/10_duplicate_rows_removed.sql` → `outputs/sql_results/10_duplicate_rows_removed.csv`

---

## 1. Exact Competition Question

- **Exact wording from `data/raw/questions.md` (line 20):**
  > `10. How many **duplicate order rows** did you remove?`

---

## 2. Authoritative Evidence vs. SQL Validation Role

- **Why file-based audit artifacts are the authoritative source:** The cleaned MySQL table `zippto_night_owl.orders` contains **only the `335,647` surviving unique production rows**. The `3,702` removed duplicate rows and `917` raw test rows were quarantined outside MySQL during Phase 3 cleaning. Therefore, **SQL cannot recover the deleted raw rows directly from the cleaned database.**
- **Independent artifact verification performed:**

| Evidence Source | Metric Verified | Observed Value | Status |
|---|---|---:|---|
| `data/raw/orders.csv` | Total raw rows − unique `order_id`s | `340,249 − 336,547 =` **`3,702`** | **VERIFIED** |
| `data/audit/duplicate_rows_removed.csv` | Physical row count (unique `order_id`s) | **`3,702`** (`3,702` unique IDs) | **VERIFIED** |
| `data/audit/cleaning_audit.csv` (`V02`) | Duplicate rows removed | **`3,702`** (`PASS`) | **VERIFIED** |
| `data/audit/before_after_report.csv` | Duplicate order rows (`before_raw → after_cleaned`) | **`3,702 → 0`** (`delta = -3,702`) | **VERIFIED** |
| `data/audit/test_orders_quarantine.csv` | Raw test rows / duplicate test copies | `917` total (`900` unique + **`17`** dup copies) | **VERIFIED** |
| MySQL `zippto_night_owl.orders` | `duplicate_prod_order_ids_remaining` | **`0`** (`335,647` rows = `335,647` distinct IDs) | **VERIFIED** |
| MySQL `zippto_night_owl.orders` | `SUM(had_duplicate_in_raw = 1)` *(non-test subset)* | **`3,685`** (`+ 17` test dup copies = **`3,702`**) | **VERIFIED** |

---

## 3. Crucial Distinctions (Do Not Confuse These Four Counts)

| Concept | Count | Exact Meaning |
|---|---:|---|
| **Extra duplicate rows removed *(Q10 Answer)*** | **`3,702`** | The extra redundant copies dropped during deduplication (keeping 1 surviving row per repeated `order_id`). |
| **Total raw rows involved in duplicate `order_id`s** | **`7,404`** | Both the kept row and the removed copy combined (`3,702 × 2`, because every repeated `order_id` appeared exactly twice in `data/raw/orders.csv`). |
| **Unique affected `order_id`s** | **`3,702`** | Distinct `order_id`s that appeared more than once. *Important:* this only equals the removed-row count (`3,702`) because every duplicated `order_id` occurred **exactly twice** (no triples/quadruples). If any order had appeared 3 times, 1 unique ID would produce 2 removed rows. |
| **Duplicate production `order_id`s remaining after cleaning** | **`0`** | Verified in MySQL `zippto_night_owl.orders` (`PRIMARY KEY (order_id)`). |

---

## 4. Breakdown of the `3,702` Removed Duplicate Rows

From independent inspection of `data/audit/duplicate_rows_removed.csv`:

### 4.1 Exact vs. Non-Identical Duplicate Pairs

| Category (`duplicate_type`) | Removed Rows (= Pairs) | Share of Removed | Description |
|---|---:|---:|---|
| **`EXACT_IDENTICAL`** | **1,133** | 30.61% | All 15 raw columns were completely identical |
| **`CITY_VARIANT_ONLY`** | **1,022** | 27.61% | Same source & timestamp, different raw city spelling (e.g., `'Bangalore'` vs. `'Bengaluru'`) |
| **`SOURCE_SYSTEM_AND_TS_ONLY`** | **775** | 20.93% | Same raw city, dual-logged as `app` (IST) and `legacy_pos` (UTC) |
| **`BOTH_CITY_AND_SOURCE_TS`** | **772** | 20.85% | Differs in both raw city AND `source_system` + timestamp format |
| **Total** | **`3,702`** | **100.00%** | **`1,133` exact + `2,569` non-identical pairs** *(zero business-column conflicts after normalization)* |

### 4.2 Breakdown by Test Flag, Status & Source System

- **By `is_test`:** **`3,685`** non-test production duplicates (`False`) + **`17`** QA test duplicates (`True`) = **`3,702`**.
- **By `status`:** **`3,477`** `DELIVERED`, **`123`** `REFUNDED` (`-R` rows), **`102`** `CANCELLED`.
- **By deterministic reconciliation priority (`app` > `legacy_pos`):**
  - Surviving (`kept_source_system`): **`3,392`** `app`, **`310`** `legacy_pos`.
  - Removed (`source_system`): **`1,857`** `legacy_pos`, **`1,845`** `app`.

---

## 5. Before-and-After Row Reconciliation

| Step | Row Count | Notes |
|---|---:|---|
| Raw `data/raw/orders.csv` | **340,249** | `336,547` unique `order_id`s |
| Less: duplicate rows removed (`duplicate_rows_removed.csv`) | **−3,702** | `3,685` non-test + `17` test duplicate copies |
| Equals: unique `order_id`s across raw dataset | **336,547** | Exact conservation of IDs |
| Less: unique QA test orders quarantined (`test_orders_quarantine.csv`) | **−900** | From `917` raw test rows (`17` already removed above as duplicates) |
| **Equals: cleaned production events in MySQL `orders`** | **`335,647`** | `316,981` `DELIVERED` + `10,005` `REFUNDED` + `8,661` `CANCELLED` |

---

## 6. Supporting Read-Only SQL Check (`10_duplicate_rows_removed.csv`)

```sql
SELECT
    COUNT(*) AS cleaned_prod_events,
    COUNT(DISTINCT order_id) AS distinct_prod_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_prod_order_ids_remaining,
    SUM(CASE WHEN had_duplicate_in_raw = 1 THEN 1 ELSE 0 END) AS prod_order_ids_with_raw_duplicate,
    SUM(CASE WHEN status = 'DELIVERED' THEN 1 ELSE 0 END) AS delivered_rows,
    SUM(CASE WHEN status = 'REFUNDED' THEN 1 ELSE 0 END) AS refunded_rows,
    SUM(CASE WHEN status = 'CANCELLED' THEN 1 ELSE 0 END) AS cancelled_rows
FROM orders;
```

| `cleaned_prod_events` | `distinct_prod_order_ids` | `duplicate_prod_order_ids_remaining` | `prod_order_ids_with_raw_duplicate` | `delivered_rows` | `refunded_rows` | `cancelled_rows` |
|---:|---:|---:|---:|---:|---:|---:|
| **335,647** | **335,647** | **0** | **3,685** | 316,981 | 10,005 | 8,661 |

*(Note: `3,685` is the non-test production subset in MySQL; adding the `17` duplicate QA test copies from `data/audit/test_orders_quarantine.csv` reconciles to the full **`3,702`** removed duplicate rows.)*
