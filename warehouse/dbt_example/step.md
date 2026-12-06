---
created: 2026-12-06T08:29
updated: 2026-12-06T08:32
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

<!-- STEP looker05.01 上下游依赖计算-->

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

