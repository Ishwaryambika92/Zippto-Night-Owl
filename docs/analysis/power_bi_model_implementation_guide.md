# Zippto Night Owl — Power BI Data Model Implementation Guide (Phase 6, Task 2)

> **Status:** IMPLEMENTATION GUIDE READY — **Not yet imported into Power BI Desktop.** Follow the steps below inside Power BI Desktop, verify every check in Section 6, and report back before starting DAX measures or visuals.
> **Source Database:** `zippto_night_owl` at `127.0.0.1:3306` (**Import Mode** — never DirectQuery).
> **Security Rule:** **Zero credentials appear in any M query below.** Passwords are entered strictly through Power BI Desktop's encrypted **Database** credential prompt. Never access `datatrust360`.
> **IST Timezone Guarantee:** `created_at_ist` and `order_date_ist` are already stored in IST (`Asia/Kolkata`). **Do NOT apply any UTC-to-local timezone shift in Power Query.**

---

## 1. How to Enter MySQL Credentials Securely in Power BI Desktop

1. Open **Microsoft Power BI Desktop**.
2. Click **Home → Get data → More... → Database → MySQL database → Connect**.
3. Enter:
   - **Server:** `127.0.0.1:3306`
   - **Database:** `zippto_night_owl`
   - **Data Connectivity mode:** **Import**
4. Click **OK**.
5. In the **MySQL database** credential dialog:
   - Select the **Database** tab on the left (not Windows).
   - **User name:** `zippto_user`
   - **Password:** *(copy locally from your `.env` file — never share or paste into M code)*
   - **Select which level to apply these settings to:** `127.0.0.1:3306;zippto_night_owl`
6. Click **Connect**. Power BI stores these credentials encrypted in your Windows user profile — completely outside your `.pbix` file and outside Power Query M code.
7. *(Optional shortcut)* For every subsequent query below, open **Home → Transform data** (Power Query Editor), click **New Source → Blank Query**, open **Advanced Editor**, paste the M code, and click **Done** — Power BI reuses your saved credential automatically!

---

## 2. Exact Power Query M Code (All 8 Queries)

> **Tip:** Rename each query in the left **Queries** pane of Power Query Editor to the exact bold name shown below before clicking **Close & Apply**.

### 2.1 `delivered_orders` (`316,981` rows — Primary Fact Table)

Selects only the analytical columns needed for KPIs, SLA, refunds, and unit economics (omitting raw audit/UTC strings like `created_at_raw` so nobody accidentally slices on UTC timestamps):

```powerquery
let
    Source = MySQL.Database("127.0.0.1:3306", "zippto_night_owl", [ReturnSingleDatabase=true]),
    zippto_night_owl_delivered_orders = Source{[Schema="zippto_night_owl", Item="delivered_orders"]}[Data],
    SelectedColumns = Table.SelectColumns(
        zippto_night_owl_delivered_orders,
        {
            "order_id",
            "customer_id",
            "store_id",
            "rider_id",
            "city",
            "gmv",
            "discount",
            "delivery_fee",
            "promo_code",
            "promised_minutes",
            "delivered_minutes",
            "created_at_ist",
            "order_date_ist",
            "order_hour_ist",
            "is_night",
            "is_since_launch",
            "has_promo",
            "is_on_time",
            "refund_order_id",
            "refund_gmv",
            "refund_abs_gmv",
            "is_refunded",
            "is_full_refund",
            "net_gmv"
        }
    ),
    ChangedTypes = Table.TransformColumnTypes(
        SelectedColumns,
        {
            {"order_id", type text},
            {"customer_id", type text},
            {"store_id", type text},
            {"rider_id", type text},
            {"city", type text},
            {"gmv", Currency.Type},
            {"discount", Currency.Type},
            {"delivery_fee", Currency.Type},
            {"promo_code", type text},
            {"promised_minutes", Int64.Type},
            {"delivered_minutes", Int64.Type},
            {"created_at_ist", type datetime},
            {"order_date_ist", type date},
            {"order_hour_ist", Int64.Type},
            {"is_night", Int64.Type},
            {"is_since_launch", Int64.Type},
            {"has_promo", Int64.Type},
            {"is_on_time", Int64.Type},
            {"refund_order_id", type text},
            {"refund_gmv", Currency.Type},
            {"refund_abs_gmv", Currency.Type},
            {"is_refunded", Int64.Type},
            {"is_full_refund", Int64.Type},
            {"net_gmv", Currency.Type}
        }
    )
in
    ChangedTypes
```

