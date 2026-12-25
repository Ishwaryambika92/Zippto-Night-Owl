# Zippto Night Owl — Data Cleaning Design & Strategy (Phase 2)

> **Status:** DESIGN PROPOSAL ONLY — **Awaiting user approval before execution.**
> **Non-Destructive Guarantee:** Files inside `data/raw/` will **never** be modified or overwritten. When approved in Phase 3, cleaned outputs and audit logs will be written to new folders (`data/cleaned/` and `data/audit/`).
> **Supporting Investigation:** `scripts/investigate_cleaning_design.py` and `docs/duplicate_investigation.md`.

---

## 1. Confirmed Raw Baseline & Design Goals

From Phase 1 & Phase 2 read-only inspections on `data/raw/`:
- `orders.csv`: **340,249** raw rows (`336,547` unique `order_id`s)
  - Duplicate `order_id` extra rows: **3,702** (`1,133` exact pairs + `2,569` non-identical pairs)
  - Raw `city` representations: **13** distinct strings (`20,665` rows have trailing whitespace)
  - UTC timestamp rows (`legacy_pos`): **102,224** (`YYYY-MM-DDTHH:MM:SSZ`)
  - IST timestamp rows (`app`): **238,025** (`YYYY-MM-DD HH:MM:SS`)
  - Test order rows (`is_test == True`): **917** raw rows (`900` unique `order_id`s; `17` duplicate pairs)
  - Order statuses (raw): `DELIVERED` (**321,328**), `REFUNDED` (**10,128**), `CANCELLED` (**8,793**)
  - Missing `delivered_minutes`: **18,921** (`8,793` `CANCELLED` + `10,128` `REFUNDED`)
  - Missing `promo_code`: **280,899** (100% co-occurring with `discount == 0.0`)
- Dimension & lookup tables (`customers.csv`, `stores.csv`, `riders.csv`, `experiment_assignment.csv`, `cost_rider_by_hour.csv`): **0** exact duplicates, **0** primary-key duplicates, **0** missing values, **0** messy city strings.

**Why order of operations matters:**
1. Record raw lineage flags (`is_utc_raw`, `city_raw`, `created_at_raw`, `source_row_index`) **first**, before any transformations.
2. Standardize `city` and convert UTC → IST **before** deduplicating, because `2,569` duplicate pairs differ only in raw `city` or `source_system`/`created_at`.
3. Deduplicate deterministically (preserving an audit log of removed rows) and assert zero business-column conflicts.
4. Separate `is_test == True` rows into a quarantine table (never discarding them silently, never letting `gmv = 1.0` / `C_TEST_QA` pollute production metrics).
5. Reconcile `REFUNDED` (`-R`) rows back to their parent `DELIVERED` orders while preserving both event-level and order-level views.

---

## 2. Proposed Pipeline Architecture (Bronze → Silver + Audit)

```
data/raw/  (READ-ONLY — NEVER MODIFIED)
   │
   ▼
[Step 1] Snapshot raw audit counts & attach lineage columns
   │
   ▼
[Step 2] Standardize `city` (13 raw strings -> 4 canonical cities)
   │
   ▼
[Step 3] Normalize `created_at` to IST (`legacy_pos` UTC->IST; `app` preserved as IST)
   │
   ▼
[Step 4] Deterministic deduplication by `order_id` -> quarantine 3,702 removed rows
   │
   ▼
[Step 5] Separate `is_test == True` -> quarantine 900 unique test orders (917 raw rows)
   │
   ▼
[Step 6] Reconcile `-R` refunds to parent `DELIVERED` orders & separate status views
   │
   ▼
[Step 7] Enforce missing-value policy & validate dimension tables
   │
   ▼
[Step 8] Write cleaned outputs (`data/cleaned/`) + Before/After Audit Report (`data/audit/`)
```

---

## 3. Detailed Cleaning Rules (Tasks 1–11)

