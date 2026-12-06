---
created: 2026-11-29T16:59
updated: 2026-12-05T20:32
---
# FPNA Dbt 入门：从参考数据建立第一个维度

> 当前 warehouse/ 还是空目录；本文是下一步实施指南，示例尚未在项目执行。先完成 [PostgreSQL 指南](postgresql.md) 5.3.8 的数据库、schema、角色授权和 Django 迁移。

## 1. Dbt 的职责

dbt 把 SQL 写成有依赖关系的模型，读取 `fpna` 库中 `django` 的业务表和 `ods_sap` 的来源表，生成 dwd、dws、ads 中的表或视图。它负责数据转换、测试和文档；不连接 SAP 抽取数据，不处理 Django 的业务录入。一个 SQL 模型通常对应数据库中的一个表或视图。

| 数仓分层 | 一行通常代表什么    | 示例           |
| ---- | ----------- | ------------ |
| ods_sap  | 来源数据落地层     |              |
| dwd  | 统一口径的业务明细   | 一条预算明细、一条订单行 |
| dim  | 跨主题复用的描述性对象 | 一座工厂、一个成本中心  |
| dws  | 固定粒度的共享汇总   | 每工厂每月预算与实际   |
| ads  | 面向消费场景的稳定输出 | 驾驶舱月度指标      |

| dbt 代码层          | 常见对应数仓层                  | 说明                           |
| ---------------- | ------------------------ | ---------------------------- |
| **Staging**      | ods_sap → DWD 的清洗准备          | 1:1 贴源，重命名、类型转换、简单清洗，通常物化为视图 |
| **Intermediate** | DWD 明细加工 / 部分 DWS 汇总     | 做 join、维度退化、轻度聚合，不直接面向业务     |
| **Marts**        | DWD 宽表 / DWS 汇总 / ADS 应用 | 最终交付，通常是 `dim_` 和 `fct_` 模型  |

- **dbt 分层约束的是依赖方向**，比如 staging 只能引用 source，intermediate 才能做 join，marts 面向消费
- **不是严格一一对应**。可以把 marts 进一步细分为 `marts/dwd`、`marts/dws`、`marts/ads`，用文件夹显式对应数仓层级。

## Yml

dbt生效优先级别：模型内部 `{{ config() }}` > 属性文件（`.yml`） > 项目文件（`dbt_project.yml`）
### properties.yml
储存连接信息，在~/.dbt/
### 项目级配置`dbt_project.yml`
dbt 项目的基本信息，并设定全局规则：
- **项目标识**：定义项目名称（`name`）和版本（`version`）。
-  **连接信息**：指定用于连接数据仓库的配置文件名（`profile`）。
- **路径映射**：告诉 dbt 去哪个文件夹找模型（`model-paths`）、种子数据（`seed-paths`）或宏（`macro-paths`）等。
- **批量配置**：可以在目录层级上统一设置模型的物化方式（如表、视图）或标签，避免在每个模型里重复写配置。
### 资源属性定义：`properties.yml`（或常被称为 `schema.yml`）
在models/。用于描述具体的模型或数据源。名字可以随意取。
- **文档与描述**：为模型和列添加详细的文字说明，这些内容会生成在 dbt 的文档网站中。
- **数据测试**：在 YAML 中直接为列配置测试（如 `unique`、`not_null`、`accepted_values`），无需单独编写 SQL 测试文件。
- **声明数据源**：定义 `sources`，用来命名和描述那些由 ELT 工具（如 Fivetran）加载到数仓中的原始表。
- **模型配置**：虽然可以在 SQL 文件里写配置，但在 YAML 中也可以定义部分属性（如标签、列级约束等）。

## 常用函数
### Jinja 函数
- `ref('model_name')`**：**最核心函数**。用于引用项目内的另一个 model，同时 dbt 会自动根据它构建任务依赖关系，model_name是在mdel/.sql 文件名字
- source('source_name', 'table_name')：用于引用项目外部的源数据表（如原始业务库抽过来的数据）,'source_name', 'table_name'在model/.yml中定义
- config(materialized='...')：用于在模型内部动态配置物化方式（如 table、view、incremental 等）。
- var('key', default)：读取 dbt_project.yml 或命令行传入的变量。
- env_var('ENV_NAME')：读取宿主机的环境变量

## Jinja模板

