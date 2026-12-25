# Zippto Night Owl — Final Read-Only Submission Readiness Audit

**Project Root:** `D:\ISHU\Zippto-Night-Owl`  
**Audit Date:** `2026-12-25`  
**Mode:** Strictly **READ-ONLY**. Zero existing files modified, renamed, moved, or deleted. This report is the **only** file created.

---

## 1. Executive Summary

- **Analytical core (M1–M4) is rock-solid:** Every single one of the 12 business questions (`Q01–Q12`), data-cleaning counts, Formula 1 contribution margins, zero-order store-night checks, and experiment ITT calculations independently recomputed from raw/cleaned CSVs and matched SQL outputs (`outputs/sql_results/01..12`) down to `₹0.01`.
- **Power BI PBIP Dashboard (M5) is visually strong and numerically accurate across all 4 pages** (confirmed visually in live screenshots + static PBIR/TMDL validation: `89/89` valid JSON, `74` measures, `0` bad field refs, `0` overlaps, white `174K` donut centre label, crisp Page 2 city/unit/break-even charts, orange/cyan Page 3 combo chart with non-overlapping labels, Page 4 `21.35%` activation card + novelty decay + stats/data-quality panels). Two minor polish items remain (Page 2 Sensitivity table scrollbar; Page 3 slicer showing `All` → `66.55%` vs. post-launch `66.58%`).
- **All mandatory documentation deliverables (M6, M7, Root `README.md`) now exist locally:**
  1. **M6 — One-Page CFO Memo (`docs/cfo_memo.md`):** **VERIFIED** (exists locally; clear decision, 3 evidence points, risks, next steps, balanced conclusion).
  2. **M7 — AI Judgment Log (`docs/ai_judgment_log.md`):** **VERIFIED** (exists locally; real `REF_ATTR` example, verification evidence, human decisions, lessons learned, interview prep).
  3. **Root `README.md`:** **VERIFIED** (exists locally and in repository).
- **Overall Submission Readiness Rating:** **`94 / 100`** *(M1–M4, M6, M7, and root `README.md` verified; M5 remains **PARTIALLY VERIFIED** until the live published Power BI dashboard link is tested and the two optional minor polish items are addressed).*

---

## 2. Requirement-Wise Scorecard (M1–M7)

| Requirement | Weight / Role | Status | Evidence Summary |
|---|---|---|---|
| **M1: Data Quality & Cleaning** | Mandatory | **VERIFIED** | `340,249` raw → `335,647` clean (`3,702` dups removed + `900` unique test orders from `917` raw test rows quarantined). `13 → 4` city names, `102,224` raw UTC rows converted to IST, `10,005` refunds linked via `parent_order_id`. |
| **M2: Unit Economics (Formula 1)** | Mandatory | **VERIFIED** | `22%` GM on `(net_gmv − discount) + delivery_fee − rider_cost − ₹7/ord pkg − ₹2,300/store-night`. `896` store-nights checked (`0` zero-order store-nights globally). Night CM = `-₹714,893.05` (`-₹24.36/ord`); Day CM = `+₹13,699,481.55` (`+₹94.88/ord`). |
| **M3: All 12 Business Questions (SQL)** | Mandatory | **VERIFIED** | All 12 SQL scripts (`sql/analysis/01..12`) and CSV outputs (`outputs/sql_results/01..12`) match independent Python CSV recomputation exactly. |
| **M4: Experiment Analysis (ITT)** | Mandatory | **VERIFIED** | `42,000` assigned users, SRM `p = 0.3389`, city balance `p = 0.4925`, pre-launch `p = 0.8270`, ITT lift `+14.86%` (`p = 1.64×10⁻¹⁰`), activation `21.53%` vs `21.18%` (`p = 0.3773`, NOT sig.), var CM diff `-₹12.73/user`, novelty decay `W9 +36.57% → W16 -0.03%`. |
| **M5: Power BI Dashboard (4 Pages)** | Mandatory | **PARTIALLY VERIFIED** | All 4 pages visually confirmed in live Desktop screenshots (`89/89` JSON valid, `74` measures, `0` bad refs). Minor: P2 Sensitivity table horizontal scrollbar; P3 slicer saved as `All` (`66.55%`) instead of post-launch (`66.58%`); Power BI Service publish link not verifiable locally. |
| **M6: One-Page CFO Memo** | Mandatory | **VERIFIED** | Exists locally at `docs/cfo_memo.md` with clear decision, 3 evidence points, profitability & experiment conclusions, risks, proposed next steps, and final CFO conclusion. |
| **M7: AI Judgment Documentation** | Mandatory | **VERIFIED** | Exists locally at `docs/ai_judgment_log.md` documenting AI usage, independent verification, real `REF_ATTR` mistake in `scripts/validate_mysql.py`, analyst-owned decisions, lessons learned, and reviewer Q&A. |

