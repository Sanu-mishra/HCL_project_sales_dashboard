# Antigravity Demo Video Prompt (Sales Performance Dashboard)

Use the prompt below directly in **Antigravity** (or your AI screen-recording / video generation workflow) to produce a crisp 2-to-3 minute capstone walkthrough video for **HCLTech Career Shaper**:

---

## Copy-Paste Antigravity Demo Video Prompt

> Create a 2.5-minute technical walkthrough video script and storyboard for **"Sales Performance Dashboard"** by **Sanu Mishra (Roll No: 2500321530168)**, built for the Retail & E-Commerce domain using `retail_customer_sales_dataset.csv`.
>
> **Scene 1 (0:00–0:25) — Hook & Business Problem:**
> Show the raw CSV (`7,084` rows, 24 columns) highlighting real data anomalies: 84 duplicate `Transaction_ID` rows, dirty region typos (`Sth`, `Nort`, `east`), 4 mixed date formats (`DD/MM/YYYY`, `MM-DD-YYYY`, `DD-Mon-YYYY`, `YYYY-MM-DD`), invalid discounts (`-0.2`, `2.0`), and negative customer ages (`-12`, `999`). State the goal: enforce <= 0.1% reconciliation variance across Python, Oracle SQL, and Power BI.
>
> **Scene 2 (0:25–1:00) — Python Cleaning & Star Schema (`src/01_clean_data.py`):**
> Show terminal output of `python run_pipeline.py` reducing 7,084 raw rows to **7,000** unique transactions (`Rs. 7,67,31,189.27` net sales, `Rs. 2,51,27,882.66` profit, `32.75%` margin) and generating `dim_region` (48), `dim_product` (25), `dim_date` (745), `dim_customer` (1,576), and `fact_sales` (7,000), plus `docs/star_schema.png` and **16/16 automated tests PASSING**.
>
> **Scene 3 (1:00–1:35) — Oracle SQL Analytical Queries (`oracle/01_ddl_oracle.sql`, `03_queries_oracle.sql`):**
> Display the Star Schema DDL with bitmap indexes and 4 reporting views, then walk through `DENSE_RANK()` (Top 10 products led by `LED Monitor` at Rs. 78.60L), `LAG()` (24-month trend peaking in `2024-10` at Rs. 38.58L and Q4 2024 `+6.71%` YoY), and regional share (`East` 26.09%, `West` 25.75%).
>
> **Scene 4 (1:35–2:15) — Power BI Dashboard & Slicers (`reports/charts/powerbi_dashboard_mockup.png`):**
> Present the Executive Scorecard showing 5 KPI cards (`Rs. 7,67,31,189` Net Revenue, `7,000` Orders, `21,068` Units, `Rs. 10,961.60` AOV, `32.75%` Margin) and 3 interactive slicers (`Date Horizon`, `Region`, `Product Category`) with drill-downs (`Region -> State -> City`, `Category -> Product`).
>
> **Scene 5 (2:15–2:30) — Strategic Insights & Sign-Off:**
> Summarize the 3 insights (83.01% revenue from Top 10 Electronics & Furniture SKUs, 12.57% return rate led by Clothing at 13.50%, and 5.77-day Same-Day SLA bottleneck) and close with the GitHub repository URL (`https://github.com/Sanu-mishra/HCL_project_sales_dashboard.git`) and **0.0000% cross-stack reconciliation proof**.
