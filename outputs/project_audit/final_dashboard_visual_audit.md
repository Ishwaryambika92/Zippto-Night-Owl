# Zippto Night Owl — Final Professional Dashboard Visual Audit

> **Backup Created:** `D:\ISHU\Zippto-Night-Owl\backups\Project_pre_final_audit_20261225` (`112` files)
> **Scope:** Presentation-layer only — **0** changes to DAX measures, formulas, SQL queries, MySQL, CSVs, relationships, or filter logic.

---

## 1. Visuals Changed (6 Native Chart-Variety Upgrades)

| Page | Visual ID | Before | After (Native Power BI) | Why / Native Fallback Note |
|---|---|---|---|---|
| **Page 1** | `p1_ch_night_day_0001` | `clusteredColumnChart` | **`donutChart`** | Native Donut chart showing Night vs. Day share clearly |
| **Page 1** | `p1_ch_hourly_ord0001` | `clusteredColumnChart` | **`areaChart`** | Native Area chart for 24-hour IST order curve |
| **Page 2** | `p2_ch_cm_band0000001` | `clusteredColumnChart` | **`waterfallChart`** | Native Waterfall chart with Emerald (`#10B981`) / Red (`#F43F5E`) / Cyan (`#22D3EE`) sentiment colors |
| **Page 2** | `p2_ch_city_unit00001` | `clusteredColumnChart` | **`clusteredBarChart`** | Horizontal diverging bar (Dumbbell requires a custom visual) |
| **Page 3** | `p3_ch_city_ontime001` | `clusteredColumnChart` | **`lineChart`** | Native Line & Marker chart (`showMarker: true`, `strokeWidth: 2.5`) |
| **Page 4** | `p4_ch_varcm_usr00001` | `clusteredColumnChart` | **`clusteredBarChart`** | Horizontal diverging bar for variable CM per assigned user |

*(Existing native visuals already in place and preserved: `columnChart` for Cost Breakdown, `hundredPercentStackedColumnChart` for On-Time vs. Late, `clusteredBarChart` with 1-decimal K labels for Break-Even vs. Actual, `lineChart` for Weekly Trends & Hourly Delivery, `tableEx` with wide `wordWrap` columns for all 3 tables.)*

---

## 2. KPI Colour Improvements
- **`25 / 25`** KPI `cardVisual` cards confirmed with dark inner `fillCustom` (`#171D33`) — **0** white or blank cards.
- Semantic accents preserved across all 4 pages: Revenue/GMV/Costs/Night (`#FF781F`/`#FF9A3D`), Day/Order Volume/Net GMV/Activation (`#12D9E8`/`#36E7F0`), Positive CM/Retention/Lift (`#12D9A0`), Negative CM/Risk (`#FF5268`).
- Notable individual refinements already live: **`NET GMV`** value `#12D9E8`, **`OVERALL ACTIVATION (1+)`** value `#12D9E8`, **`DAY REPEAT RATE`** value `#12D9E8`, **`ZIPPTO NIGHT OWL`** header `#FF781F` on all 4 pages.

---

## 3. Theme Consistency Results
- Active theme: **`Zippto_Premium_Dark_Neon.json`** (`RegisteredResources`, mirrored in `assets/Zippto_Premium_Dark_Neon.json`).
- **12** distinct native visual types used harmoniously across `65` visuals (**0** custom visuals):
  `areaChart` (1), `cardVisual` (25), `clusteredBarChart` (6), `clusteredColumnChart` (4), `columnChart` (1), `donutChart` (1), `hundredPercentStackedColumnChart` (1), `lineChart` (4), `slicer` (8), `tableEx` (3), `textbox` (10), `waterfallChart` (1).

---

## 4. Filter & Calculation Preservation Results
- **`SemanticModel/` files changed vs. backup:** **`0`** (all `74` DAX measures, `14` tables, `9` relationships, `compatibilityLevel: 1606` byte-identical).
- **`.pbip` byte-identical:** **`True`**.
- **Visual `query` / `filterConfig` / `position` / `name` diffs:** **`0`**.
- **Experiment ITT isolation preserved:** Page 4 has **no** `stores[city]` slicer — `42,000`-user denominator stays intact.
- **Slicers intact:** `8` dropdown slicers across 4 pages with unchanged filter behavior.

---

## 5. Broken / Blank Visual Check & Remaining Items
- **PBIR JSON validation:** **`77 / 77`** valid (`0` parse errors).
- **Non-textbox visuals missing `query`:** **`0`**.
- **Manual desktop verification needed:** Open [Zippto_Night_Owl_Dashboard.pbip](file:///D:/ISHU/Zippto-Night-Owl/Zippto_Night_Owl_Dashboard.pbip) in Power BI Desktop to visually confirm the 6 upgraded native charts (especially `donutChart`, `waterfallChart`, `areaChart`, and `lineChart` markers) render cleanly at 100% scale and respond properly to slicers.
- **Documented optional items (intentionally left unchanged):**
  - Page 1 `Gross GMV` KPI card not restored (per prior approval).
  - Page 3 `DAY ON-TIME %` shows 16-week `66.55%` when `LAUNCH PERIOD` slicer is unfiltered vs. `66.58%` post-launch (Q5).
  - Page 4 `ADJUSTED ARM IMPACT*` shows `-₹268,664.04` vs. exact `-₹268,664.30` (`₹0.26` 4-dp Currency rounding).
