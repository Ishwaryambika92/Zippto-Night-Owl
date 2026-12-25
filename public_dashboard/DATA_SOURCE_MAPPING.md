# Zippto Night Owl — Public Dashboard Data Source Mapping

Every metric and chart inside `public_dashboard/` is rendered from `data/validated_dashboard_data.json` (and identical `file://`-safe wrapper `data/validated_dashboard_data.js`), generated read-only from the project's validated cleaned CSVs and SQL outputs.

## Page 1 — Executive Overview

| Metric / Visual | Source File(s) | Reporting Scope | Verified Value | Display Format |
|---|---|---|---|---|
| `TOTAL ORDERS` | `data/cleaned/orders_delivered.csv`, `outputs/sql_results/01_delivered_orders_count.csv` | Controlled by `LAUNCH PERIOD` slicer (default `All` = 16 wks) | `316,981` | Integer (`en-IN`) |
| `NIGHT ORDERS (00-04)` | `data/cleaned/orders_delivered.csv`, `outputs/sql_results/03_delivered_orders_by_hour_band.csv` | Post-launch (Wk 9–16) | `29,343` | Integer (`en-IN`) |
| `DAY ORDERS (04-24)` | `data/cleaned/orders_delivered.csv`, `outputs/sql_results/03_delivered_orders_by_hour_band.csv` | Post-launch (Wk 9–16) | `144,383` | Integer (`en-IN`) |
| `NIGHT ORDER SHARE` | `outputs/sql_results/03_delivered_orders_by_hour_band.csv` | Post-launch (Wk 9–16) | `16.89%` | Percent (`2 dp`) |
| `NET GMV` | `orders_delivered.csv` + `orders_refunded.csv` (`parent_order_id`) | Controlled by `LAUNCH PERIOD` slicer (default `All` = 16 wks) | `₹176,256,652.75` | `₹176.26M` |
| `NIGHT GROSS AOV` | `outputs/sql_results/04_aov_night_vs_day.csv` | Post-launch Night | `₹475.08` | `₹#,##0.00` |
| `NIGHT CM / ORDER` | `outputs/sql_results/06_contribution_margin_night_vs_day.csv` | Post-launch Night (Formula 1) | `-₹24.36` | `₹#,##0.00` |
| Donut (`Night vs. Day Performance`) | `cube_main` (`is_since_launch = 1`) | Post-launch (Wk 9–16) | `144,383` / `29,343` (`174K` centre) | Count + `%` |
| Weekly Orders Trend | `cube_week` | Weeks 1–16 chronological | Matches `orders_delivered.csv` | Line |
| Night vs. Day CM | `cube_main` + `store_nights` | Slicer scope (default 16 wks) | Day `~₹27M`, Night `-₹714.89K` | Horizontal Bar |
| City-Wise Net GMV | `cube_main` | Slicer scope (default 16 wks) | BLR/MUM/GGN/HYD | Horizontal Bar |
| Hourly Order Distribution | `cube_hour` | Slicer scope (default 16 wks) | `00–23 IST` | Area Chart |

## Page 2 — Unit Economics & City Profitability

Default `LAUNCH PERIOD`: **`Since Launch (Wk 9-16)`**. Formula 1: `0.22 × (Net GMV − Discount) + Delivery Fee − Rider Cost − ₹7/order − ₹2,300/store-night`.

| Metric / Visual | Verified Source | Scope | Verified Value |
|---|---|---|---|
| `NIGHT NET REVENUE (F1)` | `06_contribution_margin_night_vs_day.csv` | Post-launch Night | `₹3.25M` (`₹3,253,201.95`) |
| `NIGHT CONTRIBUTION MARGIN` | `06_contribution_margin_night_vs_day.csv` | Post-launch Night | `-₹714.89K` (`-₹714,893.05`) |
| `NIGHT CM / ORDER` | `06_contribution_margin_night_vs_day.csv` | Post-launch Night | `-₹24.36` |
| `DAY CM / ORDER` | `06_contribution_margin_night_vs_day.csv` | Post-launch Day | `₹94.88` |
| `NIGHT RIDER COST / ORDER` | `cost_rider_by_hour.csv` + `orders_delivered.csv` | Post-launch Night | `₹58.00` |
| `NIGHT STORE FIXED COST` | `896` store-nights × `₹2,300` | Post-launch Night | `₹2.06M` (`₹2,060,800.00`) |
| City Night CM (`p2-ch-citycm`) | `07_city_night_contribution_margin.csv` | Post-launch Night | GGN `-₹280.2K`, HYD `-₹276.7K`, MUM `-₹110.7K`, BLR `-₹47.3K` |
| Break-Even vs. Actual | `store_nights` + `cube_main` | Post-launch Night | `44,929` vs `29,343` (`+53.1%` gap) |
| Sensitivity Table | Verified Formula 1 / 1b / 2 | Post-launch | Day `94.88 / 94.93 / 86.76`, Night `-24.36 / -24.30 / -34.44` |

## Page 3 — Operations & Customer Retention

Default `LAUNCH PERIOD`: **`Since Launch (Wk 9-16)`**.

| Metric | Verified Source | Post-Launch Verified Value |
|---|---|---|
| `NIGHT ON-TIME %` | `05_on_time_delivery_night_vs_day.csv` | `80.31%` (`15-min SLA`) |
| `DAY ON-TIME %` | `05_on_time_delivery_night_vs_day.csv` | `66.58%` (`10-min SLA`) |
| `NIGHT AVG DELIVERY (MIN)` | `05_on_time_delivery_night_vs_day.csv` | `12.51` |
| `DAY AVG DELIVERY (MIN)` | `05_on_time_delivery_night_vs_day.csv` | `9.12` |
| `NIGHT REPEAT RATE` | `08_night_customer_repeat_rate.csv` | `85.72%` (`7,687 / 8,968`) |
| `DAY REPEAT RATE` | `08_night_customer_repeat_rate.csv` | `80.20%` (`29,155 / 36,352`) |
| Refund Rate (`GMV %` / `Order %`) | `09_refund_rate_night_vs_day.csv` | Night `2.72% / 4.62%`, Day `1.81% / 2.99%` |

## Page 4 — Experiment & Data Quality

| Metric | Verified Source | Verified Value |
|---|---|---|
| `FREE DELIVERY ORD / USER` | `12_night_orders_per_assigned_user_experiment.csv` | `0.7467` (`15,754 / 21,098`) |
| `CONTROL ORD / USER` | `12_night_orders_per_assigned_user_experiment.csv` | `0.6501` (`13,589 / 20,902`) |
| `RELATIVE LIFT (ITT)` | Power BI display (`+14.8550%` unrounded) | `+14.85%` (exact `+14.86%`) |
| `OVERALL ACTIVATION (1+)` | `experiment_assignment.csv` | `21.35%` (`8,968 / 42,000`) |
| `VAR CM DIFF / USER*` | Pre-store Var CM cube | `-₹12.73` (`-12.7341`) |
| `ADJUSTED ARM IMPACT*` | Power BI 4-dp Currency display | `-₹2,68,664.04` (exact `-₹268,664.30`) |
| Weekly Novelty Decay | `cube_week` + `experiment_assignment.csv` | `W9 +36.57% → W16 -0.03%` |
| Data Quality Panel | `data/audit/before_after_report.csv` | `340,249 → 335,647` clean |
