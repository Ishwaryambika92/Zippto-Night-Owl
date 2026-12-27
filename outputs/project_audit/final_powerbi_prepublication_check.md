# Zippto Night Owl — Final Read-Only Power BI Pre-Publication Check

**Project:** `D:\ISHU\Zippto-Night-Owl\Zippto_Night_Owl_Dashboard.pbip`  
**Audit Date:** `2026-12-25`  
**Mode:** Strictly **READ-ONLY**. This report is the **only** file created. **Report has NOT been published or verified online.**

---

## Summary Scorecard

| Section | Status | Key Finding |
|---|---|---|
| **1. Project Files** | **PASS** | Valid `.pbip`, `.Report/`, `.SemanticModel/`, `cache.abf`, `compatibilityLevel: 1606`, `9` relationships, `Zippto_Premium_Dark_Neon` registered theme. |
| **2. Dashboard Visuals** | **PASS** *(2 minor polish notes)* | All 4 pages (`77` visuals, `13` native types, `0` custom visuals) render cleanly in live Desktop screenshots. Minor: P2 Sensitivity table scrollbar; P3 `LAUNCH PERIOD` saved as `All`. |
| **3. Measure & Data Validation** | **PASS** | `74` DAX measures intact, `0` bad field refs, `0` blank data visuals, `0` JSON errors; KPIs reconcile to SQL/CSV outputs. |
| **4. Interactions & Filters** | **MANUAL CHECK** | All `8` slicers are validly bound (`city`, `launch_period_label`, `hour_band`, `experiment_group`). Cross-filtering & drill-down require live testing in Desktop/Service. |
| **5. Publication Readiness** | **PASS (with gateway note)** | **`mode: import`** allows publishing as a self-contained snapshot with **no gateway needed to view**. **Scheduled cloud refresh** would require an On-premises Data Gateway because 7 tables point to `MySQL.Database("127.0.0.1:3306", "zippto_night_owl")`. |

**Final Publication Readiness Score:** **`92 / 100`** *(Ready to publish immediately as an imported snapshot for evaluation; minor deductions only for P3 slicer default, P2 table scrollbar, and unverified live Service link/cross-filtering).*

---

## 1. Project Files — **PASS**

- **`Zippto_Night_Owl_Dashboard.pbip`:** Exists, valid JSON (`artifacts[0].report.path = Zippto_Night_Owl_Dashboard.Report`).
- **Folders:** `Zippto_Night_Owl_Dashboard.Report/` and `Zippto_Night_Owl_Dashboard.SemanticModel/` both exist.
- **Data Cache:** `Zippto_Night_Owl_Dashboard.SemanticModel/.pbi/cache.abf` (`13.26 MB`) exists.
- **Model Metadata:** `compatibilityLevel: 1606`, `14` tables, `9` relationships, `74` measures in `DimMeasures`.
- **Theme:** `Zippto_Premium_Dark_Neon` (`type: RegisteredResources`, `reportVersionAtImport: visual 2.15.0 / report 3.4.0 / page 2.3.1`).
- **All 4 Report Pages Present:**
  1. `Executive Overview` (`60601ef72806a543ca04`) — `20` visuals
  2. `Unit Economics & City Profitability` (`p2_unit_economics_01`) — `20` visuals
  3. `Operations & Customer Retention` (`p3_ops_retention_01`) — `19` visuals
  4. `Experiment & Data Quality` (`p4_experiment_quality_01`) — `18` visuals

---

## 2. Dashboard Visuals — **PASS** *(2 minor visual issues)*

- **Page 1 — Executive Overview:** Verified `TOTAL ORDERS` (`3,16,981`), `NIGHT ORDERS` (`29,343`), `DAY ORDERS` (`1,44,383`), `NIGHT ORDER SHARE` (`16.89%`), `NET GMV` (`₹176.26M`), `NIGHT GROSS AOV` (`₹475.08`), `NIGHT CM / ORDER` (`-₹24.36`), donut chart with white `174K` centre label (`29K / 16.89%`, `144K / 83.11%`), weekly trend, Day/Night CM (`₹27M` 16-wk), city-wise GMV, hourly area chart, and warning banner.
- **Page 2 — Unit Economics & City Profitability:** Verified all 6 KPIs (`₹3.25M`, `-₹714.89K`, `-₹24.36`, `₹94.88`, `₹58.00`, `₹2.06M`), waterfall (`₹13.7M / -₹0.7M / ₹13.0M`), City CM (`-₹280.2K` to `-₹47.3K`), Revenue vs Cost, Cost Breakdown, Unit Economics, Break-Even (`+53.1%`), and Sensitivity table. **Minor:** `Sensitivity Scenarios (Non-Primary)` shows a thin horizontal scrollbar.
- **Page 3 — Operations & Customer Retention:** Verified orange/cyan `Actual vs. Promised Delivery Minutes` combo chart (`9.12` / `10.00` Day, `12.51` / `15.00` Night, no overlap), on-time vs. late, city-wise on-time, hourly delivery time, refund rates, and customer retention table. **Minor:** `LAUNCH PERIOD` slicer is saved as **`All`**, so `DAY ON-TIME %` reads **`66.55%`** (16-wk) while the bottom banner cites post-launch **`66.58%`**.
- **Page 4 — Experiment & Data Quality:** Verified `FREE DELIVERY ORD/USER` (`0.7467`), `CONTROL ORD/USER` (`0.6501`), `RELATIVE LIFT` (`+14.85%` display / `+14.86%` exact), `OVERALL ACTIVATION (1+)` (`21.35%`), `VAR CM DIFF / USER*` (`-₹12.73`), `ADJUSTED ARM IMPACT` (`-₹2,68,664.04` vs `-₹268,664.30` exact), novelty decay line chart, ITT breakdown table, Python-verified stats panel, data quality panel, and CFO banner.

