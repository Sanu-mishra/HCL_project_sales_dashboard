-- =====================================================================
-- Sales Performance Dashboard : Oracle 19c Star Schema DDL & Views
-- Tested logic mirrors sql/schema.sql with Oracle-native types,
-- bitmap indexes on low-cardinality FKs, and 4 production BI views.
-- =====================================================================

-- Re-run safe cleanup
DROP VIEW  v_bi_regional_metrics;
DROP VIEW  v_bi_product_performance_ranking;
DROP VIEW  v_bi_monthly_sales_trend;
DROP VIEW  v_bi_sales_fact_conformed;
DROP TABLE fact_sales    PURGE;
DROP TABLE dim_date      PURGE;
DROP TABLE dim_customer  PURGE;
DROP TABLE dim_product   PURGE;
DROP TABLE dim_region    PURGE;

CREATE TABLE dim_region (
    region_key   NUMBER(5)     PRIMARY KEY,
    region_name  VARCHAR2(20)  NOT NULL CHECK (region_name IN ('East', 'North', 'South', 'West')),
    state        VARCHAR2(60)  NOT NULL,
    city         VARCHAR2(60)  NOT NULL,
    CONSTRAINT uq_dim_region_geo UNIQUE (region_name, state, city)
);

CREATE TABLE dim_product (
    product_key       NUMBER(5)      PRIMARY KEY,
    product_name      VARCHAR2(120)  NOT NULL UNIQUE,
    product_category  VARCHAR2(40)   NOT NULL
);

CREATE TABLE dim_date (
    date_key     NUMBER(8)     PRIMARY KEY,
    full_date    VARCHAR2(10)  NOT NULL UNIQUE,
    year_num     NUMBER(4)     NOT NULL,
    quarter_num  NUMBER(1)     NOT NULL CHECK (quarter_num BETWEEN 1 AND 4),
    month_num    NUMBER(2)     NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name   VARCHAR2(3)   NOT NULL,
    year_month   VARCHAR2(7)   NOT NULL,
    day_name     VARCHAR2(3)   NOT NULL
);

CREATE TABLE dim_customer (
    customer_key     NUMBER(6)     PRIMARY KEY,
    customer_id      VARCHAR2(20)  NOT NULL UNIQUE,
    gender           VARCHAR2(10)  NOT NULL CHECK (gender IN ('Male', 'Female', 'Unknown')),
    age              NUMBER(3),
    income           NUMBER(12,2),
    primary_segment  VARCHAR2(20)  NOT NULL,
    age_group        VARCHAR2(15)  NOT NULL,
    income_bracket   VARCHAR2(30)  NOT NULL
);

CREATE TABLE fact_sales (
    sales_key           NUMBER(8)      PRIMARY KEY,
    transaction_id      VARCHAR2(20)   NOT NULL UNIQUE,
    date_key            NUMBER(8)      NOT NULL REFERENCES dim_date(date_key),
    delivery_date_key   NUMBER(8)      REFERENCES dim_date(date_key),
    customer_key        NUMBER(6)      NOT NULL REFERENCES dim_customer(customer_key),
    product_key         NUMBER(5)      NOT NULL REFERENCES dim_product(product_key),
    region_key          NUMBER(5)      NOT NULL REFERENCES dim_region(region_key),
    customer_segment    VARCHAR2(20)   NOT NULL CHECK (customer_segment IN ('Consumer', 'Corporate', 'Home Office')),
    payment_method      VARCHAR2(30)   NOT NULL,
    delivery_mode       VARCHAR2(20)   NOT NULL,
    quantity            NUMBER(4)      NOT NULL CHECK (quantity > 0),
    unit_price          NUMBER(12,2)   NOT NULL CHECK (unit_price > 0),
    gross_sales         NUMBER(14,2)   NOT NULL CHECK (gross_sales > 0),
    discount            NUMBER(4,2)    NOT NULL CHECK (discount BETWEEN 0 AND 1),
    discount_amount     NUMBER(14,2)   NOT NULL CHECK (discount_amount >= 0),
    sales               NUMBER(14,2)   NOT NULL CHECK (sales > 0),
    cost                NUMBER(14,2)   NOT NULL CHECK (cost >= 0),
    profit              NUMBER(14,2)   NOT NULL,
    customer_rating     NUMBER(3,1),
    satisfaction_level  VARCHAR2(15)   NOT NULL,
    returned            VARCHAR2(5)    NOT NULL CHECK (returned IN ('Yes', 'No')),
    delivery_days       NUMBER(4)
);

