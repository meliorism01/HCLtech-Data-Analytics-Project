"""Generate a realistic Kaggle-style retail sales CSV with seeded data-quality anomalies.

This script creates `data/raw/retail_sales_raw.csv` (~5,000+ rows across 2024-2025)
including intentional test cases:
  - Null values (order_date, customer_id, product_name, sales_amount)
  - Exact duplicate rows & duplicate (order_id, order_line_num)
  - Negative sales_amount and zero/negative quantity
  - Mixed date formats (YYYY-MM-DD, MM/DD/YYYY, DD-Mon-YYYY) and invalid dates
  - Inconsistent casing/whitespace in region and category
"""

from __future__ import annotations

import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42

PRODUCTS = [
    ("PROD-1001", "ErgoMesh Executive Chair", "Furniture", "Chairs", 185.00, 329.99),
    ("PROD-1002", "Standing Desk Pro 60", "Furniture", "Tables", 290.00, 549.00),
    ("PROD-1003", "Modular Bookcase 5-Tier", "Furniture", "Bookcases", 95.00, 179.99),
    ("PROD-1004", "Acoustic Office Partition", "Furniture", "Furnishings", 60.00, 119.50),
    ("PROD-1005", "Conference Table Oak", "Furniture", "Tables", 420.00, 789.00),
    ("PROD-2001", "UltraBook Pro 14", "Technology", "Laptops", 680.00, 1149.00),
    ("PROD-2002", "4K IPS Monitor 27-inch", "Technology", "Monitors", 210.00, 379.99),
    ("PROD-2003", "Noise-Canceling Headset", "Technology", "Accessories", 75.00, 159.99),
    ("PROD-2004", "Wireless Mechanical Keyboard", "Technology", "Accessories", 48.00, 99.99),
    ("PROD-2005", "Enterprise Laser Printer", "Technology", "Machines", 260.00, 469.00),
    ("PROD-2006", "USB-C Thunderbolt Dock", "Technology", "Accessories", 88.00, 179.00),
    ("PROD-2007", "SmartMesh Wi-Fi Router", "Technology", "Networking", 110.00, 219.00),
    ("PROD-3001", "Heavy-Duty Paper Shredder", "Office Supplies", "Appliances", 62.00, 129.00),
    ("PROD-3002", "Ergonomic Gel Wrist Rest", "Office Supplies", "Binders", 8.50, 21.99),
    ("PROD-3003", "Archive Storage Boxes (12pk)", "Office Supplies", "Storage", 18.00, 39.50),
    ("PROD-3004", "Thermal Label Maker", "Office Supplies", "Supplies", 34.00, 74.99),
    ("PROD-3005", "Premium Copy Paper Case", "Office Supplies", "Paper", 24.00, 48.00),
    ("PROD-3006", "Executive Leather Portfolio", "Office Supplies", "Binders", 22.00, 49.99),
]

REGIONS = [
    ("West", "United States", "California", "San Francisco"),
    ("West", "United States", "Washington", "Seattle"),
    ("West", "United States", "Colorado", "Denver"),
    ("East", "United States", "New York", "New York"),
    ("East", "United States", "Massachusetts", "Boston"),
    ("East", "United States", "Pennsylvania", "Philadelphia"),
    ("Central", "United States", "Illinois", "Chicago"),
    ("Central", "United States", "Texas", "Austin"),
    ("Central", "United States", "Minnesota", "Minneapolis"),
    ("South", "United States", "Georgia", "Atlanta"),
    ("South", "United States", "Florida", "Miami"),
    ("South", "United States", "North Carolina", "Charlotte"),
]

SEGMENTS = ["Consumer", "Corporate", "Home Office"]

FIRST_NAMES = [
    "Aarav", "Priya", "Liam", "Emma", "Noah", "Olivia", "Sophia", "Mason",
    "Ethan", "Ava", "Lucas", "Mia", "Ananya", "Rohan", "Chloe", "Daniel",
]
LAST_NAMES = [
    "Sharma", "Patel", "Johnson", "Williams", "Brown", "Jones", "Garcia",
    "Miller", "Davis", "Martinez", "Hernandez", "Lopez", "Wilson", "Anderson",
]


def _seasonal_weight(month: int) -> float:
    """Higher order volume in Q4 and back-to-school months."""
    weights = {
        1: 0.75, 2: 0.72, 3: 0.85, 4: 0.88, 5: 0.92, 6: 0.95,
        7: 0.90, 8: 1.05, 9: 1.12, 10: 1.18, 11: 1.38, 12: 1.48,
    }
    return weights[month]


