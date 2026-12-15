"""
Automated Pipeline & Reconciliation Tests.
Run:
    python tests/test_pipeline.py
"""
import json
import sqlite3
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import dashboard_logic as dl  # noqa: E402
CLEAN = ROOT / "data" / "clean"
REPORTS = ROOT / "reports"

fact = pd.read_csv(CLEAN / "fact_sales.csv")
dim_date = pd.read_csv(CLEAN / "dim_date.csv")
dim_cust = pd.read_csv(CLEAN / "dim_customer.csv")
dim_prod = pd.read_csv(CLEAN / "dim_product.csv")
dim_reg = pd.read_csv(CLEAN / "dim_region.csv")
raw = pd.read_csv(ROOT / "data" / "raw" / "retail_customer_sales_dataset.csv", dtype=str)
truth = json.loads((ROOT / "data" / "raw" / "source_truth.json").read_text(encoding="utf-8"))
kpis = json.loads((REPORTS / "kpis.json").read_text(encoding="utf-8"))
con = sqlite3.connect(ROOT / "db" / "sales.db")


def test_no_duplicate_transaction_ids():
    assert fact["sales_key"].is_unique
    assert fact["transaction_id"].is_unique
    assert len(fact) == 7000


def test_raw_dedup_reconciliation():
    assert len(raw) - truth["duplicates_removed"] == len(fact)


def test_no_missing_required_fields():
    req = ["transaction_id", "date_key", "customer_key", "product_key", "region_key",
           "customer_segment", "quantity", "unit_price", "discount", "sales", "cost", "profit", "returned"]
    assert fact[req].isna().sum().sum() == 0


def test_no_negative_or_zero_amounts():
    assert (fact["sales"] > 0).all()
    assert (fact["unit_price"] > 0).all()
    assert (fact["quantity"] > 0).all()
    assert (fact["cost"] >= 0).all()


def test_discount_recovered_in_unit_interval():
    assert fact["discount"].between(0, 1).all()


def test_age_outliers_cleaned():
    valid_ages = dim_cust["age"].dropna()
    assert ((valid_ages >= 18) & (valid_ages <= 100)).all()


def test_dates_normalized_and_chronological():
    parsed = pd.to_datetime(dim_date["full_date"], format="%Y-%m-%d", errors="raise")
    assert parsed.notna().all()
    valid_dd = fact["delivery_date_key"].dropna()
    mask = fact["delivery_date_key"].notna()
    assert (fact.loc[mask, "delivery_date_key"] >= fact.loc[mask, "date_key"]).all()
    assert len(valid_dd) > 0


def test_referential_integrity():
    assert fact["date_key"].isin(dim_date["date_key"]).all()
    assert fact["customer_key"].isin(dim_cust["customer_key"]).all()
    assert fact["product_key"].isin(dim_prod["product_key"]).all()
    assert fact["region_key"].isin(dim_reg["region_key"]).all()


def test_region_slicer_exactly_four_clean_values():
    assert sorted(dim_reg["region_name"].unique().tolist()) == ["East", "North", "South", "West"]


def test_region_slicer_totals_match_grand_total():
    q3 = pd.read_csv(REPORTS / "query_results" / "q3_region_performance.csv")
    assert abs(float(q3["total_sales"].sum()) - float(fact["sales"].sum())) < 0.05


def test_python_equals_sql_row_count_and_sales():
    sql_cnt, sql_sales = con.execute("SELECT COUNT(*), SUM(sales) FROM fact_sales").fetchone()
    assert sql_cnt == len(fact)
    assert abs(float(sql_sales) - float(fact["sales"].sum())) < 0.01


def test_total_sales_within_0_1_percent_of_source():
    diff_pct = 100.0 * abs(float(fact["sales"].sum()) - truth["valid_total_sales"]) / truth["valid_total_sales"]
    assert diff_pct <= 0.1, f"diff_pct={diff_pct:.6f}%"


