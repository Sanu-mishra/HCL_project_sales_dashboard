# Power BI Dashboard Build Guide (.pbix)

This guide explains how to assemble the **Sales Performance Dashboard** in **Power BI Desktop** using the cleaned Star Schema tables in `data/clean/`.

## 1. Data Model & Star Schema Relationships
Import all 5 CSVs from `data/clean/` (`dim_date.csv`, `dim_customer.csv`, `dim_product.csv`, `dim_region.csv`, `fact_sales.csv`) and configure single-direction `1 : Many` relationships:
- `dim_date[date_key]` -> `fact_sales[date_key]` (Active)
- `dim_date[date_key]` -> `fact_sales[delivery_date_key]` (Inactive, for optional delivery-date role-playing)
- `dim_customer[customer_key]` -> `fact_sales[customer_key]`
- `dim_product[product_key]` -> `fact_sales[product_key]`
- `dim_region[region_key]` -> `fact_sales[region_key]`

Mark `dim_date` as a **Date Table** using `dim_date[full_date]` (parse as `Date` type).

## 2. Drill-Down Hierarchies
Create three drill-down hierarchies in the Model view:
1. **Calendar Hierarchy** (`dim_date`): `year_num` -> `quarter_num` -> `year_month` -> `full_date`
2. **Geography Hierarchy** (`dim_region`): `region_name` -> `state` -> `city`
3. **Merchandise Hierarchy** (`dim_product`): `product_category` -> `product_name`

## 3. Interactive Slicers (3+ Required)
1. **Date Horizon Slicer**: `dim_date[full_date]` (Between slider: `2023-01-01` to `2024-12-31`)
2. **Region Slicer**: `dim_region[region_name]` (Tile / Horizontal buttons: `East`, `West`, `South`, `North`)
3. **Product Category Slicer**: `dim_product[product_category]` (Dropdown / Multi-select: `Electronics`, `Furniture`, `Clothing`, `Grocery`, `Office Supplies`)
4. **Customer Segment Slicer** *(Optional 4th slicer)*: `fact_sales[customer_segment]`

## 4. Executive Visual Layout (5+ KPI Cards & 4 Core Charts)
- **Top KPI Row (5 Cards)**: `Total Net Sales` (Rs. 7,67,31,189), `Total Orders` (7,000), `Total Units Sold` (21,068), `Average Order Value` (Rs. 10,961.60), `Gross Profit Margin %` (32.75%) — plus secondary subtitle badges for `Return Rate %` (12.57%) and `Total Profit` (Rs. 2,51,27,883).
- **Visual 1 (Combo Chart)**: Monthly Net Sales (`dim_date[year_month]`) with `Moving Avg 3M Sales` line overlay + Calendar drill-down.
- **Visual 2 (Horizontal Bar Chart)**: Top 10 Products by `Total Net Sales` using Top N visual filter (`Product Revenue Rank <= 10`).
- **Visual 3 (Donut Chart)**: Net Revenue Share by `dim_region[region_name]` with Geography drill-down (`Region -> State -> City`).
- **Visual 4 (Clustered Bar / Matrix)**: `dim_product[product_category]` showing `Total Net Sales`, `Total Orders`, `Gross Profit Margin %`, and `Return Rate %` with drill-down to `product_name`.

## 5. Cross-Tool Reconciliation Check
With all slicers cleared, Power BI must display:
- **Row Count**: `7,000`
- **Total Net Sales**: `76,731,189.27` (0.00% difference vs CSV and SQL)
- **Total Profit**: `25,127,882.66`
