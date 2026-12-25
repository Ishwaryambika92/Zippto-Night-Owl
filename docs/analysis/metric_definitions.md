# Zippto Night Owl — Business Metric Definitions (Phase 5)

> **Source Authorities:** `data/raw/README.md`, `data/raw/questions.md`, `data/raw/cost_sheet.json`, `data/raw/cost_rider_by_hour.csv`, and live schema inspection of `zippto_night_owl`.
> **Scope Notice:** No competition question answers have been calculated yet. Any ambiguity not explicitly resolved in the project documentation is marked **[REQUIRES CONFIRMATION]** below before writing Phase 5/6 analytical SQL.

---

## Global Filters & Time Window Definitions (Documented)

- **Cleaned Production Universe (`questions.md`):** *"Answer on cleaned data: delivered orders only, duplicates, test orders and city spellings fixed, timestamps in IST. Refunds are separate negative rows linked by `order_id`."*
  - In `zippto_night_owl`, duplicates (`3,702` rows), test orders (`917` raw rows), city spellings (`13 → 4`), and UTC timestamps (`102,224` rows converted to IST) are already resolved inside `delivered_orders`, `orders`, `refunds`, and `cancelled_orders`.
- **Night vs. Day (`questions.md`):**
  - **Night:** Orders placed between **00:00 and 04:00 IST** (`order_hour_ist IN (0, 1, 2, 3)` → `is_night = 1`). *(Confirmed in Phase 2: `0` orders occur at exact `04:00:00 IST`, and `cost_rider_by_hour` sets ₹58 specifically for hours `0–3`.)*
  - **Day:** Everything else (`order_hour_ist BETWEEN 4 AND 23` → `is_night = 0`).
- **Since Launch (`questions.md`):**
  - Orders placed on or after **28 September 2026, 00:00 IST** (`created_at_ist >= '2026-09-28 00:00:00'` → `is_since_launch = 1`). Night delivery launched in Week 9; `delivered_orders` spans `2026-08-03` through `2026-11-22` (`112` days total: `56` pre-launch days + `56` since-launch days).

---

## Proposed Definitions for All 10 Core Metrics

### 1. Delivered Orders (Q1, Q3)
- **Documented Basis (`questions.md`):** *"Answer on cleaned data: delivered orders only"* (Q1: all 16 weeks; Q3: night share % since launch).
- **Proposed SQL Definition:**
  - All 16 weeks: `SELECT COUNT(*) FROM delivered_orders;`
  - Night share (%) since launch: `100.0 * SUM(is_night = 1) / COUNT(*)` on `delivered_orders WHERE is_since_launch = 1`.
- **Status:** **Mostly Clear** — **[REQUIRES CONFIRMATION on 1 nuance]:**
  - Confirm that the `66` full-refunded orders (`is_full_refund = 1`) and `9,939` partial-refunded orders (`is_refunded = 1`) in `delivered_orders` remain counted as delivered orders (since physically they were delivered and refunds are separate negative rows).

---

### 2. Net GMV (Q2)
- **Documented Basis (`questions.md` Q2):** *"What is the net GMV (GMV minus refunds) by city since launch? Rank the cities."*
- **Proposed SQL Definition:**
  - On `delivered_orders WHERE is_since_launch = 1`:
    $$\text{Net GMV} = \sum (\text{gmv} + \text{refund\_gmv}) = \sum \text{net\_gmv}$$
    *(Since `refund_gmv <= 0`, adding `refund_gmv` equals subtracting refunded GMV.)*
- **Status:** **[REQUIRES CONFIRMATION on 2 points]:**
  1. **Refund attribution timestamp (`parent` vs. `refund` event time):** Using `delivered_orders` attributes refunds (`+6.00h` later) to their parent delivered order's `is_since_launch` date (`2026-09-28` to `2026-11-22`). By contrast, filtering `orders` by raw event timestamp (`orders.is_since_launch = 1`) would pull in `33` refunds logged on `2026-09-28` whose parent orders happened pre-launch on `2026-09-27`. *(Recommended: parent-order attribution via `delivered_orders.net_gmv`, matching *"Refunds are separate negative rows linked by `order_id`"*.)*
  2. **Discounts not deducted from Net GMV:** `questions.md` defines Net GMV explicitly as `(GMV minus refunds)`, whereas `discount` is subtracted separately inside `cost_sheet.json` for `Net revenue = 22% of (GMV - discount) + delivery fee`. Confirm Net GMV does **not** subtract `discount`.

---

### 3. Night Orders (`00:00–03:59 IST`) (Q3–Q9, Q12)
- **Documented Basis (`questions.md`):** *"Night = orders placed between 00:00 and 04:00 IST."*
- **Proposed SQL Definition:**
  - `delivered_orders` where `is_night = 1` (`order_hour_ist IN (0, 1, 2, 3)`), scoped to `is_since_launch = 1` for Q3–Q9 and Q12.
- **Status:** **Confirmed** (`0` orders exist at exact `04:00:00 IST`, and `0` pre-launch night delivered orders exist in the dataset).

