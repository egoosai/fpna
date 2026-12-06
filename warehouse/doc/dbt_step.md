<!-- STEP dbt01.01 install -->
```shell
cd warehouse
python -m venv .venv
source .venv/bin/activate
python -m pip install dbt-postgres
dbt --version
```

<!-- STEP dbt01.02 init -->
```shell
dbt init
mfoa # 输入项目名称
1 # 选择数据库
127.0.0.1 # host
5432 # port
analysis_dbt_user # user
**** # password
analysis # dbname
dbt_dev # schema
4 #threads

cd mfoa
dbt debug
```
dbt init ➡️ .yml ➡️ 定义模型 ➡️ dbt run ➡️ 在数据仓库验证内容

<!-- STEP dbt01.03.01定义模型 -->
```shell
mkdir models/order
touch models/order/customer_order.sql
```

<!-- STEP dbt01.03.03 dbt run -->
```shell
dbt run
```
