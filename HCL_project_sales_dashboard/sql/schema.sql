-- =====================================================================
-- Sales Performance Dashboard : SQLite Star Schema DDL & Reporting Views
-- Mirrors oracle/01_ddl_oracle.sql using identical table/column names.
-- =====================================================================

DROP VIEW IF EXISTS v_bi_regional_metrics;
DROP VIEW IF EXISTS v_bi_product_performance_ranking;
DROP VIEW IF EXISTS v_bi_monthly_sales_trend;
DROP VIEW IF EXISTS v_bi_sales_fact_conformed;
DROP TABLE IF EXISTS fact_sales;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_customer;
DROP TABLE IF EXISTS dim_product;
DROP TABLE IF EXISTS dim_region;

CREATE TABLE dim_region (
    region_key   INTEGER PRIMARY KEY,
    region_name  TEXT NOT NULL,
    state        TEXT NOT NULL,
    city         TEXT NOT NULL,
    UNIQUE (region_name, state, city)
);

CREATE TABLE dim_product (
    product_key       INTEGER PRIMARY KEY,
    product_name      TEXT NOT NULL UNIQUE,
    product_category  TEXT NOT NULL
);

CREATE TABLE dim_date (
    date_key     INTEGER PRIMARY KEY,
    full_date    TEXT NOT NULL UNIQUE,
    year_num     INTEGER NOT NULL,
    quarter_num  INTEGER NOT NULL CHECK (quarter_num BETWEEN 1 AND 4),
    month_num    INTEGER NOT NULL CHECK (month_num BETWEEN 1 AND 12),
    month_name   TEXT NOT NULL,
    year_month   TEXT NOT NULL,
    day_name     TEXT NOT NULL
);

CREATE TABLE dim_customer (
    customer_key     INTEGER PRIMARY KEY,
    customer_id      TEXT NOT NULL UNIQUE,
    gender           TEXT NOT NULL CHECK (gender IN ('Male', 'Female', 'Unknown')),
    age              INTEGER,
    income           REAL,
    primary_segment  TEXT NOT NULL,
    age_group        TEXT NOT NULL,
    income_bracket   TEXT NOT NULL
);

CREATE TABLE fact_sales (
    sales_key           INTEGER PRIMARY KEY,
    transaction_id      TEXT NOT NULL UNIQUE,
    date_key            INTEGER NOT NULL REFERENCES dim_date(date_key),
    delivery_date_key   INTEGER REFERENCES dim_date(date_key),
    customer_key        INTEGER NOT NULL REFERENCES dim_customer(customer_key),
    product_key         INTEGER NOT NULL REFERENCES dim_product(product_key),
    region_key          INTEGER NOT NULL REFERENCES dim_region(region_key),
    customer_segment    TEXT NOT NULL CHECK (customer_segment IN ('Consumer', 'Corporate', 'Home Office')),
    payment_method      TEXT NOT NULL,
    delivery_mode       TEXT NOT NULL,
    quantity            INTEGER NOT NULL CHECK (quantity > 0),
    unit_price          REAL NOT NULL CHECK (unit_price > 0),
    gross_sales         REAL NOT NULL CHECK (gross_sales > 0),
    discount            REAL NOT NULL CHECK (discount BETWEEN 0 AND 1),
    discount_amount     REAL NOT NULL CHECK (discount_amount >= 0),
    sales               REAL NOT NULL CHECK (sales > 0),
    cost                REAL NOT NULL CHECK (cost >= 0),
    profit              REAL NOT NULL,
    customer_rating     REAL,
    satisfaction_level  TEXT NOT NULL,
    returned            TEXT NOT NULL CHECK (returned IN ('Yes', 'No')),
    delivery_days       INTEGER
);

CREATE INDEX idx_fact_date     ON fact_sales(date_key);
CREATE INDEX idx_fact_product  ON fact_sales(product_key);
CREATE INDEX idx_fact_region   ON fact_sales(region_key);
CREATE INDEX idx_fact_customer ON fact_sales(customer_key);

CREATE VIEW v_bi_sales_fact_conformed AS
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

CREATE VIEW v_bi_monthly_sales_trend AS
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

CREATE VIEW v_bi_product_performance_ranking AS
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

CREATE VIEW v_bi_regional_metrics AS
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
