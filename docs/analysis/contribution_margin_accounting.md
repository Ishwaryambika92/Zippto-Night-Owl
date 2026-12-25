# Zippto Night Owl — Approved Contribution Margin Accounting Methodology (Phase 5)

> **Status:** **APPROVED** — Primary formula and sensitivity scenarios formally adopted for Phase 5 SQL business analysis.
> **Primary Formula:** **Formula 1** (direct cost-sheet-based interpretation).
> **Sensitivity Scenarios:** **Formula 1b** (proportional discount allocation) and **Formula 2** (100% refund GMV absorption).
> **Scope & Safety:** Based strictly on read-only forensic inspection of `data/raw/cost_sheet.json`, `data/raw/questions.md`, `data/cleaned/orders_delivered.csv`, `data/cleaned/orders_refunded.csv`, `docs/cleaning_strategy.md`, `docs/analysis/database_data_dictionary.md`, and MySQL database `zippto_night_owl`. `datatrust360` was never accessed.
> **Not Calculated Yet:** Final city-level or overall night/day profitability (`Q6`, `Q7`) has **not** been calculated yet.

---

## 1. Approved Accounting Methodology

### 1.1 Primary Formula — Formula 1 *(Primary Cost-Sheet-Based Interpretation)*

Formula 1 applies `data/raw/cost_sheet.json`'s stated formula (`"Net revenue = 22% of (GMV - discount) + delivery fee"`) consistently across both delivered orders and their linked negative-GMV refund rows (`refund_gmv <= 0`, `refund.discount = 0.00`, `refund.delivery_fee = 0.00`).

**Per-Order Formulas:**

```text
Net Revenue =
0.22 * (net_gmv - discount) + delivery_fee

Contribution Margin =
Net Revenue
- rider_cost_per_order
- packaging_cost_per_order
- allocated_night_store_cost
```

Where:
- `net_gmv = gmv + refund_gmv` (since `refund_gmv` is stored as a negative value on `delivered_orders`, adding it subtracts the refunded GMV).
- `discount` is the parent delivered order's promotional discount (`0.00`–`75.00`).
- `delivery_fee` is the parent delivered order's delivery fee (`0.00`, `15.00`, or `25.00`).
- `rider_cost_per_order` is joined from `rider_hourly_cost` on `delivered_orders.order_hour_ist = rider_hourly_cost.hour` (`₹58.00` for IST hours `0–3`; `₹42.00` for `4–5, 22–23`; `₹34.00` for `6–21`).
- `packaging_cost_per_order = ₹7.00` (`business_costs.packaging_cost_per_order`).
- `allocated_night_store_cost = ₹2,300.00 / store_night_delivered_orders` for night delivered orders (`is_night = 1`, `is_since_launch = 1`) at the `16` night-enabled stores, and **`₹0.00`** for day orders (`is_night = 0`).

**Aggregated Period Formulas (`delivered_orders WHERE is_since_launch = 1`):**

- **Night (`is_night = 1`, `order_hour_ist IN (0, 1, 2, 3)`):**
  $$\text{Night CM per Order} = \frac{\sum \Big[ 0.22 \times (\text{net\_gmv} - \text{discount}) + \text{delivery\_fee} - \text{rider\_cost\_per\_order} - 7.00 \Big] - (\text{Night Store-Nights} \times 2300.00)}{\text{Count(Night Delivered Orders)}}$$

- **Day (`is_night = 0`, `order_hour_ist BETWEEN 4 AND 23`):**
  $$\text{Day CM per Order} = \frac{\sum \Big[ 0.22 \times (\text{net\_gmv} - \text{discount}) + \text{delivery\_fee} - \text{rider\_cost\_per\_order} - 7.00 \Big]}{\text{Count(Day Delivered Orders)}}$$

