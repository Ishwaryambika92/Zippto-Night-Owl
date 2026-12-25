# Zippto Night Owl — Phase 5, Question 7: Night Contribution Margin by City

> **Database:** `zippto_night_owl` (read-only `SELECT`)
> **SQL File:** `sql/analysis/07_city_night_contribution_margin.sql`
> **Result File:** `outputs/sql_results/07_city_night_contribution_margin.csv`
> **Post-Launch Window:** `2026-09-28 00:00:00 IST` through `2026-11-22` (`56` nights)
> **Direct Competition Answer (`questions.md` Q7 — *per night order*):** **`Hyderabad`** (`-₹54.67 / night order`)
> **Most Negative *Total* Night Contribution Margin:** **`Gurugram`** (`-₹280,221.90` total)

---

## 1. Exact Competition Question & Approved Primary Formula

- **Exact wording from `data/raw/questions.md` (line 17):**
  > `7. Which **city** has the most negative contribution margin per night order?`
- **Approved Primary Formula (`docs/analysis/contribution_margin_accounting.md`, Formula 1):**
  $$\text{Net Revenue} = 0.22 \times (\text{net\_gmv} - \text{discount}) + \text{delivery\_fee}$$
  $$\text{Contribution Margin} = \text{Net Revenue} - \text{Rider Cost} - \text{Packaging Cost} - \text{Allocated Night Store Cost}$$
- **Dynamic Cost Parameters (loaded from `business_costs` and `rider_hourly_cost`, zero hardcoded rates or dates):**
  - Goods gross margin: `22%` (`0.2200`)
  - Rider cost (`00:00–03:59 IST`): `₹58.00 / order`
  - Packaging cost: `₹7.00 / delivered order`
  - Night store fixed cost: `₹2,300.00 / night` × `4` night-enabled stores per city × `56` nights (`224` store-nights per city via complete `WITH RECURSIVE` store-date grid) = **`₹515,200.00` per city** (**`₹2,060,800.00`** total across `896` store-nights).
- **Refund Attribution:** Uses `delivered_orders` where refunds (`refund_gmv <= 0`) are already attributed once to their parent delivered order's timestamp (`00:00–03:59 IST`, `2026-09-28` onward).

---

## 2. Actual Query Results & Dual Rankings (`07_city_night_contribution_margin.csv`)

### 2.1 Ordered Lowest → Highest *Total* Night Contribution Margin

| Rank (Lowest Total CM) | Rank (Lowest CM / Order) | `city` | Night Delivered Orders | Store-Nights (`0`-Order) | Orders / Store-Night | Net Revenue (₹) | Rider Cost (₹) | Packaging Cost (₹) | Night Store Cost (₹) | Total Cost (₹) | Variable CM *(pre-store)* (₹) | **Total Night CM (₹)** | **CM / Order (₹)** | CM % of Net Rev |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **1** | 2 | **Gurugram** | 5,239 | 224 (`0`) | 23.39 | 575,513.10 | 303,862.00 | 36,673.00 | 515,200.00 | 855,735.00 | +234,978.10 | **`-280,221.90`** | **`-53.49`** | -48.69% |
| 2 | **1** | **Hyderabad** | 5,061 | 224 (`0`) | 22.59 | 567,464.58 | 293,538.00 | 35,427.00 | 515,200.00 | 844,165.00 | +238,499.58 | **`-276,700.42`** | **`-54.67`** | -48.76% |
| 3 | 3 | **Mumbai** | 8,973 | 224 (`0`) | 40.06 | 987,727.13 | 520,434.00 | 62,811.00 | 515,200.00 | 1,098,445.00 | +404,482.13 | **`-110,717.87`** | **`-12.34`** | -11.21% |
| 4 | 4 | **Bengaluru** | 10,070 | 224 (`0`) | 44.96 | 1,122,497.14 | 584,060.00 | 70,490.00 | 515,200.00 | 1,169,750.00 | +467,947.14 | **`-47,252.86`** | **`-4.69`** | -4.21% |
| — | — | **All 4 Cities** | **29,343** | **896 (`0`)** | **32.75** | **3,253,201.95** | **1,701,894.00** | **205,401.00** | **2,060,800.00** | **3,968,095.00** | **+1,345,906.95** | **`-714,893.05`** | **`-24.36`** | **-21.98%** |

*Additional GMV/discount/fee components stored in `outputs/sql_results/07_city_night_contribution_margin.csv`:*
- **Gurugram:** `gross_gmv = ₹2,469,618.56`, `refund_gmv = -₹67,463.41`, `net_gmv = ₹2,402,155.15`, `discount = ₹57,209.25`, `delivery_fee = ₹59,625.00`
- **Hyderabad:** `gross_gmv = ₹2,420,228.80`, `refund_gmv = -₹58,201.10`, `net_gmv = ₹2,362,027.70`, `discount = ₹56,052.32`, `delivery_fee = ₹60,150.00`
- **Mumbai:** `gross_gmv = ₹4,243,680.65`, `refund_gmv = -₹119,528.61`, `net_gmv = ₹4,124,152.04`, `discount = ₹96,642.38`, `delivery_fee = ₹101,675.00`
- **Bengaluru:** `gross_gmv = ₹4,806,626.25`, `refund_gmv = -₹133,805.16`, `net_gmv = ₹4,672,821.09`, `discount = ₹108,174.99`, `delivery_fee = ₹118,275.00`

