# Oracle 19c / APEX Load Instructions (SQL*Loader & Data Workshop)

## Load Order (Respecting Foreign Key Dependencies)
Load the cleaned Star Schema CSVs from `data/clean/` in this exact sequence:
1. `dim_region.csv` -> `dim_region` (48 rows)
2. `dim_product.csv` -> `dim_product` (25 rows)
3. `dim_date.csv` -> `dim_date` (731 rows)
4. `dim_customer.csv` -> `dim_customer` (1,576 rows)
5. `fact_sales.csv` -> `fact_sales` (7,000 rows)

## Option A: Oracle APEX SQL Workshop (Recommended for Academic Evaluation)
1. Open **SQL Workshop > SQL Scripts** and run `oracle/01_ddl_oracle.sql`.
2. Open **SQL Workshop > Utilities > Data Workshop > Load Data**.
3. Upload each CSV in the 1-to-5 order above, matching column headers 1:1.
4. Execute `oracle/04_reconciliation.sql` to verify `7,000` rows and `76,731,189.27` net sales.
5. Run queries from `oracle/03_queries_oracle.sql` one statement at a time.

## Option B: SQL*Loader Control File Example (`fact_sales.ctl`)
```text
LOAD DATA
INFILE 'data/clean/fact_sales.csv'
BADFILE 'fact_sales.bad'
DISCARDFILE 'fact_sales.dsc'
INTO TABLE fact_sales
APPEND
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
  sales_key, transaction_id, date_key, delivery_date_key,
  customer_key, product_key, region_key, customer_segment,
  payment_method, delivery_mode, quantity, unit_price,
  gross_sales, discount, discount_amount, sales, cost, profit,
  customer_rating, satisfaction_level, returned, delivery_days
)
```
Run: `sqlldr userid=USER/PASS@ORCLPDB control=fact_sales.ctl skip=1`
