---
created: 2026-12-06T08:29
updated: 2026-12-07T16:31
---
<!-- STEP looker01.01 init -->
```shell
cd warehouse/dbt_example
python -m venv .venv
python -m pip install dbt-duckdb
dbt --version
python -c "import duckdb; print(duckdb.__version__)"

dbt init looker_ecommerce
cd looker_ecommerce
dbt debug
```

模型命名结构：
<data_source>__<model_name>.sql
stg_looker__distribution_center.sql

yaml文件命名结构：
_<data_source>__<artifact_type>.yml
_looker__models.yml

<!-- STEP looker90.01 上下游依赖计算-->

```shell
-s 是--select的缩写，用于选择要构建的模型。
# 导入上游 seed、构建模型，再运行相关测试
dbt build -s +stg_looker__distribution_centers

# 对已存在的模型和上游依赖运行测试
dbt test -s +stg_looker__distribution_centers
```
- +模型名：模型及其所有上游依赖。
- 模型名+：模型及其所有下游依赖者。
- +模型名+：模型及其所有上游和下游。
- 模型名：只选当前模型。执行时，它直接引用的上游对象必须存在且可查询，若上游对象是view，那么会继续向上查找view引用的上游对象，直到找到可查询的table。

<!-- STEP looker90.02 dbt语句 -->

| 命令 | 核心作用 | 是否修改数据库 | 是否包含测试 |
| :--- | :--- | :--- | :--- |
| **`dbt run`** | 编译并执行模型 SQL，在数据库中创建或更新表/视图 | ✅ 会修改 | ❌ 不包含 |
| **`dbt test`** | 运行 schema 和 data 测试，输出通过/失败结果 | ❌ 只读 | ✅ 仅执行测试 |
| **`dbt seed`** | 将项目中的 CSV 文件加载为数据仓库中的表 | ✅ 会修改 | ❌ 不包含 |
| **`dbt snapshot`** | 跟踪数据随时间的变化，记录缓慢变化维的历史记录 | ✅ 会修改 | ❌ 不包含 |
| **`dbt build`** | 按依赖图顺序执行模型、测试、快照和种子文件 | ✅ 会修改 | ✅ 包含 |

| 命令                | 核心作用                                                              | 对本地文件的影响     | 是否连接数仓      | 文件                                                                          |
| :---------------- | :---------------------------------------------------------------- | :----------- | :---------- | --------------------------------------------------------------------------- |
| **`dbt clean`**   | **清理环境**：删除编译产物、依赖包等临时文件<websource>source_group_web_1</websource> | 🗑️ **删除**文件 | ❌ 不需要       | `target/` 目录（存放所有编译后的 SQL 和运行产物）和 `dbt_packages/` 目录（通过 `dbt deps` 安装的第三方包) |
| **`dbt compile`** | **编译代码**：将 Jinja 模板渲染为纯 SQL 文件，放在                                 | 📄 **生成**文件  | ✅ 需要（获取元数据） | `target/compiled/` 目录下生成对应的纯 SQL 文件                                         |

<!-- STEP looker90.03 jinja -->
## Jinja
### Jinja类型

- Jinja 语句用 {%...%} 包裹
 '{% set order_statuses = ['Shipped', 'Complete', 'Processing'] %}'
- Jinja 表达式用 {{...}} 包裹
 'SELECT * FROM {{ ref('stg_looker__users') }}' 
- Jinja 注释用 {#...#} 包裹
 '{# This is a comment #}'

### Jinja语句
语句类型：set,loop,if/else,macros等
#### Set
```sql
{% set country = 'Australia' %}

SELECT ...
FROM ...
WHERE country = '{{ country }}'
```
#### Loop
```sql
{% for order_status in order_statuses %}
	SUM( 
		CASE WHEN status = '{{ order_status }}' 
		THEN order_id 
		END) 
{% endfor %}
```
重复的sql
```sql
SELECT
  user_id,
  SUM(CASE WHEN status = 'Shipped' THEN 1 ELSE 0 END)
    AS num_orders_Shipped,
  SUM(CASE WHEN status = 'Complete' THEN 1 ELSE 0 END)
    AS num_orders_Complete,
  SUM(CASE WHEN status = 'Processing' THEN 1 ELSE 0 END)
    AS num_orders_Processing,
FROM {{ ref('stg_looker__orders') }}
GROUP BY 1
```
优化后
```sql
{% set order_statuses = ['Shipped', 'Complete', 'Processing'] %}

SELECT
  user_id,
  {% for order_status in order_statuses %}
    SUM(CASE WHEN status = '{{ order_status }}' THEN 1 ELSE 0 END)
    AS num_orders_{{ order_status }}
  {% endfor %}
FROM {{ ref('stg_looker__orders') }}
GROUP BY 1
```
#### if/else
```sql
{% if order_status == 'Shipped' %}
  Shipped
{% elif order_status == 'Complete' %}
  Complete
{% else %}
  Processing
```
#### 宏
- jinja编写的函数
- 包装常用逻辑，避免重复编写
- 存在 /macros 文件夹
##### 常用函数
- COALESCE(value1,value2,...)：将null值替换成第一个非null值

##### 例子
定义
```sql
--如果column_name是null，则返回0,否则返回原值
-- {%- endmacro %}：去掉左边的连续空白，tab和换行
{% macro coalesce_and_round(column_name, decimal_places = 2) -%}
  ROUND(COALESCE({{ column_name }}, 0), {{ decimal_places }})
{%- endmacro %}
```
使用
```sql
SELECT {{ coalesce_and_round('amount') }} AS amount,
       {{ coalesce_and_round('tax', 3) }} AS tax
FROM {{ ref('stg_orders') }}
```

## 生成文档和血缘关系
<!-- STEP looker07.01 docs -->
```shell
dbt docs generate
dbt docs serve --port 8080

dbt docs generate --static
mkdir -p site
cp target/static_index.html site/index.html
```