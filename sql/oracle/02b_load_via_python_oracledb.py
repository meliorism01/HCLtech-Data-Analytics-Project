"""
02b_load_via_python_oracledb.py
Optional helper to load data/cleaned/retail_sales_cleaned.csv into Oracle
STG_RETAIL_SALES and execute 02_load_and_merge.sql using python-oracledb (thin mode).

Usage:
  pip install oracledb
  set ORACLE_USER=system
  set ORACLE_PASSWORD=your_password
  set ORACLE_DSN=localhost:1521/XEPDB1
  python sql/oracle/02b_load_via_python_oracledb.py
"""

from __future__ import annotations

import csv
import os
from pathlib import Path


def main() -> None:
    try:
        import oracledb  # type: ignore
    except ImportError as exc:
        raise SystemExit("Install python-oracledb first: pip install oracledb") from exc

    user = os.environ["ORACLE_USER"]
    password = os.environ["ORACLE_PASSWORD"]
    dsn = os.environ["ORACLE_DSN"]

    project_root = Path(__file__).resolve().parents[2]
    csv_path = project_root / "data" / "cleaned" / "retail_sales_cleaned.csv"

    with csv_path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = [
            (
                r["order_line_id"],
                r["order_id"],
                r["order_date"],
                int(r["date_key"]),
                r["customer_id"],
                r["customer_name"],
                r["segment"],
                r["region_name"],
                r["state_name"],
                r["country"],
                r["product_id"],
                r["product_name"],
                r["category"],
                r["sub_category"],
                int(r["quantity"]),
                float(r["unit_price"]),
                float(r["discount_pct"]),
                float(r["sales_amount"]),
                float(r["unit_cost"]),
                float(r["cost_amount"]),
                float(r["gross_profit"]),
            )
            for r in reader
        ]

    insert_sql = """
        INSERT INTO STG_RETAIL_SALES (
            order_line_id, order_id, order_date, date_key,
            customer_id, customer_name, segment,
            region_name, state_name, country,
            product_id, product_name, category, sub_category,
            quantity, unit_price, discount_pct, sales_amount,
            unit_cost, cost_amount, gross_profit
        ) VALUES (
            :1, :2, TO_DATE(:3, 'YYYY-MM-DD'), :4,
            :5, :6, :7,
            :8, :9, :10,
            :11, :12, :13, :14,
            :15, :16, :17, :18,
            :19, :20, :21
        )
    """

    with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
        with conn.cursor() as cur:
            cur.execute("TRUNCATE TABLE STG_RETAIL_SALES")
            cur.executemany(insert_sql, rows, batcherrors=False)
            conn.commit()
            print(f"Loaded {len(rows)} rows into STG_RETAIL_SALES.")


if __name__ == "__main__":
    main()
