# Zippto Night Owl — Final 10/10 Quality Audit Report

**Project:** `D:\ISHU\Zippto-Night-Owl`
**PBIP:** `Zippto_Night_Owl_Dashboard.pbip`
**Backup Created Before Changes:** `backups/Project_pre_10of10_audit_20261225` (124 files)
**Scope:** Final numerical reconciliation, time-scope labeling, readability review, and static PBIR/TMDL validation. **No redesign, no DAX/SQL/Python changes, no source-data changes.**

---

## 1. Issues Discovered

| # | Area | Finding | Severity | Resolution |
|---|---|---|---|---|
| 1 | **Task 1 — Break-Even Figures** | Page 2 displays `+53.1%` (`44,929` vs. `29,343` actual), while Page 4 displays `+71.75%` break-even lift. | Medium (Label Clarity) | **Both are exact** — distinct business concepts. Added explicit labels/notes distinguishing Fixed-Cost Store Break-Even (`+53.1%`) vs. Free-Delivery Variable-CM Lift (`+71.75%`). |
| 2 | **Task 2 — Day Contribution Margin** | Page 1 Day CM bar shows ~`₹27M`, while Page 2 shows ~`₹13.7M`. | Medium (Scope Clarity) | **Both are exact** — pure time-scope difference (`All 16 wks` on Page 1 vs. `8 wks post-launch` on Page 2). Updated Page 1 chart subtitle explicitly. |
| 3 | **Task 3 — Net GMV Time Scope** | Page 1 `NET GMV` card shows `₹176.26M` (all 16 wks), while `NIGHT ORDERS`, `DAY ORDERS`, and `NIGHT ORDER SHARE` are post-launch only. | Medium (Scope Clarity) | Renamed card label from `NET GMV` → `NET GMV (16 WKS)` to match `TOTAL ORDERS (16 WKS)`. |
| 4 | **Task 4 — Precision / Rounding** | Page 4 KPI card `ADJUSTED ARM IMPACT` shows `-₹268,664.04` vs. exact Python `-₹268,664.30` (`₹0.26` delta). | Low (Documented) | Power BI `Currency` (4-dp fixed decimal) intermediate rounding. Already documented in `p4_panel_stats000001`. Intentionally left unchanged. |
| 5 | **Task 4 — DAX Edge Case** | `[Night Store Fixed Cost]` checks `COUNTROWS(delivered_orders) > 0` for `is_night = 1` instead of `rider_hourly_cost[hour]` count. | Low (Informational) | Zero numerical impact on current dataset (`0` zero-order store-nights globally). Left unchanged to avoid altering existing DAX. |

---

## 2. Original Value vs. Verified Value (Independent CSV Reconciliation)

All values below were independently recalculated from `data/cleaned/orders_delivered.csv`, `data/cleaned/orders_refunded.csv` (joined on **`parent_order_id`**), `data/raw/cost_rider_by_hour.csv`, and `data/raw/experiment_assignment.csv` using Formula 1 (`22%` gross margin on `(net_gmv - discount) + delivery_fee - rider_cost - ₹7/order packaging - ₹2,300/store-night`).

