-- =====================================================================
-- Oracle 19c Analytical Queries (7 Business Questions + Executive KPIs)
-- Executed logic mirrors sql/queries.sql using Oracle window functions.
-- =====================================================================

-- Query 0: Executive 5 Core KPIs & Cross-Tool Reconciliation
SELECT COUNT(sales_key)                                  AS total_orders,
       SUM(quantity)                                     AS units_sold,
       ROUND(SUM(gross_sales), 2)                        AS total_gross_sales,
       ROUND(SUM(sales), 2)                              AS total_net_sales,
       ROUND(SUM(profit), 2)                             AS total_profit,
       ROUND(100.0 * SUM(profit) / SUM(sales), 2)        AS margin_pct,
       ROUND(AVG(sales), 2)                              AS avg_order_value,
       ROUND(100.0 * SUM(CASE WHEN returned = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS return_rate_pct
FROM fact_sales;

-- Query 1: Top 10 Products Ranking via DENSE_RANK() Window Function
WITH prod_perf AS (
    SELECT p.product_key,
           p.product_name,
           p.product_category,
           COUNT(f.sales_key) AS total_orders,
           SUM(f.quantity) AS units_sold,
           ROUND(SUM(f.sales), 2) AS total_sales,
           ROUND(SUM(f.profit), 2) AS total_profit,
           ROUND(100.0 * SUM(f.profit) / SUM(f.sales), 2) AS margin_pct,
           DENSE_RANK() OVER (ORDER BY SUM(f.sales) DESC) AS rev_rank
    FROM fact_sales f
    JOIN dim_product p ON p.product_key = f.product_key
    GROUP BY p.product_key, p.product_name, p.product_category
)
SELECT * FROM prod_perf
WHERE rev_rank <= 10
ORDER BY rev_rank ASC;

-- Query 2: Monthly Time-Series Trend, MoM Growth & 3M Moving Avg via LAG() & Window AVG()
SELECT year_month,
       total_orders,
       units_sold,
       monthly_sales,
       monthly_profit,
       LAG(monthly_sales, 1) OVER (ORDER BY year_month) AS prev_month_sales,
       ROUND(100.0 * (monthly_sales - LAG(monthly_sales, 1) OVER (ORDER BY year_month))
             / NULLIF(LAG(monthly_sales, 1) OVER (ORDER BY year_month), 0), 2) AS mom_growth_pct,
       ROUND(AVG(monthly_sales) OVER (ORDER BY year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg_3m
FROM (
    SELECT d.year_month,
           COUNT(f.sales_key) AS total_orders,
           SUM(f.quantity) AS units_sold,
           ROUND(SUM(f.sales), 2) AS monthly_sales,
           ROUND(SUM(f.profit), 2) AS monthly_profit
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.date_key
    GROUP BY d.year_month
)
ORDER BY year_month;

-- Query 3: Regional Performance & National Revenue Share
SELECT r.region_name,
       COUNT(f.sales_key) AS total_orders,
       SUM(f.quantity) AS units_sold,
       ROUND(SUM(f.sales), 2) AS total_sales,
       ROUND(SUM(f.profit), 2) AS total_profit,
       ROUND(100.0 * SUM(f.profit) / SUM(f.sales), 2) AS margin_pct,
       ROUND(AVG(f.sales), 2) AS avg_order_value,
       ROUND(100.0 * SUM(f.sales) / SUM(SUM(f.sales)) OVER (), 2) AS revenue_share_pct
FROM fact_sales f
JOIN dim_region r ON r.region_key = f.region_key
GROUP BY r.region_name
ORDER BY total_sales DESC;

-- Query 4: Product Category Revenue, Margin & Return Rate
SELECT p.product_category,
       COUNT(f.sales_key) AS total_orders,
       SUM(f.quantity) AS units_sold,
       ROUND(SUM(f.sales), 2) AS total_sales,
       ROUND(SUM(f.profit), 2) AS total_profit,
       ROUND(100.0 * SUM(f.profit) / SUM(f.sales), 2) AS margin_pct,
       ROUND(100.0 * SUM(CASE WHEN f.returned = 'Yes' THEN 1 ELSE 0 END) / COUNT(f.sales_key), 2) AS return_rate_pct,
       ROUND(100.0 * SUM(f.sales) / SUM(SUM(f.sales)) OVER (), 2) AS revenue_share_pct
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.product_category
ORDER BY total_sales DESC;

-- Query 5: Discount Band Margin Analysis
SELECT discount_band,
       COUNT(sales_key) AS total_orders,
       ROUND(SUM(gross_sales), 2) AS total_gross_sales,
       ROUND(SUM(sales), 2) AS total_net_sales,
       ROUND(SUM(profit), 2) AS total_profit,
       ROUND(100.0 * SUM(profit) / SUM(sales), 2) AS margin_pct
FROM (
    SELECT f.*,
           CASE WHEN f.discount = 0    THEN '1. No Discount (0%)'
                WHEN f.discount <= 0.15 THEN '2. Low (1-15%)'
                WHEN f.discount <= 0.30 THEN '3. Medium (16-30%)'
                ELSE '4. High (>30%)' END AS discount_band
    FROM fact_sales f
)
GROUP BY discount_band
ORDER BY discount_band;

-- Query 6: Top 3 Customers per Segment + Customer Quartile Tiering (ROW_NUMBER + NTILE)
WITH cust_totals AS (
    SELECT f.customer_segment,
           c.customer_id,
           c.gender,
           c.age_group,
           COUNT(f.sales_key) AS total_orders,
           ROUND(SUM(f.sales), 2) AS total_sales,
           ROUND(SUM(f.profit), 2) AS total_profit,
           ROW_NUMBER() OVER (PARTITION BY f.customer_segment ORDER BY SUM(f.sales) DESC) AS seg_rank,
           NTILE(4) OVER (ORDER BY SUM(f.sales) DESC) AS value_quartile
    FROM fact_sales f
    JOIN dim_customer c ON c.customer_key = f.customer_key
    GROUP BY f.customer_segment, c.customer_id, c.gender, c.age_group
)
SELECT customer_segment, customer_id, gender, age_group, total_orders, total_sales, total_profit, seg_rank, value_quartile
FROM cust_totals
WHERE seg_rank <= 3
ORDER BY customer_segment, seg_rank;

-- Query 7: Quarterly Revenue & YoY Growth via LAG(x, 4)
SELECT year_num,
       quarter_num,
       total_orders,
       total_sales,
       total_profit,
       LAG(total_sales, 4) OVER (ORDER BY year_num, quarter_num) AS same_qtr_prev_year,
       ROUND(100.0 * (total_sales - LAG(total_sales, 4) OVER (ORDER BY year_num, quarter_num))
             / NULLIF(LAG(total_sales, 4) OVER (ORDER BY year_num, quarter_num), 0), 2) AS yoy_growth_pct
FROM (
    SELECT d.year_num,
           d.quarter_num,
           COUNT(f.sales_key) AS total_orders,
           ROUND(SUM(f.sales), 2) AS total_sales,
           ROUND(SUM(f.profit), 2) AS total_profit
    FROM fact_sales f
    JOIN dim_date d ON d.date_key = f.date_key
    GROUP BY d.year_num, d.quarter_num
)
ORDER BY year_num, quarter_num;
