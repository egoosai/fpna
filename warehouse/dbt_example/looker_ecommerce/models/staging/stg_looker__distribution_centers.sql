-- STEP looker02.02 配置seed-looker__distribution_centers.sql

-- 加载csv：dbt seed --select "looker__distribution_centers"
SELECT
    id,name,latitude,longitude
FROM
    {{ ref('looker__distribution_centers') }}