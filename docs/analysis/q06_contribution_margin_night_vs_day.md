# Zippto Night Owl — Phase 5, Question 6: Contribution Margin (Night vs. Day)

> **Database:** `zippto_night_owl` (read-only `SELECT`)
> **SQL File:** `sql/analysis/06_contribution_margin_night_vs_day.sql`
> **Result File:** `outputs/sql_results/06_contribution_margin_night_vs_day.csv`
> **Post-Launch Window:** `2026-09-28 00:00:00 IST` through `2026-11-22` (`56` days / 8 weeks)
> **Approved Primary Result (Formula 1):** Night CM/order = **`-₹24.36`** | Day CM/order = **`+₹94.88`** (`Night − Day = -₹119.25 / order`)

---

## 1. Exact Competition Question & Approved Primary Formula

- **Exact wording from `data/raw/questions.md` (line 16):**
  > `6. What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?`
- **Approved Primary Formula (`docs/analysis/contribution_margin_accounting.md`, Formula 1 — Cost-Sheet-Based Interpretation):**
  $$\text{Net Revenue} = 0.22 \times (\text{net\_gmv} - \text{discount}) + \text{delivery\_fee}$$
  $$\text{Contribution Margin} = \text{Net Revenue} - \text{Rider Cost} - \text{Packaging Cost} - \text{Allocated Night Store Cost}$$
- **Dynamic Cost Inputs (zero hardcoded rates or dates in SQL):**
  - `business_costs.gross_margin_on_goods` = `0.2200` (`22%`)
  - `business_costs.packaging_cost_per_order` = `₹7.00`
  - `business_costs.night_store_cost_per_store_per_night_inr` = `₹2,300.00`
  - `rider_hourly_cost.rider_cost_per_order` (joined on `HOUR(created_at_ist) = hour`): **`₹58.00`** (`0–3` IST), **`₹42.00`** (`4–5, 22–23` IST), **`₹34.00`** (`6–21` IST)
- **Refund Attribution & No Double-Subtraction:** Uses `delivered_orders` where each refund (`refund_gmv <= 0`) is already linked once onto its parent delivered order's timestamp (`net_gmv = gmv + refund_gmv`). Refund GMV is never subtracted twice.

---

## 2. Actual Primary Results — Formula 1 (`06_contribution_margin_night_vs_day.csv`)

### 2.1 Total P&L Components by Hour Band

| Component | Night (`00:00–03:59 IST`) | Day (`04:00–23:59 IST`) | Combined Post-Launch |
|---|---:|---:|---:|
| **Delivered orders** | **29,343** | **144,383** | **173,726** |
| Gross GMV (₹) | 13,940,154.26 | 83,063,651.18 | 97,003,805.44 |
| Refund GMV (₹) | -378,998.28 | -1,503,782.75 | -1,882,781.03 |
| **Net GMV (₹)** | **13,561,155.98** | **81,559,868.43** | **95,121,024.41** |
| Discounts (₹) | 318,078.94 | 1,693,106.82 | 2,011,185.76 |
| Delivery fee revenue (₹) | 339,725.00 | 2,165,745.00 | 2,505,470.00 |
| **Net Revenue (₹)** `0.22*(net_gmv - discount) + fee` | **3,253,201.95** | **19,736,432.55** | **22,989,634.50** |
| Rider cost (₹) | 1,701,894.00 | 5,026,270.00 | 6,728,164.00 |
| Packaging cost (₹) | 205,401.00 | 1,010,681.00 | 1,216,082.00 |
| Allocated night store cost (₹) | 2,060,800.00 | 0.00 | 2,060,800.00 |
| **Total Cost (₹)** | **3,968,095.00** | **6,036,951.00** | **10,005,046.00** |
| **Total Contribution Margin (₹)** | **-714,893.05** | **+13,699,481.55** | **+12,984,588.50** |

### 2.2 Per-Order Economics & Margin Percentages

| Metric | Night (`00:00–03:59 IST`) | Day (`04:00–23:59 IST`) | Night − Day |
|---|---:|---:|---:|
| Net Revenue per order (₹) | 110.87 | 136.69 | -25.83* |
| Rider cost per order (₹) | 58.00 | 34.81 | +23.19 |
| Packaging cost per order (₹) | 7.00 | 7.00 | 0.00 |
| Variable CM per order *(before store cost)* (₹) | **+45.87** | **+94.88** | -49.01 |
| Night store fixed cost per order (₹) | 70.23 | 0.00 | +70.23 |
| **Contribution Margin per order (₹)** | **-24.36** | **+94.88** | **-119.25*** |
| **CM % of Net Revenue** *(Primary Denominator: `CM / Net Revenue`)* | **-21.98%** | **+69.41%** | **-91.39 pp** |
| **CM % of Net GMV** *(Secondary Denominator: `CM / Net GMV`)* | **-5.27%** | **+16.80%** | **-22.07 pp** |

