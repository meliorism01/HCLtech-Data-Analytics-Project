// ============================================================================
// power_query_m.pq
// Power Query (M) template to load cleaned Star Schema CSVs into Power BI
// Replace <PROJECT_ROOT> with your local path, e.g.:
// C:\Users\MANIK MEHRA\.gemini\antigravity\scratch\sales-performance-dashboard
// ============================================================================

// --- Query 1: FACT_SALES ---
let
    Source = Csv.Document(
        File.Contents("<PROJECT_ROOT>\data\cleaned\fact_sales.csv"),
        [Delimiter=",", Columns=13, Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"sales_sk", Int64.Type},
        {"order_line_id", type text},
        {"order_id", type text},
        {"date_key", Int64.Type},
        {"product_key", Int64.Type},
        {"customer_key", Int64.Type},
        {"region_key", Int64.Type},
        {"quantity", Int64.Type},
        {"unit_price", Currency.Type},
        {"discount_pct", Percentage.Type},
        {"sales_amount", Currency.Type},
        {"cost_amount", Currency.Type},
        {"gross_profit", Currency.Type}
    })
in
    TypedTable

// --- Query 2: DIM_DATE ---
// Load <PROJECT_ROOT>\data\cleaned\dim_date.csv, promote headers,
// set full_date as type date and date_key/year_num/quarter_num/month_num as Int64.Type.
// Mark DIM_DATE as Date Table on [full_date] in Power BI Desktop.