---

### 4. Day Orders (Q4–Q6, Q9)
- **Documented Basis (`questions.md`):** *"Everything else is day."*
- **Proposed SQL Definition:**
  - `delivered_orders` where `is_night = 0` (`order_hour_ist BETWEEN 4 AND 23`), scoped to `is_since_launch = 1` when comparing night vs. day since launch (Q4, Q5, Q6, Q9).
- **Status:** **Confirmed.**

---

### 5. Average Order Value — AOV (Q4)
- **Documented Basis (`questions.md` Q4):** *"What is the average order value (GMV) of night orders and of day orders since launch?"*
- **Proposed SQL Definition:**
  - `AVG(gmv)` across `delivered_orders WHERE is_since_launch = 1` grouped by `is_night`.
- **Status:** **Mostly Clear** — **[REQUIRES CONFIRMATION]:**
  - `questions.md` explicitly specifies `(GMV)`, meaning gross `gmv` (`AVG(gmv)`). Confirm we should report gross `AVG(gmv)` rather than `AVG(net_gmv)` or `AVG(gmv - discount)`.

---

### 6. On-Time Delivery % (Q5)
- **Documented Basis (`questions.md` Q5):** *"What is the on-time % (delivered within the promised minutes) for night and for day orders since launch?"*
- **Proposed SQL Definition:**
  - `100.0 * AVG(delivered_minutes <= promised_minutes)` (i.e., `100.0 * AVG(is_on_time)`) on `delivered_orders WHERE is_since_launch = 1`, grouped by `is_night`.
- **Status:** **[REQUIRES CONFIRMATION on boundary `<=` vs. `<`]:**
  - Inspection found `33,825` delivered orders where `delivered_minutes = promised_minutes` (exact boundary). Standard SLA wording *"within the promised minutes"* means `<=` (`10 <= 10` is on-time), which is how `delivered_orders.is_on_time` is defined. Confirm `<=` is intended rather than strict `<`.

---

### 7. Refund Rate (Q9)
- **Documented Basis (`questions.md` Q9):** *"What is the refund rate (refunded GMV as % of GMV) for night and for day orders since launch?"*
- **Proposed SQL Definition:**
  - On `delivered_orders WHERE is_since_launch = 1`, grouped by `is_night`:
    $$\text{Refund Rate (\%)} = 100.0 \times \frac{\sum \text{refund\_abs\_gmv}}{\sum \text{gmv}}$$
- **Status:** **[REQUIRES CONFIRMATION on refund timestamp attribution]:**
  - Because every refund occurs `+6.00` hours after its parent order, using `delivered_orders.is_night` / `refunds.parent_is_night` attributes refunded GMV to the original order's time window (night vs. day). Using the raw refund row's `created_at_ist` instead would misclassify `2,946` daytime orders (`18:00–21:59`) as night refunds and `1,357` night orders (`00:00–03:59`) as day refunds! *(Recommended: parent-order attribution via `delivered_orders`.)*

---

### 8. Repeat Customer Rate (Q8)
- **Documented Basis (`questions.md` Q8):** *"What is the night repeat rate: of customers with at least one night order since launch, what % placed 2 or more?"*
- **Proposed SQL Definition:**
  - First aggregate `delivered_orders WHERE is_since_launch = 1 AND is_night = 1` by `customer_id` (`night_order_count = COUNT(*)`).
  - Then compute:
    $$\text{Night Repeat Rate (\%)} = 100.0 \times \frac{\text{COUNT(customers with } \ge 2 \text{ night delivered orders)}}{\text{COUNT(customers with } \ge 1 \text{ night delivered order)}}$$
- **Status:** **Mostly Clear** — **[REQUIRES CONFIRMATION]:**
  - Confirm `delivered_orders` only (excluding `cancelled_orders`, consistent with global definition *"delivered orders only"*) and confirm delivered orders that received partial/full refunds still count toward customer order counts.

---

### 9. Contribution Margin per Order (Q6 & Q7)
- **Documented Basis:**
  - `questions.md` Q6: *"What is the contribution margin per order for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?"*
  - `questions.md` Q7: *"Which city has the most negative contribution margin per night order?"*
  - `cost_sheet.json`: `"gross_margin_on_goods": 0.22`, `"packaging_cost_per_order": 7.0`, `"night_store_cost_per_store_per_night_inr": 2300.0`, `"notes": "Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders."`
  - `rider_hourly_cost`: ₹58 (`0–3`), ₹42 (`4–5, 22–23`), ₹34 (`6–21`).

- **Base Components (Confirmed):**
  - Variable costs per delivered order: `rider_cost_per_order` (by `order_hour_ist`) + `packaging_cost_per_order` (`₹7.00`).
  - Night fixed store overhead since launch (`is_night = 1` only): `16` night-enabled stores × `56` nights (`2026-09-28` to `2026-11-22`) × `₹2,300.00` = **`₹2,060,800.00`** total (`4` night-enabled stores × `56` nights × `₹2,300` = **`₹515,200.00`** per city). By generating the full `(night_enabled store × launch date)` calendar and `LEFT JOIN`ing `delivered_orders`, every store-night (including any hypothetical zero-order store-night) is preserved.

