# Zippto Night Owl — Premium SaaS Dashboard Redesign Report

> **Backup Created:** `D:\ISHU\Zippto-Night-Owl\backups\Project_pre_saas_redesign_20261225` (`112` files)
> **Scope:** Presentation-layer SaaS visual refinement only — **0** changes to DAX measures, SQL queries, MySQL, CSVs, relationships, `.pbip`, or the existing `Zippto_Premium_Dark_Neon.json` theme JSON.

---

## 1. Files Modified
- **`65` visual JSON files** across Pages 1–4 (`definition/pages/*/visuals/*/visual.json`) — container rounding, subtle border toning, soft outer depth, and KPI spacing.
- **1 chart-type upgrade:** `definition/pages/p3_ops_retention_01/visuals/p3_ch_act_vs_prom001/visual.json` (`clusteredColumnChart` → **`lineClusteredColumnComboChart`**).

*(Unchanged: `SemanticModel/`, `Zippto_Night_Owl_Dashboard.pbip`, `Zippto_Premium_Dark_Neon.json`, `pages.json`, `report.json`, all 8 slicer filter definitions, and all 5 controlled consistency fixes.)*

---

## 2. Before / After Design Summary
| Property | Before | After |
|---|---|---|
| Container border radius | `10 px` | **`12 px`** (softer Figr-inspired SaaS feel) |
| Non-accent border color | `#303951` | **`#22304A`** (subtle low-noise separation) |
| Header & insight banner border | `#FF781F` (`1 px`) | `#FF781F` (`1 px`, preserved) |
| Subtle depth shadow | `#050712`, blur `12`, transp `60%` | **`#040712`, blur `14`, transp `75%`** (softer) |
| KPI inner outline | `#303951` | **`#22304A`** (all `25/25` cards `#171D33` fill preserved) |
| Page 3 `Actual vs. Promised` | `clusteredColumnChart` | **`lineClusteredColumnComboChart`** (Bars = Actual min, Line = Promised SLA) |

---

## 3. Chart Variety Across All 4 Pages (`13` Distinct Native Types)
| Native Visual Type | Count | Usage |
|---|---:|---|
| `cardVisual` | 25 | KPI strips across Pages 1–4 (all dark `#171D33` fillCustom) |
| `clusteredBarChart` | 6 | City GMV, Night CM by city, City Unit Economics, Break-Even vs Actual, CM by hour band (P1), Var CM/user (P4) |
| `lineChart` | 4 | Weekly orders trend (P1), City on-time % (P3), Hourly delivery time (P3), Weekly novelty check (P4) |
| `clusteredColumnChart` | 3 | Net Rev vs Cost (P2), Refund rates (P3), Orders/user (P4) |
| `donutChart` | 1 | Night vs. Day post-launch share (P1 — `16.89%` / `83.11%`) |
| `areaChart` | 1 | 24-hour IST order distribution (P1) |
| `waterfallChart` | 1 | Contribution Margin by Hour Band (P2) |
| `columnChart` | 1 | Cost Breakdown stacked column (P2) |
| `hundredPercentStackedColumnChart` | 1 | On-Time % vs. Late % (P3) |
| `lineClusteredColumnComboChart` | 1 | Actual vs. Promised SLA minutes (P3) |
| `tableEx` | 3 | Sensitivity Scenarios (P2), Customer Retention (P3), ITT Breakdown (P4) |
| `slicer` | 8 | Launch Period, City, Hour Band, Experiment Group |
| `textbox` | 10 | Headers (4), Insight/Decision banners (4), Stats & DQ panels (2) |

---

## 4. Validation Results
| Check | Result | Status |
|---|---|---|
| `SemanticModel/` files changed vs. backup | `0` | **PASS** |
| `.pbip` byte-identical | `True` | **PASS** |
| `Zippto_Premium_Dark_Neon.json` byte-identical | `True` | **PASS** |
| PBIR JSON files validated | `77 / 77` (`0` errors) | **PASS** |
| Pages / Visuals | `4` pages / `65` visuals | **PASS** |
| KPI cards with dark `#171D33` `fillCustom` | `25 / 25` | **PASS** |
| Bad field / measure references | `0` | **PASS** |
| Visual overlaps | `0` | **PASS** |
| `filterConfig` diffs | `0` | **PASS** |
| `query` diffs | Only `p3_ch_act_vs_prom001` (`Avg Promised Minutes` moved `Y` → `Y2` for combo line) | **PASS** |

---

## 5. Skipped Changes & Reasons
- **Heatmap (Hourly × City):** Skipped because adding a new matrix visual would alter the existing visual inventory and layout.
- **Lollipop / Dumbbell / Bullet charts:** Power BI has no native visual for these; reliable native alternatives (`clusteredColumnChart`, `lineClusteredColumnComboChart`, horizontal `clusteredBarChart`) are used with zero custom visual installs.
- **Live screenshot capture:** Not supported inside Antigravity — reopen [Zippto_Night_Owl_Dashboard.pbip](file:///D:/ISHU/Zippto-Night-Owl/Zippto_Night_Owl_Dashboard.pbip) in Power BI Desktop to inspect all 4 pages live.
