# Power BI Desktop Build & Verification Guide (`.pbix`)

> **Note:** `.pbix` files are binary packages created by **Power BI Desktop** (Windows). Follow these exact steps to assemble `Sales_Performance_Dashboard.pbix` from the cleaned Star Schema CSVs or Oracle SQL views.

## 1. Load Data (Star Schema)
1. Open **Power BI Desktop** -> **Get Data** -> **Text/CSV** (or **Oracle Database** pointing to `DIM_DATE`, `DIM_PRODUCT`, `DIM_CUSTOMER`, `DIM_REGION`, `FACT_SALES`).
2. Load the 5 files from `data/cleaned/`:
   - `dim_date.csv`
   - `dim_product.csv`
   - `dim_customer.csv`
   - `dim_region.csv`
   - `fact_sales.csv`
3. In **Model View**, verify the 4 single-direction `1 -> *` relationships:
   - `dim_date[date_key]` -> `fact_sales[date_key]` (Mark `dim_date` as Date Table on `full_date`)
   - `dim_product[product_sk]` -> `fact_sales[product_sk]`
   - `dim_customer[customer_sk]` -> `fact_sales[customer_sk]`
   - `dim_region[region_sk]` -> `fact_sales[region_sk]`

## 2. Create DAX Measures
Create a `_Measures` table and paste the measures from `powerbi/dax_measures.dax`:
- `Total Sales`, `Total Orders`, `Total Units Sold`, `Average Order Value`, `Gross Profit`, `Profit Margin %`, `MoM Sales Growth %`, `Product Sales Rank`.

## 3. Build Visuals & Slicers
- **Top Row (6 KPI Cards)**: `Total Sales`, `Total Orders`, `Total Units Sold`, `Average Order Value`, `Gross Profit`, `Profit Margin %`.
- **Left/Top Slicer Panel (3+ Slicers)**:
  1. `dim_region[region_name]` (Tile / Dropdown)
  2. `dim_date[year_num]` & `dim_date[year_month]` (Dropdown / Between)
  3. `dim_product[category]` (Tile)
  4. `dim_customer[segment]` (Dropdown)
- **Middle Left (Line & Clustered Column Chart)**:
  - X-Axis: `dim_date[year_month]`
  - Column Y-Axis: `[Total Sales]`
  - Line Y-Axis: `[MoM Sales Growth %]`
- **Middle Right (Clustered Bar Chart - Regional Performance)**:
  - Y-Axis: `dim_region[region_name]` -> `dim_region[state_name]` -> `dim_region[city]` (Drill-down enabled)
  - X-Axis: `[Total Sales]`
- **Bottom Left (Top 10 Products Bar Chart)**:
  - Y-Axis: `dim_product[product_name]`
  - X-Axis: `[Total Sales]`
  - Visual Filter: `Product Sales Rank <= 10`
- **Bottom Right (Matrix with Product Drill-Down)**:
  - Rows Hierarchy: `dim_product[category]` -> `dim_product[sub_category]` -> `dim_product[product_name]`
  - Values: `[Total Sales]`, `[Gross Profit]`, `[Profit Margin %]`, `[Total Units Sold]`

## 4. Reconciliation Check
With all slicers cleared, confirm Power BI's `Total Sales` card and `COUNTROWS(fact_sales)` match `docs/data_quality_report.md` and `docs/business_insights.md` within **0.1%** (expected: **0.00%**).
Save as `powerbi/Sales_Performance_Dashboard.pbix`.