### Rule 1 — Raw Lineage & UTC Flag Preservation (supports Q11)
Before altering any field:
- Add `source_row_index` (0-based original row number in `data/raw/orders.csv`).
- Copy `city` → `city_raw` and `created_at` → `created_at_raw`.
- Create `is_utc_raw = (source_system == "legacy_pos")`.
- **Audit check:** Sum of `is_utc_raw` across raw `orders.csv` equals **102,224** (verified 100% match with `YYYY-MM-DDTHH:MM:SSZ` format).

---

### Rule 2 — City Standardization (Task 5)
Map all **13 raw strings** in `orders.csv` to the **4 canonical city names** used in `customers.csv`, `stores.csv`, and `riders.csv`:

| Raw `city` (`repr`) | Raw Row Count | Canonical `city` | Rule Type |
|---|---:|---|---|
| `'Bengaluru'` | 80,300 | `'Bengaluru'` | Already canonical |
| `'bengaluru '` | 11,624 | `'Bengaluru'` | Trim whitespace + title case |
| `'Bangalore'` | 11,578 | `'Bengaluru'` | Historical city alias |
| `'BLR'` | 11,501 | `'Bengaluru'` | City abbreviation |
| `'Mumbai'` | 72,839 | `'Mumbai'` | Already canonical |
| `'mumbai'` | 15,577 | `'Mumbai'` | Lowercase |
| `'Bombay'` | 15,687 | `'Mumbai'` | Historical city alias |
| `'Gurugram'` | 42,640 | `'Gurugram'` | Already canonical |
| `'gurugram'` | 9,088 | `'Gurugram'` | Lowercase |
| `'Gurgaon'` | 9,228 | `'Gurugram'` | Historical city alias |
| `'Hyderabad'` | 42,111 | `'Hyderabad'` | Already canonical |
| `'hyderabad '` | 9,041 | `'Hyderabad'` | Trim whitespace + title case |
| `'Hyd'` | 9,035 | `'Hyderabad'` | City abbreviation |

**Validation checks verified on actual data:**
- `0` unmapped city strings (`assert orders["city"].notna().all()`).
- `0` mismatches between standardized `orders.city` and `stores.city` (on `store_id`), `riders.city` (on `rider_id`), or non-test `customers.city` (on `customer_id`).

---

### Rule 3 — Timestamp Conversion & IST Preservation (Tasks 6 & 7)
Raw `created_at` strings follow two strict patterns with **0** unparseable values:
1. **`source_system == 'legacy_pos'` (102,224 rows — UTC):**
   - Format: `YYYY-MM-DDTHH:MM:SSZ` (e.g., `2026-08-24T13:17:47Z`).
   - Action: Parse with `pd.to_datetime(..., format="%Y-%m-%dT%H:%M:%SZ", utc=True)`, convert to `"Asia/Kolkata"` (`+05:30`), and strip timezone info (`tz_localize(None)`) so all rows share a uniform naive-IST `datetime64[ns]` column (`created_at_ist`).
   - Example: `2026-08-24T13:17:47Z` → `2026-08-24 18:47:47` (IST).
2. **`source_system == 'app'` (238,025 rows — already IST):**
   - Format: `YYYY-MM-DD HH:MM:SS` (e.g., `2026-11-10 18:02:19`).
   - Action: Parse with `pd.to_datetime(..., format="%Y-%m-%d %H:%M:%S")` directly **without applying any timezone offset**, preserving existing IST timestamps intact.
3. **Derived analytical time flags (for Phase 3 consistency):**
   - `order_hour_ist = created_at_ist.dt.hour` (`0`–`23`).
   - `is_night = created_at_ist.dt.hour.isin([0, 1, 2, 3])` (represents `00:00` to `04:00` IST; confirmed `0` orders occur at exact `04:00:00` and `1` order at exact `00:00:00`, so `[00:00, 04:00)` has zero boundary ambiguity and aligns 1-to-1 with `hour in {0, 1, 2, 3}` in `cost_rider_by_hour.csv`).
   - `is_since_launch = created_at_ist >= pd.Timestamp("2026-09-28 00:00:00")`.