**Algebraic Equivalence to `cost_sheet.json`:**
$$\underbrace{0.22 \times (\text{gmv} - \text{discount}) + \text{delivery\_fee}}_{\text{Delivered Row}} + \underbrace{0.22 \times (\text{refund\_gmv} - 0) + 0}_{\text{Refund Row } (-R)} = 0.22 \times (\text{net\_gmv} - \text{discount}) + \text{delivery\_fee}$$

---

### 1.2 Sensitivity Scenarios *(Alternative Analytical Benchmarks — Not Primary)*

To quantify sensitivity around unrecorded refund-side adjustments (discount reversal and perishable inventory loss), **Formula 1b** and **Formula 2** will be reported strictly as **sensitivity scenarios** alongside the primary Formula 1 results:

| Classification | Scenario | Net Revenue Formula | Contribution Margin Formula | Analytical Interpretation |
|---|---|---|---|---|
| **PRIMARY** *(Approved Baseline)* | **Formula 1 — Cost-Sheet-Based Interpretation** | `0.22 * (net_gmv - discount) + delivery_fee` | `Net Revenue - rider_cost_per_order - packaging_cost_per_order - allocated_night_store_cost` | Directly mirrors applying `cost_sheet.json` row-by-row to delivered orders and negative `-R` refund rows. Reverses `22%` of refunded GMV; retains `delivery_fee` and full `discount`. |
| **SENSITIVITY** *(Scenario 1b)* | **Formula 1b — Proportional Discount Allocation** | `0.22 * net_gmv * (1 - discount / gmv) + delivery_fee` | `Net Revenue - rider_cost_per_order - packaging_cost_per_order - allocated_night_store_cost` | Scales promo discount proportionally with kept GMV so full refunds yield `₹0.00` goods margin (eliminates negative goods margin when `net_gmv < discount`). Not explicitly stated in `cost_sheet.json`. |
| **SENSITIVITY** *(Scenario 2)* | **Formula 2 — 100% Refund GMV Absorption** | `0.22 * (gmv - discount) + delivery_fee - refund_abs_gmv` | `Net Revenue - rider_cost_per_order - packaging_cost_per_order - allocated_night_store_cost` | Downside stress test assuming Zippto absorbs `100%` of refunded GMV (zero vendor/inventory recovery on spoiled or returned goods). Not explicitly stated in `cost_sheet.json`. |

*(Note: All three formulas produce identical results for every unrefunded order where `refund_gmv = 0.00`.)*

---

### 1.3 Core Approved Accounting Rules

1. **Refund Discount and Delivery-Fee Reversals Are Not Explicitly Recorded:**
   - Across all `10,005` rows in `refunds`, `discount = 0.00`, `promo_code IS NULL`, and `delivery_fee = 0.00`.
   - Formula 1 follows the recorded ledger fields without inventing unrecorded discount or delivery-fee reversals. Formula 1b specifically tests sensitivity to proportional discount reversal.
2. **Keep Rider and Packaging Costs on Refunded Delivered Orders:**
   - All `10,005` refunds link 1-to-1 to completed `DELIVERED` parent orders (`delivered_minutes` is populated on all `10,005` parents; `0` refunds exist on `CANCELLED` orders).
   - Because physical fulfillment occurred, `rider_cost_per_order` and `packaging_cost_per_order` (`₹7.00`) remain incurred **once per delivered order** (never duplicated onto `-R` refund rows).
   - `cancelled_orders` (`8,661` rows, `delivered_minutes IS NULL`) are excluded per `questions.md` (*"Answer on cleaned data: delivered orders only"*).
