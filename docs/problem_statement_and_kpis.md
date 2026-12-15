# Problem Statement & KPI Definitions

## 1. Business Problem Statement
A retail and e-commerce organization collects daily transactional sales data across multiple regions, customer segments, and product categories. Currently, raw sales exports (CSV) suffer from data quality anomalies—including missing values, duplicate order lines, negative/corrupted transaction amounts, and inconsistent date formats—making executive reporting unreliable and slow.

**Objective:** Build an end-to-end, auditable analytics pipeline that:
1. Ingests and cleans raw retail sales CSV data using **Python (pandas)**, quarantining invalid records with explicit rejection reasons.
2. Models the cleaned data into a **Star Schema** in **Oracle SQL** with production DDL, automated load/merge scripts, analytical window-function queries, and reporting views.
3. Delivers an executive **Power BI Sales Performance Dashboard** (plus an interactive local web demo) with at least **5 KPIs**, **3+ slicers**, **drill-down hierarchies**, and **< 0.1% reconciliation variance** across CSV, Oracle SQL, and Power BI.

---

## 2. Core KPI Definitions

| # | KPI Name | Business Definition | Formula / Grain | Target / Acceptance |
|---|---|---|---|---|
| 1 | **Total Sales (Revenue)** | Total gross revenue from valid completed order lines | `SUM(sales_amount)` | Reconciles within **0.1%** across CSV, Oracle, and Power BI |
| 2 | **Total Orders** | Count of distinct valid customer orders | `COUNT(DISTINCT order_id)` | Matches cleaned fact grain |
| 3 | **Total Units Sold** | Total quantity of items sold across all valid order lines | `SUM(quantity)` | Positive integer > 0 per line |
| 4 | **Average Order Value (AOV)** | Average revenue generated per distinct order | `Total Sales / Total Orders` | Calculated dynamically at filter context |
| 5 | **Gross Profit** | Total revenue minus total product cost | `SUM(sales_amount - cost_amount)` | Positive margin tracking |
| 6 | **Profit Margin %** | Percentage of revenue retained as gross profit | `Gross Profit / Total Sales * 100` | Monitored by Category & Region |
| 7 | **MoM Sales Growth %** | Month-over-month percentage change in Total Sales | `(Current Month Sales - Prior Month Sales) / Prior Month Sales * 100` | Computed via `LAG()` in Oracle & `DATEADD` in DAX |

---

## 3. Slicers & Drill-Down Requirements
- **Required Slicers (minimum 3):**
  1. **Region** (`North`, `South`, `East`, `West`)
  2. **Order Date / Year-Month** (Date range & Month-Year selector)
  3. **Product Category** (`Electronics`, `Furniture`, `Office Supplies`, `Apparel`)
  4. *(Bonus)* **Customer Segment** (`Consumer`, `Corporate`, `Home Office`)
- **Drill-Down Hierarchy:**
  - `Category` -> `Sub-Category` -> `Product Name`
  - `Year` -> `Quarter` -> `Month`
