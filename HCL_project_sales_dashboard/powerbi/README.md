# Power BI Assets

- `dax_measures.txt`: Complete repository of 25+ DAX measures for the `_Measures` table.
- `PowerBI_Build_Guide.md`: Step-by-step Star Schema relationship, drill-down hierarchy, slicer, and KPI card build instructions for Power BI Desktop (`.pbix`).
- Visual Proof: `../reports/charts/powerbi_dashboard_mockup.png` shows the rendered scorecard layout populated with verified numbers from `data/clean/fact_sales.csv`.

> **Note:** Microsoft `.pbix` is a proprietary binary archive authored interactively in Power BI Desktop (Windows GUI). Import the 5 CSVs from `data/clean/`, paste the measures from `dax_measures.txt`, and save as `Sales_Performance_Dashboard.pbix` in this directory.
