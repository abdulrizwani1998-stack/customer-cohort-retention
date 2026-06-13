# Customer Cohort Retention & LTV — Olist E-Commerce

Monthly **acquisition cohort retention** and **12-month customer lifetime value (LTV)** for the Olist Brazilian marketplace — a longitudinal view that complements cross-sectional RFM segmentation.

## Problem statement

Marketing teams need to know not just *who* customers are today, but **whether newly acquired buyers come back** and **how much revenue they generate over their first year**. Cohort analysis answers that by grouping customers on **first purchase month** and tracking behaviour over time.

## Business questions answered

1. What share of each cohort **returns in month 1**?
2. How does retention **decay** over the first year (heatmap)?
3. What is **average 12-month LTV per customer** by cohort?
4. Which acquisition month produced the **highest-LTV cohort**?

## Headline numbers

*From `outputs/headline_summary.json` — computed by `scripts/run_cohort_analysis.py`.*

| Metric | Value |
|---|---|
| Customers (unique) | **94,989** |
| Cohort months | **23** |
| **Month-1 retention (avg)** | **5.2%** |
| **Average 12-month LTV** | **R$ 161.15** per customer |
| Best cohort | **Jan 2017 — R$ 184.45** LTV |
| Lift vs average | **+14.5%** |

## Charts

![Retention heatmap](images/01_retention_heatmap.png)

![LTV by cohort](images/02_ltv_by_cohort.png)

## Approach

1. **Clean** — drop canceled orders; map to `customer_unique_id` (not per-order `customer_id`).
2. **Cohort month** — calendar month of each customer's first delivered order.
3. **Retention** — for period *n*, active customers ÷ cohort size (unique buyers with any order in month *n* after acquisition).
4. **LTV** — cumulative order revenue (items + freight) per cohort, divided by cohort size at month 12.

## How to run

```bash
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# Data (Kaggle token required)
.venv\Scripts\python.exe scripts\get_data.py

# Analysis + charts + outputs
.venv\Scripts\python.exe scripts\run_cohort_analysis.py

# Notebook
.venv\Scripts\jupyter.exe nbconvert --to notebook --execute --inplace notebooks\cohort_analysis.ipynb
```

## Data source & licence

- **Dataset:** [Olist Brazilian E-Commerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Kaggle).
- **Licence:** Kaggle / Olist terms — non-commercial portfolio use only. Raw CSVs are git-ignored.

## Interview talking points

- **Cohort vs RFM:** RFM is a snapshot; cohorts track **behaviour over time**. Both are needed for lifecycle marketing.
- **Why `customer_unique_id`?** Olist's `customer_id` repeats across accounts; cohort analysis requires a stable person key.
- **Low month-1 retention (5%)** is plausible for marketplace data with many one-time buyers — the insight is *which cohorts beat the average*, not pretending retention is high.
- **Honest LTV:** 12-month window only; recent cohorts are right-censored and excluded from LTV comparisons where they lack 12 months of history.
