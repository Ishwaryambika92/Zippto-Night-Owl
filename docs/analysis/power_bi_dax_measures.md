# Zippto Night Owl — Power BI DAX Measures Library (Phase 6, Task 3)

> **Status:** Copy-paste-ready DAX formulas aligned to the verified data model in [power_bi_model_implementation_guide.md](file:///D:/ISHU/Zippto-Night-Owl/docs/analysis/power_bi_model_implementation_guide.md) and all 12 verified SQL outputs in `outputs/sql_results/`.
> **Safety Guarantees:**
> - **Zero hardcoded KPI results** and **zero hardcoded cost rates** — every cost rate reads dynamically from `business_costs` or `rider_hourly_cost`.
> - **Formula 1** is the approved primary contribution-margin definition. Formula 1b and Formula 2 are isolated inside `03b_Sensitivity_Benchmarks`.
> - `experiment_assignment` and `business_costs` remain **disconnected**. Experiment measures use `TREATAS` to preserve all `42,000` assigned users (including zero-order users).
> - `Zippto_Night_Owl_Dashboard.pbix`, MySQL, and all source CSVs are **not modified** by this document.

---

## 0. Setup: Reuse Your Existing `DimMeasures` Table

Your existing Power BI model already contains a **`DimMeasures`** table with manually created measures. **Do NOT create a duplicate `_Measures` table.**

1. In Power BI Desktop **Fields / Data** pane, locate your existing **`DimMeasures`** table.
2. **Preserve existing measures & avoid duplicate names:** Before adding any measure below, check whether a measure with the same name already exists in `DimMeasures` (or any other table — Power BI requires unique measure names across the entire model).
   - If a measure already exists with an identical verified formula, **keep it as-is** and simply assign it to the matching **Display folder** in **Model View**.
   - If an existing measure has the same name with a different/draft formula, review it before updating or give the new measure a clear temporary suffix (e.g., `v2`) until you verify reconciliation against Section 7.
3. For each new DAX measure below:
   - Right-click **`DimMeasures`** → **New measure**.
   - Paste the exact DAX formula.
   - Set **Format** as indicated above the code block.
   - Switch to **Model View**, select the measure, and type the **Display folder** name shown in the section header so everything stays cleanly organized.
4. *(Do not delete existing `DimMeasures` columns or measures unless you confirm nothing in your report references them.)*

### Active Relationships Reminder (Single-Direction `1:*`)
| From (`1` Side) | To (`*` Side) | Key |
|---|---|---|
| `DimDate[date]` | `delivered_orders[order_date_ist]` | Date |
| `DimDate[date]` | `FactStoreNights[night_date]` | Date |
| `stores[store_id]` | `delivered_orders[store_id]` | `store_id` |
| `stores[store_id]` | `FactStoreNights[store_id]` | `store_id` |
| `customers[customer_id]` | `delivered_orders[customer_id]` | `customer_id` |
| `rider_hourly_cost[hour]` | `delivered_orders[order_hour_ist]` | `hour` |
| *(Disconnected)* `experiment_assignment` | Filtered via `TREATAS` on `customer_id` | Virtual |
| *(Disconnected)* `business_costs` | Read via `MAX(business_costs[...])` | Parameter |

---

## 1. Display Folder: `01_Orders_and_GMV`

Covers **Q1 (Delivered Orders)**, **Q2 (Net GMV by City)**, **Q3 (Night Share & Store-Hour Density)**, and **Q4 (AOV Night vs. Day)**.

### `Delivered Orders`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Counts every delivered order row inside the current slicer context (date, city, store, hour band). Refunded deliveries are **still included** because the rider physically delivered them.
```dax
Delivered Orders =
COUNTROWS( delivered_orders )
```

### `Night Delivered Orders`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Counts delivered orders placed between **00:00 and 03:59 IST**. Using `rider_hourly_cost[is_night] = 1` ensures consistency with the hour-band slicer.
```dax
Night Delivered Orders =
CALCULATE(
    [Delivered Orders],
    rider_hourly_cost[is_night] = 1
)
```

### `Day Delivered Orders`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Counts delivered orders placed between **04:00 and 23:59 IST**.
```dax
Day Delivered Orders =
CALCULATE(
    [Delivered Orders],
    rider_hourly_cost[is_night] = 0
)
```

### `Post-Launch Delivered Orders`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Restricts order count to the 8-week post-launch window (**2026-09-28 to 2026-11-22**, Weeks 9–16), matching Q2–Q9 and Q12.
```dax
Post-Launch Delivered Orders =
CALCULATE(
    [Delivered Orders],
    DimDate[is_since_launch] = 1
)
```

### `Gross GMV`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Total value of goods before deducting refunds or discounts.
```dax
Gross GMV =
SUM( delivered_orders[gmv] )
```

### `Refund GMV (Signed)`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Sum of refund amounts attributed to their **parent order's IST timestamp**. Values are negative in `delivered_orders[refund_gmv]` (e.g., `-₹378,998.28` for Night post-launch).
```dax
Refund GMV (Signed) =
SUM( delivered_orders[refund_gmv] )
```

### `Refund GMV (Absolute)`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Positive magnitude of refunds linked to parent delivered orders. Always use this as the numerator for Refund Rate by GMV so percentages are positive.
```dax
Refund GMV (Absolute) =
SUM( delivered_orders[refund_abs_gmv] )
```

### `Net GMV`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Gross GMV after deducting linked refund amounts (`gmv + refund_gmv`, already precomputed cleanly on every delivered order row).
```dax
Net GMV =
SUM( delivered_orders[net_gmv] )
```

### `Total Discount`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Total promotional/order discounts applied on delivered orders.
```dax
Total Discount =
SUM( delivered_orders[discount] )
```

### `Total Delivery Fee`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Total delivery fees collected from customers on delivered orders (₹0 for `free_delivery` treatment orders at night; ₹25 standard fee otherwise).
```dax
Total Delivery Fee =
SUM( delivered_orders[delivery_fee] )
```

### `Gross AOV`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Average order value based on **Gross GMV** (matches Q4 official definition: `SUM(gmv) / COUNT(*)`).
```dax
Gross AOV =
DIVIDE( [Gross GMV], [Delivered Orders] )
```

### `Net AOV`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Average order value after deducting refunds (`SUM(net_gmv) / COUNT(*)`).
```dax
Net AOV =
DIVIDE( [Net GMV], [Delivered Orders] )
```

### `Avg Discount per Order`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Average discount amount per delivered order.
```dax
Avg Discount per Order =
DIVIDE( [Total Discount], [Delivered Orders] )
```

### `Hour Band Order Share %`
*Format:* Percentage `0.00%`
*Plain-English meaning:* Each hour band's share of delivered orders while respecting date, city, and store slicers. `ALLSELECTED(rider_hourly_cost)` clears only the hour-band split inside the denominator.
```dax
Hour Band Order Share % =
DIVIDE(
    [Delivered Orders],
    CALCULATE(
        [Delivered Orders],
        ALLSELECTED( rider_hourly_cost )
    )
)
```

### `City Net GMV Share %`
*Format:* Percentage `0.00%`
*Plain-English meaning:* Each city's share of Net GMV within the active date/period/hour-band selection (Q2 target: Bengaluru `33.77%`, Mumbai `30.66%`, Gurugram `17.89%`, Hyderabad `17.68%` when sliced to `Since Launch`).
```dax
City Net GMV Share % =
DIVIDE(
    [Net GMV],
    CALCULATE(
        [Net GMV],
        ALLSELECTED( stores[city] )
    )
)
```

### `Orders per Operating Hour`
*Format:* Decimal `#,##0.00`
*Plain-English meaning:* Average delivered orders per clock hour across **all selected operating dates** (including any zero-order dates) and selected hour band(s) (Q3 post-launch target: Night `29,343 / (56 × 4) = 131.00`/hr, Day `144,383 / (56 × 20) = 128.91`/hr).
```dax
Orders per Operating Hour =
VAR SelectedOperatingDays =
    COUNTROWS( VALUES( DimDate[date] ) )
VAR HoursPerDay =
    COUNTROWS( VALUES( rider_hourly_cost[hour] ) )
RETURN
    DIVIDE( [Delivered Orders], SelectedOperatingDays * HoursPerDay )
```
*Denominator check:* Uses `VALUES(DimDate[date])` directly (no `> 0` order filter), so a date with zero delivered orders still counts as 1 operating day and properly lowers the average instead of being silently dropped.

### `Orders per Store-Hour`
*Format:* Decimal `#,##0.00`
*Plain-English meaning:* Fair operational throughput metric from Q3 (**8.19** Night vs. **4.60** Day post-launch across all cities). Counts **all selected operating dates** (including zero-order dates) and dynamically adjusts store count and hours per day whether you filter by **City**, **Hour Band**, or **Combined**: Night uses only `night_enabled = 1` stores (`16` total / `4` per city × `4` hrs/day), while Day uses all stores (`28` total / `7` per city × `20` hrs/day).
```dax
Orders per Store-Hour =
VAR SelectedOperatingDays =
    COUNTROWS( VALUES( DimDate[date] ) )
VAR SelectedNightHours =
    CALCULATE(
        COUNTROWS( VALUES( rider_hourly_cost[hour] ) ),
        rider_hourly_cost[is_night] = 1
    )
VAR SelectedDayHours =
    CALCULATE(
        COUNTROWS( VALUES( rider_hourly_cost[hour] ) ),
        rider_hourly_cost[is_night] = 0
    )
VAR NightStoreCount =
    CALCULATE(
        COUNTROWS( stores ),
        stores[night_enabled] = 1
    )
VAR AllStoreCount =
    COUNTROWS( stores )
VAR StoreHoursPerDay =
    ( SelectedNightHours * NightStoreCount )
        + ( SelectedDayHours * AllStoreCount )
RETURN
    DIVIDE( [Delivered Orders], SelectedOperatingDays * StoreHoursPerDay )
```
*Filter-context & denominator check:*
- Uses `VALUES(DimDate[date])` directly so **every selected operating date is counted, including dates with zero delivered orders**.
- At `Since Launch` (`56` days) + all cities: Night gives `29,343 / (56 × 4 × 16) = 8.19`; Day gives `144,383 / (56 × 20 × 28) = 4.60`.
- In a single city (e.g., Bengaluru): Night uses `4` stores × `4` hrs; Day uses `7` stores × `20` hrs.
- If filtered to a single day with zero orders, the denominator remains `1 × StoreHoursPerDay` and the measure returns `0.00` (not `BLANK()`).

---

## 2. Display Folder: `02_Operations_and_Quality`

Covers **Q5 (On-Time Delivery %)** and **Q9 (Refund Rate by GMV)**.

### `On-Time Orders`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Delivered orders where actual delivery time was **at or under** promised SLA (`delivered_minutes <= promised_minutes`).
```dax
On-Time Orders =
CALCULATE(
    [Delivered Orders],
    delivered_orders[is_on_time] = 1
)
```

### `Late Orders`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Delivered orders where actual delivery time exceeded promised SLA.
```dax
Late Orders =
CALCULATE(
    [Delivered Orders],
    delivered_orders[is_on_time] = 0
)
```

### `On-Time Delivery %`
*Format:* Percentage `0.00%`
*Plain-English meaning:* Share of delivered orders arriving on or before promised SLA.
```dax
On-Time Delivery % =
DIVIDE( [On-Time Orders], [Delivered Orders] )
```

### `Late Delivery %`
*Format:* Percentage `0.00%`
*Plain-English meaning:* Share of delivered orders arriving after promised SLA (`1 - On-Time %`).
```dax
Late Delivery % =
DIVIDE( [Late Orders], [Delivered Orders] )
```

### `On-Time Gap (Night vs Day pp)`
*Format:* Decimal `+0.00" pp";-0.00" pp";0.00" pp"`
*Plain-English meaning:* Percentage-point difference between Night and Day on-time performance within the active date/city selection (Q5 post-launch target: **`+13.73 pp`**).
```dax
On-Time Gap (Night vs Day pp) =
VAR NightOnTime =
    CALCULATE(
        [On-Time Delivery %],
        ALL( rider_hourly_cost ),
        rider_hourly_cost[is_night] = 1
    )
VAR DayOnTime =
    CALCULATE(
        [On-Time Delivery %],
        ALL( rider_hourly_cost ),
        rider_hourly_cost[is_night] = 0
    )
RETURN
    ( NightOnTime - DayOnTime ) * 100
```

### `Avg Promised Minutes`
*Format:* Decimal `0.00`
*Plain-English meaning:* Average SLA promise shown to customers (`15.00` min Night vs. `10.00` min Day — note the looser night SLA explains why Night looks better on raw on-time %!).
```dax
Avg Promised Minutes =
AVERAGE( delivered_orders[promised_minutes] )
```

### `Avg Delivered Minutes`
*Format:* Decimal `0.00`
*Plain-English meaning:* Average actual minutes to deliver (ignores any NULLs safely).
```dax
Avg Delivered Minutes =
AVERAGE( delivered_orders[delivered_minutes] )
```

### `Refunded Orders`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Number of parent delivered orders that received a full or partial refund.
```dax
Refunded Orders =
CALCULATE(
    [Delivered Orders],
    delivered_orders[is_refunded] = 1
)
```

### `Refunded Order %`
*Format:* Percentage `0.00%`
*Plain-English meaning:* Percentage of delivered orders with a refund (supplementary **frequency** metric: Night `4.62%` vs. Day `2.99%`).
```dax
Refunded Order % =
DIVIDE( [Refunded Orders], [Delivered Orders] )
```

### `Refund Rate by GMV %`
*Format:* Percentage `0.00%`
*Plain-English meaning:* **Approved primary Q9 metric:** Absolute refund GMV divided by parent order Gross GMV (Night **`2.72%`** vs. Day **`1.81%`**).
```dax
Refund Rate by GMV % =
DIVIDE( [Refund GMV (Absolute)], [Gross GMV] )
```

### `Refund Rate Gap (Night vs Day pp)`
*Format:* Decimal `+0.00" pp";-0.00" pp";0.00" pp"`
*Plain-English meaning:* Percentage-point gap in GMV refund rate (Night minus Day; Q9 target: **`+0.91 pp`**).
```dax
Refund Rate Gap (Night vs Day pp) =
VAR NightRef =
    CALCULATE(
        [Refund Rate by GMV %],
        ALL( rider_hourly_cost ),
        rider_hourly_cost[is_night] = 1
    )
VAR DayRef =
    CALCULATE(
        [Refund Rate by GMV %],
        ALL( rider_hourly_cost ),
        rider_hourly_cost[is_night] = 0
    )
RETURN
    ( NightRef - DayRef ) * 100
```

### `Avg Refund Severity %`
*Format:* Percentage `0.00%`
*Plain-English meaning:* For refunded orders only, what percentage of the parent order's GMV was refunded? Proves the Night vs. Day refund gap is driven by **frequency** (`4.62%` vs. `2.99%`), not severity (`~59.3%` vs. `~60.3%`).
```dax
Avg Refund Severity % =
VAR RefundedParentGMV =
    CALCULATE(
        [Gross GMV],
        delivered_orders[is_refunded] = 1
    )
RETURN
    DIVIDE( [Refund GMV (Absolute)], RefundedParentGMV )
```

---

## 3. Display Folder: `03_Unit_Economics_Formula1`

**Approved Primary Accounting Formula (Formula 1):**
```text
Net Revenue        = gross_margin_on_goods * (net_gmv - discount) + delivery_fee
Contribution Margin = Net Revenue - Rider Cost - Packaging Cost - Night Store Fixed Cost
```
All unit rates are read dynamically from `business_costs` (`0.22`, `₹7.00`, `₹2,300.00`) and `rider_hourly_cost` (`₹58`/`₹42`/`₹34` via `RELATED`).

### `Net Revenue (Formula 1)`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Zippto's net revenue after applying the 22% gross margin on `(net_gmv - discount)` and adding `delivery_fee`. Refunds are deducted once via `net_gmv`.
```dax
Net Revenue (Formula 1) =
VAR GrossMarginRate =
    MAX( business_costs[gross_margin_on_goods] )
RETURN
    GrossMarginRate * ( [Net GMV] - [Total Discount] )
        + [Total Delivery Fee]
```

### `Net Revenue per Order`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Average net revenue earned per delivered order.
```dax
Net Revenue per Order =
DIVIDE( [Net Revenue (Formula 1)], [Delivered Orders] )
```

### `Rider Cost`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Total variable rider payout across delivered orders. `SUMX` walks each order row and looks up its exact IST hourly payout from `rider_hourly_cost` via the active `1:*` relationship.
```dax
Rider Cost =
SUMX(
    delivered_orders,
    RELATED( rider_hourly_cost[rider_cost_per_order] )
)
```

### `Rider Cost per Order`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Average rider cost per delivered order (`₹58.00` Night vs. `₹34.81` Day post-launch).
```dax
Rider Cost per Order =
DIVIDE( [Rider Cost], [Delivered Orders] )
```

### `Packaging Cost`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Total packaging cost across delivered orders (`₹7.00` × order count, retained on refunded deliveries).
```dax
Packaging Cost =
VAR PkgRate =
    MAX( business_costs[packaging_cost_per_order] )
RETURN
    [Delivered Orders] * PkgRate
```

### `Packaging Cost per Order`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Average packaging cost per delivered order (`₹7.00`).
```dax
Packaging Cost per Order =
DIVIDE( [Packaging Cost], [Delivered Orders] )
```

### `Night Store Fixed Cost`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Reads the complete `FactStoreNights` grid (`16` night-enabled stores × `56` post-launch nights × `₹2,300` = **`₹2,060,800.00`** total, **`₹515,200.00`** per city) without duplicating fixed costs across individual hourly rows.
```dax
Night Store Fixed Cost =
VAR NightHoursSelected =
    CALCULATE(
        COUNTROWS( VALUES( rider_hourly_cost[hour] ) ),
        rider_hourly_cost[is_night] = 1
    )
RETURN
    IF(
        NightHoursSelected > 0,
        COALESCE( SUM( FactStoreNights[night_store_cost] ), 0 ),
        0
    )
```
*Complete filter-context behaviour (post-launch unless noted):*

| Selection / Slicer Context | `NightHoursSelected` | Result Returned | Explanation |
|---|---:|---:|---|
| **Night-only** (`00:00–03:59 IST`) | `4` | **`₹2,060,800.00`** | Full nightly fixed cost across 16 night-enabled stores × 56 nights |
| **Day-only** (`04:00–23:59 IST`) | `0` | **`₹0.00`** | No night hours in context; day stores do not incur night fixed cost |
| **Combined Night + Day** (all 24 hrs / unfiltered) | `4` | **`₹2,060,800.00`** | Charged **once** per store-night — never multiplied by 4 or 24 hours |
| **Single night hour** (e.g., `01:00` row in a table) | `1` | **`₹2,060,800.00`** | Shows full store-night fixed cost (not duplicated or split). The table **Total** row also shows `₹2,060,800.00` once — do not manually sum individual night-hour rows |
| **Single city** (via `stores[city]`) | `4` | **`₹515,200.00`** | Filters `FactStoreNights` to the 4 night-enabled stores in that city (`224 × ₹2,300`) |
| **Single post-launch date** (all cities) | `4` | **`₹36,800.00`** | `16` night-enabled stores × `₹2,300`, **including** any zero-order store-nights |
| **Pre-launch date range** (`2026-08-03`–`2026-09-27`) | `4` | **`₹0.00`** | `FactStoreNights` contains post-launch dates only; `COALESCE` returns `₹0.00` |

### `Store Cost per Order`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Fixed night-store cost spread across delivered orders (`₹70.23` Night overall; `₹101.80` Hyderabad; `₹98.34` Gurugram; `₹57.42` Mumbai; `₹51.16` Bengaluru; `₹0.00` Day).
```dax
Store Cost per Order =
DIVIDE( [Night Store Fixed Cost], [Delivered Orders] )
```

### `Total Cost (Formula 1)`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Sum of Rider Cost, Packaging Cost, and Night Store Fixed Cost.
```dax
Total Cost (Formula 1) =
[Rider Cost] + [Packaging Cost] + [Night Store Fixed Cost]
```

### `Variable CM (Pre-Store)`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Contribution margin **before** fixed night-store rent/staffing (`Net Revenue - Rider Cost - Packaging Cost`). Every city is **positive** per night order before fixed cost (`+₹44.85` to `+₹47.12`!).
```dax
Variable CM (Pre-Store) =
[Net Revenue (Formula 1)] - [Rider Cost] - [Packaging Cost]
```

### `Variable CM per Order`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Unit variable contribution per delivered order before fixed night-store costs (`+₹45.87` Night overall).
```dax
Variable CM per Order =
DIVIDE( [Variable CM (Pre-Store)], [Delivered Orders] )
```

### `Contribution Margin`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* **Primary Formula 1 Contribution Margin** after all variable and fixed night-store costs (Night **`-₹714,893.05`** vs. Day **`+₹13,699,481.55`**).
```dax
Contribution Margin =
[Net Revenue (Formula 1)] - [Total Cost (Formula 1)]
```

### `CM per Order`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Primary Contribution Margin per delivered order (Night **`-₹24.36`** vs. Day **`+₹94.88`**).
```dax
CM per Order =
DIVIDE( [Contribution Margin], [Delivered Orders] )
```

### `CM % of Net Revenue`
*Format:* Percentage `0.00%`
*Plain-English meaning:* Contribution Margin expressed as a percentage of Net Revenue (Night **`-21.98%`** vs. Day **`+69.41%`**).
```dax
CM % of Net Revenue =
DIVIDE( [Contribution Margin], [Net Revenue (Formula 1)] )
```

### `CM % of Net GMV`
*Format:* Percentage `0.00%`
*Plain-English meaning:* Contribution Margin expressed as a percentage of Net GMV (Night **`-5.27%`** vs. Day **`+16.80%`**).
```dax
CM % of Net GMV =
DIVIDE( [Contribution Margin], [Net GMV] )
```

### `CM Gap (Night - Day per Order)`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Per-order contribution margin gap between Night and Day (`-₹119.25`/ord overall post-launch).
```dax
CM Gap (Night - Day per Order) =
VAR NightCMOrd =
    CALCULATE(
        [CM per Order],
        ALL( rider_hourly_cost ),
        rider_hourly_cost[is_night] = 1
    )
VAR DayCMOrd =
    CALCULATE(
        [CM per Order],
        ALL( rider_hourly_cost ),
        rider_hourly_cost[is_night] = 0
    )
RETURN
    NightCMOrd - DayCMOrd
```

### `Store-Nights Count`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Total scheduled store-nights in the active `FactStoreNights` selection (`896` overall, `224` per city).
```dax
Store-Nights Count =
COUNTROWS( FactStoreNights )
```

### `Break-Even Night Orders`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Minimum **post-launch** night orders needed to cover fixed night-store costs at the selected post-launch period's variable CM per order (`Fixed Cost / Variable CM per Order`). Post-launch overall target: **`44,929` orders** (`50.14`/store-night, `+53.1%` above actual `29,343`).
*How it works in plain English:* `KEEPFILTERS( DimDate[is_since_launch] = 1 )` keeps **only** the post-launch dates inside whatever date range the user picked (so pre-launch orders can never mix with post-launch fixed store costs). `ALL( rider_hourly_cost )` makes sure the fixed cost is counted **once** even if both Night and Day hours are selected, and `rider_hourly_cost[is_night] = 1` restricts the variable margin per order to Night orders. `IF( NightFixedCost > 0 && NightVarCMPerOrder > 0, ... )` safely returns `BLANK()` if only pre-launch dates are selected or if variable margin is non-positive.
```dax
Break-Even Night Orders =
VAR NightFixedCost =
    CALCULATE(
        SUM( FactStoreNights[night_store_cost] ),
        KEEPFILTERS( DimDate[is_since_launch] = 1 ),
        ALL( rider_hourly_cost )
    )
VAR NightVarCMPerOrder =
    CALCULATE(
        [Variable CM per Order],
        KEEPFILTERS( DimDate[is_since_launch] = 1 ),
        ALL( rider_hourly_cost ),
        rider_hourly_cost[is_night] = 1
    )
RETURN
    IF(
        NightFixedCost > 0 && NightVarCMPerOrder > 0,
        ROUNDUP( DIVIDE( NightFixedCost, NightVarCMPerOrder ), 0 ),
        BLANK()
    )
```
*Validated filter-context behaviour (post-launch nights: `2026-09-28` to `2026-11-22`):*

| Selection / Slicer Context | Post-Launch Fixed Cost | Night Var CM / Order | Break-Even Result |
|---|---:|---:|---:|
| **Since Launch** (56 days, all cities) | `₹2,060,800.00` | `₹45.87` (`45.8681`) | **`44,929`** (`50.14`/store-night) |
| **Mixed Pre + Post-Launch** (e.g., all 16 wks) | `₹2,060,800.00` | `₹45.87` (`45.8681`) | **`44,929`** (intersects to post-launch only; pre-launch excluded by construction) |
| **Pre-Launch only** (`2026-08-03`–`2026-09-27`) | `BLANK()` / `₹0.00` | `BLANK()` | **`BLANK()`** |
| **Single post-launch date** (e.g., `2026-09-28`, all cities) | `₹36,800.00` (`16 × ₹2,300`) | That night's Night Var CM / order | `ROUNDUP(₹36,800 / Var CM per order, 0)` |
| **Single city — Gurugram** (56 days) | `₹515,200.00` | `₹44.85` (`44.8517`) | **`11,487`** (`51.28`/store-night) |
| **Single city — Hyderabad** (56 days) | `₹515,200.00` | `₹47.12` (`47.1250`) | **`10,933`** (`48.81`/store-night) |
| **Single city — Mumbai** (56 days) | `₹515,200.00` | `₹45.08` (`45.0777`) | **`11,430`** (`51.03`/store-night) |
| **Single city — Bengaluru** (56 days) | `₹515,200.00` | `₹46.47` (`46.4694`) | **`11,087`** (`49.50`/store-night) |
| **Combined Night + Day** (all 24 hrs) | `₹2,060,800.00` | `₹45.87` (`45.8681`) | **`44,929`** (no double-counting; Day orders excluded from denominator) |

### `Break-Even Orders per Store-Night`
*Format:* Decimal `0.00`
*Plain-English meaning:* Average orders per store per night required to break even (`50.14` vs. actual `32.75` post-launch).
```dax
Break-Even Orders per Store-Night =
DIVIDE( [Break-Even Night Orders], [Store-Nights Count] )
```

---

## 3b. Display Folder: `03b_Sensitivity_Benchmarks`

> **Non-Primary Sensitivity Scenarios Only.** Keep these visually separated from Formula 1 on the dashboard so executives never confuse them with the approved primary KPI.

### `CM Formula 1b (Prop. Discount)`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Scales discount down proportionally when part of an order is refunded (`discount * (net_gmv / gmv)`).
```dax
CM Formula 1b (Prop. Discount) =
VAR GrossMarginRate =
    MAX( business_costs[gross_margin_on_goods] )
VAR NetRev1b =
    SUMX(
        delivered_orders,
        VAR KeptRatio =
            DIVIDE( delivered_orders[net_gmv], delivered_orders[gmv], 0 )
        RETURN
            GrossMarginRate * ( delivered_orders[net_gmv] - delivered_orders[discount] * KeptRatio )
                + delivered_orders[delivery_fee]
    )
RETURN
    NetRev1b - [Total Cost (Formula 1)]
```

### `CM Formula 1b per Order`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Per-order Contribution Margin under Formula 1b sensitivity (Night **`-₹24.30`**, Day **`+₹94.93`**).
```dax
CM Formula 1b per Order =
DIVIDE( [CM Formula 1b (Prop. Discount)], [Delivered Orders] )
```

### `CM Formula 2 (100% Refund Loss)`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Worst-case stress test assuming Zippto absorbs 100% of refund GMV directly (not just 22% lost margin): subtracts the extra `(1 - 0.22) * refund_abs_gmv` from Formula 1.
```dax
CM Formula 2 (100% Refund Loss) =
VAR GrossMarginRate =
    MAX( business_costs[gross_margin_on_goods] )
RETURN
    [Contribution Margin]
        - ( 1 - GrossMarginRate ) * [Refund GMV (Absolute)]
```

### `CM Formula 2 per Order`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Per-order Contribution Margin under Formula 2 stress test (Night **`-₹34.44`**, Day **`+₹86.76`**).
```dax
CM Formula 2 per Order =
DIVIDE( [CM Formula 2 (100% Refund Loss)], [Delivered Orders] )
```

---

## 4. Display Folder: `04_Customers_and_Repeat`

Covers **Q8 (Night Customer Repeat Rate Since Launch)**. Always counts **distinct `customer_id`** values, includes refunded deliveries, and excludes cancelled orders.

### `Unique Customers`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Distinct customers who placed at least one delivered order inside the active slicer context.
```dax
Unique Customers =
DISTINCTCOUNT( delivered_orders[customer_id] )
```

### `Night Customers (1+)`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Distinct customers with **at least 1** night delivered order (Q8 post-launch denominator: **`8,968`**).
```dax
Night Customers (1+) =
CALCULATE(
    DISTINCTCOUNT( delivered_orders[customer_id] ),
    rider_hourly_cost[is_night] = 1
)
```

### `Repeat Night Customers (2+)`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Distinct customers who placed **2 or more** night delivered orders within the active date/city selection (Q8 post-launch numerator: **`7,687`**).
```dax
Repeat Night Customers (2+) =
VAR CustNightCounts =
    SUMMARIZE(
        CALCULATETABLE(
            delivered_orders,
            rider_hourly_cost[is_night] = 1
        ),
        delivered_orders[customer_id],
        "NightOrders", COUNTROWS( delivered_orders )
    )
RETURN
    COUNTROWS( FILTER( CustNightCounts, [NightOrders] >= 2 ) )
```

### `One-Time Night Customers`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Night customers who ordered exactly once (`8,968 - 7,687 = 1,281`).
```dax
One-Time Night Customers =
[Night Customers (1+)] - [Repeat Night Customers (2+)]
```

### `Night Repeat Rate %`
*Format:* Percentage `0.00%`
*Plain-English meaning:* **Approved Q8 primary metric:** Share of night customers with 2+ night delivered orders (post-launch target: **`85.72%`**).
```dax
Night Repeat Rate % =
DIVIDE( [Repeat Night Customers (2+)], [Night Customers (1+)] )
```

### `Day Repeat Rate %`
*Format:* Percentage `0.00%`
*Plain-English meaning:* Same repeat definition applied to Day orders for benchmarking (`29,155 / 36,352 = 80.20%` post-launch).
```dax
Day Repeat Rate % =
VAR CustDayCounts =
    SUMMARIZE(
        CALCULATETABLE(
            delivered_orders,
            rider_hourly_cost[is_night] = 0
        ),
        delivered_orders[customer_id],
        "DayOrders", COUNTROWS( delivered_orders )
    )
VAR DayCustomers1Plus = COUNTROWS( CustDayCounts )
VAR DayRepeat2Plus = COUNTROWS( FILTER( CustDayCounts, [DayOrders] >= 2 ) )
RETURN
    DIVIDE( DayRepeat2Plus, DayCustomers1Plus )
```

### `Avg Night Orders per Customer`
*Format:* Decimal `0.00`
*Plain-English meaning:* Average post-launch night delivered orders among night buyers (`29,343 / 8,968 = 3.27`).
```dax
Avg Night Orders per Customer =
DIVIDE( [Night Delivered Orders], [Night Customers (1+)] )
```

---

## 5. Display Folder: `05_Experiment_ITT`

Covers **Q12 (Free-Delivery Experiment — Intention-to-Treat)**. Keeps `experiment_assignment` **disconnected** and passes `customer_id` safely via `TREATAS`. **All `42,000` assigned users stay in the denominator.**

### `Assigned Users`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Counts every user in `experiment_assignment` inside the current `experiment_group` slicer (`free_delivery`: **`21,098`**, `control`: **`20,902`**, total: **`42,000`**), including users with **zero night orders**.
```dax
Assigned Users =
COUNTROWS( experiment_assignment )
```

### `Experiment Night Orders`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Post-launch night delivered orders placed by the selected experiment group (`free_delivery`: **`15,754`**, `control`: **`13,589`**, total: **`29,343`**).
```dax
Experiment Night Orders =
CALCULATE(
    COUNTROWS( delivered_orders ),
    DimDate[is_since_launch] = 1,
    rider_hourly_cost[is_night] = 1,
    TREATAS(
        VALUES( experiment_assignment[customer_id] ),
        delivered_orders[customer_id]
    )
)
```

### `Night Orders per Assigned User`
*Format:* Decimal `0.0000`
*Plain-English meaning:* **Approved Q12 primary metric:** Post-launch night delivered orders divided by all assigned users (`free_delivery`: **`0.7467`**, `control`: **`0.6501`**). **Not** a session conversion rate.
```dax
Night Orders per Assigned User =
DIVIDE( [Experiment Night Orders], [Assigned Users] )
```

### `Exp Users with 1+ Night Order`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Assigned users who placed at least one post-launch night delivered order (`free_delivery`: **`4,542`**, `control`: **`4,426`**).
```dax
Exp Users with 1+ Night Order =
CALCULATE(
    DISTINCTCOUNT( delivered_orders[customer_id] ),
    DimDate[is_since_launch] = 1,
    rider_hourly_cost[is_night] = 1,
    TREATAS(
        VALUES( experiment_assignment[customer_id] ),
        delivered_orders[customer_id]
    )
)
```

### `Exp Zero-Order Users`
*Format:* Whole number (`#,##0`)
*Plain-English meaning:* Assigned users who placed **zero** night delivered orders during the experiment (`16,556` treatment, `16,476` control).
```dax
Exp Zero-Order Users =
[Assigned Users] - [Exp Users with 1+ Night Order]
```

### `Exp Activation Rate % (1+)`
*Format:* Percentage `0.00%`
*Plain-English meaning:* Share of assigned users who placed 1+ night order (`21.53%` vs. `21.18%`). *Note: Python z-test confirmed this `+0.35 pp` difference is **not** statistically significant (`p = 0.3773`).*
```dax
Exp Activation Rate % (1+) =
DIVIDE( [Exp Users with 1+ Night Order], [Assigned Users] )
```

### `Exp Free Delivery Orders per User`
*Format:* Decimal `0.0000`
*Plain-English meaning:* Helper measure always evaluating `free_delivery` arm (`0.7467`).
```dax
Exp Free Delivery Orders per User =
CALCULATE(
    [Night Orders per Assigned User],
    experiment_assignment[experiment_group] = "free_delivery"
)
```

### `Exp Control Orders per User`
*Format:* Decimal `0.0000`
*Plain-English meaning:* Helper measure always evaluating `control` arm (`0.6501`).
```dax
Exp Control Orders per User =
CALCULATE(
    [Night Orders per Assigned User],
    experiment_assignment[experiment_group] = "control"
)
```

### `Exp Abs Diff (Orders per User)`
*Format:* Decimal `+0.0000;-0.0000;0.0000`
*Plain-English meaning:* Treatment minus control night orders per assigned user (**`+0.0966`**).
```dax
Exp Abs Diff (Orders per User) =
[Exp Free Delivery Orders per User] - [Exp Control Orders per User]
```

### `Exp Relative Lift %`
*Format:* Percentage `+0.00%;-0.00%;0.00%`
*Plain-English meaning:* Relative lift of `free_delivery` over `control` (**`+14.86%`**).
```dax
Exp Relative Lift % =
DIVIDE(
    [Exp Abs Diff (Orders per User)],
    [Exp Control Orders per User]
)
```

### `Exp Variable CM (Pre-Store)`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Variable contribution margin (before fixed night-store costs) generated by the selected experiment arm during the post-launch night window.
```dax
Exp Variable CM (Pre-Store) =
CALCULATE(
    [Variable CM (Pre-Store)],
    DimDate[is_since_launch] = 1,
    rider_hourly_cost[is_night] = 1,
    TREATAS(
        VALUES( experiment_assignment[customer_id] ),
        delivered_orders[customer_id]
    )
)
```

### `Exp Variable CM per Assigned User`
*Format:* Currency `₹#,##0.00`
*Plain-English meaning:* Variable contribution per assigned user (before fixed store costs): `free_delivery` **`₹25.71`** vs. `control` **`₹38.44`**.
```dax
Exp Variable CM per Assigned User =
DIVIDE( [Exp Variable CM (Pre-Store)], [Assigned Users] )
```

### `Exp Var CM Diff per User`
*Format:* Currency `+₹#,##0.00;-₹#,##0.00;₹0.00`
*Plain-English meaning:* Treatment minus control variable CM per assigned user (**`-₹12.73`**, `-33.13%`).
```dax
Exp Var CM Diff per User =
VAR TreatVarCMUser =
    CALCULATE(
        [Exp Variable CM per Assigned User],
        experiment_assignment[experiment_group] = "free_delivery"
    )
VAR CtrlVarCMUser =
    CALCULATE(
        [Exp Variable CM per Assigned User],
        experiment_assignment[experiment_group] = "control"
    )
RETURN
    TreatVarCMUser - CtrlVarCMUser
```

### `Exp Adjusted Treatment-Arm Impact`
*Format:* Currency `+₹#,##0.00;-₹#,##0.00;₹0.00`
*Plain-English meaning:* **Sample-size-adjusted** total variable CM impact on the `21,098` treatment users (`Diff per User × Treatment Assigned Users` = **`-₹268,664.30`**). This adjusts cleanly for the slight `196`-user size difference between arms (`21,098` vs. `20,902`).
```dax
Exp Adjusted Treatment-Arm Impact =
VAR TreatUsers =
    CALCULATE(
        [Assigned Users],
        experiment_assignment[experiment_group] = "free_delivery"
    )
RETURN
    [Exp Var CM Diff per User] * TreatUsers
```

---

## 6. Python-Verified Statistical Tests (Documented Separately from DAX)

> **Why separate from DAX?** Power BI DAX does not have built-in Welch-Satterthwaite degrees of freedom or Delta-method ratio CIs. Display these **verified read-only Python outputs** as a clearly labeled *"Python-Verified Statistical Test"* callout card on Page 4 (never pretend DAX computed them):

| Statistical Check | Metric / Result | Interpretation |
|---|---|---|
| **Welch's t-test (Primary ITT)** | Diff `+0.0966`, 95% CI `[+0.0670, +0.1262]`, `t = 6.3914`, `df = 41,543.1`, **`p = 1.64 × 10⁻¹⁰`** | Highly significant order lift |
| **Delta-method 95% CI (Lift %)** | **`+14.86%`** (`+14.8550%`), 95% CI **`[+10.09%, +19.83%]`** | Real lift, but far below `+71.75%` break-even lift |
| **Two-prop z-test (Activation 1+)** | `21.53%` vs. `21.18%` (`+0.35 pp`), `z = 0.8829`, **`p = 0.3773`** | **Not significant** — lift comes from repeat intensity, not new night users |
| **Sample Ratio Mismatch (SRM)** | `21,098` vs. `20,902` (`50.23%` / `49.77%`), **`p = 0.3389`** | Balanced randomization |
| **City Balance (`χ²`)** | `χ² = 2.4062`, **`p = 0.4925`** | Balanced across all 4 cities |
| **Pre-Launch Order Balance** | **`p = 0.8270`** | No pre-existing bias |
| **Experiment Compliance** | `100%` (`₹0` fee in `free_delivery` vs. `₹25` in `control`) | Clean execution |
| **Raw Unadjusted Arm CM Diff** | `-₹261,129.63` vs. adjusted `-₹268,664.30` | `₹7,534.67` explained by `+196` extra users in treatment |

---

## 7. Exact Reconciliation Targets (`outputs/sql_results/01`–`12`)

After building these measures in Power BI Desktop, verify every card/table against these verified SQL outputs (**Post-Launch = `DimDate[is_since_launch] = 1`** unless stated otherwise):

| Q | Source CSV | Metric / Slice | Exact Target |
|---:|---|---|---:|
| **Q1** | `01_delivered_orders_count.csv` | All 16 wks `Delivered Orders` | **`316,981`** |
| **Q2** | `02_net_gmv_by_city.csv` | Post-Launch `Net GMV` Total | **`₹95,121,024.41`** |
| **Q2** | `02_net_gmv_by_city.csv` | Bengaluru / Mumbai / Gurugram / Hyderabad | **`32,123,771.74` / `29,164,027.49` / `17,017,372.66` / `16,815,852.52`** |
| **Q3** | `03_delivered_orders_by_hour_band.csv` | Night / Day Orders (`Hour Band Share %`) | **`29,343` (`16.89%`) / `144,383` (`83.11%`)** |
| **Q3** | `q03_delivered_orders_by_hour_band.md` | `Orders per Store-Hour` (Night / Day) | **`8.19` / `4.60`** |
| **Q4** | `04_aov_night_vs_day.csv` | `Gross AOV` (Night / Day) | **`₹475.08` / `₹575.30`** |
| **Q5** | `05_on_time_delivery_night_vs_day.csv` | `On-Time Delivery %` (Night / Day / Gap) | **`80.31%` / `66.58%` / `+13.73 pp`** |
| **Q6** | `06_contribution_margin_night_vs_day.csv` | `Contribution Margin` (Night / Day) | **`-₹714,893.05` / `+₹13,699,481.55`** |
| **Q6** | `06_contribution_margin_night_vs_day.csv` | `CM per Order` (Night / Day / Gap) | **`-₹24.36` / `+₹94.88` / `-₹119.25`** |
| **Q6** | `06_contribution_margin_night_vs_day.csv` | `Break-Even Night Orders` | **`44,929`** (`50.14`/store-night) |
| **Q7** | `07_city_night_contribution_margin.csv` | Worst Total CM / Worst CM per Order | **Gurugram `-₹280,221.90` / Hyderabad `-₹54.67`/ord** |
| **Q7** | `07_city_night_contribution_margin.csv` | Mumbai / Bengaluru Total CM (CM/ord) | **`-₹110,717.87` (`-₹12.34`) / `-₹47,252.86` (`-₹4.69`)** |
| **Q8** | `08_night_customer_repeat_rate.csv` | `Night Repeat Rate %` | **`85.72%`** (`7,687 / 8,968`) |
| **Q9** | `09_refund_rate_night_vs_day.csv` | `Refund Rate by GMV %` (Night / Day / Gap) | **`2.72%` / `1.81%` / `+0.91 pp`** |
| **Q10** | `10_duplicate_rows_removed.csv` | Duplicate raw rows removed *(Audit file only)* | **`3,702`** (`1,133` exact + `2,569` non-identical) |
| **Q11** | `11_raw_utc_timestamp_rows.csv` | Raw UTC timestamp rows *(Raw file only)* | **`102,224`** (`30.04%` of `340,249` raw rows) |
| **Q12** | `12_night_orders_per_assigned_user_experiment.csv` | `Orders/User` (Treat / Ctrl / Lift) | **`0.7467` / `0.6501` / `+14.86%`** |
| **Q12** | `q12_night_orders_per_assigned_user_experiment.md` | `Exp Var CM/User` & Adjusted Impact | **`₹25.71` vs. `₹38.44` (`-₹268,664.30`)** |

---

## 8. Known Limitations & Edge Cases

1. **Q10 (`3,702` duplicates) & Q11 (`102,224` raw UTC rows):** These cannot be computed dynamically from `delivered_orders` because duplicates and raw UTC strings were removed/normalized during Phase 3 cleaning. Display them as clearly labeled **Data Quality Audit** callout cards sourced from `data/audit/duplicate_rows_removed.csv` and `outputs/sql_results/11_raw_utc_timestamp_rows.csv`.
2. **Refund Fee/Discount Reversal Gap:** Refund records contain negative GMV only; explicit discount reversals and delivery-fee reversals are not recorded. Formula 1b and Formula 2 quantify sensitivity bounds.
3. **Zero-Order Store-Nights:** `FactStoreNights` preserves all `896` store-nights. Globally, actual zero-order store-nights = `0` (`min = 10` orders), so no distortion occurs, and the model stays future-proof if a store ever records `0` orders on a date.
4. **No Session/Impression Data:** `Exp Activation Rate %` and `Night Orders per Assigned User` measure **assigned-user outcomes**, never app session conversion rates.
5. **Experiment Measure + City Slicer:** `Exp Assigned Users` uses `experiment_assignment`, which has no `city` column. Do **not** slice the Page 4 experiment KPI cards by `stores[city]` unless you add `city` to `experiment_assignment` from `customers` (otherwise the denominator stays `42,000` while orders shrink!). Documented explicitly in the build guide.