---

### 2.2 `customers` (`42,000` rows — Dimension Table)

```powerquery
let
    Source = MySQL.Database("127.0.0.1:3306", "zippto_night_owl", [ReturnSingleDatabase=true]),
    zippto_night_owl_customers = Source{[Schema="zippto_night_owl", Item="customers"]}[Data],
    ChangedTypes = Table.TransformColumnTypes(
        zippto_night_owl_customers,
        {
            {"customer_id", type text},
            {"city", type text},
            {"signup_date", type date}
        }
    )
in
    ChangedTypes
```

---

### 2.3 `experiment_assignment` (`42,000` rows — Experiment Dimension)

```powerquery
let
    Source = MySQL.Database("127.0.0.1:3306", "zippto_night_owl", [ReturnSingleDatabase=true]),
    zippto_night_owl_experiment_assignment = Source{[Schema="zippto_night_owl", Item="experiment_assignment"]}[Data],
    ChangedTypes = Table.TransformColumnTypes(
        zippto_night_owl_experiment_assignment,
        {
            {"customer_id", type text},
            {"experiment_group", type text},
            {"assigned_at", type date}
        }
    )
in
    ChangedTypes
```

---

### 2.4 `stores` (`28` rows — Store Dimension)

Safely handles MySQL `TINYINT(1)` whether Connector/NET returns it as `logical` (`true`/`false`) or `number` (`1`/`0`):

```powerquery
let
    Source = MySQL.Database("127.0.0.1:3306", "zippto_night_owl", [ReturnSingleDatabase=true]),
    zippto_night_owl_stores = Source{[Schema="zippto_night_owl", Item="stores"]}[Data],
    NormalizeNightEnabled = Table.TransformColumns(
        zippto_night_owl_stores,
        {
            {
                "night_enabled",
                each if Value.Is(_, type logical) then _ else (Number.From(_) = 1),
                type logical
            }
        }
    ),
    ChangedTypes = Table.TransformColumnTypes(
        NormalizeNightEnabled,
        {
            {"store_id", type text},
            {"city", type text},
            {"night_enabled", type logical}
        }
    )
in
    ChangedTypes
```

---

### 2.5 `rider_hourly_cost` (`24` rows — Hour Band & Rider Payout Lookup)

Preserves all 24 original IST hours (`0`–`23`) and adds display-friendly `hour_band`, `hour_band_sort`, `hour_label`, and `is_night` fields for Night vs. Day slicing:

```powerquery
let
    Source = MySQL.Database("127.0.0.1:3306", "zippto_night_owl", [ReturnSingleDatabase=true]),
    zippto_night_owl_rider_hourly_cost = Source{[Schema="zippto_night_owl", Item="rider_hourly_cost"]}[Data],
    ChangedTypes = Table.TransformColumnTypes(
        zippto_night_owl_rider_hourly_cost,
        {
            {"hour", Int64.Type},
            {"rider_cost_per_order", Currency.Type}
        }
    ),
    AddedIsNight = Table.AddColumn(
        ChangedTypes,
        "is_night",
        each if [hour] >= 0 and [hour] <= 3 then 1 else 0,
        Int64.Type
    ),
    AddedHourBand = Table.AddColumn(
        AddedIsNight,
        "hour_band",
        each if [is_night] = 1 then "Night (00:00-03:59 IST)" else "Day (04:00-23:59 IST)",
        type text
    ),
    AddedHourBandSort = Table.AddColumn(
        AddedHourBand,
        "hour_band_sort",
        each if [is_night] = 1 then 1 else 2,
        Int64.Type
    ),
    AddedHourLabel = Table.AddColumn(
        AddedHourBandSort,
        "hour_label",
        each Text.PadStart(Text.From([hour]), 2, "0") & ":00",
        type text
    )
in
    AddedHourLabel
```

