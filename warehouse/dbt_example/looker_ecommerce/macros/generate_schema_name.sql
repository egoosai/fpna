-- STEP looker01.02 -- 生成schema名称的宏

-- 指定schema名称的宏，不用和target.schema绑定，避免在不同环境下schema名称不一致
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}