WITH item_summary AS (
    SELECT
        order_id,
        COUNT(*) AS total_items,
        SUM(price) AS total_product_value,
        SUM(freight_value) AS total_freight_value
    FROM {{ ref('stg_order_items') }}
    GROUP BY order_id
),

payment_summary AS (
    SELECT
        order_id,
        SUM(payment_value) AS total_payment_value
    FROM {{ ref('stg_order_payments') }}
    GROUP BY order_id
),

review_summary AS (
    SELECT
        order_id,
        AVG(review_score) AS average_review_score,
        COUNT(*) AS total_reviews
    FROM {{ ref('stg_order_reviews') }}
    GROUP BY order_id
)

SELECT
    o.order_id,
    o.customer_id,
    o.order_status,
    DATE(o.order_purchase_timestamp) AS order_date,
    i.total_items,
    i.total_product_value,
    i.total_freight_value,
    p.total_payment_value,
    r.average_review_score,
    r.total_reviews
FROM {{ ref('stg_orders') }} AS o
LEFT JOIN item_summary AS i USING (order_id)
LEFT JOIN payment_summary AS p USING (order_id)
LEFT JOIN review_summary AS r USING (order_id)