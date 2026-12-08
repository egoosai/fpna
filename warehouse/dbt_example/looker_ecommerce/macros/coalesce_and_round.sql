-- STEP looker06.01 create a macro
{%- macro coalesce_and_round(column, decimal_places = 2) -%}
    ROUND(COALESCE({{ column }}, 0), {{ decimal_places }})
{%- endmacro %}