3. **Attribute Refunds to Parent Order Timestamps (Avoiding `+6.00h` Lag Misclassification):**
   - Every refund row's `created_at_ist` is stamped exactly **`+6.00` hours** after its parent delivered order's `created_at_ist` (`refund_lag_hours = 6.00`).
   - Filtering by the raw refund timestamp instead of the parent order timestamp would misclassify **`2,946`** daytime orders (`18:00–21:59 IST`) as night refunds, **`1,357`** night orders (`00:00–03:59 IST`) as day refunds, and **`33`** pre-launch orders (`2026-09-27`) as post-launch (`2026-09-28`) refunds.
   - Therefore, all analyses attribute `refund_gmv` and `refund_abs_gmv` to the **parent delivered order's timestamp, night flag, launch flag, city, store, and hour** (using `delivered_orders`, or `refunds.parent_created_at_ist` / `parent_is_night` / `parent_is_since_launch` when inspecting the refund ledger).
4. **Night Fixed Cost Allocation — All `16` Night-Enabled Stores × `56` Nights:**
   - `night_store_cost_per_store_per_night_inr = ₹2,300.00` applies to **all `16` `stores.night_enabled = 1` stores** (`4` per city across Bengaluru, Mumbai, Gurugram, and Hyderabad) across **every night (`00:00–03:59 IST`) since launch** (`2026-09-28` through `2026-11-22` = **`56` nights**; `2026-11-23` contains only `36` `+6h`-lagged refund log timestamps from `2026-11-22` orders).
   - Total night store-nights = `16 × 56 =` **`896` store-nights** (**`₹2,060,800.00`** total fixed cost); per city = `4 × 56 =` **`224` store-nights** (**`₹515,200.00`** per city).
   - Day-only stores (`12` stores with `night_enabled = 0`) have `0` night orders and incur `₹0.00` night store cost. Day orders (`is_night = 0`) incur `₹0.00` fixed store cost (none specified in `cost_sheet.json`).
5. **Including Zero-Order Store-Nights Using a Complete Store-Date Grid:**
   - Grouping only on `delivered_orders` would silently drop any store-night that received zero delivered orders, undercounting fixed night overhead (`₹2,300.00` per store-night).
   - To include zero-order store-nights structurally in MySQL 8.0, build the full Cartesian store-date calendar grid first and `LEFT JOIN` aggregated night delivered orders:
     ```sql
     WITH RECURSIVE launch_dates AS (
         SELECT DATE('2026-09-28') AS night_date
         UNION ALL
         SELECT DATE_ADD(night_date, INTERVAL 1 DAY)
         FROM launch_dates
         WHERE night_date < DATE('2026-11-22')
     ),
     store_night_grid AS (
         SELECT s.store_id, s.city, d.night_date, bc.night_store_cost_per_store_per_night_inr AS store_night_cost
         FROM stores s
         CROSS JOIN launch_dates d
         CROSS JOIN business_costs bc
         WHERE s.night_enabled = 1
     ),
     night_orders_by_store_date AS (
         SELECT store_id, order_date_ist AS night_date, COUNT(*) AS night_order_count
         FROM delivered_orders
         WHERE is_since_launch = 1 AND is_night = 1
         GROUP BY store_id, order_date_ist
     )
     SELECT
         g.store_id,
         g.city,
         g.night_date,
         g.store_night_cost,
         COALESCE(o.night_order_count, 0) AS night_order_count
     FROM store_night_grid g
     LEFT JOIN night_orders_by_store_date o
       ON g.store_id = o.store_id AND g.night_date = o.night_date;
     ```
   - Because `store_night_grid` keeps all `896` `(store_id, night_date)` combinations regardless of whether `night_order_count` is `0` (`NULL` before `COALESCE`), every zero-order store-night's `₹2,300.00` fixed cost is always retained in the total night store cost numerator (and city-level numerator) when dividing by total delivered night orders.
   - Read-only verification on `zippto_night_owl` confirmed **`0` zero-order store-nights** actually occurred globally across the `896` store-nights (`min = 10`, `max = 66` delivered orders per store-night), yet all analytical SQL will still use this complete grid so zero-order store-nights remain handled accurately for any future data or narrower filter slice.

---

## 2. Source-Backed Forensic Findings