---

## 3. Measure & Data Validation — **PASS**

- **PBIR JSON Errors:** `0` across all report JSON files.
- **Total TMDL Measures:** `74` (`4` original + `70` added in `DimMeasures`).
- **Custom / Unsupported Visuals:** **`0`** — all `77` visuals use `13` distinct native Power BI visual types (`cardVisual`, `textbox`, `slicer`, `clusteredBarChart`, `lineChart`, `clusteredColumnChart`, `tableEx`, `areaChart`, `donutChart`, `waterfallChart`, `columnChart`, `lineClusteredColumnComboChart`, `hundredPercentStackedColumnChart`).
- **Blank Data Visuals (missing `queryState`):** **`0`**.
- **Bad Field / Measure References:** **`0`**.
- **Key Reconciliation Highlights:** Night CM `-₹714,893.05` (`-₹24.36/ord`), Day CM `+₹13,699,481.55` (`+₹94.88/ord`), Night repeat rate `85.72%`, Post-launch Night share `16.89%`, Exp lift `+14.86%` (`p = 1.64e-10`), `PBI Currency` rounding delta on Adjusted Arm Impact = `₹0.26` (already documented on Page 4).

---

## 4. Interactions & Filters — **MANUAL CHECK**

| Page | Slicer ID | Bound Column | Saved Default |
|---|---|---|---|
| Page 1 | `p1_slicer_band000001` | `rider_hourly_cost[hour_band]` | `ALL` |
| Page 1 | `p1_slicer_city000001` | `stores[city]` | `ALL` |
| Page 1 | `p1_slicer_period0001` | `DimDate[launch_period_label]` | `ALL` |
| Page 2 | `p2_slicer_city000001` | `stores[city]` | `ALL` |
| Page 2 | `p2_slicer_period0001` | `DimDate[launch_period_label]` | **`FILTERED`** (`Since Launch`) |
| Page 3 | `p3_slicer_city000001` | `stores[city]` | `ALL` |
| Page 3 | `p3_slicer_period0001` | `DimDate[launch_period_label]` | **`ALL`** *(minor mismatch with banner)* |
| Page 4 | `p4_slicer_group00001` | `experiment_assignment[experiment_group]` | `ALL` |

- **Requires live manual test:** Click through City, Launch Period, Hour Band, and Experiment Group slicers + hover tooltips inside Power BI Desktop (and again on the published web report) to confirm smooth cross-filtering with no unexpected blanks.

---

## 5. Publication Readiness — **PASS (with gateway note)**

- **Critical Publication Blockers:** **NONE** for initial publishing as a static imported report.
- **Data Source Dependencies:**
  - **All `14` tables use `mode: import`** (zero DirectQuery dependencies).
  - **`0` local CSV file paths** (`D:\...`, `C:\...`) inside TMDL.
  - **`7` tables connect to local MySQL:** `MySQL.Database("127.0.0.1:3306", "zippto_night_owl")` (`business_costs`, `customers`, `delivered_orders`, `experiment_assignment`, `MySQL database`, `rider_hourly_cost`, `stores`).
  - **What this means:** Publishing from Power BI Desktop uploads the imported data snapshot—**reviewers can view and slice it with NO gateway and NO MySQL access**. **Scheduled cloud refresh** will fail without an On-premises Data Gateway (expected and normal for a local MySQL portfolio dataset).
- **Important Account Note:** *Publish to Web (public)* requires a Power BI Pro / organizational tenant account with Publish-to-Web enabled by the tenant admin.

---

## Exact Manual Steps to Complete in Power BI Desktop

1. Open `D:\ISHU\Zippto-Night-Owl\Zippto_Night_Owl_Dashboard.pbip` in Power BI Desktop.
2. *(Optional polish)* On **Page 3**, set **LAUNCH PERIOD** to `Since Launch (Wk 9-16)` so `DAY ON-TIME %` reads **`66.58%`** matching the insight banner.
3. *(Optional polish)* On **Page 2**, slightly widen **Sensitivity Scenarios (Non-Primary)** or reduce column font by `0.5pt` to remove the horizontal scrollbar.
4. Click through **all 4 pages** and briefly test **City**, **Launch Period**, **Hour Band**, and **Experiment Group** slicers + tooltips.
5. Press **`Ctrl + S`** to save.
6. Sign in to Power BI Desktop → **Home → Publish** → select your workspace (e.g., *My Workspace*).
7. Open the published report in Power BI Service (`app.powerbi.com`). Do **not** configure scheduled refresh unless you install an On-premises Data Gateway for `127.0.0.1:3306`.
8. If sharing publicly for evaluation: **File → Embed report → Publish to web (public)** *(if enabled by your tenant)*, then test the generated URL in an **incognito browser window** to confirm all 4 pages load cleanly. *(If Publish to web is disabled on your account, export a PDF or screenshots of all 4 pages and add them to GitHub.)*
