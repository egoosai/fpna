-- STEP dbt01.03.02 定义模型
select
  first_name,
  last_name,
  address,
  item_quantity,
from {{ source('dwd', 'orders') }}