| Metric | Time Scope | Dashboard / DAX Value | Independent Verified Value | Status |
|---|---|---|---|---|
| Total Delivered Orders | All 16 wks | `316,981` | `316,981` | **PASS** |
| Night Orders | Post-launch (Wk 9–16) | `29,343` | `29,343` | **PASS** |
| Day Orders | Post-launch (Wk 9–16) | `144,383` | `144,383` | **PASS** |
| Night Order Share % | Post-launch (Wk 9–16) | `16.89%` | `16.89%` | **PASS** |
| Total Net GMV | All 16 wks | `₹176.26M` | `₹176,256,652.75` (`₹176.26M`) | **PASS** |
| Total Net GMV | Post-launch (Wk 9–16) | `₹95.12M` (filtered) | `₹95,121,024.41` (`₹95.12M`) | **PASS** |
| Night Net GMV | Post-launch (Wk 9–16) | `₹13.56M` (banner) | `₹13,561,155.98` (`₹13.56M`) | **PASS** |
| Day Contribution Margin | All 16 wks (Page 1) | `~₹27M` | `₹27,335,395.28` (`₹95.03/ord`) | **PASS** |
| Day Contribution Margin | Post-launch (Page 2) | `~₹13.7M` | `₹13,699,481.55` (`₹94.88/ord`) | **PASS** |
| Night Contribution Margin | Post-launch (Wk 9–16) | `-₹714,893.05` (`-₹24.36/ord`) | `-₹714,893.05` (`-₹24.36/ord`) | **PASS** |
| Night Variable CM / Order | Post-launch (Wk 9–16) | `+₹45.87` | `+₹45.8681` | **PASS** |
| Night Store Fixed Cost | Post-launch (896 store-nights) | `₹2,060,800.00` | `₹2,060,800.00` | **PASS** |
| P2 Fixed-Cost Break-Even | Post-launch (Wk 9–16) | `44,929` (`+53.1%`) | `44,928.85` → `44,929` (`+53.12%`) | **PASS** |
| Night On-Time % (15-min SLA) | Post-launch (Wk 9–16) | `80.31%` | `80.31%` | **PASS** |
| Day On-Time % (10-min SLA) | Post-launch (Wk 9–16) | `66.58%` | `66.58%` | **PASS** |
| Day On-Time % (10-min SLA) | All 16 wks | `66.55%` | `66.55%` | **PASS** |
| Exp Orders/User (`free_delivery`) | Post-launch ITT (`21,098`) | `0.7467` | `0.746706` | **PASS** |
| Exp Orders/User (`control`) | Post-launch ITT (`20,902`) | `0.6501` | `0.650129` | **PASS** |
| Exp Relative Lift (ITT) | Post-launch ITT (`42,000`) | `+14.85%` (display) / `+14.86%` | `+14.8550%` | **PASS** |
| Exp Overall Activation (1+) | Post-launch ITT (`42,000`) | `21.35%` | `21.35%` (`8,968 / 42,000`) | **PASS** |
| Exp Gross AOV (`treat` vs `ctrl`) | Post-launch Night | `₹475.54` vs `₹474.54` | `₹475.54` vs `₹474.54` | **PASS** |
| Exp Var CM/User Diff | Post-launch ITT (`42,000`) | `-₹12.73` | `-₹12.7341` (`₹25.7081 - ₹38.4422`) | **PASS** |
| Exp Adjusted Arm Impact | Post-launch (`21,098` treat) | `-₹268,664.04` | `-₹268,664.30` (`₹0.26` PBI rounding) | **PASS** |
| P4 Free-Delivery Break-Even Lift | Post-launch Night Var CM | `+71.75%` | `₹59.130053 / ₹34.428631 - 1 = +71.75%` | **PASS** |

---

## 3. Exact Source Formulas & Time-Scope Explanation

1. **Task 1 — Two Distinct Break-Even Concepts:**
   - **Page 2 (`+53.1%` gap):** Fixed Night-Store Cost break-even = `₹2,060,800.00 / ₹45.8681 = 44,929 orders` vs. `29,343` actual (`+53.12%` more night orders needed to cover store fixed costs).
   - **Page 4 (`+71.75%` lift):** Experiment Free-Delivery break-even lift = `Control Var CM/ord (₹59.13) / Treat Var CM/ord (₹34.43) - 1 = +71.75%` (order lift needed in the treatment arm just to offset waiving the `₹25` delivery fee **before** fixed store costs).
2. **Task 2 — Day CM (`₹27M` vs `₹13.7M`):**
   - **Page 1 (`LAUNCH PERIOD = All`):** `287,638` day orders × `₹95.03/ord` = **`₹27,335,395.28`** (`~₹27M`).
   - **Page 2 (`LAUNCH PERIOD = Since Launch (Wk 9-16)`):** `144,383` day orders × `₹94.88/ord` = **`₹13,699,481.55`** (`~₹13.7M`).
3. **Task 3 — KPI Time Scope Summary:**
   - **All 16 Weeks (when slicer = `All`):** `TOTAL ORDERS (16 WKS)` (`316,981`), `NET GMV (16 WKS)` (`₹176.26M`), Page 1 `Night vs. Day Contribution Margin` (`~₹27M` Day).
   - **Post-Launch Only (hardcoded in DAX or visual/slicer default):** `Night Orders` (`29,343`), `Day Orders` (`144,383`), `Night Order Share %` (`16.89%`), Page 1 donut chart (`is_since_launch = 1`), Pages 2 & 3 (`LAUNCH PERIOD` slicer default = `'Since Launch (Wk 9-16)'`), Page 4 (experiment window, Weeks 9–16).