def test_sql_views_match_fact_table():
    view_cnt, view_sales = con.execute("SELECT COUNT(*), SUM(sales) FROM v_bi_sales_fact_conformed").fetchone()
    assert view_cnt == len(fact)
    assert abs(float(view_sales) - float(fact["sales"].sum())) < 0.01


def test_top10_products_sorted():
    q1 = pd.read_csv(REPORTS / "query_results" / "q1_top10_products.csv")
    assert len(q1) == 10
    assert q1["total_sales"].is_monotonic_decreasing


def test_monthly_trend_24_months_sums_to_total():
    q2 = pd.read_csv(REPORTS / "query_results" / "q2_monthly_trend_mom.csv")
    assert len(q2) == 24
    assert abs(float(q2["monthly_sales"].sum()) - float(fact["sales"].sum())) < 0.05


def test_kpis_json_matches_fact():
    assert abs(kpis["total_net_sales"] - float(fact["sales"].sum())) < 0.01
    assert kpis["total_orders"] == len(fact)
    assert kpis["total_units"] == int(fact["quantity"].sum())


def test_dashboard_logic_matches_sql_and_slicers():
    df_dash = dl.load_data()
    dash_kpis = dl.compute_kpis(df_dash)
    sql_total = float(con.execute("SELECT SUM(sales) FROM fact_sales").fetchone()[0])
    assert abs(dash_kpis["total_sales"] - sql_total) < 0.01
    reg_sum = sum(dl.compute_kpis(dl.apply_filters(df_dash, regions=[r]))["total_sales"] for r in ["East", "North", "South", "West"])
    assert abs(reg_sum - sql_total) < 0.05


def run_all() -> None:
    tests = [
        ("T01 No duplicate Transaction_IDs", test_no_duplicate_transaction_ids),
        ("T02 Raw row count minus 84 duplicates = 7,000", test_raw_dedup_reconciliation),
        ("T03 Zero missing required FK/financial fields", test_no_missing_required_fields),
        ("T04 Positive Sales, Unit_Price, Quantity", test_no_negative_or_zero_amounts),
        ("T05 Recovered Discounts strictly in [0, 1]", test_discount_recovered_in_unit_interval),
        ("T06 Age outliers (<18 or >100) remediated", test_age_outliers_cleaned),
        ("T07 Multi-format dates normalized & Delivery >= Order", test_dates_normalized_and_chronological),
        ("T08 Star Schema referential integrity (0 orphans)", test_referential_integrity),
        ("T09 Region slicer has exactly 4 clean regions", test_region_slicer_exactly_four_clean_values),
        ("T10 Regional slice totals sum to 100% grand total", test_region_slicer_totals_match_grand_total),
        ("T11 Python CSV totals equal SQLite totals", test_python_equals_sql_row_count_and_sales),
        ("T12 Total Sales within 0.1% of source truth", test_total_sales_within_0_1_percent_of_source),
        ("T13 SQL reporting views match fact_sales", test_sql_views_match_fact_table),
        ("T14 Top 10 products query returns 10 sorted rows", test_top10_products_sorted),
        ("T15 Monthly trend has 24 months summing to total", test_monthly_trend_24_months_sums_to_total),
        ("T16 KPI JSON matches fact_sales metrics", test_kpis_json_matches_fact),
        ("T17 Streamlit dashboard_logic matches SQL & slicers", test_dashboard_logic_matches_sql_and_slicers),
    ]
    rows = []
    failed = 0
    for name, fn in tests:
        try:
            fn()
            rows.append({"test_name": name, "status": "PASS", "detail": "OK"})
            print(f"[PASS] {name}")
        except Exception as exc:
            failed += 1
            rows.append({"test_name": name, "status": "FAIL", "detail": str(exc)})
            print(f"[FAIL] {name}: {exc}")

    pd.DataFrame(rows).to_csv(REPORTS / "test_results.csv", index=False)
    print(f"\nSummary: {len(tests) - failed}/{len(tests)} PASSED")
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    run_all()
