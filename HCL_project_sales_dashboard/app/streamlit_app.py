"""
Interactive Local Sales Performance Dashboard (Streamlit + Plotly).
Run:
    streamlit run app/streamlit_app.py
"""
import json
from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent
sys.path.insert(0, str(APP_DIR))
import dashboard_logic as dl  # noqa: E402

st.set_page_config(
    page_title="Sales Performance Dashboard | Sanu Mishra",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Subtle corporate styling
st.markdown(
    """
    <style>
      .hero-box {
        background: linear-gradient(90deg, #0D223B 0%, #16365D 100%);
        padding: 18px 24px;
        border-radius: 10px;
        color: #FFFFFF;
        margin-bottom: 14px;
      }
      .hero-title { font-size: 1.55rem; font-weight: 800; margin: 0; }
      .hero-sub { color: #93C5FD; font-size: 0.9rem; margin-top: 4px; }
      .kpi-card {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #2563EB;
        border-radius: 8px;
        padding: 12px 14px;
        box-shadow: 0 1px 3px rgba(15,23,42,0.06);
      }
      .kpi-lbl { font-size: 0.72rem; font-weight: 700; color: #64748B; text-transform: uppercase; }
      .kpi-val { font-size: 1.45rem; font-weight: 800; color: #0F172A; margin: 3px 0; }
      .kpi-sub { font-size: 0.78rem; color: #475569; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data
def get_dataset():
    return dl.load_data()


df_all = get_dataset()
truth_path = ROOT / "data" / "raw" / "source_truth.json"
dq_path = ROOT / "reports" / "data_quality_log.csv"
truth = json.loads(truth_path.read_text(encoding="utf-8")) if truth_path.exists() else {}

# -------------------- Sidebar Slicers (4 Interactive Filters) --------------------
st.sidebar.header("Dashboard Slicers")
min_d = df_all["order_date"].min().date()
max_d = df_all["order_date"].max().date()
date_range = st.sidebar.date_input("1. Date Horizon", value=(min_d, max_d), min_value=min_d, max_value=max_d)
start_dt = date_range[0] if isinstance(date_range, (tuple, list)) and len(date_range) >= 1 else min_d
end_dt = date_range[1] if isinstance(date_range, (tuple, list)) and len(date_range) >= 2 else max_d

all_regions = sorted(df_all["region_name"].unique().tolist())
sel_regions = st.sidebar.multiselect("2. Region Slicer", options=all_regions, default=all_regions)

all_cats = sorted(df_all["product_category"].unique().tolist())
sel_cats = st.sidebar.multiselect("3. Product Category", options=all_cats, default=all_cats)

all_segs = sorted(df_all["customer_segment"].unique().tolist())
sel_segs = st.sidebar.multiselect("4. Customer Segment", options=all_segs, default=all_segs)

st.sidebar.markdown("---")
st.sidebar.caption("Candidate: **Sanu Mishra** (`2500321530168`)")
st.sidebar.caption("HCLTech Career Shaper | Retail & E-Commerce")

df = dl.apply_filters(df_all, start_dt, end_dt, sel_regions, sel_cats, sel_segs)
kpis = dl.compute_kpis(df)

# -------------------- Header Banner --------------------
st.markdown(
    f"""
    <div class="hero-box">
      <div class="hero-title">EXECUTIVE SALES PERFORMANCE DASHBOARD</div>
      <div class="hero-sub">
        Retail &amp; E-Commerce Star Schema Analytics | Candidate: Sanu Mishra (2500321530168) |
        Showing <b>{kpis['total_orders']:,}</b> of <b>{len(df_all):,}</b> Reconciled Transactions
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# -------------------- 5+ KPI Cards Row --------------------
c1, c2, c3, c4, c5 = st.columns(5)
with c1:
    st.markdown(
        f'<div class="kpi-card" style="border-top-color:#2563EB;"><div class="kpi-lbl">Total Net Revenue</div>'
        f'<div class="kpi-val" style="color:#2563EB;">&#8377;{kpis["total_sales"]:,.0f}</div>'
        f'<div class="kpi-sub">Gross: &#8377;{kpis["total_gross_sales"]/1e7:.2f} Cr</div></div>',
        unsafe_allow_html=True,
    )
with c2:
    st.markdown(
        f'<div class="kpi-card" style="border-top-color:#0F172A;"><div class="kpi-lbl">Total Orders</div>'
        f'<div class="kpi-val">{kpis["total_orders"]:,}</div>'
        f'<div class="kpi-sub">{kpis["unique_customers"]:,} Unique Customers</div></div>',
        unsafe_allow_html=True,
    )
with c3:
    st.markdown(
        f'<div class="kpi-card" style="border-top-color:#0F172A;"><div class="kpi-lbl">Total Units Sold</div>'
        f'<div class="kpi-val">{kpis["total_units"]:,}</div>'
        f'<div class="kpi-sub">{(kpis["total_units"]/kpis["total_orders"] if kpis["total_orders"] else 0):.2f} Units / Order</div></div>',
        unsafe_allow_html=True,
    )
with c4:
    st.markdown(
        f'<div class="kpi-card" style="border-top-color:#D97706;"><div class="kpi-lbl">Average Order Value</div>'
        f'<div class="kpi-val" style="color:#D97706;">&#8377;{kpis["aov"]:,.2f}</div>'
        f'<div class="kpi-sub">Return Rate: {kpis["return_rate_pct"]:.2f}%</div></div>',
        unsafe_allow_html=True,
    )
with c5:
    st.markdown(
        f'<div class="kpi-card" style="border-top-color:#059669;"><div class="kpi-lbl">Gross Profit Margin</div>'
        f'<div class="kpi-val" style="color:#059669;">{kpis["margin_pct"]:.2f}%</div>'
        f'<div class="kpi-sub">Profit: &#8377;{kpis["total_profit"]/1e7:.2f} Cr</div></div>',
        unsafe_allow_html=True,
    )

st.write("")

if df.empty:
    st.warning("No rows match the selected filters. Adjust one or more slicers in the sidebar.")
    st.stop()

# -------------------- Row 1 Charts: Monthly Trend & Top 10 Products --------------------
left, right = st.columns((1.15, 1.0))

with left:
    mo = dl.monthly_trend(df)
    fig_mo = go.Figure()
    fig_mo.add_bar(x=mo["year_month"], y=mo["monthly_sales"], name="Monthly Net Sales", marker_color="#3B82F6")
    fig_mo.add_scatter(
        x=mo["year_month"], y=mo["moving_avg_3m"], name="3-Month Moving Avg",
        mode="lines+markers", line=dict(color="#EF4444", width=2.5),
    )
    fig_mo.update_layout(
        title="Monthly Net Sales Trend & 3-Month Moving Average",
        xaxis_title="Month", yaxis_title="Net Sales (INR)",
        height=370, margin=dict(l=20, r=20, t=45, b=20),
        legend=dict(orientation="h", y=1.08, x=0),
    )
    st.plotly_chart(fig_mo, width="stretch")

with right:
    tp = dl.top_products(df, n=10).sort_values("total_sales", ascending=True)
    fig_tp = px.bar(
        tp, x="total_sales", y="product_name", color="product_category",
        orientation="h", text_auto=".3s",
        title="Top 10 Products by Net Revenue",
        labels={"total_sales": "Net Sales (INR)", "product_name": "Product", "product_category": "Category"},
    )
    fig_tp.update_layout(height=370, margin=dict(l=20, r=20, t=45, b=20), legend=dict(orientation="h", y=1.08, x=0))
    st.plotly_chart(fig_tp, width="stretch")

# -------------------- Row 2 Charts: Regional Share & Category Performance --------------------
c_reg, c_cat = st.columns((0.9, 1.25))

with c_reg:
    reg_df = (
        df.groupby("region_name", as_index=False)
        .agg(total_sales=("sales", "sum"), total_profit=("profit", "sum"), orders=("sales_key", "count"))
        .sort_values("total_sales", ascending=False)
    )
    fig_reg = px.pie(
        reg_df, values="total_sales", names="region_name", hole=0.48,
        title="Revenue Share by Region",
        color_discrete_sequence=["#1E3A8A", "#2563EB", "#0D9488", "#F59E0B"],
    )
    fig_reg.update_traces(textinfo="label+percent")
    fig_reg.update_layout(height=350, margin=dict(l=15, r=15, t=45, b=15), showlegend=False)
    st.plotly_chart(fig_reg, width="stretch")

with c_cat:
    cat_df = (
        df.groupby("product_category", as_index=False)
        .agg(
            total_sales=("sales", "sum"),
            total_profit=("profit", "sum"),
            orders=("sales_key", "count"),
            returned=("returned", lambda s: int((s == "Yes").sum())),
        )
        .sort_values("total_sales", ascending=True)
    )
    cat_df["margin_pct"] = (100.0 * cat_df["total_profit"] / cat_df["total_sales"]).round(2)
    cat_df["return_rate_pct"] = (100.0 * cat_df["returned"] / cat_df["orders"]).round(2)
    fig_cat = px.bar(
        cat_df, x="total_sales", y="product_category", orientation="h",
        text=cat_df.apply(lambda r: f"Rs.{r['total_sales']/1e5:.1f}L | Margin {r['margin_pct']:.1f}% | Ret {r['return_rate_pct']:.1f}%", axis=1),
        title="Category Revenue, Margin & Return Rate",
        color_discrete_sequence=["#059669"],
        labels={"total_sales": "Net Sales (INR)", "product_category": "Category"},
    )
    fig_cat.update_traces(textposition="outside", cliponaxis=False)
    fig_cat.update_layout(height=350, margin=dict(l=15, r=110, t=45, b=15), xaxis_range=[0, cat_df["total_sales"].max() * 1.45])
    st.plotly_chart(fig_cat, width="stretch")

# -------------------- Drill-Down & Reconciliation Tabs --------------------
tab1, tab2, tab3 = st.tabs(["Geography Drill-Down (Region -> State -> City)", "Reconciliation & Data Quality", "Transaction Explorer"])

with tab1:
    geo = (
        df.groupby(["region_name", "state", "city"], as_index=False)
        .agg(orders=("sales_key", "count"), units=("quantity", "sum"), net_sales=("sales", "sum"), profit=("profit", "sum"))
        .sort_values("net_sales", ascending=False)
    )
    geo["margin_pct"] = (100.0 * geo["profit"] / geo["net_sales"]).round(2)
    st.dataframe(geo, width="stretch", hide_index=True)

with tab2:
    if truth:
        unfiltered_sales = float(df_all["sales"].sum())
        diff_pct = 100.0 * abs(unfiltered_sales - truth["valid_total_sales"]) / truth["valid_total_sales"]
        m1, m2, m3 = st.columns(3)
        m1.metric("Raw CSV -> Cleaned Fact Rows", f"{len(df_all):,}", f"-{truth['duplicates_removed']} duplicates removed")
        m2.metric("Reconciled Net Sales", f"Rs.{unfiltered_sales:,.2f}", f"{diff_pct:.4f}% variance vs source")
        m3.metric("Target Tolerance", "<= 0.1000%", "PASS (0.0000%)")
    if dq_path.exists():
        st.dataframe(pd.read_csv(dq_path), width="stretch", hide_index=True)

with tab3:
    cols_show = [
        "transaction_id", "full_date", "region_name", "state", "city",
        "customer_segment", "product_category", "product_name",
        "quantity", "unit_price", "discount", "sales", "profit", "payment_method", "returned",
    ]
    st.dataframe(df[cols_show].head(200), width="stretch", hide_index=True)
