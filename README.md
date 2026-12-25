# 🌙 Zippto Night Owl – Midnight Grocery Delivery Analytics

## Project Overview

Zippto Night Owl is an end-to-end business analytics project that evaluates the profitability and operational performance of midnight grocery delivery (12 AM–4 AM) across four cities.

The project investigates whether midnight delivery creates sustainable business value or increases operational losses.

Using SQL, Python, MySQL, and Power BI, the project analyzes customer behaviour, delivery performance, contribution margins, refunds, and a free-delivery experiment.

## Business Problem

Zippto launched midnight grocery delivery in four cities. However, the business teams have different opinions:

- Finance believes midnight operations are losing money.
- Growth believes midnight delivery improves customer retention and buying habits.

The objective is to use data to determine whether midnight delivery should be continued, modified, or expanded.

## Project Objectives

- Evaluate midnight delivery profitability.
- Compare night and day order performance.
- Identify city-wise contribution margin differences.
- Analyze customer repeat behaviour.
- Measure the impact of free delivery using an experiment.
- Build an interactive Power BI dashboard.
- Provide data-driven business recommendations.

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Data cleaning and validation |
| MySQL | Data storage and SQL analysis |
| SQL | Business questions and metrics |
| Power BI | Interactive dashboard |
| DAX | Dashboard calculations |
| Git & GitHub | Version control and project sharing |

## Key Features

1. Data cleaning and duplicate removal.
2. UTC-to-IST timestamp conversion.
3. City name standardization.
4. Delivery performance analysis.
5. Night vs. day unit economics.
6. City-wise profitability analysis.
7. Customer repeat-rate analysis.
8. Refund-rate analysis.
9. Free-delivery experiment evaluation.
10. Statistical validation and business recommendations.

## Key Business Findings

| Metric | Result |
|---|---:|
| Cleaned delivered orders | 316,981 |
| Duplicate rows removed | 3,702 |
| Raw UTC timestamp rows | 102,224 |
| Night order share since launch | 16.89% |
| Night on-time delivery | 80.31% |
| Day on-time delivery | 66.58% |
| Night contribution margin/order | -₹24.36 |
| Day contribution margin/order | ₹94.88 |
| Night customer repeat rate | 85.72% |
| Free-delivery experiment lift | +14.86% |

## Business Recommendation

The experiment shows a positive increase in night orders per assigned user under free delivery. However, the current night contribution margin is negative.

Therefore, blanket free night delivery should not be scaled immediately.

A targeted offer strategy, such as minimum-order-value-based free delivery or first-night-order incentives, should be tested further.

## Project Structure

```text
Zippto-Night-Owl/
│
├── data/
│   ├── raw/
│   ├── audit/
│   └── cleaned/
│
├── docs/
│   └── analysis/
│
├── outputs/
│   ├── project_audit/
│   └── sql_results/
│
├── scripts/
│
├── sql/
│   └── analysis/
│
├── src/
│   ├── cleaning/
│   └── db/
│
├── Zippto_Night_Owl_Dashboard.Report/
├── Zippto_Night_Owl_Dashboard.SemanticModel/
├── Zippto_Night_Owl_Dashboard.pbip
│
├── .env.example
└── README.md
```

## Business Questions

The project answers 12 business questions covering:

- Delivered orders and city-wise Net GMV.
- Night order share and average order value.
- On-time delivery performance.
- Contribution margin and city profitability.
- Night customer repeat rate.
- Refund rate.
- Duplicate and UTC timestamp counts.
- Free-delivery experiment impact.

SQL queries are available in `sql/analysis/`.

## Dashboard

**Power BI Dashboard:** [Add your published dashboard link here]

The dashboard contains four pages:

1. Executive Overview
2. Unit Economics & City Profitability
3. Operations & Customer Retention
4. Experiment & Data Quality

## Report

**Project Report:** [Add your public PDF or report link here]

## How to Run

1. Clone the repository.
2. Install the required Python packages.
3. Configure MySQL using your local environment variables.
4. Run the data-cleaning scripts.
5. Load the cleaned data into MySQL.
6. Execute the SQL analysis queries.
7. Open the `.pbip` file using Power BI Desktop.

Never commit your `.env` file or database passwords.

## Conclusion

Zippto Night Owl demonstrates how business analytics can combine data engineering, SQL, experimentation, statistical analysis, and dashboard development to solve a real-world business problem.

The project focuses not only on identifying business performance but also on converting analytical findings into practical business decisions.

---

**Developed as an end-to-end Data Analytics Project using Python, MySQL, SQL, and Power BI.**
