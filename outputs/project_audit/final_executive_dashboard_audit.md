# Zippto Night Owl — Final Executive Dashboard Redesign & Quality Audit

> **Backup Location:** `D:\ISHU\Zippto-Night-Owl\backups\Project_pre_final_polish_20261225_1831` (`124` files)
> **Scope:** Presentation-layer only — **0** changes to DAX measures, SQL queries, MySQL, CSVs, relationships, `.pbip`, slicer logic, or `Zippto_Premium_Dark_Neon.json`.

---

## 1. Files Modified (`29`) vs. Not Modified
- **Modified (`29` files):**
  - **4** page header banners (`p1_header_banner0001`, `p2_header_banner0001`, `p3_header_banner0001`, `p4_header_banner0001`)
  - **25** KPI `cardVisual` JSON files across Pages 1–4 (semantic value colors + matching `3 px` top accent bar + dark navy `#141E36` inner fill + muted `#94A3B8` labels)
- **Not modified (`0` byte diffs):**
  - `Zippto_Night_Owl_Dashboard.SemanticModel/` (all `74` DAX measures, `14` tables, `9` relationships, `compatibilityLevel: 1606`)
  - `Zippto_Night_Owl_Dashboard.pbip`
  - `Zippto_Premium_Dark_Neon.json`
  - All charts, tables, slicers, section headers, insight banners, SQL files, CSVs, MySQL, and original `.pbix`

---

## 2. Title & Subtitle Changes
| Page | New Title | New Concise Subtitle |
|---|---|---|
| **Page 1** | `Executive Overview` | `Midnight–4 AM Strategy  •  Post-Launch 28 Sep – 22 Nov 2026` |
| **Page 2** | `Unit Economics & City Profitability` | `Formula 1 Contribution Margin  •  ₹2,300 / Store-Night Fixed Cost` |
| **Page 3** | `Operations & Customer Retention` | `Delivery SLA, Refunds & Post-Launch Repeat Behaviour` |
| **Page 4** | `Experiment & Data Quality` | `Free-Delivery ITT (42,000 Assigned Users) & Pipeline Audit` |

---

## 3. KPI Card Semantic Colour Audit (`25 / 25` Cards — `0` White Backgrounds, `0` White Values)
| Semantic Category | Hex | KPI Cards Assigned |
|---|---|---|
| Neutral / Total | **`#12D9E8`** (Cyan) | `TOTAL ORDERS (16 WKS)`, `DAY ORDERS (04-24)`, `NET GMV`, `DAY AVG DELIVERY (MIN)` |
| Night / Costs / SLA | **`#FF8A24`** (Orange) | `NIGHT ORDERS (00-04)`, `NIGHT ORDER SHARE`, `NIGHT GROSS AOV`, `NIGHT NET REVENUE (F1)`, `NIGHT RIDER COST / ORDER`, `NIGHT STORE FIXED COST`, `DAY ON-TIME %`, `NIGHT AVG DELIVERY (MIN)` |
| Positive / Profit / Lift | **`#12D6A0`** (Teal) | `DAY CM / ORDER`, `NIGHT ON-TIME %`, `RELATIVE LIFT (ITT)` |
| Negative / Losses | **`#FF526B`** (Coral) | `NIGHT CM / ORDER` (P1 & P2), `NIGHT CONTRIBUTION MARGIN`, `VAR CM DIFF / USER*`, `ADJUSTED ARM IMPACT*` |
| Customer Retention | **`#A78BFA`** (Purple) | `NIGHT REPEAT RATE`, `DAY REPEAT RATE` |
| Experiment / Stats | **`#60A5FA`** (Blue) | `FREE DELIVERY ORD / USER`, `CONTROL ORD / USER`, `OVERALL ACTIVATION (1+)` |

---

## 4. Chart Types by Page (`77` Visuals Total, `13` Distinct Native Types)
- **Executive Overview (`20`):** `areaChart` (1), `cardVisual` (7), `clusteredBarChart` (2), `donutChart` (1), `lineChart` (1), `slicer` (3), `textbox` (5)
- **Unit Economics & City Profitability (`20`):** `cardVisual` (6), `clusteredBarChart` (3), `clusteredColumnChart` (1), `columnChart` (1), `slicer` (2), `tableEx` (1), `textbox` (5), `waterfallChart` (1)
- **Operations & Customer Retention (`19`):** `cardVisual` (6), `clusteredColumnChart` (1), `hundredPercentStackedColumnChart` (1), `lineChart` (2), `lineClusteredColumnComboChart` (1), `slicer` (2), `tableEx` (1), `textbox` (5)
- **Experiment & Data Quality (`18`):** `cardVisual` (6), `clusteredBarChart` (1), `clusteredColumnChart` (1), `lineChart` (1), `slicer` (1), `tableEx` (1), `textbox` (7)

---

## 5. Static Technical Validation & Reconciliation
| Check | Result | Status |
|---|---|---|
| `SemanticModel/` / `.pbip` / Theme JSON diffs | `0` / `False` / `False` | **PASS** |
| PBIR JSON files validated | `89 / 89` (`0` errors) | **PASS** |
| KPI cards inspected / white values / white backgrounds | `25` / `0` / `0` | **PASS** |
| Bad field / measure references | `0` | **PASS** |
| Visual overlaps | `0` | **PASS** |
| `query` / `filterConfig` diffs | `0` | **PASS** |
| Page 1 Donut post-launch filter (`16.89%`) | `DimDate[is_since_launch] = 1` intact | **PASS** |
| Page 2 & 3 `LAUNCH PERIOD` slicer defaults | `'Since Launch (Wk 9-16)'` intact | **PASS** |
| Page 4 `42,000`-user ITT isolation (no city slicer) | Intact | **PASS** |
| Weekly novelty decay (`W9 +36.57% → W16 -0.03%`) | Present in `p4_panel_stats000001` | **PASS** |

---

## 6. Remaining Limitations
- **Live Power BI Desktop verification:** Not executed inside Antigravity. Close Power BI Desktop (**Don't save** if an older version is open) and reopen [Zippto_Night_Owl_Dashboard.pbip](file:///D:/ISHU/Zippto-Night-Owl/Zippto_Night_Owl_Dashboard.pbip) to confirm live rendering, slicers, and tooltips across all 4 pages.
- **Page 3 Hour × City Heatmap:** Intentionally skipped to avoid crowding or removing an existing visual in the 6-visual grid at 100% scale.
- **Page 4 `₹0.26` 4-dp Currency rounding:** Documented transparently inside the Statistical Evidence panel (`-₹268,664.04` vs. `-₹268,664.30`).
