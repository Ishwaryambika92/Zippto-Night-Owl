# Zippto Night Owl — Remaining 70 Missing DAX Measures (`DimMeasures`)

> **Status:** READY FOR REVIEW — Generated from the verified [power_bi_dax_measures.md](file:///D:/ISHU/Zippto-Night-Owl/docs/analysis/power_bi_dax_measures.md) (after all `DimMeasures`, `SelectedOperatingDays`, `Night Store Fixed Cost`, and `KEEPFILTERS` Break-Even corrections).
> **Target Table:** Existing **`DimMeasures`** table (**do NOT create a new measures table**).
> **Bulk Automation Script:** [add_missing_measures.tmdl](file:///D:/ISHU/Zippto-Night-Owl/scripts/power_bi/add_missing_measures.tmdl) *(for Power BI Desktop **TMDL View** — preview before clicking Apply).*

## Existing 4 Measures Preserved (Not Recreated)

| Existing Measure in `DimMeasures` | Source Doc Equivalent | Action Taken |
|---|---|---|
| `Total Orders` | `Delivered Orders` | Preserved; all downstream references rewritten to `[Total Orders]` |
| `Night Orders` | `Night Delivered Orders` | Preserved; all downstream references rewritten to `[Night Orders]` |
| `Day Orders` | `Day Delivered Orders` | Preserved; all downstream references rewritten to `[Day Orders]` |
| `Night Order Share %` | *(Separate Night-specific measure)* | Preserved unchanged; dynamic `Hour Band Order Share %` is included below |

## Summary of 70 Missing Measures by Display Folder

| Display Folder | Missing Measures |
|---|---:|
| `01_Orders_and_GMV` | 14 |
| `02_Operations_and_Quality` | 12 |
| `03_Unit_Economics_Formula1` | 19 |
| `03b_Sensitivity_Benchmarks` | 4 |
| `04_Customers_and_Repeat` | 7 |
| `05_Experiment_ITT` | 14 |
| **Total** | **70** |

---

## Display Folder: `01_Orders_and_GMV`

### 1. `Post-Launch Delivered Orders`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Restricts order count to the 8-week post-launch window (**2026-09-28 to 2026-11-22**, Weeks 9–16), matching Q2–Q9 and Q12.

```dax
Post-Launch Delivered Orders =
CALCULATE(
    [Total Orders],
    DimDate[is_since_launch] = 1
)
```

### 2. `Gross GMV`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Total value of goods before deducting refunds or discounts.

```dax
Gross GMV =
SUM( delivered_orders[gmv] )
```

### 3. `Refund GMV (Signed)`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Sum of refund amounts attributed to their **parent order's IST timestamp**. Values are negative in `delivered_orders[refund_gmv]` (e.g., `-₹378,998.28` for Night post-launch).

```dax
Refund GMV (Signed) =
SUM( delivered_orders[refund_gmv] )
```

### 4. `Refund GMV (Absolute)`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Positive magnitude of refunds linked to parent delivered orders. Always use this as the numerator for Refund Rate by GMV so percentages are positive.

```dax
Refund GMV (Absolute) =
SUM( delivered_orders[refund_abs_gmv] )
```

### 5. `Net GMV`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Gross GMV after deducting linked refund amounts (`gmv + refund_gmv`, already precomputed cleanly on every delivered order row).

```dax
Net GMV =
SUM( delivered_orders[net_gmv] )
```

### 6. `Total Discount`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Total promotional/order discounts applied on delivered orders.

```dax
Total Discount =
SUM( delivered_orders[discount] )
```

### 7. `Total Delivery Fee`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Total delivery fees collected from customers on delivered orders (₹0 for `free_delivery` treatment orders at night; ₹25 standard fee otherwise).

```dax
Total Delivery Fee =
SUM( delivered_orders[delivery_fee] )
```

### 8. `Gross AOV`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Average order value based on **Gross GMV** (matches Q4 official definition: `SUM(gmv) / COUNT(*)`).

```dax
Gross AOV =
DIVIDE( [Gross GMV], [Total Orders] )
```

### 9. `Net AOV`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Average order value after deducting refunds (`SUM(net_gmv) / COUNT(*)`).

```dax
Net AOV =
DIVIDE( [Net GMV], [Total Orders] )
```

### 10. `Avg Discount per Order`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Average discount amount per delivered order.

```dax
Avg Discount per Order =
DIVIDE( [Total Discount], [Total Orders] )
```

### 11. `Hour Band Order Share %`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Each hour band's share of delivered orders while respecting date, city, and store slicers. `ALLSELECTED(rider_hourly_cost)` clears only the hour-band split inside the denominator.

```dax
Hour Band Order Share % =
DIVIDE(
    [Total Orders],
    CALCULATE(
        [Total Orders],
        ALLSELECTED( rider_hourly_cost )
    )
)
```

### 12. `City Net GMV Share %`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Each city's share of Net GMV within the active date/period/hour-band selection (Q2 target: Bengaluru `33.77%`, Mumbai `30.66%`, Gurugram `17.89%`, Hyderabad `17.68%` when sliced to `Since Launch`).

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

### 13. `Orders per Operating Hour`
- **Format:** `#,##0.00` (Decimal `#,##0.00`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Average delivered orders per clock hour across **all selected operating dates** (including any zero-order dates) and selected hour band(s) (Q3 post-launch target: Night `29,343 / (56 × 4) = 131.00`/hr, Day `144,383 / (56 × 20) = 128.91`/hr).

```dax
Orders per Operating Hour =
VAR SelectedOperatingDays =
    COUNTROWS( VALUES( DimDate[date] ) )
VAR HoursPerDay =
    COUNTROWS( VALUES( rider_hourly_cost[hour] ) )
RETURN
    DIVIDE( [Total Orders], SelectedOperatingDays * HoursPerDay )
```

### 14. `Orders per Store-Hour`
- **Format:** `#,##0.00` (Decimal `#,##0.00`)
- **Display Folder:** `01_Orders_and_GMV`
- **Meaning:** Fair operational throughput metric from Q3 (**8.19** Night vs. **4.60** Day post-launch across all cities). Counts **all selected operating dates** (including zero-order dates) and dynamically adjusts store count and hours per day whether you filter by **City**, **Hour Band**, or **Combined**: Night uses only `night_enabled = 1` stores (`16` total / `4` per city × `4` hrs/day), while Day uses all stores (`28` total / `7` per city × `20` hrs/day).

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
    DIVIDE( [Total Orders], SelectedOperatingDays * StoreHoursPerDay )
```

---

## Display Folder: `02_Operations_and_Quality`

### 15. `On-Time Orders`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** Delivered orders where actual delivery time was **at or under** promised SLA (`delivered_minutes <= promised_minutes`).

```dax
On-Time Orders =
CALCULATE(
    [Total Orders],
    delivered_orders[is_on_time] = 1
)
```

### 16. `Late Orders`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** Delivered orders where actual delivery time exceeded promised SLA.

```dax
Late Orders =
CALCULATE(
    [Total Orders],
    delivered_orders[is_on_time] = 0
)
```

### 17. `On-Time Delivery %`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** Share of delivered orders arriving on or before promised SLA.

```dax
On-Time Delivery % =
DIVIDE( [On-Time Orders], [Total Orders] )
```

### 18. `Late Delivery %`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** Share of delivered orders arriving after promised SLA (`1 - On-Time %`).

```dax
Late Delivery % =
DIVIDE( [Late Orders], [Total Orders] )
```

### 19. `On-Time Gap (Night vs Day pp)`
- **Format:** `+0.00" pp";-0.00" pp";0.00" pp"` (Decimal `+0.00" pp";-0.00" pp";0.00" pp"`)
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** Percentage-point difference between Night and Day on-time performance within the active date/city selection (Q5 post-launch target: **`+13.73 pp`**).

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

### 20. `Avg Promised Minutes`
- **Format:** `0.00` (Decimal `0.00`)
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** Average SLA promise shown to customers (`15.00` min Night vs. `10.00` min Day — note the looser night SLA explains why Night looks better on raw on-time %!).

```dax
Avg Promised Minutes =
AVERAGE( delivered_orders[promised_minutes] )
```

### 21. `Avg Delivered Minutes`
- **Format:** `0.00` (Decimal `0.00`)
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** Average actual minutes to deliver (ignores any NULLs safely).

```dax
Avg Delivered Minutes =
AVERAGE( delivered_orders[delivered_minutes] )
```

### 22. `Refunded Orders`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** Number of parent delivered orders that received a full or partial refund.

```dax
Refunded Orders =
CALCULATE(
    [Total Orders],
    delivered_orders[is_refunded] = 1
)
```

### 23. `Refunded Order %`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** Percentage of delivered orders with a refund (supplementary **frequency** metric: Night `4.62%` vs. Day `2.99%`).

```dax
Refunded Order % =
DIVIDE( [Refunded Orders], [Total Orders] )
```

### 24. `Refund Rate by GMV %`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** **Approved primary Q9 metric:** Absolute refund GMV divided by parent order Gross GMV (Night **`2.72%`** vs. Day **`1.81%`**).

```dax
Refund Rate by GMV % =
DIVIDE( [Refund GMV (Absolute)], [Gross GMV] )
```

### 25. `Refund Rate Gap (Night vs Day pp)`
- **Format:** `+0.00" pp";-0.00" pp";0.00" pp"` (Decimal `+0.00" pp";-0.00" pp";0.00" pp"`)
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** Percentage-point gap in GMV refund rate (Night minus Day; Q9 target: **`+0.91 pp`**).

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

### 26. `Avg Refund Severity %`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `02_Operations_and_Quality`
- **Meaning:** For refunded orders only, what percentage of the parent order's GMV was refunded? Proves the Night vs. Day refund gap is driven by **frequency** (`4.62%` vs. `2.99%`), not severity (`~59.3%` vs. `~60.3%`).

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

## Display Folder: `03_Unit_Economics_Formula1`

### 27. `Net Revenue (Formula 1)`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Zippto's net revenue after applying the 22% gross margin on `(net_gmv - discount)` and adding `delivery_fee`. Refunds are deducted once via `net_gmv`.

```dax
Net Revenue (Formula 1) =
VAR GrossMarginRate =
    MAX( business_costs[gross_margin_on_goods] )
RETURN
    GrossMarginRate * ( [Net GMV] - [Total Discount] )
        + [Total Delivery Fee]
```

### 28. `Net Revenue per Order`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Average net revenue earned per delivered order.

```dax
Net Revenue per Order =
DIVIDE( [Net Revenue (Formula 1)], [Total Orders] )
```

### 29. `Rider Cost`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Total variable rider payout across delivered orders. `SUMX` walks each order row and looks up its exact IST hourly payout from `rider_hourly_cost` via the active `1:*` relationship.

```dax
Rider Cost =
SUMX(
    delivered_orders,
    RELATED( rider_hourly_cost[rider_cost_per_order] )
)
```

### 30. `Rider Cost per Order`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Average rider cost per delivered order (`₹58.00` Night vs. `₹34.81` Day post-launch).

```dax
Rider Cost per Order =
DIVIDE( [Rider Cost], [Total Orders] )
```

### 31. `Packaging Cost`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Total packaging cost across delivered orders (`₹7.00` × order count, retained on refunded deliveries).

```dax
Packaging Cost =
VAR PkgRate =
    MAX( business_costs[packaging_cost_per_order] )
RETURN
    [Total Orders] * PkgRate
```

### 32. `Packaging Cost per Order`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Average packaging cost per delivered order (`₹7.00`).

```dax
Packaging Cost per Order =
DIVIDE( [Packaging Cost], [Total Orders] )
```

### 33. `Night Store Fixed Cost`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Reads the complete `FactStoreNights` grid (`16` night-enabled stores × `56` post-launch nights × `₹2,300` = **`₹2,060,800.00`** total, **`₹515,200.00`** per city) without duplicating fixed costs across individual hourly rows.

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

### 34. `Store Cost per Order`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Fixed night-store cost spread across delivered orders (`₹70.23` Night overall; `₹101.80` Hyderabad; `₹98.34` Gurugram; `₹57.42` Mumbai; `₹51.16` Bengaluru; `₹0.00` Day).

```dax
Store Cost per Order =
DIVIDE( [Night Store Fixed Cost], [Total Orders] )
```

### 35. `Total Cost (Formula 1)`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Sum of Rider Cost, Packaging Cost, and Night Store Fixed Cost.

```dax
Total Cost (Formula 1) =
[Rider Cost] + [Packaging Cost] + [Night Store Fixed Cost]
```

### 36. `Variable CM (Pre-Store)`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Contribution margin **before** fixed night-store rent/staffing (`Net Revenue - Rider Cost - Packaging Cost`). Every city is **positive** per night order before fixed cost (`+₹44.85` to `+₹47.12`!).

```dax
Variable CM (Pre-Store) =
[Net Revenue (Formula 1)] - [Rider Cost] - [Packaging Cost]
```

### 37. `Variable CM per Order`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Unit variable contribution per delivered order before fixed night-store costs (`+₹45.87` Night overall).

```dax
Variable CM per Order =
DIVIDE( [Variable CM (Pre-Store)], [Total Orders] )
```

### 38. `Contribution Margin`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** **Primary Formula 1 Contribution Margin** after all variable and fixed night-store costs (Night **`-₹714,893.05`** vs. Day **`+₹13,699,481.55`**).

```dax
Contribution Margin =
[Net Revenue (Formula 1)] - [Total Cost (Formula 1)]
```

### 39. `CM per Order`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Primary Contribution Margin per delivered order (Night **`-₹24.36`** vs. Day **`+₹94.88`**).

```dax
CM per Order =
DIVIDE( [Contribution Margin], [Total Orders] )
```

### 40. `CM % of Net Revenue`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Contribution Margin expressed as a percentage of Net Revenue (Night **`-21.98%`** vs. Day **`+69.41%`**).

```dax
CM % of Net Revenue =
DIVIDE( [Contribution Margin], [Net Revenue (Formula 1)] )
```

### 41. `CM % of Net GMV`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Contribution Margin expressed as a percentage of Net GMV (Night **`-5.27%`** vs. Day **`+16.80%`**).

```dax
CM % of Net GMV =
DIVIDE( [Contribution Margin], [Net GMV] )
```

### 42. `CM Gap (Night - Day per Order)`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Per-order contribution margin gap between Night and Day (`-₹119.25`/ord overall post-launch).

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

### 43. `Store-Nights Count`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Total scheduled store-nights in the active `FactStoreNights` selection (`896` overall, `224` per city).

```dax
Store-Nights Count =
COUNTROWS( FactStoreNights )
```

### 44. `Break-Even Night Orders`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Minimum **post-launch** night orders needed to cover fixed night-store costs at the selected post-launch period's variable CM per order (`Fixed Cost / Variable CM per Order`). Post-launch overall target: **`44,929` orders** (`50.14`/store-night, `+53.1%` above actual `29,343`).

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

### 45. `Break-Even Orders per Store-Night`
- **Format:** `0.00` (Decimal `0.00`)
- **Display Folder:** `03_Unit_Economics_Formula1`
- **Meaning:** Average orders per store per night required to break even (`50.14` vs. actual `32.75` post-launch).

```dax
Break-Even Orders per Store-Night =
DIVIDE( [Break-Even Night Orders], [Store-Nights Count] )
```

---

## Display Folder: `03b_Sensitivity_Benchmarks`

### 46. `CM Formula 1b (Prop. Discount)`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03b_Sensitivity_Benchmarks`
- **Meaning:** Scales discount down proportionally when part of an order is refunded (`discount * (net_gmv / gmv)`).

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

### 47. `CM Formula 1b per Order`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03b_Sensitivity_Benchmarks`
- **Meaning:** Per-order Contribution Margin under Formula 1b sensitivity (Night **`-₹24.30`**, Day **`+₹94.93`**).

```dax
CM Formula 1b per Order =
DIVIDE( [CM Formula 1b (Prop. Discount)], [Total Orders] )
```

### 48. `CM Formula 2 (100% Refund Loss)`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03b_Sensitivity_Benchmarks`
- **Meaning:** Worst-case stress test assuming Zippto absorbs 100% of refund GMV directly (not just 22% lost margin): subtracts the extra `(1 - 0.22) * refund_abs_gmv` from Formula 1.

```dax
CM Formula 2 (100% Refund Loss) =
VAR GrossMarginRate =
    MAX( business_costs[gross_margin_on_goods] )
RETURN
    [Contribution Margin]
        - ( 1 - GrossMarginRate ) * [Refund GMV (Absolute)]
```

### 49. `CM Formula 2 per Order`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `03b_Sensitivity_Benchmarks`
- **Meaning:** Per-order Contribution Margin under Formula 2 stress test (Night **`-₹34.44`**, Day **`+₹86.76`**).

```dax
CM Formula 2 per Order =
DIVIDE( [CM Formula 2 (100% Refund Loss)], [Total Orders] )
```

---

## Display Folder: `04_Customers_and_Repeat`

### 50. `Unique Customers`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `04_Customers_and_Repeat`
- **Meaning:** Distinct customers who placed at least one delivered order inside the active slicer context.

```dax
Unique Customers =
DISTINCTCOUNT( delivered_orders[customer_id] )
```

### 51. `Night Customers (1+)`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `04_Customers_and_Repeat`
- **Meaning:** Distinct customers with **at least 1** night delivered order (Q8 post-launch denominator: **`8,968`**).

```dax
Night Customers (1+) =
CALCULATE(
    DISTINCTCOUNT( delivered_orders[customer_id] ),
    KEEPFILTERS( DimDate[is_since_launch] = 1 ),
    rider_hourly_cost[is_night] = 1
)
```

### 52. `Repeat Night Customers (2+)`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `04_Customers_and_Repeat`
- **Meaning:** Distinct customers who placed **2 or more** night delivered orders within the active date/city selection (Q8 post-launch numerator: **`7,687`**).

```dax
Repeat Night Customers (2+) =
VAR CustNightCounts =
    ADDCOLUMNS(
        CALCULATETABLE(
            VALUES( delivered_orders[customer_id] ),
            KEEPFILTERS( DimDate[is_since_launch] = 1 ),
            rider_hourly_cost[is_night] = 1
        ),
        "NightOrders",
            CALCULATE(
                [Night Orders],
                KEEPFILTERS( DimDate[is_since_launch] = 1 )
            )
    )
RETURN
    COUNTROWS( FILTER( CustNightCounts, [NightOrders] >= 2 ) )
```

### 53. `One-Time Night Customers`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `04_Customers_and_Repeat`
- **Meaning:** Night customers who ordered exactly once (`8,968 - 7,687 = 1,281`).

```dax
One-Time Night Customers =
[Night Customers (1+)] - [Repeat Night Customers (2+)]
```

### 54. `Night Repeat Rate %`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `04_Customers_and_Repeat`
- **Meaning:** **Approved Q8 primary metric:** Share of night customers with 2+ night delivered orders (post-launch target: **`85.72%`**).

```dax
Night Repeat Rate % =
DIVIDE( [Repeat Night Customers (2+)], [Night Customers (1+)] )
```

### 55. `Day Repeat Rate %`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `04_Customers_and_Repeat`
- **Meaning:** Same repeat definition applied to Day orders for benchmarking (`29,155 / 36,352 = 80.20%` post-launch).

```dax
Day Repeat Rate % =
VAR CustDayCounts =
    ADDCOLUMNS(
        CALCULATETABLE(
            VALUES( delivered_orders[customer_id] ),
            KEEPFILTERS( DimDate[is_since_launch] = 1 ),
            rider_hourly_cost[is_night] = 0
        ),
        "DayOrders",
            CALCULATE(
                [Day Orders],
                KEEPFILTERS( DimDate[is_since_launch] = 1 )
            )
    )
VAR DayCustomers1Plus = COUNTROWS( CustDayCounts )
VAR DayRepeat2Plus = COUNTROWS( FILTER( CustDayCounts, [DayOrders] >= 2 ) )
RETURN
    DIVIDE( DayRepeat2Plus, DayCustomers1Plus )
```

### 56. `Avg Night Orders per Customer`
- **Format:** `0.00` (Decimal `0.00`)
- **Display Folder:** `04_Customers_and_Repeat`
- **Meaning:** Average post-launch night delivered orders among night buyers (`29,343 / 8,968 = 3.27`).

```dax
Avg Night Orders per Customer =
VAR PostLaunchNightOrders =
    CALCULATE(
        [Night Orders],
        KEEPFILTERS( DimDate[is_since_launch] = 1 )
    )
RETURN
    DIVIDE( PostLaunchNightOrders, [Night Customers (1+)] )
```

---

## Display Folder: `05_Experiment_ITT`

### 57. `Assigned Users`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Counts every user in `experiment_assignment` inside the current `experiment_group` slicer (`free_delivery`: **`21,098`**, `control`: **`20,902`**, total: **`42,000`**), including users with **zero night orders**.

```dax
Assigned Users =
COUNTROWS( experiment_assignment )
```

### 58. `Experiment Night Orders`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Post-launch night delivered orders placed by the selected experiment group (`free_delivery`: **`15,754`**, `control`: **`13,589`**, total: **`29,343`**).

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

### 59. `Night Orders per Assigned User`
- **Format:** `0.0000` (Decimal `0.0000`)
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** **Approved Q12 primary metric:** Post-launch night delivered orders divided by all assigned users (`free_delivery`: **`0.7467`**, `control`: **`0.6501`**). **Not** a session conversion rate.

```dax
Night Orders per Assigned User =
DIVIDE( [Experiment Night Orders], [Assigned Users] )
```

### 60. `Exp Users with 1+ Night Order`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Assigned users who placed at least one post-launch night delivered order (`free_delivery`: **`4,542`**, `control`: **`4,426`**).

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

### 61. `Exp Zero-Order Users`
- **Format:** `#,##0` (Whole number (`#,##0`))
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Assigned users who placed **zero** night delivered orders during the experiment (`16,556` treatment, `16,476` control).

```dax
Exp Zero-Order Users =
[Assigned Users] - [Exp Users with 1+ Night Order]
```

### 62. `Exp Activation Rate % (1+)`
- **Format:** `0.00%` (Percentage `0.00%`)
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Share of assigned users who placed 1+ night order (`21.53%` vs. `21.18%`). *Note: Python z-test confirmed this `+0.35 pp` difference is **not** statistically significant (`p = 0.3773`).*

```dax
Exp Activation Rate % (1+) =
DIVIDE( [Exp Users with 1+ Night Order], [Assigned Users] )
```

### 63. `Exp Free Delivery Orders per User`
- **Format:** `0.0000` (Decimal `0.0000`)
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Helper measure always evaluating `free_delivery` arm (`0.7467`).

```dax
Exp Free Delivery Orders per User =
CALCULATE(
    [Night Orders per Assigned User],
    experiment_assignment[experiment_group] = "free_delivery"
)
```

### 64. `Exp Control Orders per User`
- **Format:** `0.0000` (Decimal `0.0000`)
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Helper measure always evaluating `control` arm (`0.6501`).

```dax
Exp Control Orders per User =
CALCULATE(
    [Night Orders per Assigned User],
    experiment_assignment[experiment_group] = "control"
)
```

### 65. `Exp Abs Diff (Orders per User)`
- **Format:** `+0.0000;-0.0000;0.0000` (Decimal `+0.0000;-0.0000;0.0000`)
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Treatment minus control night orders per assigned user (**`+0.0966`**).

```dax
Exp Abs Diff (Orders per User) =
[Exp Free Delivery Orders per User] - [Exp Control Orders per User]
```

### 66. `Exp Relative Lift %`
- **Format:** `+0.00%;-0.00%;0.00%` (Percentage `+0.00%;-0.00%;0.00%`)
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Relative lift of `free_delivery` over `control` (**`+14.86%`**).

```dax
Exp Relative Lift % =
DIVIDE(
    [Exp Abs Diff (Orders per User)],
    [Exp Control Orders per User]
)
```

### 67. `Exp Variable CM (Pre-Store)`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Variable contribution margin (before fixed night-store costs) generated by the selected experiment arm during the post-launch night window.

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

### 68. `Exp Variable CM per Assigned User`
- **Format:** `"₹"#,##0.00` (Currency `₹#,##0.00`)
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Variable contribution per assigned user (before fixed store costs): `free_delivery` **`₹25.71`** vs. `control` **`₹38.44`**.

```dax
Exp Variable CM per Assigned User =
DIVIDE( [Exp Variable CM (Pre-Store)], [Assigned Users] )
```

### 69. `Exp Var CM Diff per User`
- **Format:** `+"₹"#,##0.00;-"₹"#,##0.00;"₹"0.00` (Currency `+₹#,##0.00;-₹#,##0.00;₹0.00`)
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** Treatment minus control variable CM per assigned user (**`-₹12.73`**, `-33.13%`).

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

### 70. `Exp Adjusted Treatment-Arm Impact`
- **Format:** `+"₹"#,##0.00;-"₹"#,##0.00;"₹"0.00` (Currency `+₹#,##0.00;-₹#,##0.00;₹0.00`)
- **Display Folder:** `05_Experiment_ITT`
- **Meaning:** **Sample-size-adjusted** total variable CM impact on the `21,098` treatment users (`Diff per User × Treatment Assigned Users` = **`-₹268,664.30`**). This adjusts cleanly for the slight `196`-user size difference between arms (`21,098` vs. `20,902`).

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
