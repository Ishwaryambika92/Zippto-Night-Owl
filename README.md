# 🌙 Zippto Night Owl
## Are Late-Night Orders Making or Losing Money?

**A Data Analytics & GenAI Project | Data Analyst Build Challenge**

Zippto Night Owl is an end-to-end data analytics project that evaluates the financial performance of midnight-to-4 AM grocery deliveries across four cities. It investigates whether late-night orders generate sustainable profits and whether free delivery encourages customer ordering habits.

The project combines data cleaning, SQL, Python, Power BI, Streamlit, statistical experimentation and business intelligence to turn raw operational data into actionable business recommendations.

---

## 1. Problem Statement

Zippto, a 10-minute grocery delivery platform, launched midnight-to-4 AM delivery in four cities. To encourage customer adoption, it waived delivery fees for a randomly selected group of users.

However, the business faces two important questions:

- Are late-night deliveries financially sustainable?
- Does free delivery increase customer ordering frequency enough to justify its cost?

This project analyzes approximately 300,000 order records across 16 weeks to answer these questions using data-driven evidence.

## 2. Project Objectives

- Clean and validate real-world operational data.
- Identify duplicate records, inconsistent city names, timestamp issues, refunds and test orders.
- Calculate contribution margins by city and hour band.
- Answer all 12 business questions.
- Evaluate the free-delivery experiment using statistical methods.
- Build interactive dashboards for business decision-making.
- Prepare a CFO recommendation supported by evidence.

## 3. Technology Stack

| Category | Technologies |
|---|---|
| Programming | Python |
| Data Analysis | Pandas, NumPy |
| Database | MySQL |
| Query Language | SQL |
| Visualization | Power BI, Plotly |
| Interactive Dashboard | Streamlit |
| Web Dashboard | HTML, CSS, JavaScript |
| Statistical Analysis | Hypothesis Testing, Confidence Intervals, Welch's t-test |
| Development Tools | VS Code / Antigravity, Git, GitHub |

## 4. Project Architecture

The project includes three dashboard implementations and a shared analytical workflow.

```text
Zippto Night Owl
│
├── Data Sources
│   ├── Orders
│   ├── Customers
│   ├── Stores
│   ├── Riders
│   └── Experiment Assignments
│
├── Data Processing
│   ├── Data Cleaning
│   ├── Duplicate Removal
│   ├── Timestamp Standardization
│   ├── City Name Standardization
│   └── Refund and Test Order Handling
│
├── Data Analysis
│   ├── Python
│   ├── MySQL / SQL
│   └── Statistical Experiment Analysis
│
├── Dashboards
│   ├── Power BI
│   ├── Streamlit
│   └── GitHub Pages
│
└── Business Deliverables
    ├── Final Report
    ├── CFO Memo
    └── AI Judgment Log
```

## 5. Dashboard Implementations

### Power BI Dashboard

An interactive business intelligence dashboard built using Power BI.

- Executive Overview
- Unit Economics and City Profitability
- Operations and Customer Retention
- Experiment and Data Quality

**Power BI project:** `Zippto_Night_Owl_Dashboard.pbip`

### Streamlit Dashboard

An interactive Python dashboard with premium Dark and Light themes.

Features include:
- Executive KPI overview
- City and period filters
- Night versus day profitability
- Customer retention analysis
- Experiment performance
- Dynamic KPI references and filter scope explanations
- Reset All Filters functionality

**Application:** `streamlit_app/streamlit_app.py`

**Live dashboard:** [ADD YOUR PUBLIC STREAMLIT URL]

### GitHub Pages Dashboard

A static web-based dashboard built using HTML, CSS and JavaScript.

**Dashboard:** [ADD YOUR PUBLIC GITHUB PAGES URL]

## 6. Key Analytical Findings

The following results are based on the validated analysis.

| Metric | Result |
|---|---:|
| Delivered orders after cleaning | 316,981 |
| Night orders since launch | 29,343 |
| Night order share | 16.89% |
| Night gross AOV | ₹475.08 |
| Day gross AOV | ₹575.30 |
| Night on-time delivery | 80.31% |
| Day on-time delivery | 66.58% |
| Night repeat rate | 85.72% |
| Night contribution margin per order, including fixed costs | -₹24.36 |
| Day contribution margin per order | +₹94.88 |

### Main Business Insight

Night orders generate positive variable contribution, but after including fixed night-store costs, the overall night contribution margin becomes negative.

This indicates that night delivery has customer demand, but its current cost structure needs improvement.

## 7. Experiment Analysis: Free Delivery vs Control

The experiment compares users assigned to free delivery with users assigned to the control group.

| Metric | Free Delivery | Control |
|---|---:|---:|
| Assigned users | 21,098 | 20,902 |
| Orders | 15,754 | 13,589 |
| Orders per assigned user | 0.7467 | 0.6501 |

