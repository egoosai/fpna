-- Fill in order status values in line 2
-- STEP looker05.02 models/marts/int_orders_pivoted.sql
{% set order_statuses = ['Shipped','Complete','Processing','Cancelled','Returned'] %} 

SELECT 
    user_id,
    COUNT(DISTINCT order_id) AS num_orders,
    -- Fill in lines 7 - 13 for looping through creating orders statuses pivot columns
    {%- for order_status in order_statuses %}
      COUNT(DISTINCT CASE WHEN status = '{{ order_status }}' THEN order_id END)
      AS num_orders_{{ order_status }}
      {% if not loop.last %},{% endif %}
    {%- endfor %}
FROM {{ ref('stg_looker__orders') }}
GROUP BY 1