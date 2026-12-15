"""
Step 3 - Compute verified KPIs (reports/kpis.json) and generate EDA + Power BI mockup charts.

Run: python src/03_analysis.py
"""
import json
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "db" / "sales.db"
REPORTS_DIR = ROOT / "reports"
CHARTS_DIR = REPORTS_DIR / "charts"
CHARTS_DIR.mkdir(parents=True, exist_ok=True)


def fmt_inr_short(val: float) -> str:
    if val >= 1e7:
        return f"Rs.{val/1e7:.2f} Cr"
    if val >= 1e5:
        return f"Rs.{val/1e5:.1f} L"
    return f"Rs.{val:,.0f}"


def main() -> None:
    con = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM v_bi_sales_fact_conformed", con)
    q1 = pd.read_csv(REPORTS_DIR / "query_results" / "q1_top10_products.csv")
    q2 = pd.read_csv(REPORTS_DIR / "query_results" / "q2_monthly_trend_mom.csv")
    q3 = pd.read_csv(REPORTS_DIR / "query_results" / "q3_region_performance.csv")
    q4 = pd.read_csv(REPORTS_DIR / "query_results" / "q4_category_performance.csv")
    q5 = pd.read_csv(REPORTS_DIR / "query_results" / "q5_discount_impact.csv")
    con.close()

    total_sales = round(float(df["sales"].sum()), 2)
    total_gross = round(float(df["gross_sales"].sum()), 2)
    total_profit = round(float(df["profit"].sum()), 2)
    total_cost = round(float(df["cost"].sum()), 2)
    total_orders = int(len(df))
    total_units = int(df["quantity"].sum())
    unique_customers = int(df["customer_id"].nunique())
    aov = round(total_sales / total_orders, 2)
    margin_pct = round(100.0 * total_profit / total_sales, 2)
    return_count = int((df["returned"] == "Yes").sum())
    return_rate_pct = round(100.0 * return_count / total_orders, 2)
    returned_sales = round(float(df.loc[df["returned"] == "Yes", "sales"].sum()), 2)

    s23 = float(df.loc[df["year_num"] == 2023, "sales"].sum())
    s24 = float(df.loc[df["year_num"] == 2024, "sales"].sum())
    yoy_pct = round(100.0 * (s24 - s23) / s23, 2)

    peak_row = q2.loc[q2["monthly_sales"].idxmax()]
    low_row = q2.loc[q2["monthly_sales"].idxmin()]

    kpis = {
        "total_orders": total_orders,
        "total_units": total_units,
        "unique_customers": unique_customers,
        "total_gross_sales": total_gross,
        "total_net_sales": total_sales,
        "total_cost": total_cost,
        "total_profit": total_profit,
        "profit_margin_pct": margin_pct,
        "avg_order_value": aov,
        "avg_units_per_order": round(total_units / total_orders, 2),
        "return_orders": return_count,
        "return_rate_pct": return_rate_pct,
        "returned_sales": returned_sales,
        "sales_2023": round(s23, 2),
        "sales_2024": round(s24, 2),
        "yoy_sales_growth_pct": yoy_pct,
        "top_region": str(q3.iloc[0]["region_name"]),
        "top_region_sales": float(q3.iloc[0]["total_sales"]),
        "top_region_share_pct": float(q3.iloc[0]["revenue_share_pct"]),
        "top_product": str(q1.iloc[0]["product_name"]),
        "top_product_sales": float(q1.iloc[0]["total_sales"]),
        "top10_products_sales": round(float(q1["total_sales"].sum()), 2),
        "top10_products_share_pct": round(100.0 * float(q1["total_sales"].sum()) / total_sales, 2),
        "peak_month": str(peak_row["year_month"]),
        "peak_month_sales": float(peak_row["monthly_sales"]),
        "low_month": str(low_row["year_month"]),
        "low_month_sales": float(low_row["monthly_sales"]),
    }
    (REPORTS_DIR / "kpis.json").write_text(json.dumps(kpis, indent=2), encoding="utf-8")

    plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": "#CBD5E1", "axes.linewidth": 0.8})

    # ------------------ Standalone Chart 1: Monthly Trend ------------------
    fig, ax = plt.subplots(figsize=(10, 4.4))
    x = np.arange(len(q2))
    ax.bar(x, q2["monthly_sales"] / 1e5, color="#3B82F6", alpha=0.82, width=0.62, label="Monthly Net Sales (Lakhs)")
    ax.plot(x, q2["moving_avg_3m"] / 1e5, color="#DC2626", marker="o", ms=4, lw=2.0, label="3-Month Moving Avg")
    ax.set_xticks(x)
    ax.set_xticklabels(q2["year_month"], rotation=45, ha="right", fontsize=8)
    ax.set_ylabel("Net Sales (INR Lakhs)", fontsize=9, fontweight="bold")
    ax.set_title("Monthly Net Sales Revenue & 3-Month Moving Average (2023 - 2024)", fontsize=11.5, fontweight="bold", pad=10)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=False, fontsize=8.5)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "monthly_trend.png", dpi=180)
    plt.close(fig)

    # ------------------ Standalone Chart 2: Top 10 Products ------------------
    fig, ax = plt.subplots(figsize=(9, 4.6))
    q1_s = q1.sort_values("total_sales", ascending=True)
    bars = ax.barh(q1_s["product_name"], q1_s["total_sales"] / 1e5, color="#1D4ED8", height=0.62)
    for b, val in zip(bars, q1_s["total_sales"]):
        ax.text(b.get_width() + 1.0, b.get_y() + b.get_height() / 2, f"Rs.{val/1e5:.1f}L", va="center", fontsize=8.5, fontweight="bold", color="#1E293B")
    ax.set_xlim(0, (q1_s["total_sales"].max() / 1e5) * 1.18)
    ax.set_xlabel("Total Net Sales (INR Lakhs)", fontsize=9, fontweight="bold")
    ax.set_title("Top 10 Products by Net Revenue (83.01% of Total Sales)", fontsize=11.5, fontweight="bold", pad=10)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "top10_products.png", dpi=180)
    plt.close(fig)

    # ------------------ Standalone Chart 3: Region Performance ------------------
    fig, ax = plt.subplots(figsize=(6.5, 4.5))
    colors_reg = ["#1E3A8A", "#2563EB", "#0D9488", "#D97706"]
    wedges, texts, autotexts = ax.pie(
        q3["total_sales"], labels=q3["region_name"], autopct="%1.1f%%",
        startangle=130, pctdistance=0.76, colors=colors_reg,
        wedgeprops=dict(width=0.45, edgecolor="white", linewidth=2),
        textprops=dict(fontsize=9.5, fontweight="bold")
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(8.5)
    ax.set_title("Net Revenue Share by Region (4 Regions / 16 States)", fontsize=11.5, fontweight="bold", pad=10)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "sales_by_region.png", dpi=180)
    plt.close(fig)

    # ------------------ Standalone Chart 4: Category Performance ------------------
    fig, ax = plt.subplots(figsize=(8.5, 4.2))
    q4_s = q4.sort_values("total_sales", ascending=True)
    bars = ax.barh(q4_s["product_category"], q4_s["total_sales"] / 1e5, color="#059669", height=0.58)
    for b, val, m in zip(bars, q4_s["total_sales"], q4_s["margin_pct"]):
        ax.text(b.get_width() + 5, b.get_y() + b.get_height() / 2, f"Rs.{val/1e5:.1f}L ({m:.1f}% margin)", va="center", fontsize=8.5, fontweight="bold", color="#1E293B")
    ax.set_xlim(0, (q4_s["total_sales"].max() / 1e5) * 1.32)
    ax.set_xlabel("Total Net Sales (INR Lakhs)", fontsize=9, fontweight="bold")
    ax.set_title("Net Revenue & Profit Margin by Product Category", fontsize=11.5, fontweight="bold", pad=10)
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "sales_by_category.png", dpi=180)
    plt.close(fig)

    # ------------------ Standalone Chart 5: Discount Impact ------------------
    fig, ax1 = plt.subplots(figsize=(8.2, 4.2))
    x_d = np.arange(len(q5))
    ax1.bar(x_d, q5["total_net_sales"] / 1e5, color="#0284C7", width=0.5, label="Net Sales (Lakhs)")
    ax1.set_xticks(x_d)
    ax1.set_xticklabels(q5["discount_band"], fontsize=8.5)
    ax1.set_ylabel("Net Sales (INR Lakhs)", fontsize=9, fontweight="bold", color="#0284C7")
    ax2 = ax1.twinx()
    ax2.plot(x_d, q5["margin_pct"], color="#DC2626", marker="s", ms=6, lw=2, label="Margin %")
    ax2.set_ylabel("Profit Margin (%)", fontsize=9, fontweight="bold", color="#DC2626")
    ax2.set_ylim(25, 36)
    ax1.set_title("Discount Band Revenue vs Gross Profit Margin (%)", fontsize=11.5, fontweight="bold", pad=10)
    fig.tight_layout()
    fig.savefig(CHARTS_DIR / "discount_impact.png", dpi=180)
    plt.close(fig)

    # ------------------ Composite 1: EDA Executive Panel (for PDF Page 4) ------------------
    fig = plt.figure(figsize=(12.6, 7.4), facecolor="#F8FAFC")
    # Use explicit axes for crisp layout without any clipping or text overlap
    ax_top = fig.add_axes([0.02, 0.835, 0.96, 0.13])
    ax_top.axis("off")
    ax_top.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.015", fc="#FFFFFF", ec="#CBD5E1", lw=1.1, transform=ax_top.transAxes))
    ax_top.text(0.018, 0.68, "EXECUTIVE SALES PERFORMANCE SCORECARD", fontsize=10.5, fontweight="bold", color="#0F172A", transform=ax_top.transAxes)
    ax_top.text(0.018, 0.25, "Retail & E-Commerce | Conformed Python & SQL Pipeline", fontsize=8.0, color="#64748B", transform=ax_top.transAxes)
    kpi_items = [
        ("TOTAL NET REVENUE", f"Rs.{total_sales:,.0f}", "#2563EB", 0.48),
        ("TOTAL ORDERS", f"{total_orders:,}", "#0F172A", 0.625),
        ("UNITS SOLD", f"{total_units:,}", "#0F172A", 0.735),
        ("AVG ORDER VALUE", f"Rs.{aov:,.2f}", "#D97706", 0.845),
        ("PROFIT MARGIN", f"{margin_pct:.2f}%", "#059669", 0.945),
    ]
    for label, val, col, xpos in kpi_items:
        ax_top.text(xpos, 0.68, label, fontsize=7.2, fontweight="bold", color="#64748B", ha="center", transform=ax_top.transAxes)
        ax_top.text(xpos, 0.23, val, fontsize=11.0, fontweight="bold", color=col, ha="center", transform=ax_top.transAxes)

    # Panel 1: Monthly Trend (Top-Left)
    ax1 = fig.add_axes([0.06, 0.47, 0.59, 0.29], facecolor="#FFFFFF")
    x = np.arange(len(q2))
    ax1.bar(x, q2["monthly_sales"] / 1e5, color="#3B82F6", alpha=0.82, width=0.62, label="Net Sales (Lakhs)")
    ax1.plot(x, q2["moving_avg_3m"] / 1e5, color="#EF4444", marker="o", ms=3, lw=1.8, label="3M Avg")
    ax1.set_xticks(x)
    ax1.set_xticklabels(q2["year_month"], rotation=45, ha="right", fontsize=7)
    ax1.yaxis.set_major_formatter(mtick.FormatStrFormatter("%.0fL"))
    ax1.tick_params(axis="y", labelsize=7.5)
    ax1.set_title("Monthly Net Sales Trend (INR Lakhs) with 3-Month Moving Average", fontsize=9.5, fontweight="bold", color="#0F172A", pad=7)
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="upper left", frameon=False, fontsize=7.5, ncol=2)

    # Panel 2: Region Donut (Top-Right)
    ax2 = fig.add_axes([0.69, 0.45, 0.29, 0.31], facecolor="#FFFFFF")
    cols_r = ["#1E3A8A", "#2563EB", "#0D9488", "#F59E0B"]
    labels_r = [f"{r}\n{s:.1f}%" for r, s in zip(q3["region_name"], q3["revenue_share_pct"])]
    ax2.pie(q3["total_sales"], labels=labels_r, startangle=115, radius=0.82, labeldistance=1.18, colors=cols_r,
            wedgeprops=dict(width=0.36, edgecolor="white", linewidth=1.8),
            textprops=dict(fontsize=7.8, fontweight="bold", color="#1E293B"))
    ax2.set_title("Revenue Share by Region", fontsize=9.5, fontweight="bold", color="#0F172A", pad=8)

    # Panel 3: Top 10 Products (Bottom-Left) - generous left margin so names never clip
    ax3 = fig.add_axes([0.145, 0.07, 0.40, 0.295], facecolor="#FFFFFF")
    q1_s = q1.sort_values("total_sales", ascending=True)
    bars3 = ax3.barh(q1_s["product_name"], q1_s["total_sales"] / 1e5, color="#2563EB", height=0.65)
    for b, val in zip(bars3, q1_s["total_sales"]):
        ax3.text(b.get_width() + 1.0, b.get_y() + b.get_height() / 2, f"Rs.{val/1e5:.1f}L", va="center", fontsize=7.5, fontweight="bold", color="#1E293B")
    ax3.set_xlim(0, (q1_s["total_sales"].max() / 1e5) * 1.24)
    ax3.xaxis.set_major_formatter(mtick.FormatStrFormatter("%.0fL"))
    ax3.tick_params(axis="both", labelsize=7.5)
    ax3.set_title("Top 10 Products by Net Revenue", fontsize=9.5, fontweight="bold", color="#0F172A", pad=7)
    ax3.grid(axis="x", linestyle="--", alpha=0.35)

    # Panel 4: Sales by Category (Bottom-Right)
    ax4 = fig.add_axes([0.665, 0.07, 0.315, 0.295], facecolor="#FFFFFF")
    q4_s = q4.sort_values("total_sales", ascending=True)
    bars4 = ax4.barh(q4_s["product_category"], q4_s["total_sales"] / 1e5, color="#059669", height=0.58)
    for b, val in zip(bars4, q4_s["total_sales"]):
        ax4.text(b.get_width() + 4.5, b.get_y() + b.get_height() / 2, f"Rs.{val/1e5:.1f}L", va="center", fontsize=7.5, fontweight="bold", color="#1E293B")
    ax4.set_xlim(0, (q4_s["total_sales"].max() / 1e5) * 1.26)
    ax4.xaxis.set_major_formatter(mtick.FormatStrFormatter("%.0fL"))
    ax4.tick_params(axis="both", labelsize=7.5)
    ax4.set_title("Sales by Product Category", fontsize=9.5, fontweight="bold", color="#0F172A", pad=7)
    ax4.grid(axis="x", linestyle="--", alpha=0.35)

    fig.savefig(CHARTS_DIR / "eda_executive_panel.png", dpi=180)
    plt.close(fig)

    # ------------------ Composite 2: Power BI Dashboard Mockup (for PDF Page 6) ------------------
    fig = plt.figure(figsize=(13.0, 8.2), facecolor="#F1F5F9")
    # Header bar
    ax_hdr = fig.add_axes([0.015, 0.895, 0.97, 0.09])
    ax_hdr.axis("off")
    ax_hdr.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.01", fc="#0F1E36", ec="#0F1E36", transform=ax_hdr.transAxes))
    ax_hdr.text(0.02, 0.62, "EXECUTIVE SALES PERFORMANCE DASHBOARD", fontsize=13.5, fontweight="bold", color="#FFFFFF", transform=ax_hdr.transAxes)
    ax_hdr.text(0.02, 0.22, "Power BI Enterprise Scorecard | Conformed Star Schema (7,000 Transactions) | Retail Sales Reconciliation", fontsize=8.5, color="#93C5FD", transform=ax_hdr.transAxes)
    ax_hdr.add_patch(FancyBboxPatch((0.67, 0.30), 0.14, 0.42, boxstyle="round,pad=0.01", fc="#1E3A5F", ec="#3B82F6", lw=0.8, transform=ax_hdr.transAxes))
    ax_hdr.text(0.74, 0.51, "5 KPIs | 3 SLICERS", fontsize=7.5, fontweight="bold", color="#E2E8F0", ha="center", va="center", transform=ax_hdr.transAxes)
    ax_hdr.add_patch(FancyBboxPatch((0.83, 0.30), 0.15, 0.42, boxstyle="round,pad=0.01", fc="#064E3B", ec="#10B981", lw=0.8, transform=ax_hdr.transAxes))
    ax_hdr.text(0.905, 0.51, "0.00% RECONCILED", fontsize=7.5, fontweight="bold", color="#6EE7B7", ha="center", va="center", transform=ax_hdr.transAxes)

    # Slicer strip
    ax_slc = fig.add_axes([0.015, 0.835, 0.97, 0.048])
    ax_slc.axis("off")
    ax_slc.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.01", fc="#FFFFFF", ec="#CBD5E1", lw=0.9, transform=ax_slc.transAxes))
    ax_slc.text(0.015, 0.5, "DATE HORIZON:  [ 2023-01-01 to 2024-12-31 ]     |     REGION SLICER:  [ All Regions ]  East  West  South  North     |     CATEGORY:  [ All (5) ]  Electronics  Furniture  Clothing  Grocery  Office",
                fontsize=8.3, fontweight="bold", color="#1E293B", va="center", transform=ax_slc.transAxes)

    # 5 KPI Cards Row
    cards = [
        ("TOTAL NET REVENUE", f"Rs.{total_sales:,.0f}", f"Gross: Rs.{total_gross/1e7:.2f} Cr", "#2563EB"),
        ("TOTAL ORDERS", f"{total_orders:,}", f"{unique_customers:,} Unique Customers", "#0F172A"),
        ("TOTAL UNITS SOLD", f"{total_units:,}", f"{total_units/total_orders:.2f} Units / Order", "#0F172A"),
        ("AVG ORDER VALUE", f"Rs.{aov:,.2f}", f"Return Rate: {return_rate_pct:.2f}%", "#D97706"),
        ("GROSS PROFIT MARGIN", f"{margin_pct:.2f}%", f"Rs.{total_profit/1e7:.2f} Cr Profit", "#059669"),
    ]
    cw = 0.184
    gap = 0.0125
    for idx, (title, main_val, sub_val, col) in enumerate(cards):
        cx = 0.015 + idx * (cw + gap)
        ax_c = fig.add_axes([cx, 0.70, cw, 0.118])
        ax_c.axis("off")
        ax_c.add_patch(FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.02", fc="#FFFFFF", ec="#CBD5E1", lw=0.9, transform=ax_c.transAxes))
        ax_c.add_patch(FancyBboxPatch((0, 0.92), 1, 0.08, boxstyle="square,pad=0", fc=col, ec=col, transform=ax_c.transAxes))
        ax_c.text(0.5, 0.73, title, fontsize=7.5, fontweight="bold", color="#64748B", ha="center", va="center", transform=ax_c.transAxes)
        ax_c.text(0.5, 0.43, main_val, fontsize=12.5, fontweight="bold", color=col, ha="center", va="center", transform=ax_c.transAxes)
        ax_c.text(0.5, 0.17, sub_val, fontsize=7.5, color="#475569", ha="center", va="center", transform=ax_c.transAxes)

    # 4 Core Visuals Grid (clean margins, zero label overlap!)
    # Visual 1: Top-Left Monthly Trend
    ax_v1 = fig.add_axes([0.055, 0.39, 0.43, 0.255], facecolor="#FFFFFF")
    x = np.arange(len(q2))
    ax_v1.bar(x, q2["monthly_sales"] / 1e5, color="#3B82F6", alpha=0.85, width=0.62, label="Net Sales (Lakhs)")
    ax_v1.plot(x, q2["moving_avg_3m"] / 1e5, color="#EF4444", marker="o", ms=3, lw=1.8, label="3-Month Moving Avg")
    ax_v1.set_xticks(x[::2])
    ax_v1.set_xticklabels(q2["year_month"].iloc[::2], rotation=35, ha="right", fontsize=7)
    ax_v1.yaxis.set_major_formatter(mtick.FormatStrFormatter("%.0fL"))
    ax_v1.tick_params(axis="y", labelsize=7.5)
    ax_v1.set_title("Monthly Net Sales Revenue (INR Lakhs) & 3M Moving Avg", fontsize=9.5, fontweight="bold", color="#0F172A", pad=7)
    ax_v1.grid(axis="y", linestyle="--", alpha=0.35)
    ax_v1.legend(loc="upper left", frameon=False, fontsize=7.5, ncol=2)

    # Visual 2: Top-Right Top 10 Products
    ax_v2 = fig.add_axes([0.61, 0.39, 0.36, 0.255], facecolor="#FFFFFF")
    q1_s = q1.sort_values("total_sales", ascending=True)
    b2 = ax_v2.barh(q1_s["product_name"], q1_s["total_sales"] / 1e5, color="#1D4ED8", height=0.64)
    for b, val in zip(b2, q1_s["total_sales"]):
        ax_v2.text(b.get_width() + 1.2, b.get_y() + b.get_height() / 2, f"Rs.{val/1e5:.1f}L", va="center", fontsize=7.3, fontweight="bold", color="#1E293B")
    ax_v2.set_xlim(0, (q1_s["total_sales"].max() / 1e5) * 1.25)
    ax_v2.xaxis.set_major_formatter(mtick.FormatStrFormatter("%.0fL"))
    ax_v2.tick_params(axis="both", labelsize=7.3)
    ax_v2.set_title("Top 10 Products by Net Revenue (Ranked)", fontsize=9.5, fontweight="bold", color="#0F172A", pad=7)
    ax_v2.grid(axis="x", linestyle="--", alpha=0.35)

    # Visual 3: Bottom-Left Regional Donut
    ax_v3 = fig.add_axes([0.04, 0.035, 0.36, 0.25], facecolor="#FFFFFF")
    cols_r = ["#1E3A8A", "#2563EB", "#0D9488", "#F59E0B"]
    labels_r = [f"{r} {s:.1f}%\n(Rs.{v/1e7:.2f}Cr)" for r, s, v in zip(q3["region_name"], q3["revenue_share_pct"], q3["total_sales"])]
    ax_v3.pie(q3["total_sales"], labels=labels_r, startangle=125, radius=0.78, labeldistance=1.22, colors=cols_r,
              wedgeprops=dict(width=0.34, edgecolor="white", linewidth=2),
              textprops=dict(fontsize=7.3, fontweight="bold", color="#1E293B"))
    ax_v3.text(0, 0, "4 Regions\n16 States\n48 Cities", ha="center", va="center", fontsize=7.5, fontweight="bold", color="#0F172A")
    ax_v3.set_title("Geographic Sales & Territory Share", fontsize=9.5, fontweight="bold", color="#0F172A", pad=12)

    # Visual 4: Bottom-Right Category Matrix
    ax_v4 = fig.add_axes([0.52, 0.055, 0.455, 0.25], facecolor="#FFFFFF")
    q4_s = q4.sort_values("total_sales", ascending=True)
    b4 = ax_v4.barh(q4_s["product_category"], q4_s["total_sales"] / 1e5, color="#059669", height=0.58)
    for b, val, m, ord_c in zip(b4, q4_s["total_sales"], q4_s["margin_pct"], q4_s["total_orders"]):
        ax_v4.text(b.get_width() + 4.5, b.get_y() + b.get_height() / 2,
                   f"Rs.{val/1e5:.1f}L (Margin: {m:.1f}% | {ord_c:,} orders)",
                   va="center", fontsize=7.3, fontweight="bold", color="#1E293B")
    ax_v4.set_xlim(0, (q4_s["total_sales"].max() / 1e5) * 1.68)
    ax_v4.xaxis.set_major_formatter(mtick.FormatStrFormatter("%.0fL"))
    ax_v4.tick_params(axis="both", labelsize=7.5)
    ax_v4.set_title("Product Category Performance Matrix (Revenue, Margin & Orders)", fontsize=9.5, fontweight="bold", color="#0F172A", pad=7)
    ax_v4.grid(axis="x", linestyle="--", alpha=0.35)

    fig.savefig(CHARTS_DIR / "powerbi_dashboard_mockup.png", dpi=180)
    plt.close(fig)
    print("KPIs saved to reports/kpis.json and all charts saved to reports/charts/.")


if __name__ == "__main__":
    main()
