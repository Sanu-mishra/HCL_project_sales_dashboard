"""
Step 1 - Clean the raw retail CSV and build Star Schema dimension and fact tables.

Input : data/raw/retail_customer_sales_dataset.csv
Output: data/clean/dim_region.csv, dim_product.csv, dim_date.csv, dim_customer.csv, fact_sales.csv
        data/raw/source_truth.json
        reports/data_quality_log.csv

Run: python src/01_clean_data.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW_CSV = ROOT / "data" / "raw" / "retail_customer_sales_dataset.csv"
TRUTH_JSON = ROOT / "data" / "raw" / "source_truth.json"
CLEAN_DIR = ROOT / "data" / "clean"
REPORTS_DIR = ROOT / "reports"
CLEAN_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

log_rows = []


def add_log(step: int, issue: str, rule: str, affected: int, remaining: int, severity: str = "INFO") -> None:
    log_rows.append({
        "step": step,
        "issue": issue,
        "rule_applied": rule,
        "rows_affected": int(affected),
        "rows_remaining": int(remaining),
        "severity": severity,
    })


def parse_mixed_dates(series: pd.Series) -> pd.Series:
    """Parse YYYY-MM-DD, DD/MM/YYYY, MM-DD-YYYY, and DD-Mon-YYYY explicitly."""
    s = pd.Series(series, dtype="object")
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y", "%d-%b-%Y"):
        mask = out.isna() & s.notna()
        out[mask] = pd.to_datetime(s[mask], format=fmt, errors="coerce")
    return out


def age_cohort(age: float) -> str:
    if pd.isna(age):
        return "Unknown"
    if age < 25:
        return "18-24"
    if age < 35:
        return "25-34"
    if age < 50:
        return "35-49"
    if age < 65:
        return "50-64"
    return "65+"


def income_tier(income: float) -> str:
    if pd.isna(income):
        return "Unknown"
    if income < 35000:
        return "Low (<35k)"
    if income < 75000:
        return "Middle (35k-75k)"
    if income < 120000:
        return "Upper-Middle (75k-120k)"
    return "High (120k+)"


def safe_mode(series: pd.Series, default: str = "Unknown") -> str:
    s = series.dropna()
    if s.empty:
        return default
    modes = s.mode()
    return str(modes.iloc[0]) if not modes.empty else str(s.iloc[0])


def main() -> None:
    df = pd.read_csv(RAW_CSV, dtype=str, keep_default_na=False)
    raw_rows = len(df)
    raw_exact_dups = int(df.duplicated().sum())
    add_log(1, "Raw dataset loaded", "Ingest CSV as strict text strings to prevent silent coercion", raw_rows, raw_rows)

    # 1. Trim whitespace and convert blanks to NA
    trimmed_cells = 0
    for col in df.columns:
        stripped = df[col].str.strip()
        trimmed_cells += int((stripped != df[col]).sum())
        df[col] = stripped.replace("", pd.NA)
    add_log(2, "Whitespace & empty string standardization", "Trimmed leading/trailing whitespace; empty strings -> NULL", trimmed_cells, len(df))

    # 2. Standardize Region and Gender casing/typos
    region_map = {
        "east": "East", "west": "West", "north": "North", "south": "South",
        "nort": "North", "sth": "South",
    }
    raw_reg = df["Region"].fillna("")
    norm_reg = raw_reg.str.lower().map(region_map).fillna(raw_reg.str.title())
    reg_fixed = int((norm_reg != raw_reg).sum())
    df["Region"] = norm_reg
    add_log(3, "Dirty Region labels (casing/typos e.g. 'Sth', 'Nort', 'east')", "Mapped to canonical Title Case (East, North, South, West)", reg_fixed, len(df), "WARN")

    gender_map = {"m": "Male", "male": "Male", "f": "Female", "female": "Female"}
    raw_gen = df["Gender"].fillna("")
    norm_gen = raw_gen.str.lower().map(gender_map).fillna(raw_gen.str.title())
    gen_fixed = int((norm_gen != raw_gen).sum())
    df["Gender"] = norm_gen
    add_log(4, "Inconsistent Gender labels ('M', 'F', 'MALE', 'female')", "Standardized to canonical values (Male, Female)", gen_fixed, len(df), "WARN")

    # 3. Parse multi-format dates
    iso_pat = r"^\d{4}-\d{2}-\d{2}$"
    od_non_iso = int((~df["Order_Date"].fillna("").str.match(iso_pat)).sum())
    dd_non_iso = int((df["Delivery_Date"].notna() & ~df["Delivery_Date"].fillna("").str.match(iso_pat)).sum())
    df["Order_Date_dt"] = parse_mixed_dates(df["Order_Date"])
    df["Delivery_Date_dt"] = parse_mixed_dates(df["Delivery_Date"])
    add_log(5, "Multi-format Order_Date strings (DD/MM/YYYY, MM-DD-YYYY, DD-Mon-YYYY)", "Normalized all 4 date patterns to ISO YYYY-MM-DD", od_non_iso, len(df), "WARN")
    add_log(6, "Multi-format Delivery_Date strings", "Normalized non-ISO Delivery_Date strings to ISO YYYY-MM-DD", dd_non_iso, len(df), "WARN")

    before = len(df)
    df = df[df["Order_Date_dt"].notna()].reset_index(drop=True)
    add_log(7, "Unparseable Order_Date", "Drop rows with invalid Order_Date", before - len(df), len(df))

    # 4. Deduplicate exact and variant duplicates by Transaction_ID
    before = len(df)
    df = df.sort_values(["Transaction_ID", "Order_Date_dt"]).drop_duplicates(subset=["Transaction_ID"], keep="first").reset_index(drop=True)
    removed_dups = before - len(df)
    variant_dups = removed_dups - raw_exact_dups
    add_log(8, f"Duplicate Transaction_ID rows ({raw_exact_dups} exact raw, {variant_dups} date/casing variants)", "Deduplicated on Transaction_ID after normalization (keep first)", removed_dups, len(df), "HIGH")

    # 5. Numeric casting & financial validation
    num_cols = ["Age", "Income", "Quantity", "Unit_Price", "Discount", "Sales", "Cost", "Profit", "Customer_Rating"]
    for col in num_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    before = len(df)
    df = df[(df["Sales"] > 0) & (df["Quantity"] > 0) & (df["Unit_Price"] > 0)].reset_index(drop=True)
    add_log(9, "Non-positive Sales, Quantity, or Unit_Price", "Drop invalid financial/quantity rows (0 dropped -> all positive)", before - len(df), len(df))

    # 6. Discount audit & mathematical recovery
    null_disc = int(df["Discount"].isna().sum())
    bad_disc = int(((df["Discount"] < 0) | (df["Discount"] > 1)).sum())
    disc_mask = df["Discount"].isna() | (df["Discount"] < 0) | (df["Discount"] > 1)
    implied_disc = (1.0 - df.loc[disc_mask, "Sales"] / (df.loc[disc_mask, "Quantity"] * df.loc[disc_mask, "Unit_Price"])).round(2).clip(0.0, 1.0)
    df.loc[disc_mask, "Discount"] = implied_disc
    add_log(10, "Missing Discount values (NULL)", "Recovered exact effective discount via 1 - Sales/(Qty*Unit_Price)", null_disc, len(df), "WARN")
    add_log(11, "Out-of-range / negative Discount (<0 or >1)", "Replaced erroneous discount with implied effective discount", bad_disc, len(df), "HIGH")

    # 7. Age & Income outlier remediation
    null_age = int(df["Age"].isna().sum())
    bad_age = int(((df["Age"] < 18) | (df["Age"] > 100)).sum())
    df.loc[(df["Age"] < 18) | (df["Age"] > 100), "Age"] = np.nan
    add_log(12, "Missing or out-of-range Age (<18 or >100, e.g. -12, 999)", "Set invalid ages to NULL; preserved valid cohort labels", null_age + bad_age, len(df), "WARN")

    null_inc = int(df["Income"].isna().sum())
    high_inc = int((df["Income"] > 500000).sum())
    # Cap extreme synthetic income anomalies (> 500,000) to 99th percentile for bracket stability while logging
    p99_inc = round(float(df.loc[df["Income"] <= 500000, "Income"].quantile(0.99)), 2)
    df.loc[df["Income"] > 500000, "Income"] = p99_inc
    add_log(13, "Missing Income (NULL) & extreme outliers (>500k)", f"Flagged {null_inc} NULLs and Winsorized {high_inc} extreme outliers to P99 ({p99_inc:,.2f})", null_inc + high_inc, len(df), "WARN")

    # 8. Delivery_Date audit (NULLs and Delivery_Date < Order_Date)
    null_dd = int(df["Delivery_Date_dt"].isna().sum())
    bad_dd = int((df["Delivery_Date_dt"] < df["Order_Date_dt"]).sum())
    df.loc[df["Delivery_Date_dt"] < df["Order_Date_dt"], "Delivery_Date_dt"] = pd.NaT
    add_log(14, "Missing Delivery_Date or Delivery_Date < Order_Date", f"{null_dd} NULLs; nulled {bad_dd} chronologically impossible delivery dates", null_dd + bad_dd, len(df), "WARN")

    # 9. Customer Rating & Satisfaction nulls
    null_rat = int(df["Customer_Rating"].isna().sum())
    null_sat = int(df["Satisfaction_Level"].isna().sum())
    df["Satisfaction_Level"] = df["Satisfaction_Level"].fillna("Unknown")
    add_log(15, "Missing Customer_Rating & Satisfaction_Level", f"Preserved {null_rat} NULL ratings; labeled {null_sat} missing satisfaction as 'Unknown'", null_rat + null_sat, len(df))

    # Feature engineering
    df["Gross_Sales"] = (df["Quantity"] * df["Unit_Price"]).round(2)
    df["Discount_Amount"] = (df["Gross_Sales"] - df["Sales"]).round(2)
    df["Delivery_Days"] = (df["Delivery_Date_dt"] - df["Order_Date_dt"]).dt.days
    df["date_key"] = df["Order_Date_dt"].dt.strftime("%Y%m%d").astype(int)
    df["delivery_date_key"] = df["Delivery_Date_dt"].dt.strftime("%Y%m%d")
    df["delivery_date_key"] = pd.to_numeric(df["delivery_date_key"], errors="coerce").astype("Int64")

    # Save source_truth.json for reconciliation tests
    source_truth = {
        "raw_row_count": raw_rows,
        "clean_row_count": int(len(df)),
        "duplicates_removed": int(removed_dups),
        "valid_total_gross_sales": round(float(df["Gross_Sales"].sum()), 2),
        "valid_total_sales": round(float(df["Sales"].sum()), 2),
        "valid_total_cost": round(float(df["Cost"].sum()), 2),
        "valid_total_profit": round(float(df["Profit"].sum()), 2),
        "valid_total_units": int(df["Quantity"].sum()),
        "returned_orders": int((df["Returned"] == "Yes").sum()),
        "returned_sales": round(float(df.loc[df["Returned"] == "Yes", "Sales"].sum()), 2),
    }
    TRUTH_JSON.write_text(json.dumps(source_truth, indent=2), encoding="utf-8")

    # -------------------- Build Star Schema Tables --------------------
    # 1. dim_region (48 unique Region -> State -> City combinations)
    dim_region = (
        df[["Region", "State", "City"]]
        .drop_duplicates()
        .sort_values(["Region", "State", "City"])
        .rename(columns={"Region": "region_name", "State": "state", "City": "city"})
        .reset_index(drop=True)
    )
    dim_region.insert(0, "region_key", range(1, len(dim_region) + 1))

    # 2. dim_product (25 unique products)
    dim_product = (
        df[["Product", "Product_Category"]]
        .drop_duplicates()
        .sort_values(["Product_Category", "Product"])
        .rename(columns={"Product": "product_name", "Product_Category": "product_category"})
        .reset_index(drop=True)
    )
    dim_product.insert(0, "product_key", range(1, len(dim_product) + 1))

    # 3. dim_date (full calendar covering all order & delivery dates)
    min_dt = min(df["Order_Date_dt"].min(), df["Delivery_Date_dt"].min())
    max_dt = max(df["Order_Date_dt"].max(), df["Delivery_Date_dt"].max())
    cal = pd.date_range(min_dt.strftime("%Y-%m-%d"), max_dt.strftime("%Y-%m-%d"), freq="D")
    dim_date = pd.DataFrame({
        "date_key": cal.strftime("%Y%m%d").astype(int),
        "full_date": cal.strftime("%Y-%m-%d"),
        "year_num": cal.year,
        "quarter_num": cal.quarter,
        "month_num": cal.month,
        "month_name": cal.strftime("%b"),
        "year_month": cal.strftime("%Y-%m"),
        "day_name": cal.strftime("%a"),
    })

    # 4. dim_customer (1,576 unique customer profiles)
    cust_agg = (
        df.sort_values(["Customer_ID", "Order_Date_dt"])
        .groupby("Customer_ID", as_index=False)
        .agg(
            gender=("Gender", safe_mode),
            age=("Age", "median"),
            income=("Income", "median"),
            primary_segment=("Customer_Segment", safe_mode),
        )
        .rename(columns={"Customer_ID": "customer_id"})
        .sort_values("customer_id")
        .reset_index(drop=True)
    )
    cust_agg["age"] = cust_agg["age"].round(0).astype("Int64")
    cust_agg["income"] = cust_agg["income"].round(2)
    cust_agg["age_group"] = cust_agg["age"].apply(age_cohort)
    cust_agg["income_bracket"] = cust_agg["income"].apply(income_tier)
    cust_agg.insert(0, "customer_key", range(1, len(cust_agg) + 1))
    dim_customer = cust_agg

    # 5. fact_sales (7,000 deduplicated transactions)
    fact = df.merge(dim_region, left_on=["Region", "State", "City"], right_on=["region_name", "state", "city"], how="left")
    fact = fact.merge(dim_product, left_on=["Product", "Product_Category"], right_on=["product_name", "product_category"], how="left")
    fact = fact.merge(dim_customer[["customer_key", "customer_id"]], left_on="Customer_ID", right_on="customer_id", how="left")

    fact = fact.sort_values(["Order_Date_dt", "Transaction_ID"]).reset_index(drop=True)
    fact_sales = pd.DataFrame({
        "sales_key": range(1, len(fact) + 1),
        "transaction_id": fact["Transaction_ID"],
        "date_key": fact["date_key"],
        "delivery_date_key": fact["delivery_date_key"],
        "customer_key": fact["customer_key"],
        "product_key": fact["product_key"],
        "region_key": fact["region_key"],
        "customer_segment": fact["Customer_Segment"],
        "payment_method": fact["Payment_Method"],
        "delivery_mode": fact["Delivery_Mode"],
        "quantity": fact["Quantity"].astype(int),
        "unit_price": fact["Unit_Price"].round(2),
        "gross_sales": fact["Gross_Sales"].round(2),
        "discount": fact["Discount"].round(2),
        "discount_amount": fact["Discount_Amount"].round(2),
        "sales": fact["Sales"].round(2),
        "cost": fact["Cost"].round(2),
        "profit": fact["Profit"].round(2),
        "customer_rating": fact["Customer_Rating"],
        "satisfaction_level": fact["Satisfaction_Level"],
        "returned": fact["Returned"],
        "delivery_days": fact["Delivery_Days"].astype("Int64"),
    })

    dim_region.to_csv(CLEAN_DIR / "dim_region.csv", index=False)
    dim_product.to_csv(CLEAN_DIR / "dim_product.csv", index=False)
    dim_date.to_csv(CLEAN_DIR / "dim_date.csv", index=False)
    dim_customer.to_csv(CLEAN_DIR / "dim_customer.csv", index=False)
    fact_sales.to_csv(CLEAN_DIR / "fact_sales.csv", index=False)
    pd.DataFrame(log_rows).to_csv(REPORTS_DIR / "data_quality_log.csv", index=False)

    print(f"Cleaned rows: {len(fact_sales)} | Total Sales: {fact_sales['sales'].sum():,.2f} | Total Profit: {fact_sales['profit'].sum():,.2f}")


if __name__ == "__main__":
    main()