---

## 3. Part 1: Data Quality Audit — M1

| Issue | Rows Affected | Cleaning Method | Before Count | After Count | Verification Status |
|---|---|---|---|---|---|
| Total order rows | `4,602` excluded | Dedup (`3,702`) + test quarantine (`900` unique) | `340,249` | `335,647` | **VERIFIED** |
| Duplicate order rows | `3,702` | Saved to `data/audit/duplicate_rows_removed.csv` | `3,702` | `0` | **VERIFIED** |
| Test orders (`is_test=True`) | `917` raw (`900` unique; `17` overlap with dups) | Saved to `data/audit/test_orders_quarantine.csv` | `917` | `0` | **VERIFIED** |
| City spelling variants | `13` raw → `4` canonical | Standardized to `Bengaluru`, `Gurugram`, `Hyderabad`, `Mumbai` | `13` variants | `4` cities | **VERIFIED** |
| Mixed UTC / IST timestamps | `102,224` raw (`100,118` post-dedup) | Converted trailing `Z` (`legacy_pos`) UTC → IST (`Asia/Kolkata`); kept `is_utc_raw` flag | `102,224` UTC | `0` UTC | **VERIFIED** |
| Midnight classification | All `335,647` clean rows | `00:00–03:59 IST` = Night (`is_night=True`) | N/A | Consistent | **VERIFIED** |
| Refunds (negative GMV) | `10,005` clean (`123` dups removed) | Linked 1:1 via `parent_order_id` (parent IST timestamp, avoids `+6h` lag) | `10,128` (`-₹3,414,789.14`) | `10,005` (`-₹3,374,553.45`) | **VERIFIED** |
| Delivered / Cancelled split | `316,981` del / `8,661` can | Split into `orders_delivered.csv`, `orders_refunded.csv`, `orders_cancelled.csv` | `321,328` / `8,793` | `316,981` / `8,661` | **VERIFIED** |

**Exact raw city spellings verified (`13` → `4`):**
- `Bengaluru`: `Bengaluru` (`79,357`), `bengaluru ` (`11,413`), `Bangalore` (`11,368`), `BLR` (`11,295`)
- `Mumbai`: `Mumbai` (`72,017`), `Bombay` (`15,395`), `mumbai` (`15,304`)
- `Gurugram`: `Gurugram` (`42,116`), `Gurgaon` (`9,041`), `gurugram` (`8,929`)
- `Hyderabad`: `Hyderabad` (`41,660`), `hyderabad ` (`8,884`), `Hyd` (`8,868`)

*Note on arithmetic reconciliation:* `340,249 − 3,702 − 917 = 335,630` only appears `17` lower because **`17` raw test rows were also duplicates** (`900` unique test `order_id`s). `340,249 − 3,702 − 900 = 335,647` reconciles **exact**.

---

## 4. Part 2: Unit Economics Audit — M2

