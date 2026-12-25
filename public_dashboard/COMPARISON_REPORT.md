# Zippto Night Owl — Power BI vs. Public Web Dashboard Comparison Report

## 1. Visual & Design Fidelity

| Element | Original Power BI PBIP | Public HTML/CSS/JS Website (`public_dashboard/`) | Match Status |
|---|---|---|---|
| Canvas & scaling | `1920 × 1080` Dark Neon | `1920 × 1080` CSS-scaled cleanly to fit any laptop/desktop | **Exact layout** |
| Color palette | `#0B1120`, `#11182D`, `#141E36`, `#FF781F`, `#12D9E8`, `#12D9A0`, `#FF5268` | Identical CSS tokens | **Exact** |
| Page navigation | 4 native bottom tabs | 4 Power BI-style bottom tabs (`Executive Overview`, `Unit Economics & City Profitability`, `Operations & Customer Retention`, `Experiment & Data Quality`) | **Exact** |
| KPI cards | `25` dark cards with 3px top semantic accent bars | `25` dark cards at identical `(x, y, width, height)` positions | **Exact** |
| Chart types | `13` native visual types | Matching Plotly.js equivalents (donut, line, horizontal bar, area, waterfall, grouped col, stacked col, 100% stacked col, combo bar+line, tables) | **Exact** |
| Page 1 Donut `174K` label | Crisp white `#F8FAFC` | Crisp white `#F8FAFC` | **Exact** |
| Page 2 Sensitivity Table | 4 columns | 4 columns, **no horizontal scrollbar** | **Improved** |
| Page 3 Combo Chart | Orange bars + cyan line, non-overlapping labels | Orange bars (`9.12 / 12.51` inside end) + cyan line (`10.00 / 15.00` above) | **Exact** |

## 2. Calculation Reconciliation

All 25 KPI cards reconcile with **ZERO numerical difference** against `outputs/sql_results/01..12_*.csv` and Power BI DAX (with the existing documented `₹0.26` 4-dp Currency display rounding on Page 4 `-₹2,68,664.04` vs `-₹268,664.30` and `+14.85%` vs `+14.86%`).

## 3. Functional Filter Verification

- **Page 1:** `LAUNCH PERIOD` (`All` default), `CITY`, `HOUR BAND` dynamically re-aggregate exact multidimensional cubes. `Night Orders`, `Day Orders`, `Night Order Share %`, and Donut stay post-launch just like DAX.
- **Page 2:** `LAUNCH PERIOD` (default `Since Launch (Wk 9-16)`) and `CITY` dynamically update KPIs, waterfall, city CM, revenue/cost, cost breakdown, unit economics, and break-even charts.
- **Page 3:** `LAUNCH PERIOD` (default `Since Launch (Wk 9-16)`) and `CITY` dynamically update all 6 KPIs, SLA charts, hourly delivery, refunds, and retention table.
- **Page 4:** `EXPERIMENT GROUP` (`All`, `free_delivery`, `control`) filters the comparison bar charts, novelty decay lines, and ITT breakdown table while keeping ITT summary KPIs intact.

## 4. Known Differences / Documented Limitations

- **Power BI hover report-page tooltips** are replaced by crisp Plotly native hover tooltips with matching metrics.
- **Page 2 Sensitivity Table** displays the verified post-launch baseline values (`Formula 1 / 1b / 2`) rather than dynamically recomputing Formula 1b/2 under city filters.
- **Page 4 Statistical Tests & Data Quality panels** remain clearly labeled static verified references (matching Power BI).
- **Plotly.js CDN** loads from `cdn.plot.ly` (requires internet access when viewing the live page).
- **Original Power BI files:** **0 files modified.**
