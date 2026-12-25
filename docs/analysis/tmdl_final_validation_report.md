# Zippto Night Owl — Final TMDL Script Validation Report

> **Final Script:** [add_missing_measures_final.tmdl](file:///D:/ISHU/Zippto-Night-Owl/scripts/power_bi/add_missing_measures_final.tmdl) (`664` lines, UTF-8 without BOM, CRLF)
> **Source Script:** [add_missing_measures.tmdl](file:///D:/ISHU/Zippto-Night-Owl/scripts/power_bi/add_missing_measures.tmdl)
> **Target Table:** Existing `DimMeasures` table (no new measure table created)
> **Parser Status:** **Static-validated only — NOT yet re-tested inside Power BI Desktop TMDL View.**

---

## 1. Root Cause of the 74 Power BI TMDL View Errors

All 74 reported errors stemmed from **one root indentation defect** in the previous script (`add_missing_measures_corrected.tmdl`):

| Power BI Error | Cause |
|---|---|
| `missing INDENT at 'ref' [Ln. 3, Col. 1]` | `ref table DimMeasures` was placed at column 1 (0 tabs) instead of indented 1 tab under `createOrReplace`. |
| `unexpected EOF [Ln. 665]` / `missing DEDENT at EOF` | Because `createOrReplace` never received its expected indented block, the TMDL parser could not close the block before EOF. |
| Unresolved references (`[Gross GMV]`, `[Net GMV]`, `[Rider Cost]`, etc.) | Because `ref table DimMeasures` failed to parse under `createOrReplace`, none of the 70 measures were registered in script scope, causing downstream measure references to cascade as unresolved. |

---

## 2. Nesting & Formatting Fixes Applied in `add_missing_measures_final.tmdl`

| Element | Previous (`_corrected.tmdl`) | Final (`_final.tmdl`) |
|---|---|---|
| `createOrReplace` | Column 1 (`0` tabs) | Column 1 (`0` tabs) |
| `ref table DimMeasures` | Column 1 (`0` tabs) ❌ | **1 indentation level (`\t`)** ✅ |
| `measure '...' = ``` ` | 1 tab (`\t`) | **2 indentation levels (`\t\t`)** ✅ |
| `formatString:` / `displayFolder:` | 2 tabs (`\t\t`) | **3 indentation levels (`\t\t\t`)** ✅ |
| DAX expression body & closing ` ``` ` | 3 tabs (`\t\t\t`) | **4 indentation levels (`\t\t\t\t`)** + inner tabs ✅ |
| Leading `//` header comments | Removed | Removed (`0` comment lines) |
| Mixed tab+space indentation | Normalized | Normalized (`0` leading-space lines) |

---

## 3. Static Validation Results

| Check | Result | Status |
|---|---|---|
| Total new measures | `70` (expected final: `74` with 4 existing) | PASS |
| Existing 4 measures preserved (not redefined) | `Total Orders`, `Night Orders`, `Day Orders`, `Night Order Share %` | PASS |
| Duplicate measure names | `0` | PASS |
| Indentation hierarchy (`createOrReplace` / `ref` / `measure` / properties / DAX body) | `0` / `1` / `2` / `3` / `4+` tabs verified on all 664 lines | PASS |
| Opening & closing code fences (`` ``` ``) | Balance `0` (`70` open, `70` close) | PASS |
| Parentheses & double-quote balance | `0` mismatches, `0` odd counts | PASS |
| Missing `formatString` / `displayFolder` | `0` / `0` | PASS |
| Missing measure dependencies | `0` | PASS |
| Circular measure dependencies | `0` | PASS |
| Invalid `Table[Column]` references | `0` | PASS |
| `stores[night_enabled]` numeric comparison | `stores[night_enabled] = 1` (`0` Boolean checks) | PASS |
| Formula / `formatString` / `displayFolder` diffs vs. original | `0` (exact 70/70 equivalence) | PASS |
| Trailing whitespace / mixed indentation / BOM | `0` / `0` / `False` (uniform CRLF, ends with CRLF) | PASS |

---

## 4. Remaining Limitations

1. **Not Yet Re-Tested in Power BI Desktop:** All checks above are static Python validations. Please paste [add_missing_measures_final.tmdl](file:///D:/ISHU/Zippto-Night-Owl/scripts/power_bi/add_missing_measures_final.tmdl) into Power BI Desktop **TMDL View** and verify zero parser errors and zero unresolved references in the preview before clicking **Apply**.
2. **`stores[night_enabled]` Type:** Preserved as numeric `= 1`; ensure the column in the live `.pbix` is numeric (`1`/`0`), not `logical` (`true`/`false`).
3. **Existing 4 Measures:** Resolution assumes the live `DimMeasures` table contains exact names `Total Orders`, `Night Orders`, `Day Orders`, and `Night Order Share %`.

---

## 5. Safety Confirmation

- `Zippto_Night_Owl_Dashboard.pbix`: **Not opened, modified, or saved.**
- MySQL database: **Not connected or modified.**
- `.env`: **Not modified.**
- Source CSV files: **Not modified.**
- No changes applied to Power BI.
