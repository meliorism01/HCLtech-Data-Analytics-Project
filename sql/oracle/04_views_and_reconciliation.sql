-- ============================================================================
-- 04_views_and_reconciliation.sql
-- Production Oracle Views for Power BI & Automated Reconciliation Checks
-- ============================================================================

CREATE OR REPLACE VIEW VW_EXECUTIVE_KPIS AS
SELECT
    COUNT(DISTINCT order_id)                                          AS total_orders,
    SUM(quantity)                                                     AS total_units_sold,
    ROUND(SUM(sales_amount), 2)                                       AS total_sales,
    ROUND(SUM(cost_amount), 2)                                        AS total_cost,
    ROUND(SUM(gross_profit), 2)                                       AS total_gross_profit,
    ROUND(SUM(sales_amount) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_order_value,
    ROUND(SUM(gross_profit) / NULLIF(SUM(sales_amount), 0) * 100, 2)  AS profit_margin_pct
FROM FACT_SALES;

CREATE OR REPLACE VIEW VW_MONTHLY_SALES_TREND AS
WITH monthly AS (
    SELECT
        d.year_num,
        d.month_num,
        d.year_month,
        COUNT(DISTINCT f.order_id)    AS total_orders,
        SUM(f.quantity)               AS total_units,
        ROUND(SUM(f.sales_amount), 2) AS monthly_sales,
        ROUND(SUM(f.gross_profit), 2) AS monthly_profit
    FROM FACT_SALES f
    JOIN DIM_DATE d ON f.date_key = d.date_key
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
    SUM(monthly_sales) OVER (PARTITION BY year_num ORDER BY month_num) AS ytd_running_sales,
    ROUND(
        (monthly_sales - LAG(monthly_sales, 1) OVER (ORDER BY year_month))
        / NULLIF(LAG(monthly_sales, 1) OVER (ORDER BY year_month), 0) * 100,
        2
    ) AS mom_growth_pct
FROM monthly;

CREATE OR REPLACE VIEW VW_TOP_10_PRODUCTS AS
SELECT
    product_rank,
    product_id,
    product_name,
    category,
    sub_category,
    total_units,
    total_sales,
    total_profit,
    revenue_share_pct
FROM (
    SELECT
        p.product_id,
        p.product_name,
        p.category,
        p.sub_category,
        SUM(f.quantity)                                               AS total_units,
        ROUND(SUM(f.sales_amount), 2)                                 AS total_sales,
        ROUND(SUM(f.gross_profit), 2)                                 AS total_profit,
        ROUND(SUM(f.sales_amount) / SUM(SUM(f.sales_amount)) OVER () * 100, 2) AS revenue_share_pct,
        RANK() OVER (ORDER BY SUM(f.sales_amount) DESC)               AS product_rank
    FROM FACT_SALES f
    JOIN DIM_PRODUCT p ON f.product_sk = p.product_sk
    GROUP BY p.product_id, p.product_name, p.category, p.sub_category
)
WHERE product_rank <= 10;

CREATE OR REPLACE VIEW VW_REGIONAL_PERFORMANCE AS
SELECT
    r.region_name,
    r.state_name,
    r.city,
    p.category,
    c.segment,
    d.year_month,
    COUNT(DISTINCT f.order_id)    AS total_orders,
    SUM(f.quantity)               AS total_units,
    ROUND(SUM(f.sales_amount), 2) AS total_sales,
    ROUND(SUM(f.gross_profit), 2) AS total_profit
FROM FACT_SALES f
JOIN DIM_REGION   r ON f.region_sk   = r.region_sk
JOIN DIM_PRODUCT  p ON f.product_sk  = p.product_sk
JOIN DIM_CUSTOMER c ON f.customer_sk = c.customer_sk
JOIN DIM_DATE     d ON f.date_key    = d.date_key
GROUP BY r.region_name, r.state_name, r.city, p.category, c.segment, d.year_month;

SELECT
    stg.stg_rows,
    fct.fact_rows,
    (stg.stg_rows - fct.fact_rows) AS row_diff,
    stg.stg_sales,
    fct.fact_sales,
    ROUND(ABS(stg.stg_sales - fct.fact_sales) / NULLIF(stg.stg_sales, 0) * 100, 4) AS pct_diff,
    CASE
        WHEN ABS(stg.stg_sales - fct.fact_sales) / NULLIF(stg.stg_sales, 0) <= 0.001
             AND stg.stg_rows = fct.fact_rows
        THEN 'PASS'
        ELSE 'FAIL'
    END AS reconciliation_status
FROM (SELECT COUNT(*) AS stg_rows, ROUND(SUM(sales_amount), 2) AS stg_sales FROM STG_RETAIL_SALES) stg
CROSS JOIN (SELECT COUNT(*) AS fact_rows, ROUND(SUM(sales_amount), 2) AS fact_sales FROM FACT_SALES) fct;