- **Formula 1 (approved primary):** `Net Revenue = 0.22 × (Net GMV − Discount) + Delivery Fee`; `CM = Net Revenue − Rider Cost − ₹7 × Orders − ₹2,300 × Store-Nights`.
- **Post-launch Night (`29,343` orders, `896/896` active store-nights, `0` zero-order store-nights):**
  - Gross GMV: `₹13,940,154.26` | Refunds: `-₹378,998.28` | Net GMV: `₹13,561,155.98`
  - Net Revenue: **`₹3,253,201.95`**
  - Rider Cost: **`₹1,701,894.00`** (`₹58.00/ord`) | Packaging: **`₹205,401.00`** (`₹7.00/ord`) | Fixed Store Cost: **`₹2,060,800.00`**
  - Variable CM (pre-store): **`+₹1,345,906.95`** (**`+₹45.87/ord`**)
  - Total CM (incl. fixed store): **`-₹714,893.05`** (**`-₹24.36/ord`**) → **NOT profitable at current volume.**
  - Fixed-cost break-even: `₹2,060,800 / ₹45.8681 = 44,929` night orders (**`+53.1%`** above `29,343` actual).
- **Post-launch Day (`144,383` orders, `₹0` fixed night-store cost):**
  - Total CM: **`+₹13,699,481.55`** (**`+₹94.88/ord`**) → **Strongly profitable.**
- **City-level Night CM (all `224` store-nights each):**
  - **Hyderabad:** `5,061` ord | `-₹276,700.42` | **`-₹54.67/ord`** *(worst per-order)*
  - **Gurugram:** `5,239` ord | **`-₹280,221.90`** *(worst total)* | `-₹53.49/ord`
  - **Mumbai:** `8,973` ord | `-₹110,717.87` | `-₹12.34/ord`
  - **Bengaluru:** `10,070` ord | `-₹47,252.86` | `-₹4.69/ord`

---

## 5. Part 3: All 12 Business Questions — M3

| Q | Business Definition | SQL File | SQL / Verified Output | Independent Python | Diff | Status |
|---|---|---|---|---|---|---|
| **Q1** | Delivered orders (all 16 wks) | `01_delivered_orders_count.sql` | `316,981` | `316,981` | `0` | **VERIFIED** |
| **Q2** | Net GMV by city (post-launch, ranked) | `02_net_gmv_by_city.sql` | BLR `32.12M`, MUM `29.16M`, GGN `17.02M`, HYD `16.82M` | `32,123,771.74` / `29,164,027.49` / `17,017,372.66` / `16,815,852.52` | `0.00` | **VERIFIED** |
| **Q3** | Night order share (post-launch) | `03_delivered_orders_by_hour_band.sql` | `29,343` (`16.89%`) | `29,343` (`16.89%`) | `0` | **VERIFIED** |
| **Q4** | Gross AOV Night vs Day (post-launch) | `04_aov_night_vs_day.sql` | `₹475.08` vs `₹575.30` | `₹475.08` vs `₹575.30` | `0.00` | **VERIFIED** |
| **Q5** | On-time % Night vs Day (post-launch) | `05_on_time_delivery_night_vs_day.sql` | `80.31%` vs `66.58%` | `80.31%` vs `66.58%` | `0.00` | **VERIFIED** |
| **Q6** | CM/order Night vs Day (post-launch) | `06_contribution_margin_night_vs_day.sql` | `-₹24.36` vs `+₹94.88` | `-₹24.36` vs `+₹94.88` | `0.00` | **VERIFIED** |
| **Q7** | Worst Night CM/order city | `07_city_night_contribution_margin.sql` | Hyderabad (`-₹54.67/ord`) | Hyderabad (`-₹54.67/ord`) | `0.00` | **VERIFIED** |
| **Q8** | Night repeat rate (post-launch) | `08_night_customer_repeat_rate.sql` | `85.72%` (`7,687/8,968`) | `85.72%` (`7,687/8,968`) | `0.00` | **VERIFIED** |
| **Q9** | Refund rate Night vs Day (post-launch) | `09_refund_rate_night_vs_day.sql` | GMV `2.72%` vs `1.81%` (`4.62%` vs `2.99%` ord) | `2.72%` vs `1.81%` (`4.62%` vs `2.99%` ord) | `0.00` | **VERIFIED** |
| **Q10** | Duplicate order rows removed | `10_duplicate_rows_removed.sql` | `3,702` | `3,702` | `0` | **VERIFIED** |
| **Q11** | Raw rows with UTC timestamps | `11_raw_utc_timestamp_rows.sql` | `102,224` | `102,224` | `0` | **VERIFIED** |
| **Q12** | Exp night orders/assigned user & lift | `12_night_orders_per_assigned_user_experiment.sql` | `0.7467` vs `0.6501` (`+14.86%`) | `0.746706` vs `0.650129` (`+14.8550%`) | `0.00` | **VERIFIED** |