**Relative order-frequency lift: +14.86%**

Additional findings:

- Order-frequency lift is statistically significant.
- Activation difference is not statistically significant.
- Treatment contribution margin per user is lower than control.
- The observed lift is below the estimated +71.75% break-even lift needed to cover the waived ₹25 delivery fee.
- Weekly lift declines over time, reaching approximately zero in Week 16.

### Business Recommendation

Avoid scaling blanket free delivery based only on increased order frequency. Explore targeted incentives and operational improvements that can improve customer retention while protecting contribution margins.

## 8. Data Quality and Cleaning

The analysis addresses several real-world data quality issues:

- Duplicate order records.
- Inconsistent city spellings.
- UTC and IST timestamp differences.
- Negative refund records.
- Test orders.
- Data validation and reconciliation.

Key cleaning results:

| Data Quality Metric | Result |
|---|---:|
| Raw order events | 340,249 |
| Duplicate order rows removed | 3,702 |
| Unique test order IDs quarantined | 900 |
| Clean production events | 335,647 |
| Delivered orders | 316,981 |

The cleaning process preserves the distinction between raw source data and validated analytical data.

## 9. Answers to the 12 Business Questions

The project answers all 12 questions specified in the challenge:

1. Delivered orders after cleaning.
2. Net GMV by city since launch.
3. Night order share since launch.
4. Average night and day gross order value.
5. Night and day on-time delivery percentage.
6. Night and day contribution margin per order.
7. City with the most negative night contribution margin per order.
8. Night customer repeat rate.
9. Refund GMV as a percentage of GMV.
10. Duplicate order rows removed.
11. Raw rows with UTC timestamps.
12. Free-delivery versus control orders per assigned user and percentage lift.

The corresponding SQL queries and analysis notebook are included in the repository.

## 10. Repository Structure

```text
Zippto-Night-Owl/
│
├── assets/
├── data/
│   ├── raw/
│   ├── cleaned/
│   ├── audit/
│   └── README.md
│
├── docs/
│   ├── cfo_memo.md
│   ├── ai_judgment_log.md
│   └── final_report.pdf
│
├── outputs/
├── public_dashboard/
│
├── scripts/
│   ├── power_bi/
│   ├── explore_dataset.py
│   ├── investigate_cleaning_design.py
│   ├── load_mysql.py
│   ├── run_cleaning.py
│   └── validate_mysql.py
│
├── sql/
├── notebooks/
├── src/
├── streamlit_app/
│   ├── streamlit_app.py
│   └── requirements.txt
│
├── Zippto_Night_Owl_Dashboard.pbip
├── Zippto_Night_Owl_Dashboard.Report/
├── Zippto_Night_Owl_Dashboard.SemanticModel/
│
├── README.md
└── .gitignore
```

## 11. How to Run the Streamlit Dashboard

### Step 1: Clone the repository

```bash
git clone https://github.com/Ishwaryambika92/Zippto-Night-Owl.git
cd Zippto-Night-Owl
```

### Step 2: Install dependencies

```bash
pip install -r streamlit_app/requirements.txt
```

### Step 3: Run the application

```bash
streamlit run streamlit_app/streamlit_app.py
```

The dashboard will open in your local browser.

**Dataset note:** The original challenge dataset can be obtained from the official download link below. Follow `data/raw/README.md` for local data setup and cleaning instructions.

Official dataset: https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797833337810-zippto_night_owl_v1.1.zip

## 12. Project Documentation

- **Final Report:** `docs/final_report.pdf`
- **CFO Memo:** `docs/cfo_memo.md`
- **AI Judgment Log:** `docs/ai_judgment_log.md`
- **SQL Queries:** `sql/`
- **Analysis Notebook:** `notebooks/`

## 13. Final Conclusion

The analysis shows that late-night delivery generates meaningful customer demand and positive variable contribution, but fixed store operating costs make the current night operation unprofitable overall.

The free-delivery experiment increases order frequency, but the improvement is insufficient to cover the waived delivery fee.

The business should focus on improving night-time operational efficiency, targeting incentives more carefully and monitoring contribution margin alongside customer growth.

**The goal is not simply to increase orders, but to build profitable and sustainable customer habits.**

---

## Project Repository

GitHub: https://github.com/Ishwaryambika92/Zippto-Night-Owl

**Live Streamlit Dashboard:**https://zippto-night-owl-ishwarya-92.streamlit.app/

**GitHub Pages Dashboard:**https://ishwaryambika92.github.io/Zippto-Night-Owl/

**Final Report:** docs/final_report.pdf`](https://drive.google.com/file/d/1zqYlgzrdm4ociGdGPpu6uW5gxaqf1V9m/view?usp=drivesdk

---

*Developed as part of the Data Analyst (Gen AI) Build Challenge.*