---

## 4. Corrections Made & Files Changed

**Exactly 5 report visual JSON files modified** (label/subtitle text only; zero layout, color, theme, or calculation changes):

1. `Zippto_Night_Owl_Dashboard.Report/definition/pages/60601ef72806a543ca04/visuals/p1_kpi_net_gmv000001/visual.json`
   - Updated label `'NET GMV'` → `'NET GMV (16 WKS)'`.
2. `Zippto_Night_Owl_Dashboard.Report/definition/pages/60601ef72806a543ca04/visuals/p1_ch_cm_band_000001/visual.json`
   - Updated subtitle → `'16 wks incl. ₹2.06M fixed night cost (Day post-launch = ₹13.7M)'`.
3. `Zippto_Night_Owl_Dashboard.Report/definition/pages/p2_unit_economics_01/visuals/p2_ch_breakeven00001/visual.json`
   - Updated subtitle → `'Fixed-cost: 44.9K vs. 29.3K actual (+53.1%)'`.
4. `Zippto_Night_Owl_Dashboard.Report/definition/pages/p2_unit_economics_01/visuals/p2_insight_banner001/visual.json`
   - Clarified `Fixed-cost break-even requires 44,929 night orders (+53.1% vs. 29,343 actual; distinct from Page 4's +71.75% free-delivery var-CM lift).`
5. `Zippto_Night_Owl_Dashboard.Report/definition/pages/p4_experiment_quality_01/visuals/p4_panel_stats000001/visual.json`
   - Clarified `(below +71.75% free-delivery var-CM lift; vs. +53.1% fixed-cost gap on P2)`.

---

## 5. Items Intentionally Left Unchanged & Why

- **All 74 DAX measures & `SemanticModel/`:** Byte-identical to backup (`0` diffs). Every core calculation reconciled to `0.01` against independent CSV math.
- **`.pbip` & `Zippto_Premium_Dark_Neon.json`:** Byte-identical to backup (`0` diffs). Approved Dark Neon theme, orange `ZIPPTO NIGHT OWL  |  ` brand headers, and four-color KPI palette (`#FF781F`, `#12D9E8`, `#12D9A0`, `#FF5268`) fully preserved.
- **`-₹268,664.04` vs `-₹268,664.30`:** Standard Power BI 4-dp fixed-decimal `Currency` rounding (`₹0.26` delta), already noted in `p4_panel_stats000001`.
- **SQL outputs, MySQL, `.env`, CSVs, and original `.pbix`:** Untouched.

---

## 6. Final Static Validation Results (All 4 Pages)

| Check | Result |
|---|---|
| PBIR JSON files parsed | **89 / 89 valid (`0` errors)** |
| TMDL tables & measures | **14 tables, 74 measures intact** |
| Page 1 (`Executive Overview`) | **20 visuals, 7 KPI cards** |
| Page 2 (`Unit Economics & City Profitability`) | **20 visuals, 6 KPI cards** |
| Page 3 (`Operations & Customer Retention`) | **19 visuals, 6 KPI cards** |
| Page 4 (`Experiment & Data Quality`) | **18 visuals, 6 KPI cards** |
| Total visuals & KPI dark fills (`#141E36`) | **77 visuals, 25 / 25 dark KPI cards** |
| Bad visual field references vs. TMDL | **0** |
| Chart / KPI / Slicer overlaps (`>2px`) | **0** |
| Page 1 donut `is_since_launch = 1` filter | **Present (`True`)** |
| Slicer defaults | **P1 `LAUNCH PERIOD`: `ALL`; P2 & P3 `LAUNCH PERIOD`: `FILTERED`; P4 `EXPERIMENT GROUP`: `ALL`** |
| Protected files changed (`SemanticModel/`, `.pbip`, theme) | **0** |
| `report.json` custom theme registered | **`Zippto_Premium_Dark_Neon` (`RegisteredResources`)** |

---

## 7. Remaining Limitations

- **Live Power BI Desktop verification required:** Static JSON, TMDL, and CSV math validations all passed, but final rendering check (confirming no visual truncation of the 5 updated labels/subtitles and clean load) **has not been executed inside Power BI Desktop**. Please open `Zippto_Night_Owl_Dashboard.pbip` in Power BI Desktop and visually verify all 4 pages before submission.
