# Star Schema & Entity-Relationship Diagram

The analytical data model follows a **Kimball Star Schema** optimized for Oracle SQL analytical queries and Power BI tabular relationships (single-direction `1 -> *` filtering from Dimensions to `FACT_SALES`).

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SALES : "date_key"
    DIM_PRODUCT ||--o{ FACT_SALES : "product_key"
    DIM_CUSTOMER ||--o{ FACT_SALES : "customer_key"
    DIM_REGION ||--o{ FACT_SALES : "region_key"

    FACT_SALES {
        NUMBER sales_sk PK
        VARCHAR2 order_line_id UK
        VARCHAR2 order_id
        NUMBER date_key FK
        NUMBER product_key FK
        NUMBER customer_key FK
        NUMBER region_key FK
        NUMBER quantity
        NUMBER unit_price
        NUMBER discount_pct
        NUMBER sales_amount
        NUMBER cost_amount
        NUMBER gross_profit
    }

    DIM_DATE {
        NUMBER date_key PK
        DATE full_date UK
        NUMBER year_num
        NUMBER quarter_num
        NUMBER month_num
        VARCHAR2 month_name
        VARCHAR2 year_month
        NUMBER day_of_week
    }

    DIM_PRODUCT {
        NUMBER product_key PK
        VARCHAR2 product_id UK
        VARCHAR2 product_name
        VARCHAR2 category
        VARCHAR2 sub_category
        NUMBER unit_cost
    }

    DIM_CUSTOMER {
        NUMBER customer_key PK
        VARCHAR2 customer_id UK
        VARCHAR2 customer_name
        VARCHAR2 segment
    }

    DIM_REGION {
        NUMBER region_key PK
        VARCHAR2 region_name UK
        VARCHAR2 state_name
        VARCHAR2 country
    }
```

## Grain & Integrity Rules
- **Fact Grain:** One row per valid `order_line_id` (one product line item within a customer order).
- **Surrogate Keys:** Integer keys (`date_key` in `YYYYMMDD` format; `product_key`, `customer_key`, `region_key` as surrogate integers) for fast star joins.
- **Referential Integrity:** Every foreign key in `FACT_SALES` maps to an existing dimension record; no orphan fact rows are permitted.
