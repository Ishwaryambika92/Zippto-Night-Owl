# Zippto Night Owl — Phase 5, Question 11: Raw UTC Timestamp Rows

> **Exact Answer:** **`102,224` raw rows** (`30.04%` of all `340,249` rows in `data/raw/orders.csv`)
> **Authoritative Evidence:** Direct read-only inspection of **`data/raw/orders.csv`** (saved to `outputs/sql_results/11_raw_utc_timestamp_rows.csv`).
> **Supporting SQL Check (surviving rows only):** `sql/analysis/11_raw_utc_timestamp_rows.sql`

---

## 1. Exact Competition Question

- **Exact wording from `data/raw/questions.md` (line 21):**
  > `11. How many **raw rows** have timestamps stamped in UTC?`

---

## 2. Direct Raw File Verification (`data/raw/orders.csv`)

Directly inspected every row of `data/raw/orders.csv` in Python/Pandas without modifying the raw file or using the cleaned `created_at_ist` column:

| `source_system` | `timestamp_format` | `timezone_in_raw` | **`raw_row_count`** | `% of Raw Rows` | Removed Dup Rows | Quarantined Unique Test Rows | Surviving Prod Rows (MySQL) |
|---|---|---|---:|---:|---:|---:|---:|
| **`legacy_pos`** | `ISO_UTC_Z (YYYY-MM-DDTHH:MM:SSZ)` | **UTC** | **`102,224`** | **30.04%** | 1,857 | 249 | **100,118** |
| **`app`** | `NAIVE_IST (YYYY-MM-DD HH:MM:SS)` | IST (naive) | **`238,025`** | **69.96%** | 1,845 | 651 | **235,529** |
| **`ALL`** | `ALL_FORMATS (0 NULL / 0 malformed)` | MIXED (UTC + IST) | **`340,249`** | **100.00%** | **3,702** | **900** | **335,647** |

### Format & Data Quality Checks on `data/raw/orders.csv`
- **Total raw rows:** **`340,249`**
- **Explicit UTC (`YYYY-MM-DDTHH:MM:SSZ`):** **`102,224`** rows (`0` unparseable) — 100% originate from **`source_system = 'legacy_pos'`**.
- **Any UTC marker check (`Z`, `+00:00`, or `UTC`):** **`102,224`** rows (exact match).
- **Naive IST (`YYYY-MM-DD HH:MM:SS`):** **`238,025`** rows (`0` unparseable) — 100% originate from **`source_system = 'app'`**.
- **`NULL`, empty, malformed, or unexpected formats:** **`0`** rows.
- **Reconciliation:** `102,224 + 238,025 + 0 + 0 =` **`340,249`** (exact match).
- **Raw timestamp ranges:**
  - `legacy_pos` (UTC): `2026-08-03 00:30:34+00:00` to `2026-11-22 23:33:47+00:00` (= `2026-08-03 06:00:34` to `2026-11-23 05:03:47` IST)
  - `app` (naive IST): `2026-08-03 06:00:31` to `2026-11-23 04:33:26` IST

---

## 3. Raw UTC Count vs. Post-Cleaning Count (Do Not Confuse)

| Stage | `legacy_pos` (UTC-origin) Rows | Notes |
|---|---:|---|
| **Raw `data/raw/orders.csv` *(Q11 Answer)*** | **`102,224`** | Exact raw row count stamped in UTC |
| Less: duplicate UTC rows removed (`duplicate_rows_removed.csv`) | −1,857 | `1,852` non-test + `5` test duplicate copies |
| Less: unique QA test UTC orders quarantined (`test_orders_quarantine.csv`) | −249 | From `254` raw test UTC rows (`5` already counted above) |
| **Surviving production rows in MySQL `zippto_night_owl.orders`** | **`100,118`** | Verified by `SUM(is_utc_raw = 1)` and `SUM(created_at_raw LIKE '%Z')` |

*(Supporting SQL check in `sql/analysis/11_raw_utc_timestamp_rows.sql` confirmed `legacy_pos = 100,118` and `app = 235,529` in `zippto_night_owl.orders`, with `0` discrepancies between `is_utc_raw` and the trailing `Z` character.)*

---

## 4. Why Timezone Normalization Was Essential Before Night/Day Metrics

India Standard Time (**IST**) is **`UTC +05:30`**. In the raw `legacy_pos` feed, the **00:00–03:59 IST Night Owl window** appears as **`18:30–22:29 UTC`** the previous evening, while morning hours **`05:30–09:29 IST`** appear as **`00:00–03:59 UTC`**.

Direct check on all `102,224` raw UTC rows shows what would have happened without converting UTC → IST:
- **`10,206` actual Night rows** (`00:00–03:59 IST`) would have been **wrongly classified as Day**.
- **`7,504` actual Day rows** (`05:30–09:29 IST`) would have been **wrongly classified as Night**.

That would have corrupted **Q3** (night order share), **Q4** (AOV), **Q5** (on-time %), **Q6/Q7** (contribution margin & night rider cost tier), **Q8** (night repeat rate), **Q9** (refund rate), and **Q12** (experiment lift), as well as preventing `1,547` cross-system duplicate pairs (`app` IST vs. `legacy_pos` UTC) from matching during deduplication.
