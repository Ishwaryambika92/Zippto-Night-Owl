# Zippto Night Owl — Power BI Dashboard Build Guide (Phase 6, Task 3)

> **Target File:** `D:\ISHU\Zippto-Night-Owl\Zippto_Night_Owl_Dashboard.pbix` *(This guide does NOT modify your `.pbix` file — follow these steps inside Power BI Desktop.)*
> **Theme File:** [zippto_night_owl_theme.json](file:///D:/ISHU/Zippto-Night-Owl/assets/zippto_night_owl_theme.json) (**Midnight & Amber** palette)
> **DAX Library:** [power_bi_dax_measures.md](file:///D:/ISHU/Zippto-Night-Owl/docs/analysis/power_bi_dax_measures.md) *(Add measures to your existing **`DimMeasures`** table — do **not** create a duplicate `_Measures` table; keep existing measures intact and avoid duplicate names.)*
> **Canvas Size:** Standard **16:9 (`1280 × 720 px`)** for crisp executive presentation.

---

## 1. Visual Design System — Midnight & Amber

| Token | Hex | Where to Use It |
|---|---|---|
| **Midnight Slate** | `#0F172A` | Top header banner, table headers, waterfall Total bar, primary text |
| **Canvas Light** | `#F8FAFC` | Page background behind white cards |
| **Card White** | `#FFFFFF` | All chart, KPI card, and table surfaces (with `#E2E8F0` border, 8 px radius) |
| **Indigo** | `#4F46E5` | **Day (04:00–23:59 IST)** and **Control** arm |
| **Amber** | `#F59E0B` | **Night (00:00–03:59 IST)** and **Free Delivery** treatment arm |
| **Emerald** | `#10B981` | Positive CM, On-Time %, Target Met, positive variance |
| **Rose / Red** | `#EF4444` | Negative CM, Late %, Refund Alert, Loss bars |
| **Muted Slate** | `#64748B` | Subtitles, axis labels, footnotes |

**Typography:** `Segoe UI` throughout (Semibold for KPI values & visual titles, Regular for labels & subtitles).

---

## 2. Import the Theme & Configure Global Slicers (5 Minutes)

1. Open `Zippto_Night_Owl_Dashboard.pbix` in Power BI Desktop.
   - Verify your existing **`DimMeasures`** table is visible in the **Data** pane. Reuse it for all measures in [power_bi_dax_measures.md](file:///D:/ISHU/Zippto-Night-Owl/docs/analysis/power_bi_dax_measures.md) and **do not create a `_Measures` table**.
2. Go to **View → Themes dropdown → Browse for themes**.
3. Select `D:\ISHU\Zippto-Night-Owl\assets\zippto_night_owl_theme.json` and click **Open**.
4. Confirm you see *"Theme imported successfully"*.
5. Create a **Header Bar** across the top of each page (`x: 0, y: 0, w: 1280, h: 64`, fill `#0F172A`):
   - Left: Page Title (White, `18 pt`, Semibold) + Subtitle (`#CBD5E1`, `9 pt`).
   - Right: Synced slicer strip (white dropdown style, `h: 36`).
6. **Global Slicer Sync Rules (`View → Sync slicers`):**
   - `DimDate[launch_period_label]` — **Sync across Pages 1, 2, 3**. Default selection: **`Since Launch (Wk 9-16)`**. *(Do NOT sync to Page 4 so Experiment stays strictly locked to `is_since_launch = 1`!)*
   - `stores[city]` — **Sync across Pages 1, 2, 3**. Default: **All**. *(Do NOT apply to Page 4 experiment KPI cards because `experiment_assignment` is disconnected and lacks a `city` column!)*
   - `rider_hourly_cost[hour_band]` — **Do NOT sync** (only place on Page 1 & Page 3 where Night vs. Day filtering is helpful).

---

## 3. Page-by-Page Visual Specifications

---

### Page 1 — `Executive Overview`
**Header Title:** `Zippto Night Owl — Executive Overview`
**Header Subtitle:** `Post-launch performance snapshot (28 Sep – 22 Nov 2026) | IST normalized | Formula 1 Contribution Margin`
**Header Slicers:** `DimDate[launch_period_label]` (`Since Launch`), `stores[city]` (`All`), `rider_hourly_cost[hour_band]` (`All`).

| # | Visual Type | Title / Subtitle | Fields / Measures | Key Formatting & Notes |
|---:|---|---|---|---|
| 1 | **Card** | `Delivered Orders` / `Q1: 316,981 all 16 wks` | `[Delivered Orders]` | `173,726` post-launch (`316,981` if Pre+Post selected) |
| 2 | **Card** | `Net GMV` / `After linked refunds` | `[Net GMV]` | `₹95.12M` (`₹95,121,024.41` exact) |
| 3 | **Card** | `Night Order Share` / `00:00–03:59 IST (Q3)` | `[Night Delivered Orders]`, callout `[Hour Band Order Share %]` | Accent bar `#F59E0B`; Target `29,343` / `16.89%` |
| 4 | **Card** | `Gross AOV (Night)` / `vs. ₹575.30 Day (Q4)` | `[Gross AOV]` (filtered to `is_night = 1`) | Target `₹475.08` (`-17.42%` vs. Day) |
| 5 | **Card** | `Night Contribution Margin` / `Formula 1 incl. ₹2.06M fixed cost` | `[Contribution Margin]` (filtered to `is_night = 1`) | Conditional font `#EF4444`; Target `-₹714,893.05` (`-₹24.36`/ord) |
| 6 | **Line Chart** | `Weekly Delivered Orders: Night vs. Day` / `Weeks 1–16 (Launch at Week 9)` | X: `DimDate[week_label]` · Y: `[Delivered Orders]` · Legend: `rider_hourly_cost[hour_band]` | Turn off `launch_period_label` interaction so all 16 weeks show! Vertical constant line at `Week 9`. Amber = Night, Indigo = Day |
| 7 | **Clustered Bar Chart** | `Post-Launch Net GMV by City` / `Q2: Bengaluru & Mumbai = 64.4%` | Y: `stores[city]` · X: `[Net GMV]` · Tooltips: `[City Net GMV Share %]`, `[Delivered Orders]`, `[Gross AOV]` | Data labels on; sort descending by `[Net GMV]` |
| 8 | **Clustered Column Chart** | `Orders per Store-Hour (Night vs. Day)` / `Descriptive throughput (Q3)` | X: `rider_hourly_cost[hour_band]` · Y: `[Orders per Store-Hour]` · Tooltips: `[Orders per Operating Hour]` | Night **`8.19`** (`#F59E0B`) vs. Day **`4.60`** (`#4F46E5`) — add footnote: *"Descriptive only; not profit"* |

**Bottom Insight Strip (Text Box, `#FEF3C7` soft amber fill):**
*"Takeaway: Night delivers 16.89% of post-launch orders and 78% higher throughput per store-hour (8.19 vs. 4.60), yet loses ₹714,893 (−₹24.36/order) after ₹2.06M fixed night-store costs."*

---

### Page 2 — `Unit Economics & City Profitability`
**Header Title:** `Unit Economics & City Profitability (Formula 1)`
**Header Subtitle:** `Net Revenue = 22% × (Net GMV − Discount) + Delivery Fee | Fixed cost from 896 store-nights (₹2,300/night)`
**Header Slicers:** `DimDate[launch_period_label]` (`Since Launch`), `stores[city]` (`All`).

| # | Visual Type | Title / Subtitle | Fields / Measures | Key Formatting & Notes |
|---:|---|---|---|---|
| 1 | **Card** | `Night Net Rev / Order` / `vs. ₹136.69 Day` | `[Net Revenue per Order]` (`is_night = 1`) | Target `₹110.87` |
| 2 | **Card** | `Night Rider Cost / Order` / `Peak 00:00–03:59 payout` | `[Rider Cost per Order]` (`is_night = 1`) | Target `₹58.00` (`+₹23.19` vs. Day `₹34.81`) |
| 3 | **Card** | `Night Store Cost / Order` / `₹2.06M / 29,343 orders` | `[Store Cost per Order]` (`is_night = 1`) | Target `₹70.23` (`58.9%` of gap vs. Day). *Do not place `[Night Store Fixed Cost]` on an hourly breakdown table expecting rows to sum — each night hour shows the full nightly cost once.* |
| 4 | **Card** | `Break-Even Night Orders` / `vs. 29,343 actual (+53.1%)` | `[Break-Even Night Orders]` · Tooltip `[Break-Even Orders per Store-Night]` | Target `44,929` (`50.14`/store-night). Uses `KEEPFILTERS(DimDate[is_since_launch] = 1)` so mixed pre+post date ranges never mix pre-launch orders with post-launch fixed cost |
| 5 | **Clustered Column Chart** | `Per-Order Night CM by City (Q7)` / `All 4 cities negative after fixed cost` | X: `stores[city]` · Y: `[Variable CM per Order]`, `[CM per Order]` (`is_night = 1`) | Clearly shows **Variable CM is positive (+₹44.85 to +₹47.12)** before fixed store cost drags every city negative! Highlight Hyderabad **`-₹54.67`/ord** |
| 6 | **Clustered Bar Chart** | `Total Night CM by City (Q7)` / `Gurugram = worst total rupees (−₹280.2K)` | Y: `stores[city]` · X: `[Contribution Margin]` (`is_night = 1`) | Conditional fill `#EF4444`; sort ascending. Note: Gurugram `-₹280,222` (total) vs. Hyderabad `-₹54.67`/ord (unit) |
| 7 | **Table** | `Night Store-Level P&L (All 16 Night Stores)` | Columns: `stores[store_id]`, `stores[city]`, `[Night Delivered Orders]`, `[Variable CM per Order]`, `[Store Cost per Order]`, `[CM per Order]`, `[Contribution Margin]` | Filter: `stores[night_enabled] = 1`. Conditional data bars on `[Contribution Margin]`. Shows `SBEN01` (`-₹2.61`/ord) to `SHYD02` (`-₹56.10`/ord) |
| 8 | **Matrix / Table** | `Formula 1 vs. Sensitivity Scenarios (Non-Primary)` | Rows: `rider_hourly_cost[hour_band]` · Values: `[Contribution Margin]`, `[CM per Order]`, `[CM Formula 1b per Order]`, `[CM Formula 2 per Order]` | Add header note: *"Formula 1 is approved primary; 1b & 2 are sensitivity checks"* |

**Edit Interactions:** Turn off filtering from the `Q7 City` charts to the `Break-Even` card *only if* you want it to remain company-wide; otherwise let it dynamically show each city's break-even!

---

### Page 3 — `Operations, SLA & Customer Retention`
**Header Title:** `Operations, SLA & Customer Retention`
**Header Subtitle:** `On-time delivery (Q5), GMV refund rate (Q9), and night customer repeat behaviour (Q8)`
**Header Slicers:** `DimDate[launch_period_label]` (`Since Launch`), `stores[city]` (`All`).

| # | Visual Type | Title / Subtitle | Fields / Measures | Key Formatting & Notes |
|---:|---|---|---|---|
| 1 | **Card** | `Night On-Time %` / `15-min SLA (Q5)` | `[On-Time Delivery %]` (`is_night = 1`) | Target `80.31%` (`#10B981`) |
| 2 | **Card** | `Day On-Time %` / `10-min SLA (Q5)` | `[On-Time Delivery %]` (`is_night = 0`) | Target `66.58%` (`#EF4444`) |
| 3 | **Card** | `SLA Gap (Night − Day)` / `Partly driven by looser night SLA` | `[On-Time Gap (Night vs Day pp)]` | Target **`+13.73 pp`** |
| 4 | **Card** | `Night Refund Rate (GMV)` / `vs. 1.81% Day (+0.91 pp, Q9)` | `[Refund Rate by GMV %]` (`is_night = 1`) | Target **`2.72%`** |
| 5 | **Card** | `Night Repeat Rate (Q8)` / `7,687 / 8,968 customers` | `[Night Repeat Rate %]` | Target **`85.72%`** (vs. `80.20%` Day!) |
| 6 | **Clustered Column Chart** | `On-Time % by City: Night vs. Day` / `Consistent ~13–14 pp gap in all cities` | X: `stores[city]` · Y: `[On-Time Delivery %]` · Legend: `rider_hourly_cost[hour_band]` | Tooltips: `[Avg Promised Minutes]`, `[Avg Delivered Minutes]`. Add note: *"Night avg delivery = 12.51m vs. Day 9.12m"* |
| 7 | **Clustered Column Chart** | `Refund Rate by GMV % & Frequency vs. Severity` | X: `rider_hourly_cost[hour_band]` · Y: `[Refund Rate by GMV %]`, `[Refunded Order %]` · Tooltip: `[Avg Refund Severity %]` | Shows **frequency** drives the gap (`4.62%` vs. `2.99%` orders), while severity is nearly equal (`~59.3%` vs. `~60.3%`) |
| 8 | **Table** | `Retention Summary: Night vs. Day` | Values: `[Night Customers (1+)]`, `[Repeat Night Customers (2+)]`, `[One-Time Night Customers]`, `[Night Repeat Rate %]`, `[Avg Night Orders per Customer]`, `[Day Repeat Rate %]` | Single-glance comparison proving Night has **stronger repeat loyalty** (`85.72%` vs. `80.20%`) |

---

### Page 4 — `Free-Delivery Experiment & Data Quality Audit`
**Header Title:** `Free-Delivery Experiment (ITT) & Data Quality Audit`
**Header Subtitle:** `All 42,000 assigned users preserved (TREATAS) | Post-launch night window | Q10–Q12`
**Header Slicers:** **None required** *(Experiment page is locked to `is_since_launch = 1` & `is_night = 1` inside DAX measures so users cannot accidentally break the ITT population!)*

| # | Visual Type | Title / Subtitle | Fields / Measures | Key Formatting & Notes |
|---:|---|---|---|---|
| 1 | **Card** | `Free-Delivery Orders / User` / `15,754 / 21,098 assigned` | `[Exp Free Delivery Orders per User]` | Target **`0.7467`** (`#F59E0B`) |
| 2 | **Card** | `Control Orders / User` / `13,589 / 20,902 assigned` | `[Exp Control Orders per User]` | Target **`0.6501`** (`#4F46E5`) |
| 3 | **Card** | `Relative Lift (ITT)` / `p = 1.64 × 10⁻¹⁰ (Python Welch)` | `[Exp Relative Lift %]` | Target **`+14.86%`** (`#10B981`); *note below: below `+71.75%` break-even lift* |
| 4 | **Card** | `Var CM Diff / Assigned User` / `₹25.71 Treat vs. ₹38.44 Ctrl` | `[Exp Var CM Diff per User]` | Target **`-₹12.73`** (`#EF4444`) |
| 5 | **Card** | `Adjusted Treatment Impact` / `−₹12.73 × 21,098 treat users` | `[Exp Adjusted Treatment-Arm Impact]` | Target **`-₹268,664.30`** (`#EF4444`) |
| 6 | **Clustered Column Chart** | `Experiment Arm Comparison: Volume vs. Variable CM` | X: `experiment_assignment[experiment_group]` · Y1: `[Night Orders per Assigned User]` · Y2 (separate chart): `[Exp Variable CM per Assigned User]` | Side-by-side visuals clearly tell the story: **Volume up +14.86%, Profit down −33.13%** |
| 7 | **Table** | `ITT Arm Breakdown (Zero-Order Users Preserved)` | Rows: `experiment_assignment[experiment_group]` · Values: `[Assigned Users]`, `[Exp Users with 1+ Night Order]`, `[Exp Zero-Order Users]`, `[Exp Activation Rate % (1+)]`, `[Experiment Night Orders]`, `[Night Orders per Assigned User]`, `[Exp Variable CM (Pre-Store)]` | Totals check: `42,000` users, `29,343` night orders |
| 8 | **Text / Table Callout** | `Python-Verified Statistical Tests` | *(Static verified reference box — not DAX)* | Welch `t = 6.39`, `p = 1.64e-10`; Delta 95% CI `[+10.09%, +19.83%]`; Activation 1+ `p = 0.3773` (**Not sig.**); SRM `p = 0.3389`; City `χ² p = 0.4925`; Pre-launch `p = 0.8270` |
| 9 | **Two Audit Cards** | `Q10: Duplicate Rows Removed` & `Q11: Raw UTC Rows` | *(Static audit reference cards — sourced from CSVs)* | **`3,702`** dup rows (`1,133` exact + `2,569` non-identical); **`102,224`** raw UTC rows (`legacy_pos`, `30.04%`) |

---

## 4. Documented Limitations & Presentation Notes

1. **Q10 (`3,702`) & Q11 (`102,224`) Audit Metrics:** Come from the Phase 3 cleaning audit (`data/audit/duplicate_rows_removed.csv`) and raw file inspection (`outputs/sql_results/11_raw_utc_timestamp_rows.csv`), **not** `delivered_orders`. Always label these cards *"Data Quality Audit (Static Reference)"*.
2. **Statistical Significance Source:** Power BI DAX does not compute Welch-Satterthwaite `p`-values or Delta-method CIs; keep those explicitly labeled as *"Python-Verified"*.
3. **No City Slicer on Page 4:** `experiment_assignment` is intentionally disconnected and has no `city` column. Never add a `stores[city]` slicer to Page 4 ITT KPI cards.
4. **No Session Conversion Telemetry:** Never label `[Exp Activation Rate % (1+)]` or `[Night Orders per Assigned User]` as *"Conversion Rate"*.
5. **Descriptive Throughput Warning (Q3):** `8.19` vs. `4.60` orders per store-hour reflects operating density only — pair it visually with `-₹24.36`/ord CM so executives never mistake high demand for profitability.
6. **Strategic Recommendation Footer (optional Page 4 box):** *Do **not** scale blanket free delivery (`+14.86%` lift vs. `+71.75%` break-even lift needed). Fix the `-₹24.36`/order unit economics first via minimum order value (MOV) thresholds, targeted store-hour optimization in Hyderabad/Gurugram, and night SLA/rider-dispatch efficiency.*
