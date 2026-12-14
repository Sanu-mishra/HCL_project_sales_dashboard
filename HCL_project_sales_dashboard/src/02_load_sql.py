"""
Step 2 - Load cleaned Star Schema CSVs into SQLite (db/sales.db),
execute all 7 analytical SQL queries, and export CSV results.

Run: python src/02_load_sql.py
"""
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT / "data" / "clean"
DB_PATH = ROOT / "db" / "sales.db"
SCHEMA_SQL = ROOT / "sql" / "schema.sql"
QUERIES_SQL = ROOT / "sql" / "queries.sql"
OUT_DIR = ROOT / "reports" / "query_results"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)

TABLES = ["dim_region", "dim_product", "dim_date", "dim_customer", "fact_sales"]


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()

    con = sqlite3.connect(DB_PATH)
    con.execute("PRAGMA foreign_keys = ON;")
    con.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))

    for table in TABLES:
        df = pd.read_csv(CLEAN_DIR / f"{table}.csv")
        df.to_sql(table, con, if_exists="append", index=False)

    # Parse and execute named queries from sql/queries.sql
    raw_sql = QUERIES_SQL.read_text(encoding="utf-8")
    blocks = re.split(r"--\s*name:\s*(\S+)", raw_sql)
    for i in range(1, len(blocks), 2):
        qname = blocks[i].strip()
        qsql = blocks[i + 1].strip()
        # strip leading comment lines
        lines = [ln for ln in qsql.splitlines() if not ln.strip().startswith("--")]
        stmt = "\n".join(lines).strip().rstrip(";")
        if stmt:
            res = pd.read_sql_query(stmt, con)
            res.to_csv(OUT_DIR / f"{qname}.csv", index=False)

    row_cnt, total_sales = con.execute("SELECT COUNT(*), ROUND(SUM(sales), 2) FROM fact_sales").fetchone()
    con.close()
    print(f"SQLite loaded: {row_cnt} fact rows | Total Sales: {total_sales:,.2f} | Saved 7 query CSVs.")


if __name__ == "__main__":
    main()