### 案例
```sql
-- COALESCE:返回第一个不是null的值。
SELECT
COALESCE(start_date, '2025-01-01') as start_date,
COALESCE(update_date, '2025-01-01') as update_date,
COALESCE(end_date, '2025-01-01') as end_date
FROM Events
```

```sql
SELECT
{% for column in ['start_date', 'update_date', 'end_date'] %}
COALESCE({{column}}, '2025-01-01') as {{column}}
{% endfor %}
FROM {{ref('Events')}
```
## Model（模型）

SQL model 是 `model-paths`（通常是 `models/`）下的一条查询。`SELECT` 定义**结果是什么**，物化配置决定**怎么把结果提供给下游**。通常不用手写 `CREATE TABLE`。写 SQL 前先确定粒度：例如 `factory` 应该一工厂一行，`factory_month_budget` 应该一工厂一月份一行。

| 组成 | 职责 | FPNA 示例 |
| --- | --- | --- |
| 模型 SQL | 定义字段、筛选、关联和聚合 | `models/dim/factory.sql` 清洗工厂编码 |
| 模型属性 YAML | 记录业务说明、列定义和数据测试，也可设置 `config:` | 用 `not_null` 和 `unique` 验证工厂编码 |
| 物化与命名配置 | 决定输出形式、schema 和别名 | 在 `dbt_project.yml` 为维度目录设置 `+materialized: table` |
| `ref()` / `source()` | 解析上游对象并建立血缘 | 演示用 `ref('factory_reference')`；读取外部同步表时用 `source()` |

普通 SQL 模型的资源名是文件名去掉 `.sql`，例如 `factory.sql` 对应 `ref('factory')`。即使配置 `alias` 修改了数据库表名，`ref()` 仍使用资源名。同一配置键通常按模型 SQL 的 `config()`、属性 YAML 的 `config:`、`dbt_project.yml` 的顺序取值。

### 选择物化方式

| `materialized` | dbt 怎么处理 | 适用场景 |
| --- | --- | --- |
| `view` | 创建普通视图，查询时计算 | 简单的贴源清洗；不配置时默认使用视图 |
| `table` | 每次构建时重新计算并生成表 | 常查的维度或汇总，数据量允许全量重算 |
| `incremental` | 首次建表；后续按模型 SQL 和适配器策略处理增量 | 全量重算已成为瓶颈，且能可靠识别新增、更新记录 |
| `ephemeral` | 不创建表或视图，把查询编译进下游 SQL 的 CTE | 简短的内部转换，不需要独立查询 |

**增量不会自动识别变化。** `is_incremental()` 在目标表已存在、模型配置为 `incremental` 且未要求全量刷新时为真。使用增量前先确定变化依据（如 `updated_at`）、迟到数据如何补算，以及选定策略是否使用 `unique_key` 匹配已有行。`unique_key` 不是唯一性测试；模型若要求一键一行，仍应配置 `unique` 和 `not_null`。

### 编译、构建与验证

- `dbt compile --select factory`：查看 Jinja 展开后的 SQL，默认输出到 `target/compiled/`；不会物化模型，但仍可能访问数据库。
- `dbt run --select factory`：只构建选中的模型，不会顺带装载上游 seed 或运行测试。
- `dbt build --select +factory`：将模型与上游一起纳入选择，按依赖顺序构建并运行选中的测试。前置 `+` 选上游，后置 `+` 选下游。

## Macro（宏）

宏是可复用的 Jinja 逻辑，通常定义在 `macro-paths`（默认 `macros/`）下的 `.sql` 文件中。复用**列清洗表达式**用宏，复用**有明确粒度的数据集**用模型和 `ref()`。宏可以生成 SQL 片段或返回值，不会因为放进 `macros/` 就自动运行或建表。

### 示例：统一清洗工厂编码

沿用本文的工厂维度示例。在 `macros/normalize_code.sql` 定义宏，去掉两端空格、转成大写，并把空字符串转成 `NULL`：

```sql
{% macro normalize_code(column_sql) -%}
    nullif(upper(trim({{ column_sql }})), '')
{%- endmacro %}
```

在 `models/dim/factory.sql` 中调用。先清洗、再过滤，避免只检查原始 `NULL` 而留下纯空白编码：