*(In Report/Data View, select `hour_band` → **Column tools → Sort by column → `hour_band_sort`** so Night always appears before Day!)*

---

### 2.6 `business_costs` (`1` row — Disconnected Cost Parameter Table)

```powerquery
let
    Source = MySQL.Database("127.0.0.1:3306", "zippto_night_owl", [ReturnSingleDatabase=true]),
    zippto_night_owl_business_costs = Source{[Schema="zippto_night_owl", Item="business_costs"]}[Data],
    ChangedTypes = Table.TransformColumnTypes(
        zippto_night_owl_business_costs,
        {
            {"id", Int64.Type},
            {"gross_margin_on_goods", type number},
            {"packaging_cost_per_order", Currency.Type},
            {"night_store_cost_per_store_per_night_inr", Currency.Type},
            {"notes", type text}
        }
    )
in
    ChangedTypes
```

---

### 2.7 `DimDate` (`112` rows — Calendar Table: `2026-08-03` to `2026-11-22`)

Exact 16 Monday–Sunday weeks (`112` days), launch date **`2026-09-28`** (Monday of Week 9):

```powerquery
let
    StartDate = #date(2026, 8, 3),
    EndDate = #date(2026, 11, 22),
    LaunchDate = #date(2026, 9, 28),
    DayCount = Duration.Days(EndDate - StartDate) + 1,
    DateList = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
    BaseTable = Table.FromList(DateList, Splitter.SplitByNothing(), {"date"}, null, ExtraValues.Error),
    TypedDate = Table.TransformColumnTypes(BaseTable, {{"date", type date}}),
    AddedYear = Table.AddColumn(TypedDate, "year", each Date.Year([date]), Int64.Type),
    AddedMonthNum = Table.AddColumn(AddedYear, "month_number", each Date.Month([date]), Int64.Type),
    AddedMonthName = Table.AddColumn(AddedMonthNum, "month_name", each Date.MonthName([date]), type text),
    AddedWeekNum = Table.AddColumn(
        AddedMonthName,
        "week_number",
        each Number.IntegerDivide(Duration.Days([date] - StartDate), 7) + 1,
        Int64.Type
    ),
    AddedWeekLabel = Table.AddColumn(AddedWeekNum, "week_label", each "Week " & Text.From([week_number]), type text),
    AddedDayName = Table.AddColumn(AddedWeekLabel, "day_name", each Date.DayOfWeekName([date]), type text),
    AddedDayOfWeekSort = Table.AddColumn(
        AddedDayName,
        "day_of_week_sort",
        each Date.DayOfWeek([date], Day.Monday) + 1,
        Int64.Type
    ),
    AddedSinceLaunch = Table.AddColumn(
        AddedDayOfWeekSort,
        "is_since_launch",
        each if [date] >= LaunchDate then 1 else 0,
        Int64.Type
    ),
    AddedLaunchLabel = Table.AddColumn(
        AddedSinceLaunch,
        "launch_period_label",
        each if [is_since_launch] = 1 then "Since Launch (Wk 9-16)" else "Pre-Launch (Wk 1-8)",
        type text
    ),
    AddedLaunchSort = Table.AddColumn(
        AddedLaunchLabel,
        "launch_period_sort",
        each if [is_since_launch] = 1 then 2 else 1,
        Int64.Type
    )
in
    AddedLaunchSort
```

*(After loading, right-click `DimDate` → **Mark as date table → `date`**. Sort `week_label` by `week_number`, `day_name` by `day_of_week_sort`, and `launch_period_label` by `launch_period_sort`.)*

---

