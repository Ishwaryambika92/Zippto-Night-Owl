# Zippto Night Owl — Power BI DAX & TMDL Validation Report

> **Status:** **PASS — READY FOR POWER BI TMDL VIEW** *(Not yet applied to `Zippto_Night_Owl_Dashboard.pbix`.)*
> **Audited & Updated Files:**
> - [power_bi_missing_dax_measures.md](file:///D:/ISHU/Zippto-Night-Owl/docs/analysis/power_bi_missing_dax_measures.md)
> - [add_missing_measures.tmdl](file:///D:/ISHU/Zippto-Night-Owl/scripts/power_bi/add_missing_measures.tmdl) (`19,210` bytes)
> **Safety:** `Zippto_Night_Owl_Dashboard.pbix`, MySQL (`zippto_night_owl`), `datatrust360`, and all CSVs remain untouched.

---

## 1. Corrections Applied During This Audit

| # | Item | Issue Found | Correction Applied |
|---:|---|---|---|
| 1 | **`Night Customers (1+)`** | Did not enforce `is_since_launch = 1` inside DAX | Added `KEEPFILTERS( DimDate[is_since_launch] = 1 )` |
| 2 | **`Repeat Night Customers (2+)`** | Did not enforce `is_since_launch = 1`; used `SUMMARIZE` with inline count | Switched to `ADDCOLUMNS( CALCULATETABLE( VALUES( delivered_orders[customer_id] ), KEEPFILTERS( DimDate[is_since_launch] = 1 ), rider_hourly_cost[is_night] = 1 ), "NightOrders", CALCULATE( [Night Orders], KEEPFILTERS( DimDate[is_since_launch] = 1 ) ) )` |
| 3 | **`Day Repeat Rate %`** | **Live mixed-date bug:** pre-launch contains `143,255` Day orders, so selecting all 16 weeks changed the Day repeat benchmark | Added `KEEPFILTERS( DimDate[is_since_launch] = 1 )` with the same clean `ADDCOLUMNS` + `CALCULATETABLE` pattern reusing `[Day Orders]` |
| 4 | **`Avg Night Orders per Customer`** | Numerator `[Night Orders]` lacked `KEEPFILTERS( DimDate[is_since_launch] = 1 )`, risking mismatch with post-launch denominator | Wrapped numerator in `CALCULATE( [Night Orders], KEEPFILTERS( DimDate[is_since_launch] = 1 ) )` |
| 5 | **`add_missing_measures.tmdl` indentation** | `ref table DimMeasures` was indented 1 tab under `createOrReplace` instead of indent level `0` | Regenerated with canonical TMDL View syntax: `createOrReplace` (0 tabs), `ref table DimMeasures` (0 tabs), `measure` (1 tab), `formatString`/`displayFolder` (2 tabs), DAX body/closing ```` ``` ```` (3 tabs) |
| 6 | **`Orders per Store-Hour` `night_enabled` type** | Used Boolean `stores[night_enabled] = TRUE()` against numeric `1`/`0` column | Replaced with `stores[night_enabled] = 1` across `add_missing_measures.tmdl`, `power_bi_missing_dax_measures.md`, `power_bi_dax_measures.md`, and `power_bi_dashboard_build_guide.md` |

---

## 2. 10-Point Automated Validation Results

| # | Check | Result | Evidence |
|---:|---|---|---|
| 1 | **Total missing measures** | **PASS (`70`)** | `14 + 12 + 19 + 4 + 7 + 14 = 70` across 6 display folders |
| 2 | **Existing 4 measures preserved** | **PASS (`0` overlap)** | `Total Orders`, `Night Orders`, `Day Orders`, `Night Order Share %` are NOT recreated; dynamic `Hour Band Order Share %` kept separately |
| 3 | **Duplicate measure names** | **PASS (`0`)** | All 70 names unique within script and across existing 4 |
| 4 | **Missing / unresolved dependencies** | **PASS (`0`)** | Every standalone `[Measure]` resolves to an existing or generated measure (zero leftover `[Delivered Orders]`, `[Night Delivered Orders]`, or `[Day Delivered Orders]`) |
| 5 | **Definition order (forward refs)** | **PASS (`0`)** | Zero forward references — every measure is defined after all measures it depends on |
| 6 | **DAX syntax checks** | **PASS (`0` errors)** | Balanced parentheses and quotes across all 70 expressions |
| 7 | **TMDL syntax checks** | **PASS (`0` errors)** | `measures=70`, `ref table DimMeasures` at level `0`, `createOrReplace` at level `0`, `70` matching ```` ``` ```` open/close blocks, `70` `formatString`, `70` `displayFolder`, `0` new `table` statements |
| 8 | **Post-launch date-filter logic** | **PASS (`5/5`)** | `KEEPFILTERS( DimDate[is_since_launch] = 1 )` verified in `Night Customers (1+)`, `Repeat Night Customers (2+)`, `Day Repeat Rate %`, `Avg Night Orders per Customer`, and `Break-Even Night Orders` |
| 9 | **Unit economics (Formula 1 + sensitivity)** | **PASS** | Python reconciliation against `06_contribution_margin_night_vs_day.csv`: Night `Net Rev = ₹3,253,201.95`, `CM = -₹714,893.05`; Day `Net Rev = ₹19,736,432.55`, `CM = +₹13,699,481.55`. Formula 1b & 2 isolated in `03b_Sensitivity_Benchmarks` |
| 10 | **Experiment ITT validation** | **PASS** | Exact unrounded calculation `(15,754 / 21,098) / (13,589 / 20,902) - 1 = 0.148549978189...` (**`14.8549978%`**). Rounds consistently to **`14.85%`** at two decimal places and **`14.8550%`** at four decimal places. *Reconciliation note:* `outputs/sql_results/12_night_orders_per_assigned_user_experiment.csv` reports `14.86` (`+0.01 pp` rounding discrepancy from intermediate rounding in the SQL export); the underlying formula and data remain unchanged, and Power BI DAX computes the exact unrounded ratio (`14.85%` at `0.00%`). Uses `TREATAS`, preserves all `42,000` assigned users, and never labels metrics as "conversion rate" |

---

## 3. Ready-to-Apply Checklist (Manual Step for You)

1. Open **`Zippto_Night_Owl_Dashboard.pbix`** in Power BI Desktop.
2. Click **TMDL View** (left sidebar icon below Model View).
3. Copy and paste the full contents of [add_missing_measures.tmdl](file:///D:/ISHU/Zippto-Night-Owl/scripts/power_bi/add_missing_measures.tmdl).
4. Review the preview — confirm all **70** measures target **`DimMeasures`** and none of your 4 existing measures (`Total Orders`, `Night Orders`, `Day Orders`, `Night Order Share %`) are modified.
5. Click **Apply** and check for zero red squiggles or warnings before clicking **Save**.
6. Reconcile visual cards against Section 7 of [power_bi_dax_measures.md](file:///D:/ISHU/Zippto-Night-Owl/docs/analysis/power_bi_dax_measures.md).