```sql
with cleaned as (
    select
        {{ normalize_code('src.factory_code') }} as factory_code,
        trim(src.factory_name) as factory_name,
        trim(src.region_code) as region_code
    from {{ ref('factory_reference') }} as src
)
select factory_code, factory_name, region_code
from cleaned
where factory_code is not null
```

`'src.factory_code'` 是传给 Jinja 的 SQL 表达式，编译后得到 `nullif(upper(trim(src.factory_code)), '')`，其中列名不是字符串常量。只有业务确认编码不区分大小写时才转大写；`f001` 和 `F001` 清洗后会变成同一个值，仍需用 `unique` 验证结果。

### 调用方式与执行边界

- **模型显式调用**：用 `{{ normalize_code(...) }}` 输出 SQL。先看编译产物，再构建和测试。
- **dbt 自动调用**：下文的 `generate_schema_name(custom_schema_name, node)` 是命名扩展点。覆写它会改变对象写入的 schema，要检查开发与生产是否隔离。
- **手动调用**：操作宏可用 `dbt run-operation 宏名 --args '{参数名: 参数值}'` 运行；`normalize_code` 只生成表达式，不适合当操作宏执行。
- **宏内查询数据库**：`run_query()` 会向数据库发送 SQL。用 `{% if execute %}` 保护依赖查询结果的逻辑，但它不是“只在 `dbt run` 时执行”的开关，编译和生成文档时也可能发送查询。

## 测试
### 内置测试
unique：唯一性
not_null：没有空值
accepted_values：用于验证取值是否都在指定列表中。这些值会写在 values 选项里。 
relationships：需要同时提供 to 和 field 选项。用于验证某对象与特定表或列之间的关联是否成立。

在models/model_properties.yml中进行编写测试

### 测试命令
全部测试：dbt test
只对某个模型测试：dbt test --select modelname
### 定位失败
1. 找到编译后的sql代码
2. 路径：target/complied/projectname/models/model_properties.yml
3. 找到对应的.sql文件
	1. 复制内容到数据库客户端，定位问题
### 单表测试
在test编写sql，然后dbt test --select testname
### 通用测试
#### 两个参数
编写 tests/generic/check_gt_0.sql
```sql
{% test check_gt_0(model, column_name) %}

select *
from {{ model }}
where {{ column_name }} > 0

{% endtest %}
```
添加到model_properties.yml
```yml
version: 2

models:
  - name: taxi_rides_raw
    columns:
      - name: tpep_pickup_datetime
        tests:
          - not_null
      - name: total_fare
        tests:
          - check_gt_0
```

#### 多个参数
tests/generic/check_columns_unequal.sql
```sql
{% test check_columns_unequal(model, column_name, column_name2) %}

select * from {{ model }}
where {{ column_name }} = {{ column_name2 }}

{% endtest %}
```
添加到model_properties.yml
```yml
models:
  - name: order
    columns:
      - name: order_time
        tests:
          - check_columns_unequal:
              column_name2: shipped_time
```

## Source
- **读取 dbt 项目之外维护的原始表**：先在 YAML 中声明为 `source`，再用 `{{ source('来源名', '表名') }}` 引用。
- **创建新的 dbt model**：在 `models/` 下新建一个 SQL 文件。
- **读取已有的 dbt model**：用 `{{ ref('模型名') }}`，而不是 `source()`。

简单记：**外部原始表用 `source()`，dbt 模型用 `ref()`，新建模型就写 SQL 文件。**

select * from {{ source('raw','orders')}}     

### 定义source
models/model_properties.yml
```yml
version 2

sources:
  - name:raw
    tables:
      - name:phone_orders
      - name:web_orders
```
### 访问source
```sql
select * from 
{{ source('raw', 'phone_orders') }} 
UNION 
select * from 
{{ source('raw', 'web_orders') }}
```
### 测试source
```yml
version: 2
sources:
  - name: raw
    tables:
      - name: phone_orders
        columns:
          - name: id
            tests:
              - not_null
              - unique
      - name: web_orders
```
## 3. 最小目录和配置

在 warehouse/ 下创建：

~~~text
warehouse/
├── dbt_project.yml
├── macros/generate_schema_name.sql
├── seeds/factory_reference.csv
├── seeds/budget_reference.csv
└── models/
    ├── dim/factory.sql
    ├── dim/schema.yml
    ├── dwd/budget_line.sql
    ├── dws/factory_month_budget.sql
    └── ads/factory_budget_summary.sql