def generate_raw_csv(output_path: Path, n_clean_orders: int = 3200, seed: int = SEED) -> dict[str, int]:
    """Generate raw retail sales CSV with realistic distributions and seeded anomalies."""
    rng = random.Random(seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    customers = []
    for idx in range(1, 251):
        cid = f"CUST-{idx:04d}"
        cname = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        seg = rng.choices(SEGMENTS, weights=[0.50, 0.32, 0.18])[0]
        customers.append((cid, cname, seg))

    start_date = date(2024, 1, 1)
    end_date = date(2025, 12, 31)
    all_days = [start_date + timedelta(days=d) for d in range((end_date - start_date).days + 1)]
    day_weights = [_seasonal_weight(d.month) for d in all_days]

    rows: list[list[object]] = []
    header = [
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

    for order_idx in range(1, n_clean_orders + 1):
        order_dt = rng.choices(all_days, weights=day_weights, k=1)[0]
        order_id = f"ORD-{order_dt.year}-{order_idx:05d}"
        cust_id, cust_name, segment = rng.choice(customers)
        region, country, state, city = rng.choice(REGIONS)

        n_lines = rng.choices([1, 2, 3], weights=[0.55, 0.32, 0.13])[0]
        chosen_products = rng.sample(PRODUCTS, k=n_lines)

        for line_num, (pid, pname, cat, subcat, ucost, list_price) in enumerate(chosen_products, start=1):
            qty = rng.choices([1, 2, 3, 4, 5, 8], weights=[0.42, 0.26, 0.14, 0.09, 0.06, 0.03])[0]
            discount = rng.choices([0.0, 0.05, 0.10, 0.15, 0.20], weights=[0.55, 0.15, 0.15, 0.10, 0.05])[0]
            sales_amt = round(qty * list_price * (1.0 - discount), 2)

            fmt_roll = rng.random()
            if fmt_roll < 0.04:
                date_str = order_dt.strftime("%m/%d/%Y")
            elif fmt_roll < 0.07:
                date_str = order_dt.strftime("%d-%b-%Y")
            else:
                date_str = order_dt.strftime("%Y-%m-%d")

            region_str = f" {region.lower()} " if rng.random() < 0.03 else region
            cat_str = cat.upper() if rng.random() < 0.02 else cat

            rows.append([
                order_id, line_num, date_str, cust_id, cust_name, segment,
                region_str, country, state, city, pid, pname, cat_str, subcat,
                qty, list_price, ucost, discount, sales_amt,
            ])

    clean_row_count = len(rows)
    anomalies = {"exact_duplicates": 0, "null_rows": 0, "negative_amounts": 0, "bad_dates": 0}

    for r in rng.sample(rows, k=45):
        rows.append(list(r))
        anomalies["exact_duplicates"] += 1

    for i in range(35):
        base = list(rng.choice(rows[:clean_row_count]))
        base[0] = f"ORD-NULL-{i:04d}"
        field_choice = i % 4
        if field_choice == 0:
            base[2] = ""
        elif field_choice == 1:
            base[3] = ""
        elif field_choice == 2:
            base[11] = ""
        else:
            base[18] = ""
        rows.append(base)
        anomalies["null_rows"] += 1

    for i in range(30):
        base = list(rng.choice(rows[:clean_row_count]))
        base[0] = f"ORD-NEG-{i:04d}"
        if i % 2 == 0:
            base[18] = round(-abs(float(base[18])), 2)
        else:
            base[14] = -1 if i % 4 == 1 else 0
            base[18] = round(-abs(float(base[15])), 2)
        rows.append(base)
        anomalies["negative_amounts"] += 1

    bad_dates = ["2024-02-30", "13/45/2024", "not_a_date", "2025-99-01", "N/A"]
    for i in range(25):
        base = list(rng.choice(rows[:clean_row_count]))
        base[0] = f"ORD-BADDT-{i:04d}"
        base[2] = bad_dates[i % len(bad_dates)]
        rows.append(base)
        anomalies["bad_dates"] += 1

    rng.shuffle(rows)

    with output_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)

    return {
        "total_raw_rows": len(rows),
        "expected_valid_rows": clean_row_count,
        **anomalies,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate raw retail sales CSV for testing.")
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "data" / "raw" / "retail_sales_raw.csv",
        help="Output CSV path",
    )
    parser.add_argument("--orders", type=int, default=3200, help="Number of base orders")
    args = parser.parse_args()

    stats = generate_raw_csv(args.output, n_clean_orders=args.orders)
    print(f"Generated raw dataset at {args.output}: {stats}")


if __name__ == "__main__":
    main()
