-- ============================================================================
-- 03_analytical_queries.sql
-- Core Oracle SQL: Joins, GROUP BY, ROLLUP, and Window Functions
-- ============================================================================

-- 1. Executive KPIs Summary
SELECT
    COUNT(DISTINCT order_id)                                          AS total_orders,
    SUM(quantity)                                                     AS total_units_sold,
    ROUND(SUM(sales_amount), 2)                                       AS total_sales,
    ROUND(SUM(gross_profit), 2)                                       AS total_gross_profit,
    ROUND(SUM(sales_amount) / NULLIF(COUNT(DISTINCT order_id), 0), 2) AS avg_order_value,
    ROUND(SUM(gross_profit) / NULLIF(SUM(sales_amount), 0) * 100, 2)  AS profit_margin_pct
FROM FACT_SALES;

-- 2. Top 10 Products by Total Sales (Window Function: RANK() & Revenue Share)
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
WHERE product_rank <= 10
ORDER BY product_rank;

-- 3. Monthly Sales Trend with Running Total & MoM Growth % (Window Functions: SUM() OVER, LAG())
WITH monthly_sales AS (
    SELECT
        d.year_num,
        d.month_num,
        d.year_month,
        COUNT(DISTINCT f.order_id)     AS total_orders,
        SUM(f.quantity)                AS total_units,
        ROUND(SUM(f.sales_amount), 2)  AS monthly_sales,
        ROUND(SUM(f.gross_profit), 2)  AS monthly_profit
    FROM FACT_SALES f
    JOIN DIM_DATE d ON f.date_key = d.date_key
    GROUP BY d.year_num, d.month_num, d.year_month
)
SELECT
    year_month,
    total_orders,
    total_units,
    monthly_sales,
    monthly_profit,
    SUM(monthly_sales) OVER (PARTITION BY year_num ORDER BY month_num) AS ytd_running_sales,
    LAG(monthly_sales, 1) OVER (ORDER BY year_month)                   AS prev_month_sales,
    ROUND(
        (monthly_sales - LAG(monthly_sales, 1) OVER (ORDER BY year_month))
        / NULLIF(LAG(monthly_sales, 1) OVER (ORDER BY year_month), 0) * 100,
        2
    ) AS mom_growth_pct
FROM monthly_sales
ORDER BY year_month;

-- 4. Regional Performance & Category Mix (GROUP BY + Window Partition)
SELECT
    r.region_name,
    p.category,
    COUNT(DISTINCT f.order_id)                                        AS total_orders,
    ROUND(SUM(f.sales_amount), 2)                                     AS total_sales,
    ROUND(SUM(f.gross_profit), 2)                                     AS total_profit,
    ROUND(SUM(f.sales_amount) / SUM(SUM(f.sales_amount)) OVER (PARTITION BY r.region_name) * 100, 2)
        AS pct_within_region
FROM FACT_SALES f
JOIN DIM_REGION  r ON f.region_sk  = r.region_sk
JOIN DIM_PRODUCT p ON f.product_sk = p.product_sk
GROUP BY r.region_name, p.category
ORDER BY r.region_name, total_sales DESC;

-- 5. Regional & Segment Rollup (GROUP BY ROLLUP)
SELECT
    NVL(r.region_name, 'ALL REGIONS') AS region_name,
    NVL(c.segment, 'ALL SEGMENTS')    AS segment,
    COUNT(DISTINCT f.order_id)        AS total_orders,
    ROUND(SUM(f.sales_amount), 2)     AS total_sales
FROM FACT_SALES f
JOIN DIM_REGION   r ON f.region_sk   = r.region_sk
JOIN DIM_CUSTOMER c ON f.customer_sk = c.customer_sk
GROUP BY ROLLUP (r.region_name, c.segment)
ORDER BY r.region_name NULLS LAST, total_sales DESC;