~~~

dbt_project.yml：

~~~yaml
name: fpna_warehouse
version: '1.0.0'
config-version: 2
profile: fpna_warehouse
model-paths: [models]
seed-paths: [seeds]
macro-paths: [macros]

models:
  fpna_warehouse:
    dim:
      +schema: dim
      +materialized: table
    dwd:
      +schema: dwd
      +materialized: view
    dws:
      +schema: dws
      +materialized: table
    ads:
      +schema: ads
      +materialized: view

seeds:
  fpna_warehouse:
    +schema: ods_sap
~~~

dbt 默认会把 profile 的 schema 与自定义 schema 拼成例如 public_dim。为准确写入 dim，在 macros/generate_schema_name.sql 写：

~~~sql
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- else -%}
        {{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
~~~

此宏使模型直接写入 dim/dwd/dws/ads，seed 写入 ods_sap。不要让多个开发者或 CI 在同一个 fpna库同时运行 dbt；开发和生产至少分数据库，或改用带环境前缀的 schema 规则。dbt SQL 是这些对象的建表与改表入口。

连接配置放在用户目录 ~/.dbt/profiles.yml，不放项目仓库：

~~~yaml
fpna_warehouse:
  target: local
  outputs:
    local:
      type: postgres
      host: localhost
      port: 5432
      user: fpna_dbt_user
      password: "{{ env_var('DBT_PASSWORD') }}"
      dbname: analysis
      schema: public
      threads: 2
~~~

profile 的 schema: public 是默认值；上面的宏把配置了 +schema 的模型放进业务 schema。analysis_dbt_user 拥有 ods_sap/dwd/dim/dws/ads，只读 django；不要用 Django 运行账号跑 dbt。

## 4. 第一个可运行例子：工厂维度

尚未接入 SAP 时，先将少量**经过核对**的编码放在 seed 中，后续换成 SAP/ods_sap 来源。以下 F001/F002 仅供演示，不能当真实主数据。seeds/factory_reference.csv：

~~~csv
factory_code,factory_name,region_code
F001,工厂一,CN
F002,工厂二,CN
~~~

models/dim/factory.sql：

~~~sql
select
    trim(factory_code) as factory_code,
    trim(factory_name) as factory_name,
    trim(region_code) as region_code
from {{ ref('factory_reference') }}
where factory_code is not null
~~~

ref() 表示先装载参考数据，再建立维度。模型文件名 factory.sql 对应输出表 dim.factory。models/dim/schema.yml：

~~~yaml
version: 2

models:
  - name: factory
    description: 当前有效的统一工厂清单，初期来自人工核对的参考数据。
    columns:
      - name: factory_code
        data_tests:
          - not_null
          - unique
      - name: factory_name
        data_tests:
          - not_null
  - name: budget_line
    description: 演示预算明细，一行对应一个 budget_id。
    columns:
      - name: budget_id
        data_tests:
          - not_null
          - unique
      - name: factory_code
        data_tests:
          - not_null
          - relationships:
              to: ref('factory')
              field: factory_code
~~~

在 warehouse/ 激活虚拟环境并提供 DBT_PASSWORD 后运行：

~~~bash
dbt debug
dbt seed --select factory_reference
dbt run --select factory
dbt test --select factory
dbt docs generate
~~~

debug 查 profile 和连接；seed 建 ods_sap.factory_reference；run 建 dim.factory；test 检查必填、唯一；docs generate 生成文档数据。也可用 dbt build --select +factory 执行上游 seed、模型和测试。psql 中验证：

~~~sql
SELECT * FROM ods_sap.factory_reference;
SELECT * FROM dim.factory ORDER BY factory_code;
~~~

遇到错误先查密码/连接、schema 所有权、profile 名称、seed 文件名，再查模型测试。

### 再做一条 DWD → DWS → ADS 演示链路

以下预算数字仅用于学习 dbt 依赖关系。`seeds/budget_reference.csv`：

~~~csv
budget_id,factory_code,budget_month,amount_cny
B001,F001,2026-01-01,1000.00
B002,F001,2026-01-01,2000.00
B003,F002,2026-01-01,1500.00
~~~

`models/dwd/budget_line.sql` 保留单条预算粒度：

~~~sql
select
    b.budget_id,
    b.factory_code,
    cast(b.budget_month as date) as budget_month,
    cast(b.amount_cny as numeric(18, 2)) as amount_cny
from {{ ref('budget_reference') }} as b
~~~

上面的 `relationships` 测试会发现没有映射到工厂维度的编码，避免在 JOIN 中静默丢行。实际项目还应保存未匹配编码的异常清单。`models/dws/factory_month_budget.sql` 按工厂与月份汇总：

~~~sql
select
    factory_code,
    budget_month,
    sum(amount_cny) as budget_amount_cny,
    count(*) as budget_line_count
from {{ ref('budget_line') }}
group by factory_code, budget_month
~~~

`models/ads/factory_budget_summary.sql` 输出页面可读取的字段：

~~~sql
select
    m.factory_code,
    f.factory_name,
    m.budget_month,
    m.budget_amount_cny,
    m.budget_line_count
from {{ ref('factory_month_budget') }} as m
join {{ ref('factory') }} as f
    on m.factory_code = f.factory_code
~~~

在 `warehouse/` 执行 `dbt build`，dbt 将按 `ref()` 的依赖顺序装载两个 seed、建立三个模型和工厂维度、运行已定义的测试。此时 `dwd.budget_line` 保留三行，`dws.factory_month_budget` 汇总为两行，`ads.factory_budget_summary` 提供工厂名称和预算指标。正式使用前应为预算业务键、工厂映射和金额口径添加测试，并将演示 seed 换成真实的 Django `django` 来源。

## 5. 后续接入 Django 与 SAP

Django Admin 若需显示 dim.factory，可定义 managed = False 的**只读** Django model，禁用增删改。录入表保存稳定的 factory_code，表单按当前维度清单校验，同时考虑 SAP 同步延迟与待映射编码。不要让 Django migrations 接管 dim 表。初期避免 django 表创建指向 dbt 维度表的数据库外键：dbt 的 table 模型可能重建该表。

等 Django 真正建立预算明细表（如 django.budget_line）后，再按实际表名在 dbt 的 YAML 中声明来源：

~~~yaml
version: 2
sources:
  - name: django_django
    schema: django
    tables:
      - name: budget_line
~~~

在模型中用 {{ source('django_django', 'budget_line') }} 引用。先定义一行的粒度，例如“一条预算版本中的工厂 × 科目 × 月份明细”，再统一编码、币种、单位和期间：明细进 dwd，共享维度进 dim，按月汇总进 dws，页面输出进 ads。只建确有需求的模型。接入 ingestion 后，在已有的 `ods_sap` 下装载 `ods_sap.sap_factory` 等来源表，在 dbt 中声明这些表，并用 `source()` 读取。以工厂维度为例，将 `ref('factory_reference')` 替换为相应的 SAP 来源引用，保持 `dim.factory` 的列名和业务编码稳定。

SAP 工厂、科目、成本中心接入时，保留“来源系统 + 源编码 + 统一业务编码”的映射；未匹配的编码进待处理清单，不能静默丢弃。dim.factory 先表示当前状态；如需按历史组织归属分析，再做 SCD Type 2。Type 2 至少包括业务键、生效起止、当前标记和代理键，同一业务键历史区间不能重叠，事实按业务发生时间匹配版本。dbt snapshot 可以记录源表版本，但 timestamp 策略需要可靠 updated_at；CSV seed 本身不能提供真实变更时间。先完成 Type 1、映射和数据质量，再做 Type 2。

事实表要先定粒度：事务事实如订单行，周期快照如每月库存，累积快照如订单交付生命周期，无度量事实如计划覆盖。日期可在订单日、计划日和实际日扮演不同角色；比率要在目标粒度重算。组织结构单父节点用树，指标依赖多父无环用 DAG，系统动力学反馈可以成环。

## 6. 运行与调度

前期手动运行 dbt build 即可；定时需求出现时，可以由外部脚本或 Celery 调用 dbt 命令。后续 Airflow DAG 编排 ingestion → dbt build → 质量检查 → 发布/通知。Airflow 自身使用单独的 airflow_meta 数据库，任务按角色访问 analysis；Airflow、Django 和 dbt 使用独立 Python 环境。

dbt 的 table 模型可能重建目标表。上线前执行 dbt build，处理测试失败，并确认 Django 读取的维度和 ADS 输出已更新。变更列名、业务键或粒度前先检查页面依赖。
## seed

Seed 是由 dbt 从项目内的 CSV 加载到数据库的表。适合体量小、变化少、需要随代码一起审查的参考数据，例如国家代码、邮编清单或人工维护的映射。频繁变化的业务数据（如 Django 预算明细、SAP 同步数据）应先由应用或同步任务写入数据库，再由 dbt 用 `source()` 读取；不要把敏感数据作为 seed 提交。

### 放置 CSV 与配置目标表

- 将 CSV 放到 `seed-paths` 指定的目录。当前 `fpna` 项目使用 `seeds/`。建议使用 UTF-8，首行为列名，列名采用小写下划线形式。
- `dbt_project.yml` 适合给整个项目或某个目录设置默认值，配置键带 `+`；`seeds/properties.yml` 适合给单个 seed 配置类型、描述和测试，`config:` 下的键不带 `+`。

| 配置（`dbt_project.yml` 写法） | 控制什么 | 未配置时 |
| --- | --- | --- |
| `+database` | 目标数据库；在 `dbt-postgres` 中不要用它尝试跨库写入 | 当前 target 的数据库 |
| `+schema` | 自定义 schema，默认拼成 `<target_schema>_<custom_schema>` | 当前 target 的 schema（使用默认宏时） |
| `+alias` | 数据库中的实际表名 | CSV 文件名去掉 `.csv` |

例如，target 的 schema 是 `analytics`、配置 `+schema: lookup` 时，默认落到 `analytics_lookup`。只有实际采用本笔记前文的自定义 `generate_schema_name` 宏时，本例才会直接落到 `lookup`。

### 示例：配置 `fpna` 的邮编 seed

以下示例假设先把 `seeds/zipcodes.cn.csv` 改名为 `seeds/zipcodes_cn.csv`，使资源名不含点号。这里只展示配置，不改动项目文件。将下面的 `seeds:` 合并进现有 `dbt_project.yml`（不要新增第二个同名键）：

```yaml
seeds:
  fpna:
    zipcodes_cn:
      +schema: lookup
      +alias: ref_zipcodes_cn
```

在 `seeds/properties.yml` 声明列类型和数据测试：

```yaml
version: 2

seeds:
  - name: zipcodes_cn
    description: 中国邮编与地点对照；同一邮编可能对应多个地点。
    config:
      column_types:
        country_code: varchar(2)
        zipcode: varchar(6)
        state_code: varchar(20)
        province_code: varchar(20)
        community_code: varchar(20)
    columns:
      - name: zipcode
        description: 邮编是文本编码，不是数值，也不是这张表的主键。
        data_tests:
          - not_null
```

未显式配置的列由 dbt 推断类型。邮编、行政区代码等即使只含数字也应按文本存储，以保留 CSV 中原有的前导零（例如 `state_code` 的 `01`）；类型配置不会补回 CSV 里已丢失的零。当前 CSV 中 `214100`、`515100` 和 `518100` 各出现两次，不应直接对 `zipcode` 加 `unique`。如果下游需要“一邮编一行”，先定义聚合或选取规则，再对结果加 `unique` 和 `not_null`；否则按邮编直接连接可能放大事实表行数。

### 加载、重建与测试

| 场景 | 命令（沿用上方示例名） | 结果 |
| --- | --- | --- |
| 首次加载，或只改了 CSV 的数据行 | `dbt seed --select zipcodes_cn` | 不存在时建表；已有表则保留表结构，清空后重新加载整份 CSV，不是追加或增量更新 |
| 新增、删除或改名列，或修改了列类型 | `dbt seed --select zipcodes_cn --full-refresh` | 删除并重建该 seed 表；执行前确认目标环境和下游依赖 |
| 单独验证 seed | `dbt test --select zipcodes_cn` | 测试已加载的表，不会重新读取 CSV |
| 加载 seed 并更新下游 | `dbt build --select zipcodes_cn+` | 按依赖顺序构建选中的资源并运行相关测试；尾部的 `+` 表示包含下游 |

在 dbt 项目根目录执行命令。只想确认选择器命中了哪个 seed，可先运行 `dbt ls --resource-type seed --select zipcodes_cn`。不要手工补写 seed 表：下次加载会覆盖这些改动。改了 `schema` 或 `alias` 是改写入位置，不会自动清理旧位置的表。

## 访问seed

模型中的 `ref()` 使用 **seed 资源名** `zipcodes_cn`，而不是数据库表名 `ref_zipcodes_cn`。dbt 由此解析实际表名并建立依赖；SQL 执行时读取的是已加载的表，不是 CSV。`dbt run` 不会加载 seed，所以首次加载或修改 CSV 后，先运行 `dbt seed`，或用 `dbt build` 一起更新。

```sql
select zipcode, place, state
from {{ ref('zipcodes_cn') }}
```

## snapshots
dbt snapshot 为会被原地更新的源表保留版本历史，实现 SCD Type 2（SCD2）。同一个业务主键可以有多个版本，每个版本占一行。以订单为例，首次运行记录当时看到的状态。后续发现订单从 `pending` 变为 `shipped` 时，dbt 结束旧版本的有效期并插入新版本。SCD3 则通常在同一行用额外列保存有限的历史值，例如 `previous_status`。

### 变更策略

| 策略          | 如何识别变更                        | 何时使用                                          |
| ----------- | ----------------------------- | --------------------------------------------- |
| `timestamp` | 源行的 `updated_at` 晚于已保存版本的更新时间 | 有可靠的更新时间，而且每次需追踪的变更都会推进该时间                    |
| `check`     | `check_cols` 中任一字段的值发生变化      | 缺少可靠的更新时间，例如只需跟踪订单的 `status` 和 `is_cancelled` |

`unique_key` 用于匹配同一业务实体的不同版本。对快照输入的 `id` 添加 `unique` 和 `not_null` 测试。`check` 策略可用 `check_cols: all`，显式列出业务字段更容易控制哪些变化会生成新版本。

### 定义订单快照

dbt v1.9+ 可将以下配置放在 `snapshots/snapshot_orders.yml`。

```yaml
snapshots:
  - name: snapshot_orders
    relation: source('raw', 'orders')
    config:
      schema: snapshots
      unique_key: id
      strategy: timestamp
      updated_at: last_updated
```

`schema` 是自定义 schema 的配置值。默认命名规则通常会拼接目标 schema，例如 `<target_schema>_snapshots`。已有 SQL 快照或旧版项目可以沿用 `snapshots/snapshot_orders.sql` 的写法。同名快照保留一种定义即可。

```sql
{% snapshot snapshot_orders %}
  {{ config(
      target_schema='snapshots',
      strategy='timestamp',
      unique_key='id',
      updated_at='last_updated'
  ) }}

  select * from {{ source('raw', 'orders') }}
{% endsnapshot %}
```

### 查询当前与历史版本

- `dbt_valid_from` 和 `dbt_valid_to` 分别是版本生效时间和失效时间。默认情况下，有效期尚未关闭的版本的 `dbt_valid_to` 为 `NULL`。
- `dbt_updated_at` 记录版本对应的时间。`timestamp` 策略使用源表的更新时间，`check` 策略未配置 `updated_at` 时使用快照执行时的时间。
- `dbt_scd_id` 是 dbt 生成的版本标识。`id` 标识订单，可在历史表中重复出现。

下游模型用 `ref()` 引用快照。以下示例沿用默认的 `NULL` 结束时间。

```sql
select id, status
from {{ ref('snapshot_orders') }}
where dbt_valid_to is null
```

按时点查询时使用左闭右开的区间。在版本切换时刻，查询会命中新版本。

```sql
with as_of as (
    select cast('2026-10-03 12:00:00' as timestamp) as query_at
)
select orders.id, orders.status
from {{ ref('snapshot_orders') }} as orders
cross join as_of
where orders.dbt_valid_from <= as_of.query_at
  and (orders.dbt_valid_to > as_of.query_at or orders.dbt_valid_to is null)
```

如果配置了 `dbt_valid_to_current`（v1.9+），请用配置的结束时间值判断当前版本。

### 删除处理与调度

- `hard_deletes: ignore` 是默认行为。源行消失后，已保存的有效版本继续保持开启。
- v1.9+ 在支持该配置的 adapter 上可选 `hard_deletes: invalidate`，在发现删除时关闭有效版本。`hard_deletes: new_record` 还会增加带 `dbt_is_deleted` 标记的删除版本，查询当前在源记录时需过滤该标记。旧版可用 `invalidate_hard_deletes: true` 关闭有效版本。修改已有快照的删除策略前，先规划历史表迁移。
- `dbt snapshot` 运行所有快照。`dbt snapshot --select snapshot_orders` 只运行订单快照。将作业安排在源数据更新完成后、依赖快照的下游模型运行前。
- 每次运行只能读取源表当时的状态。两次运行之间多次改动时，中间状态可能丢失。调度频率应匹配历史记录所需的粒度。需要逐次变更时，应使用源系统的 CDC 或审计日志。

参考 [dbt Snapshots](https://docs.getdbt.com/docs/build/snapshots)、[Snapshot configurations](https://docs.getdbt.com/reference/snapshot-configs) 和 [hard_deletes](https://docs.getdbt.com/reference/resource-configs/hard-deletes)。
## dbt build

`dbt build`：

- 多个任务的组合
- 运行模型（`dbt run`）
- 通过测试进行验证（`dbt test`）
- 处理 seeds（`dbt seed`）
- 其他可用选项（`dbt snapshot`）
- 不执行 `dbt docs` 操作

### 为何使用 dbt build？

**左栏**

- 各子命令可单独使用，但无法覆盖所有潜在问题
- `dbt run` 不会先做验证（即不运行测试）
- `dbt seed` 对某些查询可能不完整

**右栏**

- `dbt build` 会解析依赖，并在生产变更前运行所有测试
- 仅测试或小型增量变更时，`dbt build` 可能过度
- 如需，可改为手动逐步运行
### dbt build 命令
```shell
dbt build --select <object>
dbt build --exclude <object>
dbt build -d
```

## dbt docs

dbt Docs 用来查看模型、source 和 seed 的说明、列信息及上下游血缘。`generate` 生成文档产物，`serve` 在本机预览；两者都不替代 `dbt build`，不会帮你建模或运行数据测试。

### 生成并预览

在 `warehouse/fpna/`（包含 `dbt_project.yml` 的目录）执行：

```bash
dbt docs generate
dbt docs serve --host 127.0.0.1 --port 8080 --no-browser
```

浏览器打开 `http://127.0.0.1:8080`，搜索资源名，例如 `customer_order`，然后打开血缘图查看上下游。`Ctrl+C` 停止预览；端口被占用就换成 `8081`。修改 SQL、YAML 或数据库表结构后，重新执行 `dbt docs generate`，再刷新浏览器；`serve` 不会自动重新生成文档。

### `target/` 下的产物

| 文件 | 内容 |
| --- | --- |
| `index.html` | 文档网站入口 |
| `manifest.json` | dbt 项目定义，包括资源、描述、测试定义和依赖关系 |
| `catalog.json` | 从数据库读取的实际表和列元数据，例如列名与类型 |

`ref()` 和 `source()` 会为项目建立血缘；直接在 SQL 中写死 `schema.table`，不会自动建立相应的依赖边。`dbt docs generate` 默认连接当前 target 查询元数据。如果只想生成项目定义和血缘、不查询数据库 catalog，可用 `dbt docs generate --empty-catalog`；它会生成空的 catalog，且不保证编译过程中完全不连接数据库。

### 补充模型与列说明

例如，可在 `models/order/` 下的属性 YAML 中补充下面的条目。如果已有同名模型条目，就合并说明，不要重复声明：

```yaml
version: 2

models:
  - name: customer_order
    description: 从订单来源表选取客户姓名、地址和订购数量。
    columns:
      - name: item_quantity
        description: 该订单记录的订购数量。
```

`description` 用来解释业务含义，不会修改数据。除了字段释义，建议把模型的粒度（每行代表什么）、关键筛选条件和统计口径写清楚。要记录测试定义，可在相应列下写 `data_tests`；要实际验证数据，另跑 `dbt test` 或 `dbt build`。

### 常见问题

- **有模型说明，但没有实际列类型**：确认没有使用 `--empty-catalog`，模型已在当前 target 建表，且数据库账号有权限查看其元数据。
- **只想分享单个文件**：执行 `dbt docs generate --static`，产物是 `target/static_index.html`。它内嵌 manifest 和 catalog；分享前检查是否包含不应对外披露的 SQL、对象名或字段说明。`dbt docs serve` 适合本地预览，不用于对外发布。


