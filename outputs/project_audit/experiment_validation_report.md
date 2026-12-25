# Zippto Night Owl — Experiment Validation Report (Read-Only Audit)

## 1. Assignment & ITT Denominator Verification
- **Total assigned users:** **`42,000`** (`free_delivery`: **`21,098`**, `control`: **`20,902`**)
- **Zero-order users preserved in denominator:** `16,556` (`free_delivery`) + `16,476` (`control`) = **`33,032`**
- **Active night buyers (1+ night order post-launch):** `4,542` (`free_delivery`) + `4,426` (`control`) = **`8,968`** *(matches Q8 exactly)*
- **Post-launch night delivered orders:** `15,754` (`free_delivery`) + `13,589` (`control`) = **`29,343`** *(matches Q3–Q9 exactly)*
- **Delivery-fee compliance:** `100%` (`₹0` in `free_delivery` vs. `₹25` in `control`)
- **Randomization balance:** SRM `p = 0.3389` · City `χ² p = 0.4925` · Pre-launch orders `p = 0.8270`

## 2. Primary KPIs & Statistical Tests
| Metric | `free_delivery` | `control` | Diff / Lift | 95% CI | Test / p-value | Verdict |
|---|---:|---:|---:|---|---|---|
| **Night Orders / Assigned User (ITT)** | `0.7467` | `0.6501` | `+0.0966` (`+14.86%`) | Abs `[+0.0670, +0.1262]` · Rel `[+10.09%, +19.83%]` | Welch `t = 6.3914`, `p = 1.64e-10` | **Significant (Frequency)** |
| **Activation Rate % (1+ Night Order)** | `21.53%` | `21.18%` | `+0.35 pp` | — | Two-prop `z = 0.8829`, `p = 0.3773` | **NOT Significant** |
| **Gross AOV (Night Post-Launch)** | `₹475.54` | `₹474.54` | `+₹1.00` | — | Verified reference | Virtually identical |
| **Variable CM / Assigned User (Pre-Store)** | `₹25.71` | `₹38.44` | **`-₹12.73`** (`-33.13%`) | — | Adjusted impact **`-₹268,664.30`** | **Margin-Dilutive** |
| **Break-Even Order Lift** | — | — | **`+71.75%`** needed | — | vs. `+14.86%` actual | **Nearly 5× short** |

## 3. MAJOR NEW AUDIT FINDING — Severe Novelty Effect (Weeks 9 → 16)
Independently computed from `data/cleaned/orders_delivered.csv` × `data/raw/experiment_assignment.csv` (using constant assigned-user denominators `21,098` and `20,902`):

| Week | Treatment Orders | Treat Ord/User | Control Orders | Ctrl Ord/User | **Relative Lift %** |
|---|---:|---:|---:|---:|---:|
| **Week 9** *(Launch)* | `2,287` | `0.1084` | `1,659` | `0.0794` | **`+36.57%`** |
| **Week 10** | `2,117` | `0.1003` | `1,649` | `0.0789` | **`+27.19%`** |
| **Week 11** | `2,012` | `0.0954` | `1,779` | `0.0851` | `+12.05%` |
| **Week 12** | `1,908` | `0.0904` | `1,652` | `0.0790` | `+14.42%` |
| **Week 13** | `1,863` | `0.0883` | `1,675` | `0.0801` | `+10.19%` |
| **Week 14** | `1,934` | `0.0917` | `1,703` | `0.0815` | `+12.51%` |
| **Week 15** | `1,856` | `0.0880` | `1,711` | `0.0819` | `+7.47%` |
| **Week 16** *(Latest)* | `1,777` | `0.0842` | `1,761` | `0.0843` | **`-0.03%`** |

**Conclusion:** The aggregate `+14.86%` lift is heavily front-loaded by novelty (**`+36.57%` in Week 9 decaying steadily to `-0.03%` by Week 16**). This makes the case **against** blanket free night delivery overwhelmingly stronger.

## 4. Open Technical Items Detected (Not Modified)
1. **Broken KPI card binding (`p4_kpi_activ_rt00001`):** `DimMeasures.tmdl` line 432 was renamed to **`OVERALL ACTIVATION (1+)`**, while `visual.json` still references **`Exp Activation Rate % (1+)`**. Update the visual binding to fix the blank white card.
2. **Power BI Currency rounding (`-₹268,664.04` vs. `-₹268,664.30`):** `₹0.26` difference from 4-decimal fixed-decimal rounding on intermediate per-user rates.
3. **Display rounding (`+14.85%` vs. `+14.86%`):** Unrounded lift is `+14.8550%`.