*\*Computed from unrounded per-order figures: Net Rev diff = `-₹25.83`, Rider diff = `-₹23.19`, Store cost diff = `-₹70.23`, Total CM/order diff = **`-₹119.2463`** → **`-₹119.25`**.*

---

## 3. City-Level Breakdown (Primary Formula 1)

*Night store cost uses the same complete `store × 56 nights` grid per city (`4` night-enabled stores × `56` nights = `224` store-nights × `₹2,300` = **`₹515,200.00`** per city).*

### 3.1 Night Orders (`00:00–03:59 IST`)

| City | Delivered Orders | Store-Nights | Net Revenue (₹) | Rider Cost (₹) | Packaging (₹) | Night Store Cost (₹) | Store Cost / Order (₹) | Total CM (₹) | **CM / Order (₹)** | CM % of Net Rev |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Hyderabad** | 5,061 | 224 | 567,464.58 | 293,538.00 | 35,427.00 | 515,200.00 | 101.80 | -276,700.42 | **-54.67** | -48.76% |
| **Gurugram** | 5,239 | 224 | 575,513.10 | 303,862.00 | 36,673.00 | 515,200.00 | 98.34 | -280,221.90 | **-53.49** | -48.69% |
| **Mumbai** | 8,973 | 224 | 987,727.13 | 520,434.00 | 62,811.00 | 515,200.00 | 57.42 | -110,717.87 | **-12.34** | -11.21% |
| **Bengaluru** | 10,070 | 224 | 1,122,497.14 | 584,060.00 | 70,490.00 | 515,200.00 | 51.16 | -47,252.86 | **-4.69** | -4.21% |
| **Total Night** | **29,343** | **896** | **3,253,201.95** | **1,701,894.00** | **205,401.00** | **2,060,800.00** | **70.23** | **-714,893.05** | **-24.36** | **-21.98%** |

### 3.2 Day Orders (`04:00–23:59 IST`)

| City | Delivered Orders | Net Revenue (₹) | Rider Cost (₹) | Packaging (₹) | Night Store Cost (₹) | Total CM (₹) | **CM / Order (₹)** | CM % of Net Rev |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Bengaluru** | 48,679 | 6,644,092.97 | 1,694,742.00 | 340,753.00 | 0.00 | +4,608,597.97 | **+94.67** | +69.36% |
| **Mumbai** | 44,353 | 6,060,636.81 | 1,544,258.00 | 310,471.00 | 0.00 | +4,205,907.81 | **+94.83** | +69.40% |
| **Hyderabad** | 25,581 | 3,497,145.44 | 890,202.00 | 179,067.00 | 0.00 | +2,427,876.44 | **+94.91** | +69.42% |
| **Gurugram** | 25,770 | 3,534,557.34 | 897,068.00 | 180,390.00 | 0.00 | +2,457,099.34 | **+95.35** | +69.52% |
| **Total Day*** | **144,383** | **19,736,432.55** | **5,026,270.00** | **1,010,681.00** | **0.00** | **+13,699,481.55** | **+94.88** | **+69.41%** |

*\*Display rounding note: summing the 4 rounded Day city `net_revenue` values equals `19,736,432.56` (`₹0.01` rounding difference vs. unrounded total `19,736,432.55`).*

---

## 4. Sensitivity Analysis *(Separated from Approved Primary Result)*

*These alternative benchmarks test unrecorded refund-side adjustments; they do **not** replace Primary Formula 1.*

| Scenario | Classification | Night Net Rev (₹) | Night Total CM (₹) | **Night CM / Order (₹)** | Day Net Rev (₹) | Day Total CM (₹) | **Day CM / Order (₹)** |
|---|---|---:|---:|---:|---:|---:|---:|
| **Formula 1** `0.22*(net_gmv - discount) + fee` | **PRIMARY** *(Approved)* | 3,253,201.95 | -714,893.05 | **-24.36** | 19,736,432.55 | +13,699,481.55 | **+94.88** |
| **Formula 1b** `0.22*net_gmv*(1 - discount/gmv) + fee` | **SENSITIVITY** *(Proportional discount)* | 3,254,998.98 | -713,096.02 | **-24.30** | 19,743,525.74 | +13,706,574.74 | **+94.93** |
| **Formula 2** `0.22*(gmv - discount) + fee - refund_abs_gmv` | **SENSITIVITY** *(100% refund absorption)* | 2,957,583.29 | -1,010,511.71 | **-34.44** | 18,563,482.01 | +12,526,531.01 | **+86.76** |

- **Robustness takeaway:** **Night is contribution-margin negative across all three formulas** (`-₹24.30` to `-₹34.44 / order`), while **Day is strongly positive across all three** (`+₹86.76` to `+₹94.93 / order`). Formula 1b shifts margins by only **`+₹0.06`** (Night) and **`+₹0.05`** (Day) vs. Formula 1.

---

## 5. Validation, NULL Checks & Reconciliation (All Passed)

