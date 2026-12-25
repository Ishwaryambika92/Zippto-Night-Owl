# Zippto Night Owl — Duplicate Order ID Investigation (Phase 2)

> **Status:** Read-only investigation completed on `data/raw/orders.csv`.
> **Important:** No raw rows have been deleted or modified yet.
> **Inspection Script:** `scripts/investigate_cleaning_design.py`

---

## 1. Executive Summary

Raw `orders.csv` contains **340,249 rows** representing **336,547 unique `order_id` values**, leaving **3,702 extra rows** (**3,702 unique `order_id`s**, each appearing **exactly 2 times** = **7,404 total rows involved**; zero `order_id`s appear 3 or more times).

Crucially, **only 1,133 pairs are exact 15-column duplicates**. The remaining **2,569 pairs (5,138 rows)** are **non-identical duplicates** where the two rows differ in `city`, `created_at`, and/or `source_system`.

However, deep inspection proves that **zero true business conflicts exist** among those 2,569 non-identical pairs:
- Once raw `city` strings are standardized and `legacy_pos` UTC timestamps are converted to IST (`+05:30`), **0 pairs differ in standardized city**, **0 pairs differ in IST timestamp**, and **0 pairs differ in any financial, customer, store, rider, SLA, or status column**.
- Therefore, **blindly deleting duplicates in arbitrary CSV row order would leave messy city spellings or UTC-formatted rows behind**, whereas **normalizing first and applying deterministic source-system priority** resolves 100% of duplicate pairs cleanly and reproducibly.

---

## 2. Complete Classification of All 3,702 Duplicate Pairs

Grouping the 7,404 involved rows by `order_id` produces 4 mutually exclusive categories:

| Category | Duplicate Pairs | Rows Involved | Extra Rows | Description |
|---|---:|---:|---:|---|
| **1. Exact Identical Pairs** | **1,133** | 2,266 | 1,133 | All 15 columns are completely identical |
| **2. City Variant Only** | **1,022** | 2,044 | 1,022 | Same `source_system` & `created_at`, different raw `city` spelling |
| **3. Source System & Timestamp Only** | **775** | 1,550 | 775 | Same raw `city`, one row `app` (IST) and one row `legacy_pos` (UTC) |
| **4. Both City & Source/Timestamp** | **772** | 1,544 | 772 | Differs in both raw `city` AND `source_system` (`app` IST vs. `legacy_pos` UTC) |
| **Total** | **3,702** | **7,404** | **3,702** | **All non-identical pairs total `2,569` (`1,022 + 775 + 772`)** |

### Breakdown by `status` and `is_test`

| `status` | 1. Exact Identical | 2. City Variant Only | 3. Source & TS Only | 4. Both City & Source/TS | Total Pairs |
|---|---:|---:|---:|---:|---:|
| `DELIVERED` | 1,053 | 965 | 730 | 729 | **3,477** |
| `REFUNDED` | 42 | 31 | 26 | 24 | **123** |
| `CANCELLED` | 38 | 26 | 19 | 19 | **102** |
| **Total** | **1,133** | **1,022** | **775** | **772** | **3,702** |

| `is_test` | 1. Exact Identical | 2. City Variant Only | 3. Source & TS Only | 4. Both City & Source/TS | Total Pairs |
|---|---:|---:|---:|---:|---:|
| `False` (Production) | 1,127 | 1,015 | 774 | 769 | **3,685** |
| `True` (QA Test) | 6 | 7 | 1 | 3 | **17** |
| **Total** | **1,133** | **1,022** | **775** | **772** | **3,702** |

*(Among the 17 duplicate `is_test=True` pairs: `16` are `DELIVERED` and `1` is `CANCELLED`.)*

---

## 3. Exact Duplicate Records (`1,133` Pairs)

Of the `1,133` exact identical duplicate pairs:
- **`953` pairs** originate from `app` (`888` `DELIVERED`, `34` `REFUNDED`, `31` `CANCELLED`).
- **`180` pairs** originate from `legacy_pos` (`165` `DELIVERED`, `8` `REFUNDED`, `7` `CANCELLED`).

### Real Examples from `data/raw/orders.csv`

| Raw Row Index | `order_id` | `store_id` | `city` | `created_at` | `source_system` | `status` | `gmv` | `is_test` |
|---:|---|---|---|---|---|---|---:|---|
| `43054` | `O0000987` | `SHYD06` | `Hyderabad` | `2026-08-05 20:18:58` | `app` | `DELIVERED` | 529.04 | `False` |
| `157414` | `O0000987` | `SHYD06` | `Hyderabad` | `2026-08-05 20:18:58` | `app` | `DELIVERED` | 529.04 | `False` |
| `63375` | `O0001063` | `SMUM03` | `Mumbai` | `2026-08-03T14:53:50Z` | `legacy_pos` | `DELIVERED` | 753.14 | `False` |
| `265420` | `O0001063` | `SMUM03` | `Mumbai` | `2026-08-03T14:53:50Z` | `legacy_pos` | `DELIVERED` | 753.14 | `False` |

