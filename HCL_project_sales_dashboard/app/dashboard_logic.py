"""
Reusable filter, KPI, and aggregation logic for the Sales Performance Dashboard.
Reads the reconciled Star Schema view from db/sales.db (with CSV fallback).
"""
import sqlite3
from pathlib import Path
from typing import Iterable, Optional

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "sales.db"
CLEAN_DIR = ROOT / "data" / "clean"


def load_data() -> pd.DataFrame:
    """Load the conformed Star Schema sales dataset."""
    if DB_PATH.exists():
        con = sqlite3.connect(DB_PATH)
        try:
            df = pd.read_sql_query("SELECT * FROM v_bi_sales_fact_conformed", con)
        finally:
            con.close()
    else:
        fact = pd.read_csv(CLEAN_DIR / "fact_sales.csv")
        dim_date = pd.read_csv(CLEAN_DIR / "dim_date.csv")
        dim_cust = pd.read_csv(CLEAN_DIR / "dim_customer.csv")
        dim_prod = pd.read_csv(CLEAN_DIR / "dim_product.csv")
        dim_reg = pd.read_csv(CLEAN_DIR / "dim_region.csv")
        df = (
            fact.merge(dim_date, on="date_key")
            .merge(dim_cust, on="customer_key")
            .merge(dim_prod, on="product_key")
            .merge(dim_reg, on="region_key")
        )

    df["order_date"] = pd.to_datetime(df["full_date"], format="%Y-%m-%d")
    return df


def apply_filters(
    df: pd.DataFrame,
    start_date: Optional[pd.Timestamp] = None,
    end_date: Optional[pd.Timestamp] = None,
    regions: Optional[Iterable[str]] = None,
    categories: Optional[Iterable[str]] = None,
    segments: Optional[Iterable[str]] = None,
) -> pd.DataFrame:
    """Apply interactive slicer filters to the conformed dataframe."""
    out = df
    if start_date is not None:
        out = out[out["order_date"] >= pd.Timestamp(start_date)]
    if end_date is not None:
        out = out[out["order_date"] <= pd.Timestamp(end_date)]
    if regions is not None:
        reg_list = list(regions)
        out = out[out["region_name"].isin(reg_list)]
    if categories is not None:
        cat_list = list(categories)
        out = out[out["product_category"].isin(cat_list)]
    if segments is not None:
        seg_list = list(segments)
        out = out[out["customer_segment"].isin(seg_list)]
    return out


def compute_kpis(df: pd.DataFrame) -> dict:
    """Compute core executive KPIs for the filtered dataset."""
    total_orders = int(len(df))
    if total_orders == 0:
        return {
            "total_sales": 0.0,
            "total_gross_sales": 0.0,
            "total_profit": 0.0,
            "total_orders": 0,
            "total_units": 0,
            "unique_customers": 0,
            "aov": 0.0,
            "margin_pct": 0.0,
            "return_rate_pct": 0.0,
        }
    total_sales = round(float(df["sales"].sum()), 2)
    total_gross = round(float(df["gross_sales"].sum()), 2)
    total_profit = round(float(df["profit"].sum()), 2)
    total_units = int(df["quantity"].sum())
    unique_customers = int(df["customer_id"].nunique())
    return_cnt = int((df["returned"] == "Yes").sum())
    return {
        "total_sales": total_sales,
        "total_gross_sales": total_gross,
        "total_profit": total_profit,
        "total_orders": total_orders,
        "total_units": total_units,
        "unique_customers": unique_customers,
        "aov": round(total_sales / total_orders, 2),
        "margin_pct": round(100.0 * total_profit / total_sales, 2),
        "return_rate_pct": round(100.0 * return_cnt / total_orders, 2),
    }


def monthly_trend(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate monthly net sales, profit, and 3-month moving average."""
    if df.empty:
        return pd.DataFrame(columns=["year_month", "monthly_sales", "monthly_profit", "orders", "moving_avg_3m"])
    mo = (
        df.groupby("year_month", as_index=False)
        .agg(monthly_sales=("sales", "sum"), monthly_profit=("profit", "sum"), orders=("sales_key", "count"))
        .sort_values("year_month")
    )
    mo["moving_avg_3m"] = mo["monthly_sales"].rolling(window=3, min_periods=1).mean().round(2)
    return mo


def top_products(df: pd.DataFrame, n: int = 10) -> pd.DataFrame:
    """Return Top N products sorted by total net sales descending."""
    if df.empty:
        return pd.DataFrame(columns=["product_name", "product_category", "total_sales", "total_profit", "units_sold", "margin_pct"])
    tp = (
        df.groupby(["product_name", "product_category"], as_index=False)
        .agg(total_sales=("sales", "sum"), total_profit=("profit", "sum"), units_sold=("quantity", "sum"))
        .sort_values("total_sales", ascending=False)
        .head(n)
    )
    tp["margin_pct"] = (100.0 * tp["total_profit"] / tp["total_sales"]).round(2)
    return tp
