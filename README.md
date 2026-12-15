# Sales Performance Dashboard (Retail & E-Commerce)

End-to-end **Python (pandas) → Oracle SQL (Star Schema) → Power BI** analytics project with automated data quality auditing, cross-layer reconciliation (`< 0.1%` variance), unit/integration tests, and an interactive browser dashboard demo.

---

## Project Structure

```text
sales-performance-dashboard/
├── data/
│   ├── raw/                        # Raw retail sales CSV (with seeded anomalies)
│   ├── cleaned/                    # Cleaned Star Schema CSVs + reconciliation_summary.json
│   ├── quarantine/                 # Rejected rows with explicit rejection_reason
│   └── demo_retail.db              # Local SQLite Star Schema DB for instant SQL verification
├── docs/
│   ├── problem_statement_and_kpis.md
│   ├── star_schema_diagram.md      # Mermaid ER / Star Schema diagram
│   ├── data_quality_report.md      # Auto-generated data quality audit
│   └── business_insights.md        # Auto-generated insights & reconciliation table
├── notebooks/
│   └── 01_eda_and_cleaning.ipynb   # Step-by-step EDA & pandas cleaning notebook
├── sql/oracle/
│   ├── 01_ddl_star_schema.sql      # Oracle DDL (STG, DIM_DATE, DIM_PRODUCT, DIM_CUSTOMER, DIM_REGION, FACT_SALES)
│   ├── 02_load_and_merge.sql       # Idempotent MERGE INTO Star Schema load
│   ├── 02b_load_via_python_oracledb.py # Optional python-oracledb loader
│   ├── load_data.ctl               # SQL*Loader control file
│   ├── 03_analytical_queries.sql   # Joins, GROUP BY, ROLLUP, RANK, DENSE_RANK, LAG, YTD running total
│   └── 04_views_and_reconciliation.sql # BI reporting views & STG vs FACT reconciliation
├── powerbi/
│   ├── dax_measures.dax            # 10 production DAX measures (6 KPIs + MoM + Top 10)
│   ├── power_query_m.pq            # Power Query M ingestion template
│   └── POWERBI_BUILD_GUIDE.md      # Step-by-step .pbix build & verification guide
├── dashboard_demo/
│   ├── index.html                  # Interactive browser dashboard (6 KPIs, 4 slicers, drill-down)
│   └── dashboard_data.js           # Exported fact-joined dataset for offline browser demo
├── src/
│   ├── generate_raw_data.py        # Deterministic Kaggle-style CSV generator
│   ├── clean_and_transform.py      # pandas ETL + Star Schema exporter
│   └── run_local_demo_db.py        # Local SQLite verification & insights generator
├── tests/
│   └── test_pipeline.py            # pytest suite for all key test cases & acceptance criteria
├── requirements.txt
└── README.md
```

---

## Quickstart (Run End-to-End Locally)

```powershell
# 1. Activate virtual environment (or create one and pip install -r requirements.txt)
.\.venv\Scripts\Activate.ps1

# 2. Generate raw CSV (with seeded nulls, duplicates, negative amounts, date errors)
python src/generate_raw_data.py

# 3. Run pandas cleaning, quarantine & Star Schema export
python src/clean_and_transform.py

# 4. Load local SQLite Star Schema, run SQL verification & generate insights
python src/run_local_demo_db.py

# 5. Run automated pytest verification suite
pytest -v
```

### View the Interactive Dashboard Demo
Open `dashboard_demo/index.html` directly in any web browser (Chrome/Edge) to interact with all **6 KPI cards**, **4 slicers** (Region, Year, Category, Segment), **Monthly Trend**, **Regional Sales**, **Top 10 Products**, and **Category → Sub-Category → Product** drill-down.

### Deploy to Oracle Database & Power BI Desktop
1. Run `sql/oracle/01_ddl_star_schema.sql` in your Oracle DB.
2. Load `data/cleaned/retail_sales_cleaned.csv` into `STG_RETAIL_SALES` via `sqlldr control=sql/oracle/load_data.ctl` or `python sql/oracle/02b_load_via_python_oracledb.py`.
3. Execute `sql/oracle/02_load_and_merge.sql`, `03_analytical_queries.sql`, and `04_views_and_reconciliation.sql`.
4. Follow `powerbi/POWERBI_BUILD_GUIDE.md` with `powerbi/dax_measures.dax` to build and save your `.pbix` file in Power BI Desktop.