---

## 3. Critical Distinction: Total CM vs. CM per Night Order

**All four cities have negative night contribution margin** under Primary Formula 1 — both in total rupees and per order — **but the #1 worst city flips depending on which metric is used:**

| Metric | Most Negative City | Value | Runner-Up | Value | Difference |
|---|---|---:|---|---:|---:|
| **Most Negative *Total* Night CM (₹)** | **Gurugram** | **`-₹280,221.90`** | Hyderabad | `-₹276,700.42` | `-₹3,521.48` |
| **Most Negative *Per-Order* Night CM (₹/order)** *(Exact Q7 Competition Answer)* | **Hyderabad** | **`-₹54.67 / order`** | Gurugram | `-₹53.49 / order` | `-₹1.19 / order` *(unrounded: `-₹1.1854`)* |

**Why they flip (simple math):**
- Both cities pay the **exact same fixed night-store cost** (`₹515,200.00` for `4` stores × `56` nights).
- **Per-order (`questions.md` Q7):** Hyderabad has **`178` fewer orders** (`5,061` vs. `5,239`), so its fixed cost per order is **`₹3.46 / order` higher** (`₹101.80` vs. `₹98.34`). That more than cancels out Hyderabad's **`+₹2.27 / order` advantage** in variable CM (`+₹47.12` vs. `+₹44.85`) → **`+2.27 - 3.46 = -₹1.19 / order` worse** (`-₹54.67` vs. `-₹53.49`).
- **Total rupees:** Because total CM equals `Total Variable CM − ₹515,200.00`, Gurugram loses **`₹3,521.48` more in total** despite having `178` more orders! Why? Because Gurugram's **lower variable margin per order** (`+₹44.85` vs. Hyderabad's `+₹47.12`) produces a smaller total variable-margin pool to offset the fixed store cost (`+₹234,978.10` vs. `+₹238,499.58`, a `-₹3,521.48` gap).

---

## 4. What Drives the Negative Margin? (Volume vs. Per-Order Economics)

| City | Night Orders | Gross AOV (₹) | Discount / Ord (₹) | Fee / Ord (₹) | Free-Deliv % | Refund % of Gross GMV | Net Rev / Ord (₹) | Var CM / Ord (₹) | Store Cost / Ord (₹) | CM / Ord (₹) | Break-Even Orders (`+/Night`) | Growth Needed |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Gurugram** | 5,239 | 471.39 | 10.92 | 11.38 | 54.48% | 2.73% | 109.85 | **+44.85** | 98.34 | -53.49 | 11,487 (`51.28`) | **+119.3%** |
| **Hyderabad** | 5,061 | 478.21 | 11.08 | 11.89 | 52.46% | 2.40% | 112.12 | **+47.12** | 101.80 | -54.67 | 10,933 (`48.81`) | **+116.0%** |
| **Mumbai** | 8,973 | 472.94 | 10.77 | 11.33 | 54.68% | 2.82% | 110.08 | **+45.08** | 57.42 | -12.34 | 11,429 (`51.02`) | **+27.4%** |
| **Bengaluru** | 10,070 | 477.32 | 10.74 | 11.75 | 53.02% | 2.78% | 111.47 | **+46.47** | 51.16 | -4.69 | 11,087 (`49.49`) | **+10.1%** |

**Clear Diagnosis — *Both* Matter, but Low Order Volume Against Fixed Costs Dominates City Ranking:**
1. **City-to-city losses are overwhelmingly driven by *order volume* vs. fixed store cost:** Variable CM per order is positive and tightly clustered across all 4 cities (**`+₹44.85` to `+₹47.12 / order`**, a spread of only **`₹2.27`**). By contrast, **fixed store cost per order ranges from `₹51.16` (Bengaluru) to `₹101.80` (Hyderabad)** — a **`₹50.64 / order` spread (`22×` larger!)** caused purely by identical `4`-store night footprints serving roughly half the volume in Hyderabad (`22.59` orders/store-night) and Gurugram (`23.39`) compared to Mumbai (`40.06`) and Bengaluru (`44.96`).
2. **Within the two bottom cities (Gurugram vs. Hyderabad), *per-order economics* tip total loss:** Gurugram's `-₹2.27/order` lower variable CM (driven by lower Gross AOV `₹471.39` vs. `₹478.21`, lower delivery fee/order `₹11.38` vs. `₹11.89`, and higher refund rate `2.73%` vs. `2.40%`) makes its **total** loss slightly worse than Hyderabad's (`-₹280,221.90` vs. `-₹276,700.42`) even with `178` more orders.
3. **Store-level check confirms NO individual night store breaks even yet:** All **`16 / 16`** night-enabled stores have negative night CM, ranging from **`-₹2.61 / order`** (`SBEN01`, Bengaluru, `2,588` orders / `46.21` per night) down to **`-₹56.10 / order`** (`SHYD02`, Hyderabad, `1,240` orders / `22.14` per night).

