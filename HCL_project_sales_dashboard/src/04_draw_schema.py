"""
Step 4 - Draw the Star Schema (ER) diagram -> docs/star_schema.png

Run: python src/04_draw_schema.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
DOCS.mkdir(parents=True, exist_ok=True)

TABLES = {
    "dim_customer": (0.2, 6.2, [
        "customer_key  PK", "customer_id (UQ)", "gender", "age",
        "income", "primary_segment", "age_group", "income_bracket"
    ]),
    "dim_product": (8.0, 7.2, [
        "product_key  PK", "product_name (UQ)", "product_category"
    ]),
    "dim_date": (0.2, 0.4, [
        "date_key  PK (YYYYMMDD)", "full_date", "year_num", "quarter_num",
        "month_num", "month_name", "year_month", "day_name"
    ]),
    "dim_region": (8.0, 1.8, [
        "region_key  PK", "region_name", "state", "city"
    ]),
    "fact_sales": (3.9, 1.3, [
        "sales_key  PK", "transaction_id (UQ)", "date_key  FK", "delivery_date_key  FK",
        "customer_key  FK", "product_key  FK", "region_key  FK", "customer_segment",
        "payment_method", "delivery_mode", "quantity", "unit_price", "gross_sales",
        "discount", "discount_amount", "sales", "cost", "profit", "returned"
    ]),
}


def main() -> None:
    w = 3.2
    fig, ax = plt.subplots(figsize=(13, 9.5))
    ax.set_xlim(0, 11.4)
    ax.set_ylim(0, 10.6)
    ax.axis("off")

    pos = {}
    for name, (x, y, cols) in TABLES.items():
        h = 0.37 * len(cols) + 0.9
        is_fact = name == "fact_sales"
        ax.add_patch(FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.03",
            fc="#FFF7ED" if is_fact else "#EFF6FF",
            ec="#EA580C" if is_fact else "#1D4ED8", lw=2
        ))
        ax.text(x + w / 2, y + h - 0.28, name, ha="center", va="center", fontweight="bold", fontsize=11.5, color="#0F172A")
        ax.plot([x, x + w], [y + h - 0.56, y + h - 0.56], color="#94A3B8", lw=0.9)
        for i, col in enumerate(cols):
            ax.text(x + 0.14, y + h - 0.85 - i * 0.37, col, va="center", fontsize=8.8, family="monospace", color="#1E293B")
        pos[name] = (x, y, w, h)

    def edge(tbl: str, side: str, frac: float = 0.5):
        tx, ty, tw, th = pos[tbl]
        return (tx, ty + th * frac) if side == "l" else (tx + tw, ty + th * frac)

    links = [
        ("dim_customer", "r", "l", 0.78),
        ("dim_date", "r", "l", 0.25),
        ("dim_product", "l", "r", 0.78),
        ("dim_region", "l", "r", 0.25),
    ]
    for dim, ds, fs, fr in links:
        x1, y1 = edge(dim, ds, 0.52)
        x2, y2 = edge("fact_sales", fs, fr)
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color="#475569", lw=1.7))
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.15, "1 : N", fontsize=8.5, fontweight="bold",
                color="#334155", ha="center", bbox=dict(fc="white", ec="none", pad=1.5))

    ax.set_title("Star Schema Dimensional Model - Sales Performance Dashboard (1 Fact, 4 Conformed Dimensions)",
                 fontsize=13, fontweight="bold", color="#0F172A", pad=10)
    fig.tight_layout()
    fig.savefig(DOCS / "star_schema.png", dpi=180)
    plt.close(fig)
    print("Saved docs/star_schema.png")


if __name__ == "__main__":
    main()
