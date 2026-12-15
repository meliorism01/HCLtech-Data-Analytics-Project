-- ============================================================================
-- load_data.ctl
-- Oracle SQL*Loader Control File for loading retail_sales_cleaned.csv
-- Usage: sqlldr userid=user/pass@db control=load_data.ctl log=load_data.log
-- ============================================================================
OPTIONS (SKIP=1, ERRORS=50, DIRECT=TRUE)
LOAD DATA
INFILE '../../data/cleaned/retail_sales_cleaned.csv'
TRUNCATE INTO TABLE STG_RETAIL_SALES
FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
TRAILING NULLCOLS
(
    order_id          CHAR(30),
    order_line_num    INTEGER EXTERNAL,
    order_date        FILLER CHAR(20),
    customer_id       CHAR(30),
    customer_name     CHAR(120),
    segment           CHAR(40),
    region            CHAR(40),
    country           CHAR(60),
    state             CHAR(60),
    city              CHAR(80),
    product_id        CHAR(30),
    product_name      CHAR(150),
    category          CHAR(60),
    sub_category      CHAR(60),
    quantity          INTEGER EXTERNAL,
    unit_price        DECIMAL EXTERNAL,
    unit_cost         DECIMAL EXTERNAL,
    discount_pct      DECIMAL EXTERNAL,
    sales_amount      DECIMAL EXTERNAL,
    order_date_std    DATE "YYYY-MM-DD",
    date_key          INTEGER EXTERNAL,
    order_year        FILLER INTEGER EXTERNAL,
    order_quarter     FILLER INTEGER EXTERNAL,
    order_month       FILLER INTEGER EXTERNAL,
    year_month        FILLER CHAR(7),
    cost_amount       DECIMAL EXTERNAL,
    gross_profit      DECIMAL EXTERNAL
)
