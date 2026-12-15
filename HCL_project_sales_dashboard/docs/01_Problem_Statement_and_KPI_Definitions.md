# Problem Statement & KPI Definitions

**Project Title:** Sales Performance Dashboard  
**Domain:** Retail and E-Commerce  
**Candidate:** Sanu Mishra (Roll No: 2500321530168) | HCLTech Career Shaper  
**Repository:** https://github.com/Sanu-mishra/HCL_project_sales_dashboard.git

---

## 1. Problem Statement
Multi-region retail and e-commerce operations generate high-volume transactional logs across diverse payment rails and fulfillment channels. Raw exports (`retail_customer_sales_dataset.csv`, 7,084 records across 24 attributes) routinely suffer from duplicate transaction IDs, inconsistent region and gender casing/typos (`Sth`, `Nort`, `east`, `M`, `F`), mixed date formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `MM-DD-YYYY`, `DD-Mon-YYYY`), missing or out-of-range discounts (`-0.2`, `2.0`), invalid customer ages (`-12`, `999`), and impossible delivery timestamps (`Delivery_Date < Order_Date`). Without automated cleaning, conformed dimensional modeling, and cross-stack reconciliation, executive dashboards report conflicting revenue and margin figures.

This project implements an end-to-end analytics pipeline using **Python (pandas)** for reproducible cleaning, **Oracle SQL / SQLite** for Kimball Star Schema warehousing and analytical window queries, and **Power BI** for executive KPI tracking, regional slicing, and drill-down insights—enforcing strict **<= 0.1% financial variance** across all tools (achieved **0.0000%**).

---

## 2. Core KPI Definitions (5+ Primary Executive KPIs)

| # | KPI Name | Formula / Business Rule | Verified Value |
|---|----------|-------------------------|----------------|
| 1 | **Total Net Sales (INR)** | `SUM(fact_sales[sales])` after dedup & validation | **Rs. 7,67,31,189.27** |
| 2 | **Total Orders (Transactions)** | `COUNT(DISTINCT transaction_id)` | **7,000** |
| 3 | **Total Physical Units Sold** | `SUM(fact_sales[quantity])` | **21,068** |
| 4 | **Average Order Value (AOV)** | `Total Net Sales / Total Orders` | **Rs. 10,961.60** |
| 5 | **Gross Profit Margin (%)** | `(SUM(profit) / SUM(sales)) * 100` | **32.75%** |
| 6 | **Total Gross Profit (INR)** | `SUM(fact_sales[profit])` | **Rs. 2,51,27,882.66** |
| 7 | **Product Return Rate (%)** | `COUNT(returned = 'Yes') / Total Orders * 100` | **12.57%** (880 orders) |
| 8 | **MoM / YoY Sales Growth (%)** | `(Current Period - Prior Period) / Prior Period * 100` | **Q4 YoY: +6.71%** |

---

## 3. Acceptance Criteria Mapping
- **Top 10 Products & Monthly Trend:** Ranked via SQL `DENSE_RANK()` and `LAG()` + 3-month moving average over 24 months (`2023-01` to `2024-12`).
- **Financial Reconciliation:** Raw deduplicated CSV (`76,731,189.27`) = Cleaned Star Schema CSV = SQLite/Oracle SQL = Power BI (`0.0000%` difference, limit `0.1%`).
- **Dashboard Interactivity:** 5+ KPI cards and 3+ slicers (`Date Horizon`, `Region`, `Product Category`, plus `Customer Segment`) with drill-down hierarchies.
