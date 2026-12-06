-- STEP looker03.02 looker_ecommerce.orders.sql
SELECT *
FROM
{{ source('looker_ecommerce','orders') }}