### 2.8 `FactStoreNights` (`896` rows — Complete Fixed Store-Night Cost Grid)

Cross-joins the **`16` night-enabled stores** (from `stores`) with all **`56` post-launch dates** (from `DimDate`, `2026-09-28` to `2026-11-22`) and reads the fixed nightly rate dynamically from `business_costs` (**zero hardcoded `2300`!**). Preserves every store-night even if it has zero orders:

```powerquery
let
    NightStores = Table.SelectColumns(
        Table.SelectRows(stores, each [night_enabled] = true),
        {"store_id", "city"}
    ),
    PostLaunchDates = Table.SelectColumns(
        Table.SelectRows(DimDate, each [is_since_launch] = 1),
        {"date"}
    ),
    RenamedDate = Table.RenameColumns(PostLaunchDates, {{"date", "night_date"}}),
    NightStoreRate = Record.Field(business_costs{0}, "night_store_cost_per_store_per_night_inr"),
    CrossJoined = Table.AddColumn(NightStores, "Dates", each RenamedDate),
    ExpandedDates = Table.ExpandTableColumn(CrossJoined, "Dates", {"night_date"}, {"night_date"}),
    AddedCost = Table.AddColumn(
        ExpandedDates,
        "night_store_cost",
        each NightStoreRate,
        Currency.Type
    ),
    AddedKey = Table.AddColumn(
        AddedCost,
        "store_night_key",
        each [store_id] & "|" & Date.ToText([night_date], "yyyy-MM-dd"),
        type text
    ),
    ChangedTypes = Table.TransformColumnTypes(
        AddedKey,
        {
            {"store_id", type text},
            {"city", type text},
            {"night_date", type date},
            {"night_store_cost", Currency.Type},
            {"store_night_key", type text}
        }
    )
in
    ChangedTypes
```

---

## 3. Recommended Data Types Checklist

| Table | Currency (`Currency.Type`) | Whole Number (`Int64.Type`) | Date / DateTime | Boolean (`true/false`) | Text (`type text`) |
|---|---|---|---|---|---|
| `delivered_orders` | `gmv`, `discount`, `delivery_fee`, `refund_gmv`, `refund_abs_gmv`, `net_gmv` | `promised_minutes`, `delivered_minutes`, `order_hour_ist`, `is_night`, `is_since_launch`, `has_promo`, `is_on_time`, `is_refunded`, `is_full_refund` | `order_date_ist` (`Date`), `created_at_ist` (`Date/Time`) | — | `order_id`, `customer_id`, `store_id`, `rider_id`, `city`, `promo_code`, `refund_order_id` |
| `customers` | — | — | `signup_date` (`Date`) | — | `customer_id`, `city` |
| `experiment_assignment` | — | — | `assigned_at` (`Date`) | — | `customer_id`, `experiment_group` |
| `stores` | — | — | — | `night_enabled` | `store_id`, `city` |
| `rider_hourly_cost` | `rider_cost_per_order` | `hour`, `is_night`, `hour_band_sort` | — | — | `hour_band`, `hour_label` |
| `business_costs` | `packaging_cost_per_order`, `night_store_cost_per_store_per_night_inr` | `id` | — | — | `notes` (`gross_margin_on_goods` = Decimal `type number`) |
| `DimDate` | — | `year`, `month_number`, `week_number`, `day_of_week_sort`, `is_since_launch`, `launch_period_sort` | `date` (`Date`) | — | `month_name`, `week_label`, `day_name`, `launch_period_label` |
| `FactStoreNights` | `night_store_cost` | — | `night_date` (`Date`) | — | `store_id`, `city`, `store_night_key` |

*(Hide redundant FK/duplicate columns in Report View once relationships are built: `delivered_orders[city]`, `FactStoreNights[city]`, `customers[city]` if using `stores[city]` as the single City slicer, and all `*_sort` columns.)*

---

## 4. Relationship Configuration (Model View)

Go to **Model View** in Power BI Desktop and configure **strictly these 6 active relationships** (all **One-to-Many `1:*`**, all **Single** cross-filter direction):

