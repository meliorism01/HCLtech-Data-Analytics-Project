"""
run_local_demo_db.py
Loads the Star Schema CSVs into a local SQLite database (data/demo_retail.db)
to execute the exact analytical SQL queries (joins, GROUP BY, window functions),
verify CSV-to-DB reconciliation within 0.1%, export dashboard JSON data for
the interactive web demo, and generate docs/business_insights.md.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd


def build_sqlite_star_schema(cleaned_dir: Path, db_path: Path) -> None:
    """Load Star Schema CSVs into SQLite for local SQL verification."""
    with sqlite3.connect(db_path) as conn:
        for table in ("fact_sales", "dim_date", "dim_product", "dim_customer", "dim_region"):
            conn.execute(f"DROP TABLE IF EXISTS {table}")
            conn.execute(f"DROP TABLE IF EXISTS {table.upper()}")
        for table in ("dim_date", "dim_product", "dim_customer", "dim_region", "fact_sales"):
            df = pd.read_csv(cleaned_dir / f"{table}.csv")
            df.to_sql(table.upper(), conn, if_exists="replace", index=False)


def verify_and_export_insights(project_root: Path) -> dict[str, Any]:
    """Run analytical SQL queries, reconcile totals, and export insights + dashboard JSON."""
    cleaned_dir = project_root / "data" / "cleaned"
    db_path = project_root / "data" / "demo_retail.db"
    build_sqlite_star_schema(cleaned_dir, db_path)

    csv_metrics = json.loads((cleaned_dir / "reconciliation_summary.json").read_text(encoding="utf-8"))

    with sqlite3.connect(db_path) as conn:
        # 1. KPI Summary
        kpi_row = pd.read_sql_query(
            """
            SELECT
                COUNT(*) AS total_line_items,
                COUNT(DISTINCT order_id) AS total_orders,
                SUM(quantity) AS total_units_sold,
                ROUND(SUM(sales_amount), 2) AS total_sales,
                ROUND(SUM(cost_amount), 2) AS total_cost,
                ROUND(SUM(gross_profit), 2) AS total_gross_profit,
                ROUND(SUM(sales_amount) / COUNT(DISTINCT order_id), 2) AS avg_order_value,
                ROUND((SUM(gross_profit) / SUM(sales_amount)) * 100.0, 2) AS profit_margin_pct
            FROM FACT_SALES
            """,
            conn,
        ).iloc[0].to_dict()

        # 2. Top 10 Products (Window RANK)
        top10_df = pd.read_sql_query(
            """
            SELECT *
            FROM (
                SELECT
                    p.product_id,
                    p.product_name,
                    p.category,
                    p.sub_category,
                    SUM(f.quantity) AS units_sold,
                    ROUND(SUM(f.sales_amount), 2) AS total_sales,
                    ROUND(SUM(f.gross_profit), 2) AS total_profit,
                    RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) AS sales_rank
                FROM FACT_SALES f
                JOIN DIM_PRODUCT p ON p.product_sk = f.product_sk
                GROUP BY p.product_id, p.product_name, p.category, p.sub_category
            )
            WHERE sales_rank <= 10
            ORDER BY sales_rank
            """,
            conn,
        )

        # 3. Monthly Trend (Window LAG)
        monthly_df = pd.read_sql_query(
            """
            WITH monthly_agg AS (
                SELECT
                    d.year_num,
                    d.month_num,
                    d.year_month,
                    COUNT(DISTINCT f.order_id) AS total_orders,
                    SUM(f.quantity) AS total_units,
                    ROUND(SUM(f.sales_amount), 2) AS monthly_sales,
                    ROUND(SUM(f.gross_profit), 2) AS monthly_profit
                FROM FACT_SALES f
                JOIN DIM_DATE d ON d.date_key = f.date_key
                GROUP BY d.year_num, d.month_num, d.year_month
            )
            SELECT
                year_num,
                month_num,
                year_month,
                total_orders,
                total_units,
                monthly_sales,
                monthly_profit,
                ROUND(
                    CASE
                        WHEN LAG(monthly_sales) OVER (ORDER BY year_month) > 0 THEN
                            ((monthly_sales - LAG(monthly_sales) OVER (ORDER BY year_month))
                             / LAG(monthly_sales) OVER (ORDER BY year_month)) * 100.0
                        ELSE NULL
                    END,
                    2
                ) AS mom_growth_pct
            FROM monthly_agg
            ORDER BY year_month
            """,
            conn,
        )

        # 4. Regional Performance
        region_df = pd.read_sql_query(
            """
            SELECT
                r.region_name,
                COUNT(DISTINCT f.order_id) AS total_orders,
                SUM(f.quantity) AS total_units,
                ROUND(SUM(f.sales_amount), 2) AS total_sales,
                ROUND(SUM(f.gross_profit), 2) AS total_profit,
                ROUND((SUM(f.gross_profit) / SUM(f.sales_amount)) * 100.0, 2) AS profit_margin_pct
            FROM FACT_SALES f
            JOIN DIM_REGION r ON r.region_sk = f.region_sk
            GROUP BY r.region_name
            ORDER BY total_sales DESC
            """,
            conn,
        )

        # 5. Category Performance
        category_df = pd.read_sql_query(
            """
            SELECT
                p.category,
                COUNT(DISTINCT f.order_id) AS total_orders,
                SUM(f.quantity) AS total_units,
                ROUND(SUM(f.sales_amount), 2) AS total_sales,
                ROUND(SUM(f.gross_profit), 2) AS total_profit,
                ROUND((SUM(f.gross_profit) / SUM(f.sales_amount)) * 100.0, 2) AS profit_margin_pct
            FROM FACT_SALES f
            JOIN DIM_PRODUCT p ON p.product_sk = f.product_sk
            GROUP BY p.category
            ORDER BY total_sales DESC
            """,
            conn,
        )

        # 6. Flat fact-joined export for interactive web dashboard slicers
        dashboard_rows = pd.read_sql_query(
            """
            SELECT
                f.order_id,
                d.year_num,
                d.year_month,
                r.region_name AS region,
                p.category,
                p.sub_category,
                p.product_name,
                c.segment,
                f.quantity,
                f.sales_amount,
                f.gross_profit
            FROM FACT_SALES f
            JOIN DIM_DATE d ON d.date_key = f.date_key
            JOIN DIM_REGION r ON r.region_sk = f.region_sk
            JOIN DIM_PRODUCT p ON p.product_sk = f.product_sk
            JOIN DIM_CUSTOMER c ON c.customer_sk = f.customer_sk
            """,
            conn,
        )

    # Reconciliation check
    sales_diff_pct = abs(csv_metrics["total_sales"] - kpi_row["total_sales"]) / csv_metrics["total_sales"] * 100.0
    row_diff = abs(csv_metrics["cleaned_row_count"] - int(kpi_row["total_line_items"]))
    reconciliation = {
        "csv_rows": csv_metrics["cleaned_row_count"],
        "db_rows": int(kpi_row["total_line_items"]),
        "row_diff": row_diff,
        "csv_total_sales": csv_metrics["total_sales"],
        "db_total_sales": kpi_row["total_sales"],
        "sales_diff_pct": round(sales_diff_pct, 6),
        "status": "PASS" if row_diff == 0 and sales_diff_pct <= 0.1 else "FAIL",
    }

    # Export dashboard_data.js for interactive HTML dashboard (works offline via file:// too!)
    demo_dir = project_root / "dashboard_demo"
    demo_dir.mkdir(parents=True, exist_ok=True)
    records_json = dashboard_rows.to_json(orient="records")
    (demo_dir / "dashboard_data.js").write_text(
        f"window.DASHBOARD_DATA = {records_json};\n",
        encoding="utf-8",
    )

    # Generate docs/business_insights.md
    best_region = region_df.iloc[0]
    best_cat = category_df.iloc[0]
    top_prod = top10_df.iloc[0]
    best_month = monthly_df.loc[monthly_df["monthly_sales"].idxmax()]

    insights_md = f"""# Executive Business Insights & Reconciliation

