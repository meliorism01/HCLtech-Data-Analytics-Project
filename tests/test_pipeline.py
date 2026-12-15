"""End-to-end pytest suite covering all Key Test Cases & Measurable Acceptance Criteria."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.clean_and_transform import build_star_schema, clean_retail_sales, run_pipeline
from src.generate_raw_data import generate_raw_csv
from src.run_local_demo_db import verify_and_export_insights


def _sample_raw_df() -> pd.DataFrame:
    """Create a minimal deterministic DataFrame exercising all Key Test Cases."""
    rows = [
        ["ORD-1", "1", "2024-01-15", "C1", "Alice", "Consumer", " west ", "US", "CA", "SF", "P1", "Chair", "furniture", "Chairs", "2", "100.00", "50.00", "0.0", "200.00"],
        ["ORD-2", "1", "02/20/2024", "C2", "Bob", "Corporate", "East", "US", "NY", "NYC", "P2", "Desk", "Technology", "Tables", "1", "300.00", "150.00", "0.0", "300.00"],
        ["ORD-3", "1", "05-Mar-2024", "C1", "Alice", "Consumer", "East", "US", "NY", "NYC", "P1", "Chair", "Furniture", "Chairs", "3", "100.00", "50.00", "0.0", "300.00"],
        ["ORD-1", "1", "2024-01-15", "C1", "Alice", "Consumer", "West", "US", "CA", "SF", "P1", "Chair", "Furniture", "Chairs", "2", "100.00", "50.00", "0.0", "200.00"],
        ["ORD-4", "1", "2024-04-10", "", "NoCust", "Consumer", "South", "US", "GA", "ATL", "P1", "Chair", "Furniture", "Chairs", "1", "100.00", "50.00", "0.0", "100.00"],
        ["ORD-5", "1", "2024-04-11", "C2", "Bob", "Corporate", "South", "US", "GA", "ATL", "P1", "Chair", "Furniture", "Chairs", "1", "100.00", "50.00", "0.0", "-100.00"],
        ["ORD-6", "1", "2024-02-30", "C2", "Bob", "Corporate", "Central", "US", "IL", "CHI", "P1", "Chair", "Furniture", "Chairs", "1", "100.00", "50.00", "0.0", "100.00"],
    ]
    cols = [
        "order_id", "order_line_num", "order_date", "customer_id", "customer_name",
        "segment", "region", "country", "state", "city", "product_id", "product_name",
        "category", "sub_category", "quantity", "unit_price", "unit_cost", "discount_pct", "sales_amount",
    ]
    return pd.DataFrame(rows, columns=cols)


def test_key_test_cases_cleaning_and_quarantine() -> None:
    """Verify null rows, duplicates, negative amounts, and date errors are handled."""
    cleaned_df, rejected_df, metrics = clean_retail_sales(_sample_raw_df())

    assert metrics["raw_row_count"] == 7
    assert metrics["cleaned_row_count"] == 3
    assert metrics["rejected_row_count"] == 4
    assert metrics["total_sales"] == pytest.approx(800.00, abs=0.01)

    reasons = rejected_df["rejection_reason"].value_counts().to_dict()
    assert reasons["DUPLICATE_ORDER_LINE"] == 1
    assert reasons["NULL_CRITICAL_FIELD"] == 1
    assert reasons["NEGATIVE_OR_NON_POSITIVE_AMOUNT"] == 1
    assert reasons["INVALID_DATE_FORMAT"] == 1

    assert set(cleaned_df["region"]) == {"West", "East"}
    assert list(cleaned_df["order_date_std"]) == ["2024-01-15", "2024-02-20", "2024-03-05"]


def test_region_slicer_and_star_schema_integrity() -> None:
    """Verify Star Schema joins and region slicer totals match cleaned flat table."""
    cleaned_df, _, _ = clean_retail_sales(_sample_raw_df())
    star = build_star_schema(cleaned_df)

    fact = star["fact_sales"]
    dim_region = star["dim_region"]
    merged = fact.merge(dim_region, on="region_sk", how="left")

    east_sales = merged.loc[merged["region_name"] == "East", "sales_amount"].sum()
    west_sales = merged.loc[merged["region_name"] == "West", "sales_amount"].sum()

    assert east_sales == pytest.approx(600.00, abs=0.01)
    assert west_sales == pytest.approx(200.00, abs=0.01)


def test_end_to_end_reconciliation_within_0_1_pct(tmp_path: Path) -> None:
    """Run full pipeline (generate -> clean -> SQLite Star Schema) and assert <= 0.1% diff."""
    raw_csv = tmp_path / "data" / "raw" / "retail_sales_raw.csv"
    gen_stats = generate_raw_csv(raw_csv, n_clean_orders=400, seed=99)
    assert gen_stats["total_raw_rows"] > 400

    metrics = run_pipeline(raw_csv, tmp_path)
    assert metrics["cleaned_row_count"] == gen_stats["expected_valid_rows"]

    out = verify_and_export_insights(tmp_path)
    recon = out["reconciliation"]
    assert recon["status"] == "PASS"
    assert recon["row_diff"] == 0
    assert recon["sales_diff_pct"] <= 0.1

    db_path = tmp_path / "data" / "demo_retail.db"
    with sqlite3.connect(db_path) as conn:
        top10 = pd.read_sql_query(
            """
            SELECT p.product_name, SUM(f.sales_amount) AS sales
            FROM FACT_SALES f
            JOIN DIM_PRODUCT p ON p.product_sk = f.product_sk
            GROUP BY p.product_name
            ORDER BY sales DESC
            LIMIT 10
            """,
            conn,
        )
        assert len(top10) == 10
        assert top10["sales"].is_monotonic_decreasing

        monthly = pd.read_sql_query(
            """
            SELECT d.year_month, SUM(f.sales_amount) AS monthly_sales
            FROM FACT_SALES f
            JOIN DIM_DATE d ON d.date_key = f.date_key
            GROUP BY d.year_month
            ORDER BY d.year_month
            """,
            conn,
        )
        assert not monthly.empty
        assert (monthly["monthly_sales"] > 0).all()