| # | From Table (`1` Side — Unique PK) | To Table (`*` Side — Fact) | Column Mapping | Cardinality | Cross-Filter Direction |
|---:|---|---|---|---|---|
| 1 | `DimDate` | `delivered_orders` | `date → order_date_ist` | `1 : *` | **Single** (`DimDate → delivered_orders`) |
| 2 | `DimDate` | `FactStoreNights` | `date → night_date` | `1 : *` | **Single** (`DimDate → FactStoreNights`) |
| 3 | `stores` | `delivered_orders` | `store_id → store_id` | `1 : *` | **Single** (`stores → delivered_orders`) |
| 4 | `stores` | `FactStoreNights` | `store_id → store_id` | `1 : *` | **Single** (`stores → FactStoreNights`) |
| 5 | `customers` | `delivered_orders` | `customer_id → customer_id` | `1 : *` | **Single** (`customers → delivered_orders`) |
| 6 | `rider_hourly_cost` | `delivered_orders` | `hour → order_hour_ist` | `1 : *` | **Single** (`rider_hourly_cost → delivered_orders`) |

**Intentionally left disconnected (zero ambiguity, zero fan-out):**
- **`business_costs` (`1` row):** Read in DAX measures using `MAX(business_costs[...])`.
- **`experiment_assignment` (`42,000` rows):** Uses the validated **`TREATAS`** pattern documented in Section 5 below (so we never create a `1:1` bidirectional relationship with `customers`!).
- **No raw `refunds` or `orders` table:** Refunds are already linked once onto `delivered_orders` (`refund_gmv`, `refund_abs_gmv`, `net_gmv`), and fixed store costs live exclusively inside `FactStoreNights` (never duplicated onto individual order rows!).

---

## 5. Experiment Filtering Strategy (`TREATAS` — Zero Ambiguity, Zero Lost Users)

### Why NOT a Bidirectional `1:1` Relationship?
If you link `experiment_assignment[customer_id]` `1:1` to `customers[customer_id]`, Power BI defaults to **Both** cross-filter directions. Adding slicers or multiple facts later risks ambiguous filter paths. Even worse, counting assigned users from `delivered_orders` would **drop all `33,032` assigned users who placed zero night orders**!

### Approved Safe Design: Disconnected `experiment_assignment` + `TREATAS`

Keep `experiment_assignment` **disconnected** from `customers` and `delivered_orders`, then apply its `customer_id` filter virtually inside DAX measures using `TREATAS`:

```dax
-- 1. Denominator: ALWAYS counts all assigned users (including 0-order users!)
Assigned Users =
COUNTROWS( experiment_assignment )

-- 2. Numerator: Passes selected experiment_group's customer_ids safely into delivered_orders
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

-- 3. Ratio: Night Orders per Assigned User
Night Orders per Assigned User =
DIVIDE( [Experiment Night Orders], [Assigned Users] )
```

**Why this is safe & exact:**
- `VALUES(experiment_assignment[customer_id])` pulls the exact `21,098` (`free_delivery`) or `20,902` (`control`) customer IDs for whatever group is on the axis/slicer — preserving **100% of zero-order users** in `[Assigned Users]`.
- `TREATAS(...)` applies those IDs as a **virtual single-direction filter** onto `delivered_orders[customer_id]`, with **zero** physical bidirectional relationships and **zero** row duplication.
- *(Alternative if you ever prefer a single merged dimension: you can merge `experiment_group` & `assigned_at` onto `customers` via a 1:1 Left Outer Join in Power Query — both approaches yield the exact same Q12 numbers.)*

---

## 6. Model Validation Checklist (Run After Clicking *Close & Apply*)

### 6.1 Exact Table Row Counts (Check in Power BI **Data View** Bottom Status Bar)