## 1. Cross-Layer Reconciliation (CSV vs. Analytical Star Schema DB)

| Check | Cleaned CSV | Star Schema DB | Variance | Status |
|---|---:|---:|---:|---|
| **Row Count** | {reconciliation["csv_rows"]:,} | {reconciliation["db_rows"]:,} | {reconciliation["row_diff"]} | **{reconciliation["status"]}** |
| **Total Sales** | ${reconciliation["csv_total_sales"]:,.2f} | ${reconciliation["db_total_sales"]:,.2f} | {reconciliation["sales_diff_pct"]:.4f}% | **{reconciliation["status"]}** (<= 0.1% threshold) |

---

## 2. Headline KPIs

- **Total Sales:** ${kpi_row["total_sales"]:,.2f}
- **Total Gross Profit:** ${kpi_row["total_gross_profit"]:,.2f} (**{kpi_row["profit_margin_pct"]:.2f}%** margin)
- **Total Orders:** {int(kpi_row["total_orders"]):,}
- **Total Units Sold:** {int(kpi_row["total_units_sold"]):,}
- **Average Order Value (AOV):** ${kpi_row["avg_order_value"]:,.2f}

---

## 3. Key Findings

1. **Top-Performing Region:** **{best_region["region_name"]}** leads all regions with **${best_region["total_sales"]:,.2f}** in revenue across **{int(best_region["total_orders"]):,}** orders ({best_region["profit_margin_pct"]:.2f}% margin).
2. **Dominant Category:** **{best_cat["category"]}** drives **${best_cat["total_sales"]:,.2f}** in sales ({best_cat["profit_margin_pct"]:.2f}% margin).
3. **#1 Product:** **{top_prod["product_name"]}** (`{top_prod["category"]} / {top_prod["sub_category"]}`) generated **${top_prod["total_sales"]:,.2f}** across **{int(top_prod["units_sold"]):,}** units.
4. **Peak Seasonality:** **{best_month["year_month"]}** was the highest-revenue month at **${best_month["monthly_sales"]:,.2f}**, reflecting strong Q4 holiday demand.

---

## 4. Top 10 Products by Revenue

| Rank | Product | Category | Units Sold | Total Sales | Gross Profit |
|---:|---|---|---:|---:|---:|
"""
    for _, r in top10_df.iterrows():
        insights_md += (
            f"| {int(r['sales_rank'])} | {r['product_name']} | {r['category']} | "
            f"{int(r['units_sold']):,} | ${r['total_sales']:,.2f} | ${r['total_profit']:,.2f} |\n"
        )

    (project_root / "docs" / "business_insights.md").write_text(insights_md, encoding="utf-8")
    return {"kpis": kpi_row, "reconciliation": reconciliation}


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    out = verify_and_export_insights(root)
    print("Verification & Insights:", json.dumps(out, indent=2))
