-- STEP looker05.03 定义marts/customers.sql

WITH customer_base AS (
    SELECT 
        id AS user_id,
        first_name AS customer_first_name,
        last_name AS customer_last_name,
        country AS customer_country,
        traffic_source AS customer_acquisition_channel
    FROM {{ ref('stg_looker__users')}}
)

, order_items AS (
    SELECT 
        user_id,
        SUM(sale_price) AS total_amount_spent,
        COUNT(DISTINCT id) AS total_items_purchased,
        MIN(created_at) AS first_order_completed_at,
        MAX(created_at) AS last_order_completed_at
    FROM {{ ref('stg_looker__order_items') }}
    WHERE status = 'Complete'
    -- GROUP BY 1是按照第一个字段分组，这里是user_id
    GROUP BY 1
)

, orders AS (
    -- SELECT 
    --     user_id,
    --     COUNT(DISTINCT order_id) AS num_orders,
    --     COUNT(DISTINCT 
    --         CASE WHEN status = 'Shipped'
    --         THEN order_id
    --         END) AS num_orders_shipped,
    --     COUNT(DISTINCT 
    --         CASE WHEN status = 'Complete'
    --         THEN order_id
    --         END) AS num_orders_complete,
    --     COUNT(DISTINCT 
    --         CASE WHEN status = 'Processing'
    --         THEN order_id
    --         END) AS num_orders_processing,
    --     COUNT(DISTINCT 
    --         CASE WHEN status = 'Cancelled'
    --         THEN order_id
    --         END) AS num_orders_cancelled,
    --     COUNT(DISTINCT 
    --         CASE WHEN status = 'Returned'
    --         THEN order_id
    --         END) AS num_orders_returned
    -- FROM {{ ref('stg_looker__orders') }}
    -- GROUP BY 1
    -- STEP looker05.04 替换orders子查询
    SELECT *
    FROM {{ref('int_orders__pivoted')}}
)

, web_traffic AS (
    -- SELECT 
    -- --     user_id,
    -- --     COUNT(DISTINCT session_id) AS num_web_sessions
    -- -- FROM {{ ref('stg_looker__events') }}
    -- -- GROUP BY 1
    -- STEP looker05.05 替换web_traffic子查询
    SELECT *
    FROM {{ref('int_events__pivoted')}}
)

SELECT
    cb.user_id,
    -- dimensions
    cb.customer_first_name,
    cb.customer_last_name,
    cb.customer_country,
    cb.customer_acquisition_channel,
    -- facts 
    oi.total_amount_spent,
    oi.total_items_purchased,
    oi.first_order_completed_at,
    oi.last_order_completed_at,
    o.num_orders,
    o.num_orders_shipped,
    o.num_orders_complete,
    o.num_orders_processing,
    o.num_orders_cancelled,
    o.num_orders_returned,
    wt.num_web_sessions,
FROM customer_base cb
LEFT JOIN order_items oi 
    on cb.user_id = oi.user_id
LEFT JOIN orders o
    ON cb.user_id = o.user_id 
LEFT JOIN web_traffic wt 
    ON cb.user_id = wt.user_id