### 2.1 Refund Row Contents (`gmv`, `discount`, `delivery_fee`, `promo_code`)
Read-only SQL verification across all **`10,005`** rows in `refunds` (`data/cleaned/orders_refunded.csv`):

| Refund Field | Observed Value Across All `10,005` Refund Rows | Comparison to Parent `delivered_orders` |
|---|---|---|
| `gmv` | **Always negative** (`-₹3,166.67` to `-₹24.55`; sum = **`-₹3,374,553.45`**) | Ranges from **`20.00%`** (`0.199978`) to **`100.00%`** (`1.000000`) of **gross `parent_gmv`**. |
| `discount` | **`0.00` on all `10,005` rows** (`promo_code` is `NULL` on all `10,005` rows) | **`1,790`** parent orders had `parent_discount > 0.00` (`NIGHT15` / `SAVE15`). |
| `delivery_fee` | **`0.00` on all `10,005` rows** | **`9,267`** parent orders had `parent_delivery_fee > 0.00` (`₹15.00` or `₹25.00`). |

### 2.2 Refund Discounts & Delivery-Fee Reversals Evidence
- **Refund discounts not recorded (`0` rows):** All **`66` full refunds** (`refund_abs_gmv == parent_gmv`, including **`13` full refunds** whose parent order used a promo discount, e.g., `O0149455-R` and `O0165974-R`) equal `100%` of **gross `parent_gmv`** without deducting `parent_discount`. (`60` rows match `parent_gmv - parent_discount` only because `parent_discount = 0` on `53` of them plus `7` coincidental partial ratios.)
- **Consequence under Formula 1:** On **`275` refunded orders** (`30` in night since launch), `refund_abs_gmv > (parent_gmv - parent_discount)`, causing `(net_gmv - discount) < 0` and therefore a slightly negative goods margin component (`-0.22 * (discount - net_gmv)`). Example: `O0165974` (`gmv = ₹276.76`, `discount = ₹41.51`, `refund_gmv = -₹276.76`, `net_gmv = ₹0.00`, `net_gmv - discount = -₹41.51`).
- **Delivery fees not reversed (`0` rows):** Across all `10,005` refund rows — including all `66` full refunds — `refunds.delivery_fee = 0.00` and `refund_abs_gmv <= parent_gmv` (`max = 1.000000 × parent_gmv`). Delivery fees remain retained on refunded deliveries.

### 2.3 Store-Night Coverage Verified in `zippto_night_owl`
- `stores.night_enabled = 1`: **`16` stores** (`4` per city); `night_enabled = 0`: **`12` stores** (`3` per city), with **`0`** night orders fulfilled at day-only stores.
- Post-launch `delivered_orders` range: **`2026-09-28` to `2026-11-22`** (`56` consecutive nights).
- Store-night grid (`16 × 56`): **`896` store-nights**, **`0` zero-order store-nights**, `min = 10` delivered orders/store-night, `max = 66` delivered orders/store-night.

---

## 3. Documented Assumptions & Limitations

1. **Formula 1 (`0.22 * (net_gmv - discount) + delivery_fee`) is an approved interpretation of `cost_sheet.json`:** Because `cost_sheet.json` does not explicitly specify perishable write-off rules or discount clawback on refunds, Formula 1b and Formula 2 are retained as transparent sensitivity checks.
2. **No explicit refund-side `discount` or `delivery_fee` reversals exist in the source ledger:** Under Formula 1, `delivery_fee` remains counted as revenue even on the `66` full refunds (`15` night since launch), and `275` orders (`30` night since launch) produce negative `(net_gmv - discount)`.
3. **Day store fixed cost:** Not provided in `cost_sheet.json`; treated as `₹0.00` for day orders (`is_night = 0`).
4. **Physical fulfillment cost persistence:** `rider_cost_per_order` and `packaging_cost_per_order` (`₹7.00`) apply once to every delivered order regardless of subsequent refund; `cancelled_orders` (`8,661`) are excluded.
5. **Profitability results deferred:** Final aggregated night, day, and city-level contribution margins (`Q6`, `Q7`) will be computed only in the upcoming Phase 5 SQL query execution step.