**Why this happens & resolution:** Likely duplicate ingestion/retry events where the exact same record was written twice. After standardizing `city` and `created_at_ist`, keeping one deterministic row removes the extra copy with zero information loss.

---

## 4. Non-Identical Duplicate Investigation (`2,569` Pairs)

### 4.1 Type 2 — City Variant Only (`1,022` Pairs)
Both rows come from the exact same `source_system` and `created_at`, but at least one row uses an alias, lowercase spelling, or trailing space in `city`.

**Real Examples:**

| Raw Row Index | `order_id` | `store_id` | Raw `city` | Standardized `city_std` | `created_at` | `source_system` | `status` | `gmv` |
|---:|---|---|---|---|---|---|---|---:|
| `260779` | `O0001556` | `SHYD00` | `'Hyderabad'` | `Hyderabad` | `2026-08-04T12:57:01Z` | `legacy_pos` | `DELIVERED` | 417.97 |
| `45971` | `O0001556` | `SHYD00` | `'hyderabad '` | `Hyderabad` | `2026-08-04T12:57:01Z` | `legacy_pos` | `DELIVERED` | 417.97 |
| `68203` | `O0001690` | `SBEN00` | `'Bangalore'` | `Bengaluru` | `2026-08-06T12:00:09Z` | `legacy_pos` | `DELIVERED` | 556.66 |
| `228117` | `O0001690` | `SBEN00` | `'Bengaluru'` | `Bengaluru` | `2026-08-06T12:00:09Z` | `legacy_pos` | `DELIVERED` | 556.66 |
| `237750` | `O0007078` | `SGUR03` | `'Gurugram'` | `Gurugram` | `2026-08-07 18:33:47` | `app` | `CANCELLED` | 494.30 |
| `28507` | `O0007078` | `SGUR03` | `'gurugram'` | `Gurugram` | `2026-08-07 18:33:47` | `app` | `CANCELLED` | 494.30 |
| `12847` | `T0007163` | `SGUR06` | `'Gurgaon'` | `Gurugram` | `2026-08-03 13:36:26` | `app` | `DELIVERED` (`is_test=True`) | 1.00 |
| `197939` | `T0007163` | `SGUR06` | `'Gurugram'` | `Gurugram` | `2026-08-03 13:36:26` | `app` | `DELIVERED` (`is_test=True`) | 1.00 |

**Key lesson:** Look at row `45971` (`'hyderabad '`) vs. `260779` (`'Hyderabad'`) or `68203` (`'Bangalore'`) vs. `228117` (`'Bengaluru'`): if we ran `drop_duplicates(subset=["order_id"], keep="first")` *before* fixing `city`, row `68203` appears earlier in the file and would keep `'Bangalore'`! Standardizing `city` **before** deduplication eliminates this hazard.

---

### 4.2 Type 3 — Source System & Timestamp Only (`775` Pairs)
One row was emitted by `app` (in IST) and the other row was emitted by `legacy_pos` (in UTC). Notice how the raw strings look 5 hours 30 minutes apart, yet convert to the **exact same second in IST**.

**Real Examples:**

| Raw Row Index | `order_id` | `store_id` | `city` | Raw `created_at` | Converted `created_at_ist` | `source_system` | `status` | `gmv` |
|---:|---|---|---|---|---|---|---|---:|
| `226239` | `O0000131` | `SGUR06` | `Gurugram` | `2026-08-07 06:21:08` | `2026-08-07 06:21:08` | `app` | `DELIVERED` | 689.88 |
| `138344` | `O0000131` | `SGUR06` | `Gurugram` | `2026-08-07T00:51:08Z` | `2026-08-07 06:21:08` | `legacy_pos` | `DELIVERED` | 689.88 |
| `49000` | `O0000206` | `SBEN02` | `Bengaluru` | `2026-08-04 13:51:29` | `2026-08-04 13:51:29` | `app` | `DELIVERED` | 352.27 |
| `185622` | `O0000206` | `SBEN02` | `Bengaluru` | `2026-08-04T08:21:29Z` | `2026-08-04 13:51:29` | `legacy_pos` | `DELIVERED` | 352.27 |

Notice `O0000131`: `00:51:08 UTC + 05:30 = 06:21:08 IST`. They are dual-system logs of the **same single order**.

---

### 4.3 Type 4 — Both City Variant AND Source System/Timestamp (`772` Pairs)
Both raw `city` AND `source_system` + `created_at` differ between the two copies (total cross-system pairs = `775 + 772 = 1,547`).

**Real Examples (including a `REFUNDED` `-R` duplicate pair):**

