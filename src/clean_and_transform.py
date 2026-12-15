"""Pandas ETL pipeline: clean raw retail sales CSV, quarantine anomalies, and export Star Schema.

Outputs:
  - data/cleaned/retail_sales_cleaned.csv
  - data/cleaned/dim_date.csv
  - data/cleaned/dim_product.csv
  - data/cleaned/dim_customer.csv
  - data/cleaned/dim_region.csv
  - data/cleaned/fact_sales.csv
  - data/quarantine/rejected_rows.csv
  - data/cleaned/reconciliation_summary.json
  - docs/data_quality_report.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

REQUIRED_COLUMNS = [
    "order_id",
    "order_line_num",
    "order_date",
    "customer_id",
    "customer_name",
    "segment",
    "region",
    "country",
    "state",
    "city",
    "product_id",
    "product_name",
    "category",
    "sub_category",
    "quantity",
    "unit_price",
    "unit_cost",
    "discount_pct",
    "sales_amount",
]

CRITICAL_NON_NULL_COLS = [
    "order_id",
    "order_line_num",
    "order_date",
    "customer_id",
    "region",
    "product_id",
    "product_name",
    "category",
    "quantity",
    "unit_price",
    "unit_cost",
    "sales_amount",
]

STRING_COLS = [
    "order_id",
    "customer_id",
    "customer_name",
    "segment",
    "region",
    "country",
    "state",
    "city",
    "product_id",
    "product_name",
    "category",
    "sub_category",
]


def _normalize_strings(df: pd.DataFrame) -> pd.DataFrame:
    """Strip whitespace and normalize casing on categorical columns."""
    out = df.copy()
    for col in STRING_COLS:
        if col in out.columns:
            out[col] = out[col].astype("string").str.strip()
            out.loc[out[col] == "", col] = pd.NA

    for title_col in ("region", "category", "sub_category", "segment", "country", "state", "city"):
        if title_col in out.columns:
            out[title_col] = out[title_col].str.title()
    return out


def _parse_mixed_dates(series: pd.Series) -> pd.Series:
    """Parse mixed date string formats safely without raising on invalid dates."""
    s = series.astype("string").str.strip()
    return pd.to_datetime(s, format="mixed", errors="coerce")


def clean_retail_sales(raw_df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Clean raw retail DataFrame and return (cleaned_df, rejected_df, metrics)."""
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in raw_df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns in input CSV: {missing_cols}")

    df = raw_df.copy()
    raw_count = len(df)
    df = _normalize_strings(df)

    for num_col in ("order_line_num", "quantity", "unit_price", "unit_cost", "discount_pct", "sales_amount"):
        df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

    df["parsed_order_date"] = _parse_mixed_dates(df["order_date"])

    reasons = pd.Series(pd.NA, index=df.index, dtype="string")

    bad_date_mask = df["order_date"].notna() & df["parsed_order_date"].isna()
    reasons = reasons.mask(reasons.isna() & bad_date_mask, "INVALID_DATE_FORMAT")

    null_mask = df[CRITICAL_NON_NULL_COLS].isna().any(axis=1)
    reasons = reasons.mask(reasons.isna() & null_mask, "NULL_CRITICAL_FIELD")

    neg_mask = (df["sales_amount"] <= 0) | (df["quantity"] <= 0) | (df["unit_price"] <= 0)
    reasons = reasons.mask(reasons.isna() & neg_mask, "NEGATIVE_OR_NON_POSITIVE_AMOUNT")

    rejected_initial = df[reasons.notna()].copy()
    rejected_initial["rejection_reason"] = reasons[reasons.notna()]

    valid_df = df[reasons.isna()].copy()

    dup_mask = valid_df.duplicated(subset=["order_id", "order_line_num"], keep="first")
    rejected_dups = valid_df[dup_mask].copy()
    rejected_dups["rejection_reason"] = "DUPLICATE_ORDER_LINE"

    cleaned_df = valid_df[~dup_mask].copy()
    rejected_df = pd.concat([rejected_initial, rejected_dups], ignore_index=True)

    cleaned_df["order_date_std"] = cleaned_df["parsed_order_date"].dt.strftime("%Y-%m-%d")
    cleaned_df["date_key"] = cleaned_df["parsed_order_date"].dt.strftime("%Y%m%d").astype(int)
    cleaned_df["order_year"] = cleaned_df["parsed_order_date"].dt.year.astype(int)
    cleaned_df["order_quarter"] = cleaned_df["parsed_order_date"].dt.quarter.astype(int)
    cleaned_df["order_month"] = cleaned_df["parsed_order_date"].dt.month.astype(int)
    cleaned_df["year_month"] = cleaned_df["parsed_order_date"].dt.strftime("%Y-%m")
    cleaned_df["order_line_num"] = cleaned_df["order_line_num"].astype(int)
    cleaned_df["quantity"] = cleaned_df["quantity"].astype(int)
    cleaned_df["discount_pct"] = cleaned_df["discount_pct"].fillna(0.0).round(4)
    cleaned_df["sales_amount"] = cleaned_df["sales_amount"].round(2)
    cleaned_df["cost_amount"] = (cleaned_df["quantity"] * cleaned_df["unit_cost"]).round(2)
    cleaned_df["gross_profit"] = (cleaned_df["sales_amount"] - cleaned_df["cost_amount"]).round(2)

    cleaned_df = cleaned_df.drop(columns=["parsed_order_date"]).sort_values(
        ["date_key", "order_id", "order_line_num"]
    ).reset_index(drop=True)

    reason_counts = (
        rejected_df["rejection_reason"].value_counts().to_dict() if not rejected_df.empty else {}
    )

    metrics: dict[str, Any] = {
        "raw_row_count": int(raw_count),
        "cleaned_row_count": int(len(cleaned_df)),
        "rejected_row_count": int(len(rejected_df)),
        "rejection_breakdown": {str(k): int(v) for k, v in reason_counts.items()},
        "distinct_orders": int(cleaned_df["order_id"].nunique()),
        "total_sales": round(float(cleaned_df["sales_amount"].sum()), 2),
        "total_cost": round(float(cleaned_df["cost_amount"].sum()), 2),
        "total_gross_profit": round(float(cleaned_df["gross_profit"].sum()), 2),
        "total_units": int(cleaned_df["quantity"].sum()),
        "date_min": str(cleaned_df["order_date_std"].min()) if not cleaned_df.empty else None,
        "date_max": str(cleaned_df["order_date_std"].max()) if not cleaned_df.empty else None,
    }
    return cleaned_df, rejected_df, metrics