| Check | Expected | Actual | Status |
|---|---|---|---|
| Active database | `zippto_night_owl` | `zippto_night_owl` | **PASS** |
| Post-launch rows & uniqueness (`order_id`) | `173,726` / `173,726` | `173,726` / `173,726` | **PASS** |
| `NULL` / missing financial & time values | `0` | `0` (`gmv`, `discount`, `delivery_fee`, `refund_gmv`, `net_gmv`, `created_at_ist`, `order_date_ist`, `order_hour_ist`) | **PASS** |
| `NULL` / missing `rider_cost_per_order` or `store_id` | `0` | `0` (all `29,343` Night orders match `₹58.00`; Day: `14,656` @ `₹42.00` + `129,727` @ `₹34.00`) | **PASS** |
| Night orders at `night_enabled = 0` stores | `0` | `0` | **PASS** |
| `HOUR(created_at_ist)` vs. `order_hour_ist` / `DATE(...)` vs. `order_date_ist` | `0` mismatches | `0` mismatches | **PASS** |
| Store-night calendar grid (`16 × 56`, `2026-09-28`–`2026-11-22`) | `896` store-nights, `₹2,060,800.00` | `896` store-nights, `0` zero-order store-nights, `₹2,060,800.00` | **PASS** |
| Per-order `2300 / sn_orders` allocation sum check | `₹2,060,800.00` | `₹2,060,800.00` (`0.00` delta) | **PASS** |
| Independent `orders` ledger check (`DELIVERED` + parent-attributed `REFUNDED`) | Night `₹3,253,201.95`; Day `₹19,736,432.55` | Exact match (`0.00` delta — proves zero double-subtraction!) | **PASS** |
| Reconcile formula algebra on totals | `0.22*(net_gmv - disc) + fee` | Night `3,253,201.9488`, Day `19,736,432.5542` (`0.00` delta rounded) | **PASS** |
| Order counts & GMV vs. Q2–Q5 | `29,343` + `144,383` = `173,726`; Net GMV `₹95,121,024.41` | Exact match (`0.00` delta) | **PASS** |

---

## 6. Business Interpretation

- **Fixed night-store cost drives the negative night margin — NOT negative variable economics:**
  - Before fixed store overhead, **every Night order generates `+₹45.87` in positive variable contribution margin** (`₹110.87` net revenue − `₹58.00` rider − `₹7.00` packaging = **`+₹1,345,906.95`** total).
  - However, fixed night-store overhead (`₹2,060,800.00` across `896` store-nights = **`₹70.23 / order`**) turns Night negative at **`-₹714,893.05`** (**`-₹24.36 / order`**).
- **Waterfall of the `-₹119.25` Night − Day CM/order gap:**
  - **58.9%** (`-₹70.23`): Fixed night-store cost (`₹70.23` vs. `₹0.00` allocated to Day).
  - **21.7%** (`-₹25.83`): Lower net revenue per order (`₹110.87` vs. `₹136.69` — smaller baskets + refunds).
  - **19.4%** (`-₹23.19`): Higher rider cost per order (`₹58.00` vs. blended `₹34.81`).
  - **0.0%** (`₹0.00`): Packaging cost (`₹7.00` both bands).
- **Night break-even scale requirement:** At the current `+₹45.87` variable CM/order, covering `₹2,060,800.00` in fixed night-store cost requires **`~44,929` night orders** (**`50.14` orders/store-night** vs. the current **`32.75`** orders/store-night — a **`+53.1%`** volume increase, *holding AOV, discounts, fees, and rider payouts constant*).
- **City divergence is pure fixed-cost dilution:** Daytime CM/order is nearly identical across all four cities (`+₹94.67` to `+₹95.35`). At Night, because every city pays the exact same `₹515,200.00` fixed cost across `4` night-enabled stores, **Hyderabad (`5,061` orders, `₹101.80`/order store cost → `-₹54.67`/order)** and **Gurugram (`5,239` orders, `₹98.34`/order → `-₹53.49`/order)** lose far more per order than **Mumbai (`-₹12.34`/order)** and **Bengaluru (`-₹4.69`/order)**!

---

## 7. Limitations & Assumptions

1. **Refund discount & delivery-fee reversals not explicitly recorded:** All `10,005` refund rows record `discount = 0.00` and `delivery_fee = 0.00`. Under Primary Formula 1, delivery fees remain counted on all **`36` post-launch full refunds** (`15` Night, `21` Day), and **`174` post-launch orders** (`30` Night, `144` Day) have `discount > net_gmv`.
2. **Day store fixed cost = `₹0.00`:** `cost_sheet.json` provides fixed store cost only for night (`00:00–04:00 IST`), not for daytime operations. Thus Day CM (`+₹94.88/order`) is **before** any daytime rent/staffing overhead, which partially inflates the raw Night − Day gap.
3. **Marginal vs. allocated fixed-cost perspective:** Night orders already generate `+₹1.35M` in variable contribution before fixed store overhead; operating decisions (closing stores vs. growing volume/AOV/delivery fees) should weigh store-level economics separately.
4. **Delivered orders only:** Excludes `cancelled_orders` (`8,661` all-time; `1,253` night since launch).
