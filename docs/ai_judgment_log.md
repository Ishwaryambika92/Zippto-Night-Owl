# Zippto Night Owl — M7 AI Judgment Log

**Project:** Zippto Night Owl  
**Folder:** `D:\ISHU\Zippto-Night-Owl`  
**Date:** December 25, 2026  
**Purpose:** Document how AI assisted this project, how outputs were independently verified, where an error occurred and was caught, and which decisions remained human-owned.

---

## 1. Where AI Helped *(Confirmed Project Evidence)*

Based on project scripts, SQL outputs, TMDL files, and documentation in this repository, AI assistance supported the following technical and documentation tasks:

| Area | What AI Suggested / Generated | How It Was Used |
|---|---|---|
| **Data Cleaning & Validation Pipeline** | Modular Python cleaning/audit code (`src/cleaning/`, `scripts/run_cleaning.py`, `scripts/validate_mysql.py`) for deduplication, city standardization, UTC→IST conversion, test quarantine, and refund linkage. | Executed against `data/raw/` to generate `data/cleaned/` and `data/audit/` artifacts and validate MySQL tables. |
| **SQL Analysis (`Q01–Q12`)** | Structured analytical SQL queries in `sql/analysis/01..12_*.sql` with corresponding output documentation in `docs/analysis/q01..q12_*.md`. | Run against `zippto_night_owl` to produce `outputs/sql_results/01..12_*.csv`. |
| **Contribution Margin & Experiment Analysis** | Formula documentation (`docs/analysis/contribution_margin_accounting.md`, `metric_definitions.md`), statistical checks (Welch *t*-test, two-prop *z*-test, SRM, weekly novelty decay), and break-even math. | Cross-checked against cleaned CSVs and reflected in Page 2 & Page 4 analytics. |
| **Power BI TMDL & PBIR Dashboard** | Bulk TMDL measure scripts (`scripts/power_bi/add_missing_measures*.tmdl`, `waves/wave_01..07.tmdl`), PBIR report JSON pages (`Zippto_Night_Owl_Dashboard.Report/`), and Dark Neon theme formatting. | Applied to existing `DimMeasures` (`74` measures total) and opened/reviewed visually inside Power BI Desktop. |
| **Technical Debugging & Audit Reports** | Diagnostics (`docs/refund_linkage_diagnostics.md`, `docs/analysis/tmdl_validation_report.md`, `outputs/project_audit/`), PBIP compatibility fix (`1600 → 1606`), and `docs/cfo_memo.md`. | Used to resolve parser/schema errors and check submission readiness before GitHub push. |

*(Only tasks evidenced by repository files are listed. Final Power BI Desktop rendering checks, MySQL execution, and approval gates were performed manually by the analyst.)*

---

## 2. How AI Outputs Were Verified

No AI output was accepted solely from text summaries. Project verification relied on the following checks:

1. **Before/After Data-Quality Reconciliation (`data/audit/before_after_report.csv`):**
   - Verified `340,249` raw rows − `3,702` duplicate rows − `900` unique test orders (`917` raw test rows; `17` overlapped with duplicates) = **`335,647`** clean rows (`316,981` delivered + `10,005` refunded + `8,661` cancelled).
   - Confirmed `13` raw city spellings mapped cleanly to `4` canonical cities, `102,224` raw UTC rows converted to IST, and `0` unparseable timestamps.
2. **Independent Python Recomputation vs. SQL Outputs (`outputs/sql_results/01..12`):**
   - Recomputed all 12 business questions directly from `data/cleaned/orders_delivered.csv`, `orders_refunded.csv` (joined on `parent_order_id`), `cost_rider_by_hour.csv`, and `experiment_assignment.csv`.
   - Matched SQL exactly on core figures: `316,981` delivered orders, Night CM `-₹714,893.05` (`-₹24.36/order`), Day CM `+₹13,699,481.55` (`+₹94.88/order`), Night repeat rate `85.72%`, Night On-Time `80.31%` vs. Day `66.58%`, ITT lift `+14.86%` (`p = 1.64e-10`), and weekly lift decay (`W9 +36.57% → W16 -0.03%`).