---

## 4. Worked Examples Using Actual Database Records

All values below come directly from `delivered_orders`, `refunds`, `stores`, and `rider_hourly_cost` in `zippto_night_owl` (with `packaging_cost_per_order = ₹7.00` and `rider_cost_per_order = ₹58.00` for IST hours `0–3`):

| Attribute / Calculation | Case 1: Unrefunded Night Order | Case 2: Partial Refund (No Discount) | Case 3: Partial Refund (`NIGHT15`) | Case 4: Full Refund (`NIGHT15`) |
|---|---|---|---|---|
| **Order ID / Refund ID** | `O0165436` / `None` | `O0165500` / `O0165500-R` | `O0165463` / `O0165463-R` | `O0165974` / `O0165974-R` |
| **Store / Date / Hour (IST)** | `SBEN01` / `2026-09-30` / `00h` | `SGUR03` / `2026-10-01` / `02h` | `SHYD03` / `2026-09-30` / `01h` | `SBEN01` / `2026-10-01` / `00h` |
| **Delivered `gmv`** | ₹291.07 | ₹441.44 | ₹273.44 | ₹276.76 |
| **Delivered `discount`** | ₹0.00 | ₹0.00 | ₹41.02 | ₹41.51 |
| **Delivered `delivery_fee`** | ₹0.00 | ₹25.00 | ₹0.00 | ₹25.00 |
| **Refund `gmv` (`refund_abs_gmv`)** | ₹0.00 (`0.00`) | -₹97.12 (`97.12`, 22%) | -₹87.50 (`87.50`, 32%) | -₹276.76 (`276.76`, 100%) |
| **Refund `discount` & `delivery_fee`** | — | `₹0.00` & `₹0.00` | `₹0.00` & `₹0.00` | `₹0.00` & `₹0.00` |
| **`net_gmv` (`gmv + refund_gmv`)** | **₹291.07** | **₹344.32** | **₹185.94** | **₹0.00** |
| **Variable Cost (`rider + pkg`)** | `58.00 + 7.00 = ₹65.00` | `58.00 + 7.00 = ₹65.00` | `58.00 + 7.00 = ₹65.00` | `58.00 + 7.00 = ₹65.00` |
| **Store-Night Orders on Date** | `55` orders (`SBEN01`) | `22` orders (`SGUR03`) | `29` orders (`SHYD03`) | `46` orders (`SBEN01`) |
| **Allocated Store Cost (`2300 / N`)** | ₹41.82 | ₹104.55 | ₹79.31 | ₹50.00 |
| **Total Cost (`var + store`)** | **₹106.82** | **₹169.55** | **₹144.31** | **₹115.00** |
| **PRIMARY — Formula 1 Net Revenue** `0.22*(net_gmv - disc) + fee` | **₹64.04** | **₹100.75** | **₹31.88** | **₹15.87** *(`0.22*-41.51 + 25`)* |
| **PRIMARY — Formula 1 CM** | **-₹42.78** | **-₹68.80** | **-₹112.43** | **-₹99.13** |
| **SENSITIVITY — Formula 1b Net Revenue** `0.22*net_gmv*(1-disc/gmv) + fee` | ₹64.04 | ₹100.75 | ₹34.77 | ₹25.00 |
| **SENSITIVITY — Formula 1b CM** | -₹42.78 | -₹68.80 | -₹109.54 | -₹90.00 |
| **SENSITIVITY — Formula 2 Net Revenue** `0.22*(gmv - disc) + fee - ref_abs` | ₹64.04 | ₹25.00 | -₹36.37 | -₹200.01 |
| **SENSITIVITY — Formula 2 CM** | -₹42.78 | -₹144.55 | -₹180.68 | -₹315.00 |