def build_star_schema(cleaned_df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Build normalized Star Schema tables from cleaned DataFrame."""
    dt = pd.to_datetime(cleaned_df["order_date_std"])
    dim_date = (
        pd.DataFrame({
            "date_key": cleaned_df["date_key"],
            "full_date": cleaned_df["order_date_std"],
            "year_num": dt.dt.year,
            "quarter_num": dt.dt.quarter,
            "month_num": dt.dt.month,
            "month_name": dt.dt.strftime("%b"),
            "year_month": cleaned_df["year_month"],
            "day_of_week": dt.dt.day_of_week + 1,
            "day_name": dt.dt.strftime("%A"),
        })
        .drop_duplicates(subset=["date_key"])
        .sort_values("date_key")
        .reset_index(drop=True)
    )

    dim_product = (
        cleaned_df[["product_id", "product_name", "category", "sub_category", "unit_cost", "unit_price"]]
        .drop_duplicates(subset=["product_id"])
        .sort_values("product_id")
        .reset_index(drop=True)
        .rename(columns={"unit_price": "list_price"})
    )
    dim_product.insert(0, "product_sk", range(1, len(dim_product) + 1))

    dim_customer = (
        cleaned_df[["customer_id", "customer_name", "segment"]]
        .drop_duplicates(subset=["customer_id"])
        .sort_values("customer_id")
        .reset_index(drop=True)
    )
    dim_customer.insert(0, "customer_sk", range(1, len(dim_customer) + 1))

    dim_region = (
        cleaned_df[["region", "country", "state", "city"]]
        .drop_duplicates()
        .sort_values(["region", "country", "state", "city"])
        .reset_index(drop=True)
        .rename(columns={"region": "region_name", "state": "state_name"})
    )
    dim_region.insert(0, "region_sk", range(1, len(dim_region) + 1))

    fact = (
        cleaned_df.merge(dim_product[["product_sk", "product_id"]], on="product_id", how="left")
        .merge(dim_customer[["customer_sk", "customer_id"]], on="customer_id", how="left")
        .merge(
            dim_region[["region_sk", "region_name", "country", "state_name", "city"]],
            left_on=["region", "country", "state", "city"],
            right_on=["region_name", "country", "state_name", "city"],
            how="left",
        )
    )
    fact_sales = fact[[
        "order_id",
        "order_line_num",
        "date_key",
        "product_sk",
        "customer_sk",
        "region_sk",
        "quantity",
        "unit_price",
        "discount_pct",
        "sales_amount",
        "cost_amount",
        "gross_profit",
    ]].copy()
    fact_sales.insert(0, "sales_sk", range(1, len(fact_sales) + 1))

    return {
        "dim_date": dim_date,
        "dim_product": dim_product,
        "dim_customer": dim_customer,
        "dim_region": dim_region,
        "fact_sales": fact_sales,
    }


def write_data_quality_report(metrics: dict[str, Any], report_path: Path) -> None:
    """Write a markdown Data Quality Report summarizing cleaning & reconciliation metrics."""
    report_path.parent.mkdir(parents=True, exist_ok=True)
    breakdown_lines = "\n".join(
        f"| `{reason}` | {count:,} |"
        for reason, count in sorted(metrics["rejection_breakdown"].items())
    )
    if not breakdown_lines:
        breakdown_lines = "| None | 0 |"

    pass_rate = (
        (metrics["cleaned_row_count"] / metrics["raw_row_count"] * 100.0)
        if metrics["raw_row_count"]
        else 0.0
    )
    aov = metrics["total_sales"] / metrics["distinct_orders"] if metrics["distinct_orders"] else 0.0
    margin_pct = (
        metrics["total_gross_profit"] / metrics["total_sales"] * 100.0
        if metrics["total_sales"]
        else 0.0
    )

    content = f"""# Data Quality & ETL Reconciliation Report

## 1. Pipeline Execution Summary
- **Raw Input Rows**: {metrics['raw_row_count']:,}
- **Cleaned Valid Rows**: {metrics['cleaned_row_count']:,} ({pass_rate:.2f}% pass rate)
- **Quarantined (Rejected) Rows**: {metrics['rejected_row_count']:,}
- **Date Coverage**: `{metrics['date_min']}` to `{metrics['date_max']}`

## 2. Quarantine Breakdown by Test Case
| Rejection Reason | Row Count |
|---|---|
{breakdown_lines}

## 3. Baseline Financial & Volume Totals (Source of Truth for Reconciliation)
| Metric | Value |
|---|---|
| **Distinct Orders** | {metrics['distinct_orders']:,} |
| **Total Units Sold** | {metrics['total_units']:,} |
| **Total Sales (Revenue)** | ${metrics['total_sales']:,.2f} |
| **Total Cost (COGS)** | ${metrics['total_cost']:,.2f} |
| **Total Gross Profit** | ${metrics['total_gross_profit']:,.2f} |
| **Gross Profit Margin %** | {margin_pct:.2f}% |
| **Average Order Value (AOV)** | ${aov:,.2f} |

## 4. Verification Checks Applied
1. **Null / Missing Critical Fields**: Quarantined rows missing `order_id`, `order_date`, `customer_id`, `product_name`, `sales_amount`, or `quantity`.
2. **Duplicate Detection**: Deduplicated on composite business key `(order_id, order_line_num)`.
3. **Negative / Non-Positive Amounts**: Quarantined rows with `sales_amount <= 0`, `quantity <= 0`, or `unit_price <= 0`.
4. **Date Format Standardization**: Parsed mixed `YYYY-MM-DD`, `MM/DD/YYYY`, and `DD-Mon-YYYY` formats into ISO `YYYY-MM-DD`; quarantined invalid calendar dates (`2024-02-30`, `not_a_date`, etc.).
5. **Categorical Standardization**: Trimmed whitespace and normalized casing on `region`, `category`, `sub_category`, and `segment`.
"""
    report_path.write_text(content, encoding="utf-8")


def run_pipeline(raw_csv: Path, project_root: Path) -> dict[str, Any]:
    """Execute the full pandas cleaning + star schema export pipeline."""
    cleaned_dir = project_root / "data" / "cleaned"
    quarantine_dir = project_root / "data" / "quarantine"
    docs_dir = project_root / "docs"
    cleaned_dir.mkdir(parents=True, exist_ok=True)
    quarantine_dir.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(raw_csv, dtype=str, keep_default_na=True)
    cleaned_df, rejected_df, metrics = clean_retail_sales(raw_df)
    star_tables = build_star_schema(cleaned_df)

    cleaned_df.to_csv(cleaned_dir / "retail_sales_cleaned.csv", index=False)
    rejected_df.to_csv(quarantine_dir / "rejected_rows.csv", index=False)
    for name, table_df in star_tables.items():
        table_df.to_csv(cleaned_dir / f"{name}.csv", index=False)

    (cleaned_dir / "reconciliation_summary.json").write_text(
        json.dumps(metrics, indent=2), encoding="utf-8"
    )
    write_data_quality_report(metrics, docs_dir / "data_quality_report.md")
    return metrics


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description="Clean retail sales CSV and build Star Schema.")
    parser.add_argument(
        "--input",
        type=Path,
        default=project_root / "data" / "raw" / "retail_sales_raw.csv",
        help="Path to raw retail sales CSV",
    )
    args = parser.parse_args()

    metrics = run_pipeline(args.input, project_root)
    print(json.dumps(metrics, indent=2))


if __name__ == "__main__":
    main()