3. **Power BI Static + Live Desktop Reconciliation:**
   - Static checks validated `89/89` PBIR JSON files (`0` errors), `14` tables, `74` measures, `0` bad field references, and `0` overlaps.
   - Live Power BI Desktop inspection caught real visual issues that static JSON checks missed (e.g., overlapping data labels on Page 3 combo chart, dark donut centre label `174K`, horizontal scrollbar on Page 2 Sensitivity table, Page 1 vs. Page 2 Day CM time-scope difference `₹27M` vs `₹13.7M`).
4. **Statistical & Business-Definition Review:**
   - Checked that all `42,000` assigned experiment users (including zero-order users) stayed in the ITT denominator.
   - Distinguished activation (`p = 0.3773`, not significant) from order frequency (`p = 1.64e-10`, significant).
   - Reconciled the two different break-even metrics (`+53.1%` fixed night-store break-even gap vs. `+71.75%` free-delivery variable-CM lift).

---

## 3. One Actual AI Mistake *(Documented in Project Files)*

> **Status:** Directly evidenced in [`docs/refund_linkage_diagnostics.md`](refund_linkage_diagnostics.md) and [`scripts/validate_mysql.py`](../scripts/validate_mysql.py). *(Analyst note: please confirm whether you want to present this example or one of the additional candidates below during your reviewer walkthrough.)*

### Primary Example — Wrong Sign Check in `REF_ATTR` Validation Query (`scripts/validate_mysql.py`)
- **What was suggested / generated:** The MySQL validation check `REF_ATTR` (lines `140–152` of `scripts/validate_mysql.py`) tested refund amount consistency using:
  `SUM(ABS(r.gmv + d.refund_gmv) > 0.001)`
- **Why it was wrong:** Both `refunds.gmv` (`r.gmv`) and `delivered_orders.refund_gmv` (`d.refund_gmv`) store **negative** refund values (e.g., `-213.43`). Adding two negative numbers produced `2 × r.gmv` (`-426.86`), flagging all **`10,005`** valid joined refund pairs as mismatches even though the underlying data was correct.
- **How it was detected:** Running `validate_mysql.py` reported `10,005` `REF_ATTR` mismatches—100% of all refund rows—which triggered a read-only forensic diagnostic (`docs/refund_linkage_diagnostics.md`).
- **Evidence that exposed the mistake:** Field-by-field SQL diagnostics showed `0` mismatches on `customer_id`, `store_id`, `city`, `is_refunded`, `r.gmv <> d.refund_gmv`, and `ABS(r.gmv + d.refund_abs_gmv) > 0.001`.
- **How it was corrected:** The bug was isolated to the validator logic (`r.gmv + d.refund_gmv` should compare equality `r.gmv <> d.refund_gmv` or add `r.gmv + d.refund_abs_gmv`), confirming the MySQL database itself required no data edits.
- **Lesson learned:** A validation failure can be caused by a faulty test expression itself—always inspect actual column sign conventions and row-level evidence before modifying data.

### Additional Verified Candidates *(Requiring Analyst Confirmation Before Use)*
1. **TMDL Parser / Indentation Error (`docs/analysis/tmdl_validation_report.md`):** Initial `add_missing_measures.tmdl` contained leading `//` comments and mixed tab+space indentation; later drafts also hit `missing INDENT at 'ref'` in Power BI Desktop TMDL View until re-indented (`createOrReplace` → 1 tab `ref table` → 2 tabs `measure` → 3 tabs properties).
2. **Donut Centre Label Property (`p1_ch_night_day_0001/visual.json`):** Assumed `centerValue.color` / `centerValue.fontColor` would persist in PBIR JSON, but Power BI Desktop stripped both keys on save, requiring direct formatting inside the Desktop UI.

---

## 4. Human Judgment and Responsibility

The following decisions were explicitly reviewed and approved by the analyst rather than delegated blindly to AI:

- **Cleaning & Audit Rules:** Approving non-destructive cleaning (`data/raw/` untouched), deduplicating `3,702` rows, quarantining `900` unique test orders, and linking refunds to parent delivered timestamps (`+6h` lag fix).
- **Business Definitions:** Fixing the night delivery window as **`00:00–03:59 IST`** (with `04:00–23:59 IST` as day) and excluding cancelled orders while retaining refunded orders in delivered-order counts.
- **Contribution Margin Methodology:** Adopting **Formula 1** as the primary accounting method and keeping **Formula 1b** and **Formula 2** strictly as sensitivity checks, plus allocating `₹2,300` per store-night across all `896` store-nights.
- **Experiment Interpretation:** Retaining all `42,000` assigned users in the ITT denominator and distinguishing statistically significant order-frequency lift (`+14.86%`, `p = 1.64e-10`) from non-significant activation (`p = 0.3773`) and fading novelty lift (`W9 +36.57% → W16 -0.03%`).
- **Final CFO Recommendation:** Concluding that increased order frequency did **not** justify a `-₹268,664` variable CM loss and recommending against blanket free midnight delivery in [`docs/cfo_memo.md`](cfo_memo.md).
- **Project Governance & Safety:** Keeping `.env` out of Git, preserving backups before edits, and manually checking live Power BI Desktop rendering before final sign-off.

---

## 5. Lessons Learned

1. **AI speeds up execution, not correctness:** AI generated useful SQL, Python, TMDL, and report scaffolding quickly, but subtle bugs (sign errors, TMDL indentation, PBIR key names) still occurred.
2. **Business definitions come before code:** Small definition differences—such as 16-week vs. 8-week post-launch scope, or Gross vs. Net AOV—change headline KPIs without any syntax error.
3. **Independent verification is non-negotiable:** Recomputing `Q01–Q12` directly from cleaned CSVs and inspecting live Power BI Desktop screenshots caught issues that documentation checks alone never would.
4. **Statistical significance ≠ commercial value:** A `+14.86%` lift with `p = 1.64e-10` still lost roughly `₹268,664` in variable contribution margin and faded to `-0.03%` by Week 16.
5. **The analyst owns the final decision:** AI can draft options and memo text, but the analyst is accountable for accuracy, trade-offs, and the final CFO recommendation.

---

## 6. Reviewer Interview Preparation

1. **Where exactly did you use AI?**  
   I used AI to assist with modular Python cleaning/validation code, drafting SQL queries for Q01–Q12, generating Power BI TMDL measure scripts and PBIR formatting, debugging parser/schema errors, and structuring documentation like the CFO memo and audit reports.

2. **How did you verify AI-generated SQL or Python code?**  
   I verified outputs against raw and cleaned CSVs independently in Python, reconciled all 12 SQL result CSVs (`outputs/sql_results/01..12`), checked MySQL integrity with `validate_mysql.py`, validated `89/89` PBIR JSON files and `74` DAX measures, and visually inspected all 4 pages in Power BI Desktop.

3. **Tell me one mistake AI made in your project.**  
   In `scripts/validate_mysql.py` (`REF_ATTR`), the check added `r.gmv + d.refund_gmv`, assuming one was positive and one was negative. Both columns were negative, so all `10,005` valid refund pairs showed up as false mismatches. Running field-by-field SQL diagnostics proved `0` actual mismatches on customer, store, city, flag, or exact refund amount (`r.gmv <> d.refund_gmv`).

4. **Why didn't you blindly trust AI-generated results?**  
   Because errors in sign conventions, reporting periods (`16 wks` vs. `8 wks post-launch`), or visual formatting (`centerValue` stripped by Power BI Desktop, overlapping chart labels) don't always throw loud crashes—they silently mislead stakeholders unless verified against source data and live visuals.

5. **Which important decision did you make yourself?**  
   I decided **not** to recommend scaling blanket free midnight delivery. Even though the experiment showed a statistically significant `+14.86%` lift (`p = 1.64e-10`), I prioritized contribution margin (`-₹268,664` variable CM impact, `-₹714,893.05` total night CM) and novelty decay (`+36.57%` in W9 to `-0.03%` in W16) over headline order volume.
