# Data Quality & ETL Reconciliation Report

## 1. Pipeline Execution Summary
- **Raw Input Rows**: 5,165
- **Cleaned Valid Rows**: 5,030 (97.39% pass rate)
- **Quarantined (Rejected) Rows**: 135
- **Date Coverage**: `2024-01-01` to `2025-12-31`

## 2. Quarantine Breakdown by Test Case
| Rejection Reason | Row Count |
|---|---|
| `DUPLICATE_ORDER_LINE` | 45 |
| `INVALID_DATE_FORMAT` | 20 |
| `NEGATIVE_OR_NON_POSITIVE_AMOUNT` | 30 |
| `NULL_CRITICAL_FIELD` | 40 |

## 3. Baseline Financial & Volume Totals (Source of Truth for Reconciliation)
| Metric | Value |
|---|---|
| **Distinct Orders** | 3,200 |
| **Total Units Sold** | 11,367 |
| **Total Sales (Revenue)** | $3,060,091.23 |
| **Total Cost (COGS)** | $1,736,843.50 |
| **Total Gross Profit** | $1,323,247.73 |
| **Gross Profit Margin %** | 43.24% |
| **Average Order Value (AOV)** | $956.28 |

## 4. Verification Checks Applied
1. **Null / Missing Critical Fields**: Quarantined rows missing `order_id`, `order_date`, `customer_id`, `product_name`, `sales_amount`, or `quantity`.
2. **Duplicate Detection**: Deduplicated on composite business key `(order_id, order_line_num)`.
3. **Negative / Non-Positive Amounts**: Quarantined rows with `sales_amount <= 0`, `quantity <= 0`, or `unit_price <= 0`.
4. **Date Format Standardization**: Parsed mixed `YYYY-MM-DD`, `MM/DD/YYYY`, and `DD-Mon-YYYY` formats into ISO `YYYY-MM-DD`; quarantined invalid calendar dates (`2024-02-30`, `not_a_date`, etc.).
5. **Categorical Standardization**: Trimmed whitespace and normalized casing on `region`, `category`, `sub_category`, and `segment`.