---

## 5. Sensitivity Check *(Formula 1b & Formula 2 — Non-Primary Benchmarks)*

| City | Primary F1 Total (₹) | **Primary F1 / Ord (₹)** | F1b Total (₹) | F1b / Ord (₹) | F2 Total (₹) | F2 / Ord (₹) |
|---|---:|---:|---:|---:|---:|---:|
| **Hyderabad** | -276,700.42 | **`-54.67`** *(Rank #1 worst)* | -276,420.28 | `-54.62` *(Rank #1)* | -322,097.27 | **`-63.64`** *(Rank #1)* |
| **Gurugram** | **`-280,221.90`** *(Rank #1 worst)* | `-53.49` | **`-279,918.51`** *(Rank #1)* | `-53.43` | **`-332,843.36`** *(Rank #1)* | `-63.53` |
| **Mumbai** | -110,717.87 | `-12.34` | -110,085.79 | `-12.27` | -203,950.19 | `-22.73` |
| **Bengaluru** | -47,252.86 | `-4.69` | -46,671.44 | `-4.63` | -151,620.88 | `-15.06` |

- **Rankings are 100% robust across all three formulas:** **Hyderabad** stays #1 worst *per night order* (`-₹54.67`, `-₹54.62`, `-₹63.64`) and **Gurugram** stays #1 worst *in total rupees* (`-₹280,221.90`, `-₹279,918.51`, `-₹332,843.36`) across every accounting variant!

---

## 6. Validation & Reconciliation vs. Question 6 (All Exact `0.00` Delta)

| Metric | Sum of 4 Cities (Q7 CSV) | Q6 Night Row (`06_...csv`) | Delta | Status |
|---|---:|---:|---:|---|
| `night_delivered_orders` | `29,343` | `29,343` | `0` | **EXACT MATCH** |
| `gross_gmv` (₹) | `13,940,154.26` | `13,940,154.26` | `0.00` | **EXACT MATCH** |
| `refund_gmv` (₹) | `-378,998.28` | `-378,998.28` | `0.00` | **EXACT MATCH** |
| `net_gmv` (₹) | `13,561,155.98` | `13,561,155.98` | `0.00` | **EXACT MATCH** |
| `discount` (₹) | `318,078.94` | `318,078.94` | `0.00` | **EXACT MATCH** |
| `delivery_fee` (₹) | `339,725.00` | `339,725.00` | `0.00` | **EXACT MATCH** |
| `net_revenue` (₹) | `3,253,201.95` | `3,253,201.95` | `0.00` | **EXACT MATCH** |
| `rider_cost` (₹) | `1,701,894.00` | `1,701,894.00` | `0.00` | **EXACT MATCH** |
| `packaging_cost` (₹) | `205,401.00` | `205,401.00` | `0.00` | **EXACT MATCH** |
| `night_store_cost` (₹) | `2,060,800.00` | `2,060,800.00` | `0.00` | **EXACT MATCH** |
| `total_cost` (₹) | `3,968,095.00` | `3,968,095.00` | `0.00` | **EXACT MATCH** |
| `total_contribution_margin` (₹) | `-714,893.05` | `-714,893.05` | `0.00` | **EXACT MATCH** |
| Weighted `cm_per_order` (₹) | `-24.36` | `-24.36` | `0.00` | **EXACT MATCH** |

- Pre-checks: `29,343` rows = `29,343` distinct `order_id`s, `0` `NULL` city/money fields, `0` night orders at `night_enabled = 0` stores, `0` zero-order store-nights (`896` store-nights verified).

---

## 7. Strategic Business Takeaway

- **Bengaluru** (`+10.1%` volume needed to break even) and **Mumbai** (`+27.4%` needed) are near-term viable markets where targeted basket-size or demand-density improvements (or testing modest night delivery fees / minimum order values) can turn Night Owl profitable.
- **Hyderabad** (`-₹54.67/order`, `+116.0%` volume needed) and **Gurugram** (`-₹53.49/order`, `+119.3%` volume needed, `-₹280,221.90` total loss) currently carry **`77.9%`** of total Night Owl dollar losses (`-₹556,922.32` of `-₹714,893.05`) despite representing only **`35.1%`** of night orders (`10,300` of `29,343`). Consolidating night operations from `4` stores down to `2` hub stores per city (cutting fixed store overhead in half from `₹515,200` to `₹257,600` per city, subject to SLA impact testing) would immediately address the dominant cost driver in both cities.