---

## 6. Part 4: Experiment Analysis Audit — M4

- **Randomization:** `21,098` `free_delivery` vs. `20,902` `control` (`42,000` assigned users, all zero-order users retained in denominator). SRM `p = 0.3389`, city χ² `p = 0.4925`, pre-launch order balance (`71,893` vs `71,362`, `p = 0.8270`) — **balanced**.
- **Primary ITT outcome:** `+0.0966` ord/user (`+14.86%` lift, Welch `t = 6.3914`, `p = 1.64×10⁻¹⁰`, 95% abs CI `[+0.0670, +0.1262]`, rel CI `[+10.09%, +19.83%]`).
- **Activation (1+ night order):** `21.53%` (`4,542/21,098`) vs `21.18%` (`4,426/20,902`) (`+0.35 pp`, `z = 0.8829`, `p = 0.3773`, **NOT significant**). Pooled = **`21.35%`** (`8,968/42,000`). Lift comes from **order frequency** (`3.47` vs `3.07` orders/active buyer), **not** session conversion.
- **Gross AOV:** `₹475.54` (`free_delivery`) vs `₹474.54` (`control`) — virtually identical.
- **Variable CM impact:** `₹25.71` vs `₹38.44`/assigned user (`-₹12.73/user`, exact arm impact **`-₹268,664.30`**; PBI 4-dp Currency rounding = `-₹268,664.04`, `₹0.26` delta). Free-delivery variable-CM break-even lift = **`+71.75%`** (distinct from Page 2's **`+53.1%`** fixed-cost break-even gap).
- **Weekly novelty decay (independently verified):**
  `W9: +36.57% → W10: +27.19% → W11: +12.05% → W12: +14.42% → W13: +10.19% → W14: +12.51% → W15: +7.47% → W16: -0.03%`.
- **Commercial conclusion:** **Statistically significant but commercially value-destructive** — blanket free delivery should **NOT** be scaled. Recommend MOV-gated or first-night-only offers while optimizing fixed night-store hours in Hyderabad and Gurugram.

---

## 7. Part 5: Power BI Dashboard Audit — M5

Reviewed against **both** static PBIR/TMDL validation and the **4 live Desktop screenshots** uploaded (`2026-12-25 20:39`):

- **Page 1 — Executive Overview:** **PASS (Excellent).** All 7 KPIs (`TOTAL ORDERS`, `NIGHT ORDERS`, `DAY ORDERS`, `NIGHT ORDER SHARE`, `NET GMV`, `NIGHT GROSS AOV`, `NIGHT CM / ORDER`), white `174K` donut centre label, `29K (16.89%)` / `144K (83.11%)`, hourly area chart, city bars, and insight banner are clean and accurate.
- **Page 2 — Unit Economics & City Profitability:** **PASS (1 minor polish item).** `Since Launch (Wk 9-16)` default active; all 6 KPIs exact (`₹3.25M`, `-₹714.89K`, `-₹24.36`, `₹94.88`, `₹58.00`, `₹2.06M`). Waterfall (`₹13.7M / -₹0.7M / ₹13.0M`), City CM (`-₹280.2K` to `-₹47.3K`), Revenue vs Cost, Cost Breakdown, Unit Economics, and Break-Even charts are all crisp with zero label overlap. **Minor issue:** `Sensitivity Scenarios (Non-Primary)` shows a horizontal scrollbar at the bottom (`490px` width slightly too tight).
- **Page 3 — Operations & Customer Retention:** **PASS (1 minor slicer default mismatch).** Orange/cyan `Actual vs. Promised Delivery Minutes` combo chart renders cleanly (`9.12` / `10.00` Day, `12.51` / `15.00` Night, zero overlap). **Minor issue:** Screenshot shows `LAUNCH PERIOD = All` (giving `DAY ON-TIME % = 66.55%`, all 16 weeks) while the bottom insight banner cites post-launch `66.58%`. *(Check default slicer selection when saving.)*
- **Page 4 — Experiment & Data Quality:** **PASS (Excellent).** All 6 KPIs (`0.7467`, `0.6501`, `+14.85%`, `21.35%`, `-₹12.73`, `-₹2,68,664.04`), novelty decay chart, ITT table, Python-verified stats panel (incl. `W9–W16` decay & `₹0.26` rounding note), data quality panel, and CFO banner are clear and readable.
- **Needs manual check:** Slicer cross-filtering live behavior in Power BI Service & published web link (not verifiable offline).

---

## 8. Parts 6–8: M6, M7 & GitHub Readiness

- **M6 (One-Page CFO Memo):** **VERIFIED.** Exists locally at `docs/cfo_memo.md` (concise one-page structure, verified figures, clear distinction between actual results, experiment findings, and recommendations).
- **M7 (AI Judgment Log):** **VERIFIED.** Exists locally at `docs/ai_judgment_log.md` (grounded in `docs/refund_linkage_diagnostics.md`, `scripts/validate_mysql.py`, `docs/analysis/tmdl_validation_report.md`, and audit outputs; clearly notes optional candidates requiring analyst confirmation).
- **Root `README.md`:** **VERIFIED.** Exists locally at `README.md` (and in the GitHub repository per user update).
- **GitHub Hygiene:** `.gitignore` properly excludes `.env`, `backups/`, `__pycache__/`, `cache.abf`, `.pbix`, duplicate `TMDLScripts/`, and the two `>50 MB` cleaned CSVs (`orders_delivered.csv`, `orders_cleaned_all.csv`). `git diff --cached --check` passed (`0` warnings). Largest tracked file: `data/raw/orders.csv` (`35.21 MB`).
- **Python Notebooks:** No `.ipynb` notebooks exist (scripts live in `scripts/` and `src/`). Document the Python scripts clearly in `README.md`.

---

## 9. Remaining Issues Before Final Submission

1. **Test live published Power BI dashboard link (M5):** Live publication status and public link accessibility **cannot be verified offline** and must be tested manually before submitting.
2. **Confirm M7 primary AI mistake choice:** Review `docs/ai_judgment_log.md` and confirm whether to present `REF_ATTR` (`scripts/validate_mysql.py`) or one of the additional candidates during the walkthrough.
3. **Commit & push new files:** Ensure `docs/cfo_memo.md`, `docs/ai_judgment_log.md`, `README.md`, and this updated audit report are committed and pushed to GitHub.

## 10. Optional Improvements

1. On **Page 2**, widen `Sensitivity Scenarios` by ~`10–15px` (or shrink font by `0.5pt`) to remove the horizontal scrollbar.
2. On **Page 3**, set `LAUNCH PERIOD` slicer to `Since Launch (Wk 9-16)` and save so `DAY ON-TIME %` reads **`66.58%`** matching the bottom insight banner.
3. Export PDF/PNG screenshots of all 4 pages into `docs/screenshots/` and embed them in root `README.md`.
4. Note `[Night Store Fixed Cost]` edge case in technical docs (`0` impact on current data since all `896` store-nights have orders).

---

## 11. Concise Manual Action Checklist

1. Publish/export your Power BI dashboard link or PDF and **test that the public link opens cleanly** (if required by the submission portal).
2. Review **`docs/cfo_memo.md`**, **`docs/ai_judgment_log.md`**, and root **`README.md`** one last time before walkthrough.
3. Optionally widen **Page 2 Sensitivity table** slightly (remove scrollbar) and set **Page 3 `LAUNCH PERIOD` slicer** to `Since Launch (Wk 9-16)` before saving.
4. Commit and push any newly added/updated files to GitHub and verify the repository is public with no secrets (`.env` stays local).