---

### Rule 4 — Deterministic Source-System Reconciliation & Deduplication (Tasks 2, 3 & 4)
See full evidence in [docs/duplicate_investigation.md](file:///d:/ISHU/Zippto-Night-Owl/docs/duplicate_investigation.md).
- After applying Rules 2 and 3, verify programmatically that all `3,702` repeated `order_id` pairs have **zero** differences across `city`, `created_at_ist`, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `customer_id`, `store_id`, `rider_id`, `promised_minutes`, `delivered_minutes`, and `is_test`.
- Rank rows deterministically by:
  1. `source_priority`: `'app'` → `1`, `'legacy_pos'` → `2`
  2. `raw_city_is_canonical`: `0` if `city_raw` was already canonical else `1`
  3. `source_row_index`: ascending original row number
- Keep `first` per `order_id`, reducing `340,249` raw rows → `336,547` unique `order_id`s (`3,702` duplicate rows removed: `3,685` non-test + `17` test).
- Save all `3,702` removed duplicate rows to `data/audit/duplicate_rows_removed.csv` with a `removal_reason` column (`EXACT_DUPLICATE` vs. `RECONCILED_NON_IDENTICAL_DUPLICATE`) so Question 10 ("How many duplicate order rows did you remove?") is completely transparent (reporting both **3,702 total** and **3,685 production / 17 test**).

---

### Rule 5 — Separating Test Orders (Task 8)
Inspection shows `is_test == True` identifies **917 raw rows** (**900 unique `order_id`s** after deduplicating the `17` test duplicate pairs: `870` `DELIVERED`, `30` `CANCELLED`, `0` `REFUNDED`).
- Every test row also matches `order_id.str.startswith("T")`, `customer_id == "C_TEST_QA"`, and `gmv == 1.0`.
- **Action:** Separate (do **not** silently drop without logging) all test orders into `data/audit/test_orders_quarantine.csv`, leaving **335,647** unique production rows:
  - `DELIVERED`: **316,981**
  - `REFUNDED`: **10,005**
  - `CANCELLED`: **8,661**

*(Note: Whether test rows are separated before deduplication or after deduplication, the final production set is identical: `335,647` rows.)*

---

### Rule 6 — Refund Reconciliation (`-R` Convention) & Status Treatment (Tasks 9 & 10)

#### Critical Investigation Finding (+6.00 Hour Refund Lag)
Inspecting all **10,005** deduplicated `REFUNDED` rows reveals:
- **100% (`10,005 / 10,005`)** have `order_id` ending in `"-R"`, and stripping `"-R"` links **100%** back to a unique production `DELIVERED` order with **0** mismatches in `customer_id`, `store_id`, or `city`.
- `66` are full refunds (`|refund_gmv| ≈ parent_gmv`) and `9,939` are partial refunds (`0 < |refund_gmv| < parent_gmv`). Never exceeds `parent_gmv`.
- **Crucial discovery:** Every single refund's `created_at_ist` is stamped **exactly +6.00 hours** after its parent `DELIVERED` order's `created_at_ist` (`min=6.00h, median=6.00h, max=6.00h`)! Because of that 6-hour delay:
  - **2,946** **daytime** orders (`18:00–21:59 IST`) have refund rows stamped at `00:00–03:59 IST` (**night**)!
  - **1,357** **night** orders (`00:00–03:59 IST`) have refund rows stamped at `06:00–09:59 IST` (**day**)!
  - **33** **pre-launch** orders (late `2026-09-27`) have refund rows stamped on `2026-09-28` (**since launch**)!

#### Why This Matters & How We Treat `CANCELLED` and `REFUNDED`
- **Never discard refund financial impacts:** `questions.md` requires net GMV (GMV minus refunds, Q2), contribution margin (Q6–Q7), and refund rate for night vs. day orders since launch (Q9), noting *"Refunds are separate negative rows linked by `order_id`."*
- **Link refunds via `parent_order_id`:** For every `REFUNDED` row, compute `parent_order_id = order_id.str.removesuffix("-R")`. Attach parent order attributes (`parent_created_at_ist`, `parent_is_night`, `parent_is_since_launch`, `parent_gmv`) onto the refund table AND join refund totals (`refund_gmv`, `is_refunded`, `net_gmv = gmv + refund_gmv`) onto the delivered-orders table! That way, refunds for a night order are attributed to **that night order** (and pre-launch order refunds are not falsely counted in post-launch metrics), while still retaining the raw refund timestamp (`refund_created_at_ist`) for auditability.
- **How `CANCELLED` orders (`8,661` unique non-test rows) are treated:**
  - `CANCELLED` orders were never delivered (`delivered_minutes` is `NaN`), yet `questions.md` specifies *"Answer on cleaned data: delivered orders only"* for business KPIs (Q1–Q9, Q12).
  - Therefore, **do NOT delete `CANCELLED` rows blindly**; instead, keep them in the master event table (`orders_cleaned_all.csv`) **and** isolate them into `orders_cancelled.csv` (`8,661` rows) so delivered-only tables (`orders_delivered_reconciled.csv`, `316,981` rows) cannot accidentally include cancelled GMV (`+4.9M`-ish cancelled order values) or missing delivery times!

---

### Rule 7 — Missing Value Handling Policy (Task 11)

| Table & Column | Missing Count (Raw) | Observed Pattern | Cleaning Rule | Why (Beginner-Friendly Rationale) |
|---|---:|---|---|---|
| `orders.delivered_minutes` | **18,921** (`5.5609%`) | Missing **100% exclusively** on `CANCELLED` (`8,793`) and `REFUNDED` (`10,128`) rows; `0` missing on `DELIVERED` | **Leave as `NaN`** (do NOT fill with `0`, mean, or median) | Filling `0` would falsely imply instant 0-minute deliveries (`0 <= promised_minutes`), corrupting on-time % and average delivery time. `NaN` accurately represents "not applicable / no delivery duration on event." |
| `orders.promo_code` | **280,899** (`82.5569%`) | Missing **100% exclusively** where `discount == 0.0` | **Leave as `NaN`** (and optionally add boolean `has_promo = promo_code.notna()`) | No promo code was used on those rows. Keeping `NaN` avoids inventing synthetic text; `has_promo` makes filtering safe in Python/SQL. |
| All other columns & tables | **0** | No `NaN`, no empty strings `""` | **Assert `0` nulls** | Fail pipeline loudly if any unexpected null appears. |

---

### Rule 8 — Supporting Dimension & Cost Tables
- `customers.csv` (`42,000` rows): Parse `signup_date` (`%Y-%m-%d`), assert PK uniqueness (`customer_id`) and canonical `city`.
- `experiment_assignment.csv` (`42,000` rows): Parse `assigned_at` (`%Y-%m-%d`), assert PK uniqueness and 100% 1-to-1 match with `customers.csv` (`free_delivery` = `21,098`, `control` = `20,902`).
- `stores.csv` (`28` rows): Assert PK uniqueness (`store_id`), boolean `night_enabled` (`16` True, `12` False), canonical `city`.
- `riders.csv` (`240` rows): Assert PK uniqueness (`rider_id`), canonical `city`.
- `cost_rider_by_hour.csv` (`24` rows): Assert `hour` covers `0`–`23` completely with non-negative `rider_cost_per_order`.

---

## 4. Proposed Planned Output Artifacts (Upon Phase 3 Approval)

When you approve execution, the cleaning script will generate (without touching `data/raw/`):
- **Cleaned Datasets (`data/cleaned/`):**
  1. `orders_cleaned_all.csv` — `335,647` deduplicated, non-test rows (standardized `city`, `created_at_ist`, `parent_order_id`, lineage flags) across `DELIVERED`, `REFUNDED`, `CANCELLED`.
  2. `orders_delivered_reconciled.csv` — `316,981` unique production `DELIVERED` orders with linked refund columns (`is_refunded`, `refund_order_id`, `refund_gmv`, `net_gmv`, `refund_created_at_ist`), `is_night`, `is_since_launch`, `order_hour_ist`, `is_on_time`.
  3. `orders_refunded.csv` — `10,005` unique production `REFUNDED` rows with `parent_order_id` and parent order time flags (`parent_created_at_ist`, `parent_is_night`, `parent_is_since_launch`).
  4. `orders_cancelled.csv` — `8,661` unique production `CANCELLED` rows.
  5. Cleaned/validated dimension copies (`customers_cleaned.csv`, `experiment_assignment_cleaned.csv`, `stores_cleaned.csv`, `riders_cleaned.csv`, `cost_rider_by_hour_cleaned.csv`).
- **Audit Logs & Quarantines (`data/audit/`):**
  1. `duplicate_rows_removed.csv` — `3,702` removed duplicate rows with `removal_reason`.
  2. `test_orders_quarantine.csv` — `900` deduplicated test orders (plus note of `917` raw rows).
  3. `cleaning_audit_report.md` & `cleaning_audit_summary.json` — full Before-vs-After reconciliation proof.

---

## 5. Before-and-After Audit Report Design (Task 12)

Every cleaning run will compute and verify an automated audit report comparing **Before (Raw)** vs. **After (Cleaned)**:

| Audit Metric | Before (`data/raw/orders.csv`) | Expected After Cleaning (Verified via Simulation) | Reconciliation Invariant |
|---|---:|---:|---|
| Total rows (`orders`) | 340,249 | **335,647** (`orders_cleaned_all`) | `340,249 - 3,702 (dups) - 900 (unique test) = 335,647` |
| Unique `order_id`s (incl. test) | 336,547 | **336,547** (`335,647` prod + `900` test) | Exact 1-to-1 conservation of IDs |
| Duplicate rows removed | — | **3,702** total (`3,685` prod + `17` test) | Logged in `duplicate_rows_removed.csv` |
| Test rows quarantined | 917 raw rows (`900` unique) | **0** in production tables | `900` unique in `test_orders_quarantine.csv` |
| `DELIVERED` rows | 321,328 | **316,981** | `321,328 - 3,477 (dups) - 870 (unique test) = 316,981` |
| `REFUNDED` rows | 10,128 | **10,005** | `10,128 - 123 (dups) - 0 (test) = 10,005` |
| `CANCELLED` rows | 8,793 | **8,661** | `8,793 - 102 (dups) - 30 (unique test) = 8,661` |
| Unique raw `city` strings | 13 | **4** (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`) | `0` unmapped; `0` mismatches with `stores.csv` |
| Raw UTC rows (`legacy_pos`) | 102,224 | **0** mixed timezones (`100%` IST) | `is_utc_raw.sum() == 102,224` preserved |
| Unparseable timestamps (`NaT`) | 0 | **0** | `created_at_ist.isna().sum() == 0` |
| Missing `delivered_minutes` | 18,921 (`5.56%`) | **18,666** in `orders_cleaned_all` / **0** in `orders_delivered_reconciled` | `8,661 (CANCELLED) + 10,005 (REFUNDED) = 18,666` |
| Missing `promo_code` | 280,899 (`82.56%`) | Kept as `NaN` (`discount == 0.0` only) | `assert (promo_code.isna() == (discount == 0)).all()` |
| Unmatched `-R` refunds | — | **0** (`10,005 / 10,005` linked) | `100%` parent order match |
| Positive GMV sum (gross) | 186,503,838.40 | Audited before vs. after dup/test/cancel separation | Exact rupee-level waterfall logged |
| Negative GMV sum (refunds) | -3,414,789.14 | Audited before vs. after dup removal (`123` dup refunds) | Exact rupee-level waterfall logged |

---

## 6. Proposed Python & Pandas Code Design (Beginner-Friendly Walkthrough)

> **Note:** This code blueprint illustrates the exact cleaning functions proposed for Phase 3. It has **not** been executed destructively.

```python
# 1. Preserve raw lineage BEFORE changing anything
df["source_row_index"] = df.index                      # Remembers original row position (0..340248)
df["city_raw"] = df["city"]                            # Keeps original messy city spelling for audit
df["created_at_raw"] = df["created_at"]                # Keeps original timestamp text for audit
df["is_utc_raw"] = df["source_system"].eq("legacy_pos")# Flags the 102,224 raw UTC rows (for Q11)

# 2. Standardize city names cleanly via explicit dictionary
df["city"] = df["city"].map(CITY_MAP)                  # Replaces all 13 raw strings with 4 canonical cities
assert df["city"].notna().all()                        # Fails immediately if an unknown city appears

# 3. Convert UTC timestamps to IST while preserving existing IST timestamps
df["created_at_ist"] = pd.NaT                          # Creates empty datetime column first
is_app = df["source_system"].eq("app")                 # True for rows already in IST
is_pos = df["source_system"].eq("legacy_pos")          # True for rows stamped in UTC

df.loc[is_app, "created_at_ist"] = pd.to_datetime(     # Parse app timestamps directly (no shift!)
    df.loc[is_app, "created_at_raw"],
    format="%Y-%m-%d %H:%M:%S",
)
utc_ts = pd.to_datetime(                               # Parse legacy_pos explicitly as UTC
    df.loc[is_pos, "created_at_raw"],
    format="%Y-%m-%dT%H:%M:%SZ",
    utc=True,
)
df.loc[is_pos, "created_at_ist"] = (                   # Shift +05:30 to IST, then remove tz tag
    utc_ts.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
)

# 4. Deterministic deduplication (AFTER city & timestamp normalization)
df["source_priority"] = df["source_system"].map({"app": 1, "legacy_pos": 2})
df["raw_city_not_canonical"] = (~df["city_raw"].isin(CANONICAL_CITIES)).astype(int)
df = df.sort_values(
    ["order_id", "source_priority", "raw_city_not_canonical", "source_row_index"]
)
removed_dups = df[df.duplicated(subset=["order_id"], keep="first")].copy()  # Quarantine 3,702 extra rows
df_dedup = df.drop_duplicates(subset=["order_id"], keep="first").copy()     # Keep 336,547 unique order_ids

# 5. Separate test orders (never silently deleted)
test_orders = df_dedup[df_dedup["is_test"]].copy()     # 900 unique test orders (917 raw rows)
prod_orders = df_dedup[~df_dedup["is_test"]].copy()    # 335,647 production events

# 6. Link -R refunds back to their parent DELIVERED order
refunds = prod_orders[prod_orders["status"] == "REFUNDED"].copy()
refunds["parent_order_id"] = refunds["order_id"].str.removesuffix("-R")
# Join parent timestamps/night flags onto refunds & join refund_gmv onto delivered orders
```

---

## 7. Next Step — Awaiting Your Approval

Please review:
1. [docs/duplicate_investigation.md](file:///d:/ISHU/Zippto-Night-Owl/docs/duplicate_investigation.md)
2. [docs/cleaning_strategy.md](file:///d:/ISHU/Zippto-Night-Owl/docs/cleaning_strategy.md)

Once you confirm these rules (especially the deterministic `app > legacy_pos` reconciliation rule, keeping missing `delivered_minutes` / `promo_code` as `NaN`, quarantining `is_test` & duplicates, and linking `-R` refunds to parent orders so the +6h refund lag does not misclassify day vs. night refunds), let me know and I will proceed to Phase 3: **Data Cleaning Execution & Audit Verification**.