-- B-tree and bitmap indexes for sub-second analytical aggregations
CREATE INDEX        idx_fact_date     ON fact_sales(date_key);
CREATE INDEX        idx_fact_customer ON fact_sales(customer_key);
CREATE BITMAP INDEX bmx_fact_product  ON fact_sales(product_key);
CREATE BITMAP INDEX bmx_fact_region   ON fact_sales(region_key);
CREATE BITMAP INDEX bmx_fact_segment  ON fact_sales(customer_segment);

-- 1. Conformed Sales Fact View
CREATE OR REPLACE VIEW v_bi_sales_fact_conformed AS
SELECT f.sales_key, f.transaction_id, d.full_date, d.year_num, d.quarter_num, d.month_num, d.year_month,
       c.customer_id, c.gender, c.age_group, c.income_bracket, f.customer_segment,
       r.region_name, r.state, r.city,
       p.product_name, p.product_category,
       f.payment_method, f.delivery_mode, f.quantity, f.unit_price, f.gross_sales,
       f.discount, f.discount_amount, f.sales, f.cost, f.profit,
       f.customer_rating, f.satisfaction_level, f.returned, f.delivery_days
FROM fact_sales f
JOIN dim_date     d ON d.date_key     = f.date_key
JOIN dim_customer c ON c.customer_key = f.customer_key
JOIN dim_product  p ON p.product_key  = f.product_key
JOIN dim_region   r ON r.region_key   = f.region_key;

-- 2. Monthly Time-Series Trend & 3-Month Moving Average View
CREATE OR REPLACE VIEW v_bi_monthly_sales_trend AS
SELECT d.year_num,
       d.month_num,
       d.year_month,
       COUNT(f.sales_key) AS total_orders,
       SUM(f.quantity) AS units_sold,
       ROUND(SUM(f.sales), 2) AS monthly_sales,
       ROUND(SUM(f.profit), 2) AS monthly_profit,
       ROUND(AVG(SUM(f.sales)) OVER (ORDER BY d.year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS moving_avg_3m
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.date_key
GROUP BY d.year_num, d.month_num, d.year_month;

-- 3. Product Performance Ranking View
CREATE OR REPLACE VIEW v_bi_product_performance_ranking AS
SELECT p.product_key,
       p.product_name,
       p.product_category,
       COUNT(f.sales_key) AS total_orders,
       SUM(f.quantity) AS units_sold,
       ROUND(SUM(f.sales), 2) AS total_sales,
       ROUND(SUM(f.profit), 2) AS total_profit,
       ROUND(100.0 * SUM(f.profit) / SUM(f.sales), 2) AS margin_pct,
       ROUND(100.0 * SUM(f.sales) / SUM(SUM(f.sales)) OVER (), 2) AS revenue_share_pct,
       DENSE_RANK() OVER (ORDER BY SUM(f.sales) DESC) AS rev_rank
FROM fact_sales f
JOIN dim_product p ON p.product_key = f.product_key
GROUP BY p.product_key, p.product_name, p.product_category;

-- 4. Regional & State Store Performance View
CREATE OR REPLACE VIEW v_bi_regional_metrics AS
SELECT r.region_name,
       r.state,
       COUNT(f.sales_key) AS total_orders,
       SUM(f.quantity) AS units_sold,
       ROUND(SUM(f.sales), 2) AS total_sales,
       ROUND(SUM(f.profit), 2) AS total_profit,
       ROUND(100.0 * SUM(f.profit) / SUM(f.sales), 2) AS margin_pct,
       ROUND(100.0 * SUM(f.sales) / SUM(SUM(f.sales)) OVER (), 2) AS national_share_pct
FROM fact_sales f
JOIN dim_region r ON r.region_key = f.region_key
GROUP BY r.region_name, r.state;