- **Status:** **[REQUIRES EXPLICIT CONFIRMATION — Documentation Leaves 4 Accounting Details Unspecified]:**
  1. **How refunds enter `Net revenue` and `Contribution Margin`:**
     Neither `cost_sheet.json` nor `questions.md` explicitly states whether refunds affect the 22% net revenue formula or subtract 100% from margin. Two plausible accounting treatments exist (and note `275` refunded rows have `discount > net_gmv`!):
     - *Interpretation A (Refunds reduce GMV inside Net Revenue):* `0.22 * (net_gmv - discount) + delivery_fee - rider_cost - packaging_cost - allocated_night_store_cost`
     - *Interpretation B (Merchant absorbs 100% of refunded GMV, or only `0.22 * gmv` margin loss?):* `0.22 * (gmv - discount) + delivery_fee - refund_abs_gmv - rider_cost - packaging_cost - allocated_night_store_cost`
     - *Interpretation C (Gross revenue formula taken literally without refund adjustment):* `0.22 * (gmv - discount) + delivery_fee - ...`
     We **must not guess** which treatment the benchmark expects without confirmation (or clearly reporting sensitivity if needed).
  2. **Whether `delivery_fee`, `packaging_cost`, and `rider_cost` still apply on `66` full-refunded / `9,939` partial-refunded delivered orders:** Standard physical fulfillment incurred rider & packaging costs upon delivery; confirm whether `delivery_fee` revenue is retained on refunded orders.
  3. **Zero-order store-nights date window:** `delivered_orders` since launch spans `2026-09-28` through `2026-11-22` (`56` nights = `8` weeks). Confirm night-store count uses those exact `56` nights (not `2026-11-23`, which only has `+6h` delayed refund timestamps from `2026-11-22` orders).
  4. **Day store cost:** `cost_sheet.json` specifies fixed store cost **only** for night (`2300.0` for `00:00–04:00 IST`), with no day store cost provided. Confirm day store fixed cost = `₹0`.

---

### 10. Experiment Treatment and Control (Q12)
- **Documented Basis (`questions.md` Q12 & `README.md`):**
  - *"Experiment: how many night orders per assigned user did the free-delivery group and the control group place since launch, and what is the % lift?"*
  - Treatment group = `'free_delivery'` (`21,098` assigned customers); Control group = `'control'` (`20,902` assigned customers); `assigned_at = '2026-09-28'` for all `42,000` users.
- **Proposed SQL Definition:**
  - `LEFT JOIN` `experiment_assignment` (all `42,000` assigned users) to `delivered_orders` filtered to `is_since_launch = 1 AND is_night = 1`:
    - `night_orders_per_assigned_user = COUNT(delivered_orders.order_id) / COUNT(DISTINCT experiment_assignment.customer_id)`
    - `pct_lift = 100.0 * (treatment_rate - control_rate) / control_rate`
- **Status:** **Mostly Clear** — **[REQUIRES CONFIRMATION on 1 detail]:**
  - Confirm numerator counts **delivered** night orders (`delivered_orders`, per global rule *"delivered orders only"*) rather than `delivered + cancelled` placed attempts (`orders WHERE status <> 'REFUNDED'`), and confirm denominator includes all `42,000` assigned users (`21,098` and `20,902`) including assigned users with zero orders.

---

## Summary Checklist — Items Requiring User Confirmation Before Phase 5/6 Execution

| # | Metric(s) | Specific Question to Confirm |
|---|---|---|
| **C1** | Contribution Margin (Q6, Q7) | How should refunds adjust `Net revenue = 22% of (GMV - discount) + delivery fee`? *(A: use `net_gmv` inside `22% * (net_gmv - discount)`, B: subtract full `refund_abs_gmv` from contribution margin, or C: literal `gmv` without refund deduction?)* |
| **C2** | Net GMV (Q2) & Refund Rate (Q9) | Confirm attributing refunds (`+6h` lag) to the **parent delivered order's** `is_since_launch` and `is_night` flags (`delivered_orders`), rather than the raw refund event timestamp. |
| **C3** | On-time Delivery % (Q5) | Confirm `"within the promised minutes"` uses `delivered_minutes <= promised_minutes` (inclusive of the `33,825` exact-match orders) rather than `<`. |
| **C4** | Delivered Counts, AOV, Repeat Rate, Experiment (Q1, Q4, Q8, Q12) | Confirm that `delivered_orders` (including the `66` full-refunded and `9,939` partial-refunded deliveries) is the exact order universe across all KPIs, and that Q12 denominator is all `42,000` assigned users. |
| **C5** | Night Store Calendar (Q6, Q7) | Confirm `56` launch nights (`2026-09-28` to `2026-11-22`) × `16` `night_enabled = 1` stores = `896` store-nights (`₹2,060,800` total; `₹515,200` per city), and day store fixed cost = `₹0`. |
