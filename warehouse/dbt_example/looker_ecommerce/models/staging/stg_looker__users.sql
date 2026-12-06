-- STEP looker03.02 looker_ecommerce.users.sql
SELECT *
FROM
{{ source('looker_ecommerce','users') }}
