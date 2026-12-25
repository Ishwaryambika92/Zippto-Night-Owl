# Zippto Night Owl — TMDL Script Validation Report

> **Validated Output:** [add_missing_measures_corrected.tmdl](file:///D:/ISHU/Zippto-Night-Owl/scripts/power_bi/add_missing_measures_corrected.tmdl)
> **Source Script:** [add_missing_measures.tmdl](file:///D:/ISHU/Zippto-Night-Owl/scripts/power_bi/add_missing_measures.tmdl)
> **Target Table:** Existing `DimMeasures` table (no new measure table created)
> **Parser Status:** **Static-validated only — NOT yet tested inside Power BI Desktop TMDL View.**

---

## 1. Measure Count Summary

| Category | Count |
|---|---:|
| Existing measures preserved in `DimMeasures` (`Total Orders`, `Night Orders`, `Day Orders`, `Night Order Share %`) | **4** |
| New measures in `add_missing_measures_corrected.tmdl` | **70** |
| Expected final measure count in `DimMeasures` | **74** |

### Breakdown by Display Folder

| Display Folder | Measure Count |
|---|---:|
| `01_Orders_and_GMV` | 14 |
| `02_Operations_and_Quality` | 12 |
| `03_Unit_Economics_Formula1` | 19 |
| `03b_Sensitivity_Benchmarks` | 4 |
| `04_Customers_and_Repeat` | 7 |
| `05_Experiment_ITT` | 14 |
| **Total** | **70** |

---

## 2. Issues Detected in Original Script (`add_missing_measures.tmdl`)

1. **Leading `//` Header Comment Block (Lines 1–9):**
   - Contained 9 lines of explanatory `//` comments (including em-dash `—` and manual Power BI Desktop instructions) before `createOrReplace`.
   - Removed to avoid any parser incompatibility in Power BI Desktop TMDL View.
2. **Mixed Tab + Space Indentation Inside DAX Code Blocks (196 lines):**
   - All 70 multi-line DAX bodies used 3 tabs (`\t\t\t`) followed by 4-space or 8-space inner indentation (`\t\t\t    `, `\t\t\t        `).
   - Normalized to pure tab indentation (`\t\t\t` base + 1 tab per 4 spaces) so the entire file uses uniform tab-only indentation.

---

## 3. Corrections Made in `add_missing_measures_corrected.tmdl`

- Removed all 9 leading `//` comment lines and the following blank line so the script begins cleanly on **Line 1** with `createOrReplace`.
- Preserved the canonical Power BI TMDL script structure:
  - Line 1: `createOrReplace`
  - Line 2: *(blank line)*
  - Line 3: `ref table DimMeasures`
  - Line 4: *(blank line)*
  - Measures indented **1 tab** (`\t`) under `ref table DimMeasures`
  - Multi-line DAX bodies fenced with triple backticks (`` ``` ``), closing fence at **3 tabs** (`\t\t\t`)
  - `formatString:` and `displayFolder:` properties indented **2 tabs** (`\t\t`) under each `measure`
- Converted all **196** mixed tab+space lines inside DAX expressions to pure tabs.
- Preserved **all 70** measure names, DAX formulas, `formatString` values, and `displayFolder` values verbatim (whitespace-normalized equivalence check: **0 diffs**).
- Preserved UTF-8 encoding without BOM and uniform CRLF line endings (**664 lines**, **664 CRLF**, **0 LF-only**, **0 trailing spaces**).

---

## 4. Validation Results (Static Checks)

| Check | Result | Status |
|---|---|---|
| Total new measures | `70` (expected final: `74` with 4 existing) | PASS |
| Duplicate measure names | `0` | PASS |
| Overlap with existing 4 measures | `0` | PASS |
| Missing `formatString` properties | `0` | PASS |
| Missing `displayFolder` properties | `0` | PASS |
| Missing measure dependencies | `0` (all refs resolve to the 4 existing + 70 new measures, or `ADDCOLUMNS` temp cols `NightOrders`/`DayOrders`) | PASS |
| Circular measure dependencies | `0` | PASS |
| Invalid `Table[Column]` references vs. model schema | `0` (checked against `DimDate`, `FactStoreNights`, `business_costs`, `delivered_orders`, `experiment_assignment`, `rider_hourly_cost`, `stores`) | PASS |
| `stores[night_enabled]` numeric comparison | `stores[night_enabled] = 1` in `Orders per Store-Hour` (0 Boolean comparisons) | PASS |
| Post-launch filters in customer & break-even measures | `KEEPFILTERS( DimDate[is_since_launch] = 1 )` verified in `Break-Even Night Orders`, `Night Customers (1+)`, `Repeat Night Customers (2+)`, `Day Repeat Rate %`, `Avg Night Orders per Customer` | PASS |
| Experiment `TREATAS` & assigned-user denominator | `TREATAS( VALUES( experiment_assignment[customer_id] ), delivered_orders[customer_id] )` and `[Assigned Users] = COUNTROWS( experiment_assignment )` preserved | PASS |
| Formula 1 contribution-margin accounting | `GrossMarginRate * ( [Net GMV] - [Total Discount] ) + [Total Delivery Fee]` and `[Net Revenue (Formula 1)] - [Total Cost (Formula 1)]` preserved | PASS |
| Parentheses balance across all 70 measures | `0` mismatches | PASS |
| Double-quote balance across all 70 measures | `0` odd-count measures | PASS |
| Code-fence (`` ``` ``) balance | `0` (70 open, 70 close) | PASS |
| Leading `//` comment lines | `0` | PASS |
| Mixed tab+space leading indentation | `0` | PASS |
| Trailing whitespace | `0` | PASS |
| Equivalence with `power_bi_missing_dax_measures.md` | `70 / 70` names and formulas match exactly | PASS |

### Referenced Tables & Format Strings Verified

- **Tables referenced:** `DimDate`, `FactStoreNights`, `business_costs`, `delivered_orders`, `experiment_assignment`, `rider_hourly_cost`, `stores`.
- **Format strings (70 total):**
  - `"₹"#,##0.00` (29)
  - `#,##0` (14)
  - `0.00%` (12)
  - `0.00` (4)
  - `0.0000` (3)
  - `#,##0.00` (2)
  - `+"₹"#,##0.00;-"₹"#,##0.00;"₹"0.00` (2)
  - `+0.00" pp";-0.00" pp";0.00" pp"` (2)
  - `+0.00%;-0.00%;0.00%` (1)
  - `+0.0000;-0.0000;0.0000` (1)

---

## 5. Remaining Limitations

1. **Not Parser-Validated in Power BI Desktop:** All checks above were performed via static inspection and Python validation scripts. **No PBIX, MySQL, `.env`, or CSV files were opened or modified.** You must paste the corrected script into Power BI Desktop **TMDL View**, inspect the preview for zero red squiggles/warnings, and click **Apply** to confirm live parser acceptance.
2. **Existing 4 Measures Not Inspected Live:** Compatibility with `Total Orders`, `Night Orders`, `Day Orders`, and `Night Order Share %` assumes their exact names match the prompt and that no other table contains conflicting measure names.
3. **`stores[night_enabled]` Data Type Alignment:** The script uses numeric comparison `stores[night_enabled] = 1` as instructed. Note that the reference M query in [power_bi_model_implementation_guide.md](file:///D:/ISHU/Zippto-Night-Owl/docs/analysis/power_bi_model_implementation_guide.md) converts `night_enabled` to `type logical` (`true`/`false`). Confirm that `stores[night_enabled]` in your live `.pbix` is stored as numeric (`1`/`0`) before applying; otherwise Power BI will report a type mismatch on `Orders per Store-Hour`.
4. **Documentation Note (`power_bi_dax_measures.md`):** The older reference doc [power_bi_dax_measures.md](file:///D:/ISHU/Zippto-Night-Owl/docs/analysis/power_bi_dax_measures.md) omits `KEEPFILTERS( DimDate[is_since_launch] = 1 )` on `Night Customers (1+)`, `Repeat Night Customers (2+)`, `Day Repeat Rate %`, and `Avg Night Orders per Customer`. The newer [power_bi_missing_dax_measures.md](file:///D:/ISHU/Zippto-Night-Owl/docs/analysis/power_bi_missing_dax_measures.md) and both TMDL scripts include those post-launch filters and match each other 100%.
5. **TMDL Format String Serialization:** Currency format strings containing leading quotes (e.g., `"₹"#,##0.00`, `+"₹"#,##0.00;-"₹"#,##0.00;"₹"0.00`) are preserved as written. Confirm in Power BI Desktop TMDL View preview that none trigger a property-value syntax warning.

---

## 6. Safety Confirmation

- `Zippto_Night_Owl_Dashboard.pbix`: **Not opened, modified, or saved.**
- MySQL database: **Not connected or modified.**
- `.env`: **Not modified.**
- Source CSV files: **Not modified.**
- Semantic model write operations: **None executed.**
