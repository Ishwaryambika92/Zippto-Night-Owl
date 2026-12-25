# Zippto Night Owl — Complete Read-Only Project Audit Report

> **Audit Mode:** Strictly read-only. **Zero** modifications made to DAX measures, SQL files, MySQL tables, source CSVs, or dashboard pages.
> **Project Path:** `D:\ISHU\Zippto-Night-Owl`

---

## Executive Verdict

- **Data, SQL & Business Logic (`M1–M5`):** **PASS — 100% Complete & Mathematically Reconciled.** All **12** business questions have matching SQL scripts, CSV outputs, and independent Python verification with `0.00` discrepancy.
- **Power BI Dashboard (`M6`):** **2 Concrete Issues Found** (1 broken card binding caused by a measure rename in `DimMeasures.tmdl`, plus 1 missing `Gross GMV` card on Page 1) and **2 Minor Display/Rounding Notes** (Documented below).
- **Major Strategic Finding:** Independent weekly analysis confirms a **severe novelty effect** — free-delivery lift decays from **`+36.57%` in Week 9** down to **`-0.03%` in Week 16**, reinforcing the recommendation **not** to scale blanket free night delivery.

---

## 1. Power BI Audit (4 Pages, 65 Visuals, 74 Measures)
- **JSON Validity:** `0` parse errors across all PBIR JSON files.
- **Overlaps / Duplicate IDs / Invalid `visualType`:** `0` / `0` / `0`.
- **Pages:** `Executive Overview` (`17`), `Unit Economics & City Profitability` (`17`), `Operations & Customer Retention` (`16`), `Experiment & Data Quality` (`15`).
- **Issues Found:**
  1. **FAIL — `p4_kpi_activ_rt00001` (Page 4 blank card):** In `DimMeasures.tmdl` line 432, the measure was renamed to **`OVERALL ACTIVATION (1+)`**, while `p4_kpi_activ_rt00001/visual.json` still references **`Exp Activation Rate % (1+)`**.
  2. **FAIL — Page 1 missing `Gross GMV` card:** `p1_kpi_gross_gmv0001` is absent from the current Page 1 (backup version was bound to `Net GMV` and overlapped adjacent cards).
  3. **WARN — Page 3 `DAY ON-TIME %` (`66.55%` vs `66.58%`):** Visual lacks `is_since_launch = 1` filter, so it displays all 16 weeks (`66.55%`) when the `LAUNCH PERIOD` slicer is unfiltered; selecting `Since Launch (Wk 9-16)` gives exact SQL Q5 **`66.58%`**.
  4. **WARN — Page 4 Currency/Display rounding:** Adjusted arm impact shows `-₹268,664.04` vs exact `-₹268,664.30` (`₹0.26` 4-dp Currency rounding); relative lift shows `+14.85%` vs `+14.86%` (unrounded `14.8550%`).

---

## 2. SQL Questions (`Q1–Q12`)
All **12 / 12** SQL scripts and CSV outputs are present and verified. Full details in [sql_question_completion_matrix.csv](file:///D:/ISHU/Zippto-Night-Owl/outputs/project_audit/sql_question_completion_matrix.csv).

---

## 3. Data Quality Audit
- `340,249` raw rows → `3,702` duplicates removed (`0` dup `order_id`s left) → `900` unique test rows quarantined → `335,647` clean events (`316,981` delivered, `10,005` refunded linked 1:1 to parent order IST timestamp, `8,661` cancelled excluded).
- `13` raw city spellings standardized cleanly to `4` cities (`Bengaluru`, `Mumbai`, `Gurugram`, `Hyderabad`).
- `102,224` raw UTC timestamps (`30.04%`, all `legacy_pos`) normalized to IST.
- Full details in [data_quality_validation_report.csv](file:///D:/ISHU/Zippto-Night-Owl/outputs/project_audit/data_quality_validation_report.csv).

---

## 4. Unit Economics Audit
- Cost parameters verified in `cost_sheet.json` and `business_costs.tmdl`: **`22%`** gross margin, **`₹7.00`** packaging/order, **`₹2,300.00`** per store-night.
- `cost_rider_by_hour.csv` verified: `24` hours (`₹58.00` night hours `0–3`; `₹34.00` / `₹42.00` day hours `4–23`).
- `FactStoreNights` preserves the full `16 × 56 = 896` store-night grid (**`₹2,060,800.00`** total; `0` zero-order store-nights occurred globally, structurally protected for any future zero-order store-night).
- Formula 1 CM reconciled (`Night: -₹714,893.05 / -₹24.36/ord`, `Day: +₹13,699,481.55 / +₹94.88/ord`, city sum delta = `0.00`).

---

## 5. Experiment Audit & Novelty Decay
See [experiment_validation_report.md](file:///D:/ISHU/Zippto-Night-Owl/outputs/project_audit/experiment_validation_report.md) for full statistical tables and the **Week 9 (`+36.57%`) → Week 16 (`-0.03%`)** novelty decay table.

---

## 6. Deliverables Generated
1. [project_audit_report.md](file:///D:/ISHU/Zippto-Night-Owl/outputs/project_audit/project_audit_report.md)
2. [sql_question_completion_matrix.csv](file:///D:/ISHU/Zippto-Night-Owl/outputs/project_audit/sql_question_completion_matrix.csv)
3. [kpi_validation_report.csv](file:///D:/ISHU/Zippto-Night-Owl/outputs/project_audit/kpi_validation_report.csv)
4. [data_quality_validation_report.csv](file:///D:/ISHU/Zippto-Night-Owl/outputs/project_audit/data_quality_validation_report.csv)
5. [experiment_validation_report.md](file:///D:/ISHU/Zippto-Night-Owl/outputs/project_audit/experiment_validation_report.md)
6. [requirement_gap_analysis.csv](file:///D:/ISHU/Zippto-Night-Owl/outputs/project_audit/requirement_gap_analysis.csv)

---

## Recommended Next Actions (Waiting for Your Approval)
1. **Fix `p4_kpi_activ_rt00001/visual.json`** to reference the renamed measure **`OVERALL ACTIVATION (1+)`** (1-line fix — immediately restores the blank white card on Page 4!).
2. *(Optional)* Add the **Week 9 (`+36.57%`) → Week 16 (`-0.03%`) novelty decay** finding to Page 4's statistical evidence panel.
3. *(Optional)* Restore/reflow the `Gross GMV` KPI card on Page 1.
