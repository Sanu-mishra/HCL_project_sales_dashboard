-- =====================================================================
-- Cross-Stage Financial & Row-Count Reconciliation (Oracle SQL)
-- =====================================================================

-- 1. Row count check across all Star Schema tables
SELECT 'dim_region'   AS table_name, COUNT(*) AS row_count FROM dim_region
UNION ALL
SELECT 'dim_product'  AS table_name, COUNT(*) AS row_count FROM dim_product
UNION ALL
SELECT 'dim_date'     AS table_name, COUNT(*) AS row_count FROM dim_date
UNION ALL
SELECT 'dim_customer' AS table_name, COUNT(*) AS row_count FROM dim_customer
UNION ALL
SELECT 'fact_sales'   AS table_name, COUNT(*) AS row_count FROM fact_sales;

-- 2. Grand financial totals check against source CSV (expected: 7000 rows, 76731189.27 sales, 25127882.66 profit)
SELECT COUNT(*)               AS total_transactions,
       SUM(quantity)          AS total_units,
       ROUND(SUM(sales), 2)   AS total_net_sales,
       ROUND(SUM(cost), 2)    AS total_cost,
       ROUND(SUM(profit), 2)  AS total_profit
FROM fact_sales;

-- 3. Referential integrity & orphan FK check (must return 0 rows)
SELECT COUNT(*) AS orphan_fk_count
FROM fact_sales f
LEFT JOIN dim_date d     ON d.date_key = f.date_key
LEFT JOIN dim_customer c ON c.customer_key = f.customer_key
LEFT JOIN dim_product p  ON p.product_key = f.product_key
LEFT JOIN dim_region r   ON r.region_key = f.region_key
WHERE d.date_key IS NULL OR c.customer_key IS NULL OR p.product_key IS NULL OR r.region_key IS NULL;
