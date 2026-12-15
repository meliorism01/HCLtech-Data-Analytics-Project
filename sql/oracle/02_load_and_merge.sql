-- ============================================================================
-- 02_load_and_merge.sql
-- Idempotent MERGE load from STG_RETAIL_SALES into Star Schema tables
-- ============================================================================

MERGE INTO DIM_DATE d
USING (
    SELECT DISTINCT
        date_key,
        order_date_std                       AS full_date,
        EXTRACT(YEAR FROM order_date_std)    AS year_num,
        TO_NUMBER(TO_CHAR(order_date_std, 'Q')) AS quarter_num,
        EXTRACT(MONTH FROM order_date_std)   AS month_num,
        TO_CHAR(order_date_std, 'Mon')       AS month_name,
        TO_CHAR(order_date_std, 'YYYY-MM')   AS year_month,
        TO_NUMBER(TO_CHAR(order_date_std, 'D')) AS day_of_week,
        TRIM(TO_CHAR(order_date_std, 'Day')) AS day_name
    FROM STG_RETAIL_SALES
) s
ON (d.date_key = s.date_key)
WHEN NOT MATCHED THEN
    INSERT (date_key, full_date, year_num, quarter_num, month_num, month_name, year_month, day_of_week, day_name)
    VALUES (s.date_key, s.full_date, s.year_num, s.quarter_num, s.month_num, s.month_name, s.year_month, s.day_of_week, s.day_name);

MERGE INTO DIM_PRODUCT d
USING (
    SELECT DISTINCT product_id, product_name, category, sub_category, unit_cost, unit_price AS list_price
    FROM STG_RETAIL_SALES
) s
ON (d.product_id = s.product_id)
WHEN MATCHED THEN
    UPDATE SET
        d.product_name = s.product_name,
        d.category     = s.category,
        d.sub_category = s.sub_category,
        d.unit_cost    = s.unit_cost,
        d.list_price   = s.list_price
WHEN NOT MATCHED THEN
    INSERT (product_id, product_name, category, sub_category, unit_cost, list_price)
    VALUES (s.product_id, s.product_name, s.category, s.sub_category, s.unit_cost, s.list_price);

MERGE INTO DIM_CUSTOMER d
USING (
    SELECT DISTINCT customer_id, customer_name, segment
    FROM STG_RETAIL_SALES
) s
ON (d.customer_id = s.customer_id)
WHEN MATCHED THEN
    UPDATE SET
        d.customer_name = s.customer_name,
        d.segment       = s.segment
WHEN NOT MATCHED THEN
    INSERT (customer_id, customer_name, segment)
    VALUES (s.customer_id, s.customer_name, s.segment);

MERGE INTO DIM_REGION d
USING (
    SELECT DISTINCT region AS region_name, country, state AS state_name, city
    FROM STG_RETAIL_SALES
) s
ON (d.region_name = s.region_name AND d.country = s.country AND d.state_name = s.state_name AND d.city = s.city)
WHEN NOT MATCHED THEN
    INSERT (region_name, country, state_name, city)
    VALUES (s.region_name, s.country, s.state_name, s.city);

MERGE INTO FACT_SALES f
USING (
    SELECT
        s.order_id,
        s.order_line_num,
        s.date_key,
        p.product_sk,
        c.customer_sk,
        r.region_sk,
        s.quantity,
        s.unit_price,
        s.discount_pct,
        s.sales_amount,
        s.cost_amount,
        s.gross_profit
    FROM STG_RETAIL_SALES s
    JOIN DIM_PRODUCT  p ON p.product_id  = s.product_id
    JOIN DIM_CUSTOMER c ON c.customer_id = s.customer_id
    JOIN DIM_REGION   r ON r.region_name = s.region
                       AND r.country     = s.country
                       AND r.state_name  = s.state
                       AND r.city        = s.city
) src
ON (f.order_id = src.order_id AND f.order_line_num = src.order_line_num)
WHEN MATCHED THEN
    UPDATE SET
        f.quantity     = src.quantity,
        f.sales_amount = src.sales_amount,
        f.cost_amount  = src.cost_amount,
        f.gross_profit = src.gross_profit
WHEN NOT MATCHED THEN
    INSERT (order_id, order_line_num, date_key, product_sk, customer_sk, region_sk,
            quantity, unit_price, discount_pct, sales_amount, cost_amount, gross_profit)
    VALUES (src.order_id, src.order_line_num, src.date_key, src.product_sk, src.customer_sk, src.region_sk,
            src.quantity, src.unit_price, src.discount_pct, src.sales_amount, src.cost_amount, src.gross_profit);

COMMIT;