| Table | Expected Rows | Pass? |
|---|---:|---|
| `delivered_orders` | **316,981** | ☐ |
| `customers` | **42,000** | ☐ |
| `experiment_assignment` | **42,000** | ☐ |
| `stores` | **28** | ☐ |
| `rider_hourly_cost` | **24** | ☐ |
| `business_costs` | **1** | ☐ |
| `DimDate` | **112** (`2026-08-03` to `2026-11-22`) | ☐ |
| `FactStoreNights` | **896** (`16` night stores × `56` nights) | ☐ |

### 6.2 Key Dimension Counts
- `stores` filtered to `night_enabled = true`: **`16`** rows (`4` per city).
- `experiment_assignment` grouped by `experiment_group`: `free_delivery` = **`21,098`**, `control` = **`20,902`**.
- `FactStoreNights` sum of `night_store_cost`: **`₹2,060,800.00`** (`₹515,200.00` per city).

### 6.3 Reconciliation Against Verified Phase 5 SQL Outputs (`outputs/sql_results/`)

After we add DAX measures in Task 3, verify every visual/card matches these exact SQL targets:

| Phase 5 Reference | Metric | Exact Target to Match |
|---|---|---:|
| **Q3** (`03_delivered_orders_by_hour_band.csv`) | Post-launch Night / Day orders | **`29,343`** (`16.89%`) / **`144,383`** (`83.11%`) |
| **Q6** (`06_contribution_margin_night_vs_day.csv`) | Post-launch Total CM (Night / Day) | **`-₹714,893.05`** (`-₹24.36`/ord) / **`+₹13,699,481.55`** (`+₹94.88`/ord) |
| **Q8** (`08_night_customer_repeat_rate.csv`) | Night Repeat Rate (`>= 2` / `>= 1` customers) | **`85.72%`** (`7,687 / 8,968`) |
| **Q12** (`12_night_orders_per_assigned_user_experiment.csv`) | Experiment Night Orders (`free_delivery` / `control`) | **`15,754`** (`0.7467`) / **`13,589`** (`0.6501`), Lift **`+14.86%`** |

---

## 7. Common MySQL Connector Errors & Troubleshooting

| Error / Symptom | Likely Cause | Safe Fix |
|---|---|---|
| *"Unable to connect... An error occurred while reading data from the provider: 'SSL..."* | Connector/NET `8.0.28` TLS handshake mismatch with local MySQL `8.0.46` | In **File → Options and settings → Data source settings → Edit Permissions**, uncheck **Encrypt connections** for the local `127.0.0.1` connection (local loopback only). |
| *"Authentication method 'caching_sha2_password' failed"* | Older Connector/NET `8.0.28` auth plugin negotiation | Verify `MySQL Connector/NET` is loaded cleanly (restart Power BI Desktop after checking), or install the latest MySQL Connector/NET 8.x/9.x 64-bit if prompted; **do not** weaken `root` or touch `datatrust360`. |
| *"We couldn't authenticate with the credentials provided"* | Wrong tab selected or typo in password | Make sure the **Database** tab (not Windows) is selected, user is `zippto_user`, and password matches `.env`. |
| *"Column 'night_enabled' cannot convert value to Logical"* | `TINYINT(1)` returned as `1`/`0` integer instead of `true`/`false` | The `stores` M query above handles **both** `logical` and `number` automatically via `Value.Is(_, type logical)`. |
| *"The column 'created_at_ist' shifted by 5.5 hours"* | Applying a timezone conversion in Power Query | Never use `DateTimeZone.ToLocal`. Keep `created_at_ist` as plain **`Date/Time` (`type datetime`)** so IST stays exact. |
| *"Can't connect to MySQL server on '127.0.0.1:3306'"* | Windows `MySQL` service stopped after reboot | Open Windows `services.msc`, confirm **MySQL** service status is **Running**, then retry Refresh in Power BI. |

---

## 8. Next Step — Stop & Review

Complete the Power Query imports and Model View relationships in Power BI Desktop, verify the 8 table row counts in Section 6.1, and reply once ready for **Phase 6 Task 3: DAX Measures & Competition Dashboard Visuals**.
