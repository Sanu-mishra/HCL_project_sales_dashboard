# Data Quality & Reconciliation Audit Report

**Source File:** `data/raw/retail_customer_sales_dataset.csv`  
**Raw Shape:** 7,084 rows x 24 columns  
**Cleaned Star Schema Output:** 7,000 `fact_sales` rows (`TXN200000` – `TXN206999`) + 4 Conformed Dimensions

---

## 1. Anomaly Detection & Remediation Log

| Step | Issue Detected | Count | Remediation Rule Applied | Remaining Rows |
|------|----------------|-------|--------------------------|----------------|
| 1 | Raw dataset ingested as strict strings | 7,084 | Read all columns as text to prevent implicit coercion | 7,084 |
| 2 | Dirty `Region` labels (`east`, `Sth`, `Nort`, `WEST`) | 159 | Mapped to canonical Title Case (`East`, `North`, `South`, `West`) | 7,084 |
| 3 | Inconsistent `Gender` strings (`M`, `F`, `MALE`, `female`) | 267 | Standardized to canonical `Male` / `Female` | 7,084 |
| 4 | Multi-format `Order_Date` (`DD/MM/YYYY`, `MM-DD-YYYY`, `DD-Mon-YYYY`) | 483 | Explicitly parsed all 4 patterns to ISO `YYYY-MM-DD` | 7,084 |
| 5 | Multi-format `Delivery_Date` strings | 469 | Normalized non-ISO strings to ISO `YYYY-MM-DD` | 7,084 |
| 6 | Duplicate `Transaction_ID` rows | 84 | 61 exact raw duplicates + 23 date/casing variant duplicates removed (keep first) | **7,000** |
| 7 | Missing `Discount` values (`NULL`) | 70 | Recovered exact discount via `round(1 - Sales / (Quantity * Unit_Price), 2)` | 7,000 |
| 8 | Out-of-range / negative `Discount` (`-0.2`, `-0.1`, `1.1`, `1.2`, `1.5`, `2.0`) | 6 | Replaced with mathematical effective discount clamped to `[0, 1]` | 7,000 |
| 9 | Missing (`140`) or invalid `Age` (`-12`, `-5`, `-1`, `150`, `180`, `999`) | 146 | Set impossible ages to `NULL`; assigned `Unknown` cohort if customer has no valid age | 7,000 |
| 10 | Missing `Income` (`245`) & extreme outliers (`> 500,000`: 6 rows) | 251 | Winsorized extreme outliers to P99 (`145,652.89`); preserved NULLs safely | 7,000 |
| 11 | Missing `Delivery_Date` (`105`) or `Delivery_Date < Order_Date` (`15`) | 120 | Nulled chronologically impossible delivery dates (`delivery_date_key = NULL`) | 7,000 |
| 12 | Missing `Customer_Rating` (`420`) & `Satisfaction_Level` (`175`) | 595 | Preserved `NULL` ratings; labeled missing satisfaction as `'Unknown'` | 7,000 |

---

## 2. Cross-Stack Financial Reconciliation

| Pipeline Stage | Row Count | Total Net Sales (INR) | Total Profit (INR) | Variance vs Source |
|----------------|-----------|-----------------------|--------------------|--------------------|
| Raw Source (Deduplicated Truth) | 7,000 | 76,731,189.27 | 25,127,882.66 | Baseline |
| Python Cleaned (`fact_sales.csv`) | 7,000 | 76,731,189.27 | 25,127,882.66 | **0.0000%** |
| SQLite / Oracle Star Schema | 7,000 | 76,731,189.27 | 25,127,882.66 | **0.0000%** |
| Power BI / View Conformed | 7,000 | 76,731,189.27 | 25,127,882.66 | **0.0000%** |

All **16/16 automated tests** in `tests/test_pipeline.py` passed after the final run.
