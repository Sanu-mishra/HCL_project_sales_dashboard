# Sales Performance Dashboard (Retail & E-Commerce)

**Candidate:** Sanu Mishra (Roll No: `2500321530168`) | B.Tech 2nd Year, HCLTech Career Shaper  
**GitHub Repository:** https://github.com/Sanu-mishra/HCL_project_sales_dashboard.git

---

## Executive Overview
This capstone analytics solution builds an end-to-end **Sales Performance Dashboard** on `retail_customer_sales_dataset.csv` (7,084 raw transactions across 24 attributes, Jan 2023 – Dec 2024). The pipeline cleans dirty records with **Python (pandas)**, models a **Kimball Star Schema** in **Oracle SQL 19c / SQLite**, computes **25+ DAX measures** for **Power BI** (5+ KPI cards, 3+ interactive slicers, drill-downs), and enforces **0.0000% financial reconciliation variance** across every layer.

### Key Reconciled Metrics
| Metric | Value |
|--------|-------|
| Raw Rows -> Cleaned Transactions | `7,084` -> `7,000` (`84` duplicates removed) |
| Total Gross Sales | `Rs. 9,56,43,992.57` |
| Total Net Sales (Reconciled) | `Rs. 7,67,31,189.27` (0.0000% variance across CSV, SQL & Power BI) |
| Total Gross Profit / Margin % | `Rs. 2,51,27,882.66` / `32.75%` |
| Total Physical Units Sold | `21,068` (`3.01` units/order) |
| Average Order Value (AOV) | `Rs. 10,961.60` |
| Unique Registered Customers | `1,576` |
| Geography Network | `4` Regions (`East`, `West`, `South`, `North`), `16` States, `48` Cities |
| Top Product / Top Category | `LED Monitor` (`Rs. 78.60L`) / `Electronics` (`Rs. 3.76 Cr`, `49.05%` share) |
| Return Rate | `12.57%` (`880` returned orders, `Rs. 90.38L`) |
| Automated Verification Tests | `16 / 16 PASS` (`reports/test_results.csv`) |

---

## Repository Structure
```text
HCL_project_sales_dashboard/
├── data/
│   ├── raw/
│   │   ├── retail_customer_sales_dataset.csv
│   │   └── source_truth.json
│   └── clean/
│       ├── dim_customer.csv     (1,576 rows)
│       ├── dim_date.csv         (745 rows)
│       ├── dim_product.csv      (25 rows)
│       ├── dim_region.csv       (48 rows)
│       └── fact_sales.csv       (7,000 rows)
├── db/
│   └── sales.db                 (SQLite mirror of Oracle Star Schema)
├── docs/
│   ├── 01_Problem_Statement_and_KPI_Definitions.md
│   ├── 02_Data_Quality_Report.md
│   ├── 03_Insights_Summary_and_ROI.md
│   ├── 04_Demo_Video_Prompt_Antigravity.md
│   └── star_schema.png
├── notebooks/
│   └── Sales_Performance_EDA_and_Cleaning.ipynb
├── oracle/
│   ├── 01_ddl_oracle.sql
│   ├── 02_load_instructions.md
│   ├── 03_queries_oracle.sql
│   └── 04_reconciliation.sql
├── powerbi/
│   ├── dax_measures.txt
│   ├── PowerBI_Build_Guide.md
│   └── README.md
├── reports/
│   ├── charts/                  (EDA composite, Power BI mockup, 5 standalone charts)
│   ├── query_results/           (q1..q7 CSV outputs)
│   ├── data_quality_log.csv
│   ├── kpis.json
│   └── test_results.csv
├── sql/
│   ├── schema.sql
│   └── queries.sql
├── src/
│   ├── 01_clean_data.py
│   ├── 02_load_sql.py
│   ├── 03_analysis.py
│   └── 04_draw_schema.py
├── submission_pdfs/             (Dataset Proof PDF, Academic Report PDF, Combined PDF)
├── tests/
│   └── test_pipeline.py
├── requirements.txt
└── run_pipeline.py
```

---

## Quick Start
```bash
pip install -r requirements.txt
python run_pipeline.py
python -m streamlit run app/streamlit_app.py
```
1. `python run_pipeline.py` executes data cleaning, Star Schema CSV generation, SQLite database loading, 7 analytical SQL queries, KPI JSON export, chart generation, Star Schema diagram rendering, and all **17 automated verification tests**.
2. `python -m streamlit run app/streamlit_app.py` launches the interactive local dashboard in your browser with 5 KPI cards, 4 interactive slicers (`Date Horizon`, `Region`, `Product Category`, `Customer Segment`), Plotly charts, and drill-down tabs.