| Raw Row Index | `order_id` | `store_id` | Raw `city` | `city_std` | Raw `created_at` | `created_at_ist` | `source_system` | `status` | `gmv` |
|---:|---|---|---|---|---|---|---|---|---:|
| `86886` | `O0000129` | `SMUM00` | `'mumbai'` | `Mumbai` | `2026-08-03 07:09:24` | `2026-08-03 07:09:24` | `app` | `DELIVERED` | 473.98 |
| `162194` | `O0000129` | `SMUM00` | `'Mumbai'` | `Mumbai` | `2026-08-03T01:39:24Z` | `2026-08-03 07:09:24` | `legacy_pos` | `DELIVERED` | 473.98 |
| `152010` | `O0000438` | `SGUR05` | `'gurugram'` | `Gurugram` | `2026-08-06 12:10:45` | `2026-08-06 12:10:45` | `app` | `DELIVERED` | 408.22 |
| `177831` | `O0000438` | `SGUR05` | `'Gurugram'` | `Gurugram` | `2026-08-06T06:40:45Z` | `2026-08-06 12:10:45` | `legacy_pos` | `DELIVERED` | 408.22 |
| `104518` | `O0013109-R` | `SBEN05` | `'Bangalore'` | `Bengaluru` | `2026-08-06 16:59:06` | `2026-08-06 16:59:06` | `app` | `REFUNDED` | -178.48 |
| `100724` | `O0013109-R` | `SBEN05` | `'Bengaluru'` | `Bengaluru` | `2026-08-06T11:29:06Z` | `2026-08-06 16:59:06` | `legacy_pos` | `REFUNDED` | -178.48 |

#### Why we cannot blindly prefer `app` before city standardization:
Among the `1,547` cross-system duplicate pairs (`app` vs. `legacy_pos`):

| `source_system` | Messy Raw `city` | Canonical Raw `city` | Total |
|---|---:|---:|---:|
| `app` | 486 | 1,061 | 1,547 |
| `legacy_pos` | 497 | 1,050 | 1,547 |

Both systems contain raw city inconsistencies (~31–32% messy). Therefore, **city standardization and UTC→IST conversion MUST happen before deduplication**.

---

## 5. Verification of Remaining Columns Across All 3,702 Pairs

After computing `city_std` and `created_at_ist` on all 7,404 duplicate rows:
- Pairs differing in `city_std`: **0**
- Pairs differing in `created_at_ist`: **0**
- Pairs differing in `customer_id`, `store_id`, `rider_id`, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `promised_minutes`, `delivered_minutes`, or `is_test`: **0**

Every single duplicate pair in `orders.csv` represents **one identical real-world transaction**.

---

## 6. Deterministic Source-System Reconciliation Strategy

To guarantee that deduplication always produces the **exact same output regardless of row ordering** in the CSV:

1. **Normalize before deduplicating:**
   - Compute `city_std` from `city` using the canonical city lookup table.
   - Compute `created_at_ist` from `created_at` + `source_system` (`app` preserved as IST; `legacy_pos` converted from UTC to IST).
   - Preserve raw audit columns (`city_raw`, `created_at_raw`, `is_utc_raw`, `source_row_index`).
2. **Assign deterministic priority score per row:**
   - `source_priority`: **`app` = 1**, **`legacy_pos` = 2** (prefer native IST primary app record over legacy UTC feed when both exist).
   - `raw_city_is_canonical`: **`0` if `city_raw` is already canonical** (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`), **`1` otherwise** (tie-breaker when both rows have the same `source_system`, such as the 1,022 Type 2 pairs).
   - `source_row_index`: Original 0-based row number in `data/raw/orders.csv` (final tie-breaker for exact identical pairs).
3. **Assert zero semantic conflict before dropping:**
   - Programmatically assert that within every duplicate `order_id` group, `nunique(dropna=False) == 1` on `city_std`, `created_at_ist`, `customer_id`, `store_id`, `rider_id`, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `promised_minutes`, `delivered_minutes`, and `is_test`. If any future dataset introduced a real conflict, the pipeline fails loudly rather than silently dropping conflicting data.
4. **Sort & deduplicate deterministically:**
   - Sort by `["order_id", "source_priority", "raw_city_is_canonical", "source_row_index"]`.
   - Record audit metadata (`duplicate_row_count` seen for that `order_id` and `duplicate_sources_seen`, e.g., `"app,legacy_pos"`).
   - Keep `first` per `order_id` and write the **3,702 removed rows** to a separate audit log (`data/audit/duplicate_rows_removed.csv`) for full traceability (answering Question 10 cleanly).

---

## 7. Beginner-Friendly Explanation of the Investigation Code

In [scripts/investigate_cleaning_design.py](file:///d:/ISHU/Zippto-Night-Owl/scripts/investigate_cleaning_design.py):
- `orders.duplicated(subset=["order_id"], keep=False)` marks **both** rows of every repeated `order_id` (`True` for all `7,404` rows) so we can inspect pairs side-by-side instead of blindly dropping them.
- `dups.iloc[::2]` and `dups.iloc[1::2]` split the sorted duplicate rows into "first row of each pair" (`even`) and "second row of each pair" (`odd`), allowing column-by-column comparison across all 3,702 pairs.
- `assert (even["order_id"] == odd["order_id"]).all()` verifies our assumption that every duplicated ID occurs in pairs (no triples or quadruples).
- `even[col].eq(odd[col]) | (even[col].isna() & odd[col].isna())` safely checks whether two rows match even when a column has missing values (`NaN == NaN` is normally `False` in Pandas, so checking `isna()` on both sides avoids false mismatches).
- `pd.crosstab(...)` builds clear contingency tables breaking down conflict types by `status` and `is_test`.
