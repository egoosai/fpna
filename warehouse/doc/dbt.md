---
created: 2026-11-29T16:59
updated: 2026-12-06T13:09
---
# FPNA dbt 入门与实战：从工厂维度到预算汇总

> [!summary] 一句话结论
> dbt 不负责从 SAP 抽取或替 Django 录入；它用 SQL 把 PostgreSQL 里已有的数据变成有明确粒度、可测试、可追踪血缘的维度、明细和汇总。

**项目现状**：现有 dbt 项目根目录是 `fpna/warehouse/fpna/`，`dbt_project.yml` 中的 `name` 和 `profile` 都是 `fpna`。目录里已有示例模型、`customer_order.sql` 和邮编 CSV；它们不等于下文的工厂预算链路已经部署。下文 SQL、YAML 和演示数据是实施示例，不是运行记录。已有项目不要再执行 `dbt init`。

**阅读路线**：[[#1. 职责与分层|先理解分层]] → [[#2. 项目与连接配置|配置 PostgreSQL]] → [[#5. 质量策略与测试|了解测试]] → [[#8. 调度、发布与排错|上线与排错]] → [[#9. 实战示例|动手练习]]。安装步骤见 [[fpna/warehouse/doc/dbt_step|dbt 操作笔记]]；其初始化示例使用 `mfoa`，不要替换现有项目名。

日常操作可直接查 [[#10. 开发与生产常用 dbt 命令]]。

## 1. 职责与分层

| PostgreSQL schema | 谁负责写入 | 粒度或用途 |
| --- | --- | --- |
| `core` | Django | 应用业务表，例如预算录入明细 |
| `ods` | SAP 等同步任务；开发时可放演示 seed | 来源数据，保留可追溯的源编码 |
| `dwd` | dbt | 统一口径的业务明细，例如一条预算行 |
| `dim` | dbt | 复用维度，例如当前一行一工厂 |
| `dws` | dbt | 固定粒度的共享汇总，例如每工厂每月一行 |
| `ads` | dbt | 面向 Django、Cube 或 BI 的稳定输出 |

以上沿用 [[fpna/warehouse/doc/postgresql#5.3.8 实战：MFOA 的两个数据库和六个 schema|PostgreSQL 的 `analysis` 库与角色方案]]。旧示例中的 `django`、`ods_sap` 不作为本文 schema 名。

`staging → intermediate → marts` 是 **dbt 代码的组织方式**，不是 PostgreSQL schema 的同义词：staging 通常贴源清洗，intermediate 复用关联或转换，marts 对外提供事实、维度和汇总。本文的最小示例直接按 `dim`、`dwd`、`dws`、`ads` 分目录，不必为了凑齐层级多建模型。通用建模示例见 [[fpna/warehouse/doc/dbt 电商数据模型案例|电商数据模型案例]]。

## 2. 项目与连接配置

| 文件 | 管什么 |
| --- | --- |
| `~/.dbt/profiles.yml` | adapter、连接参数、target 和默认 schema；密码从环境读取 |
| `dbt_project.yml` | 项目名、profile 名、资源路径和目录级默认配置 |
| 资源属性 YAML，如 `models/dim/properties.yml` | 模型及列说明、数据测试、source 声明和资源级 `config:`；文件名不必是 `schema.yml` |

对同一个**模型配置键**，通常是模型 SQL 的 `config()` > 属性 YAML 的 `config:` > 项目级配置；项目里更具体的目录或资源配置覆盖上级默认值。`dbt_project.yml` 的目录配置使用 `+schema`、`+materialized` 等键；属性 YAML 的 `config:` 下不加 `+`。

### 连接 `analysis`

连接参数示例见 [[#本地连接与项目配置]]。

先按 PostgreSQL 指南准备连接和权限。按该方案，`analysis_dbt_user` 是管理生产数仓对象的 dbt 角色；不要把它当作共享开发账号。在个人隔离库中可以沿用该角色名；在共享实例中，开发账号应能读经授权的来源表、写自己的开发 schema，而不能改生产对象。schema 由管理员预建，或由获准创建 schema 的角色建立。不要使用 Django 应用账号跑 dbt，也不要提交含真实密码的配置。

在独立且已安装 `dbt-postgres` 的虚拟环境中，从仓库根目录执行：

```bash
cd fpna/warehouse/fpna
dbt --version
dbt debug --target dev
```

### 设置模型输出位置

默认规则：未配置 `+schema` 时，写入 `target.schema`；配置后写入 `<target.schema>_<custom_schema>`。例如 `dbt_dev` + `dim` → `dbt_dev_dim`。多人开发时各用独立前缀，不要全员用 `dbt_dev`。

如果生产确实要写入固定的 `dim`、`dwd`、`dws`、`ads`，可以在**已配置独立凭证的** `prod` target 上配合 `macros/generate_schema_name.sql` 使用 [[#本地连接与项目配置|文末的命名宏]]，非生产保留默认前缀。生产基础 schema 仍需在 profile 中显式指定，用于未配置 `+schema` 的资源。演示 seed 不纳入生产发布选择。

固定生产 schema 是部署约定，不是权限控制；不要仅凭 target 名称保护生产。参考 [自定义 schema](https://docs.getdbt.com/docs/build/custom-schemas)。

## 3. 接入真实来源

外部系统维护的表用 `source()`，dbt 管理的模型、seed、snapshot 用 `ref()`。两者都能建立血缘；在 SQL 里直接写死 `schema.table` 不会建立对应的 dbt 依赖边。`source()` **只声明和读取**，不会建表、同步或迁移来源数据。

先由应用迁移和同步任务交付来源表，再通过 staging 替换演示链路的 seed 引用；尽量保持下游使用的业务键、列名和粒度稳定。配置见 [[#接入 Django 与 SAP 的 Source]]。

- **预算口径**：正式接入前明确工厂、科目、月份、版本与币种是否进入业务键或汇总粒度。多版本数据必须先筛到目标版本，或把版本带进分组；不能直接相加。
- **主数据映射**：保留来源系统、源编码和统一编码；未匹配编码单独输出并处理。当前工厂维度不能回答历史组织归属，按历史分析应按业务日期匹配有效版本。
- **来源新鲜度**：有可靠的加载时间列时，按同步 SLA 配置 `loaded_at_field`、`warn_after` 和 `error_after`，调度时另跑 `dbt source freshness`；新鲜度说明数据是否按时到达，不代表内容完整或正确。[来源新鲜度](https://docs.getdbt.com/reference/resource-configs/freshness)
- **应用消费**：Django 可用 `managed = False` 映射 dbt 输出，但它不会自动变成只读；数据库只授 `SELECT`，并在应用层禁用写入。不要让 Django migrations 接管 dbt 表，也避免让业务表外键绑定到 dbt 可能重建的维度表。

## 4. 模型、Jinja 与宏

### Model（模型）

SQL 文件定义查询结果；属性 YAML 解释业务含义并配置测试；物化方式决定如何存放结果。先写清楚「每行代表什么」，再选主键、连接方式和物化策略。`factory.sql` 的资源名是 `factory`，即使 `alias` 改了数据库表名，也用 `ref('factory')`。

| 物化方式 | 行为与选择依据 |
| --- | --- |
| `view` | 默认方式，查询时计算；适合简单贴源转换 |
| `table` | 构建时全量重算为表；适合经常查询且全量重算可接受的维度或汇总 |
| `incremental` | 首次建表，之后由模型逻辑和 adapter 策略处理增量；用于全量已成为瓶颈的模型 |
| `ephemeral` | 不独立建表，被编译到下游的 CTE；适合短小、不需要独立查询的转换 |

`is_incremental()` 不是自动变更检测：目标已是表、配置了增量且不是全量刷新时才进入增量分支。上线前要确定更新水位、迟到数据回看、删除处理和全量重跑方式；SQL 在首次与增量两条路径上都要有效。`unique_key` 是否参与行匹配取决于策略，它不是唯一性测试。参考 [增量模型](https://docs.getdbt.com/docs/build/incremental-models)。

### Macro（宏）

复用列级表达式用宏（例如 `normalize_code()`），复用一张有明确粒度的数据集用模型。`{{ ... }}` 输出表达式，`{% ... %}` 控制流程；复杂循环先用 `dbt compile --select factory` 看生成 SQL，便于检查逗号、引号与类型。`var('name', default)` 读项目变量或 `--vars`，`env_var('NAME')` 读环境变量，`config(...)` 设置当前资源配置。

宏放进 `macros/` 不会自动建表。普通宏由模型调用返回 SQL；`generate_schema_name` 是 dbt 自动调用的命名入口；`dbt run-operation` 用于显式调用操作类宏，可能写库，先确认 target。`compile` 不物化模型，但编译期间仍可能访问数据库。

## 5. 质量策略与测试

**数据测试 SQL 返回的是失败行**：零行通过。因此「列值应大于 0」的失败条件是 `<= 0`，不是 `> 0`；若空值也非法，另配 `not_null` 或明确写进失败条件。不要默认给预算金额加正数规则，冲销是否允许取决于业务口径。

| 测试                    | 适合检查什么                                                                              |
| --------------------- | ----------------------------------------------------------------------------------- |
| `not_null` + `unique` | 键必填且不重复；一键一行需同时检查                                                                   |
| `accepted_values`     | 状态、币种等允许集合；值必填时另测 `not_null`                                                        |
| `relationships`       | 非空子键是否能在父表找到；还需分别检查子键必填、父键唯一                                                        |
| 单条数据测试（singular）      | 某一模型的复合粒度、对账、跨表异常                                                                   |
| 自定义通用数据测试（generic）    | 多个模型复用同一规则，在 `tests/generic/` 用 `{% test ... %}` 定义，再由属性 YAML 引用；额外参数放 `arguments:` |
| 单元测试（unit test）       | 用少量固定输入验证模型分支，例如工厂编码大小写、空白或跨月边界；不替代真实数据测试                                           |

运行方式和复合粒度 SQL 见 [[#检查工厂月度预算的复合粒度]]。需要持久化失败行时用 `--store-failures`，先确认存放权限与数据敏感性。`relationships` 不会替你创建数据库外键。参考 [数据测试](https://docs.getdbt.com/reference/resource-properties/data-tests) 与 [单元测试](https://docs.getdbt.com/docs/build/unit-tests)。

## 6. 参考数据与历史变更

### Seed：随项目维护的小型参考表

CSV 放在 `seed-paths`（当前为 `seeds/`），用 UTF-8 和清晰列头。它适合邮编、国家代码、少量映射；不适合频繁同步的大表或敏感数据。模型用 `ref('seed资源名')` 读取**数据库中已加载的表**，而不是读取 CSV。首次或只改数据行用 `dbt seed --select <资源名>`；这是整份重载，不是追加。改列名、列类型时用 `--full-refresh` 重建，先确认环境和依赖。改 schema 或 alias 后，新位置不会自动清理旧表。

邮编与行政区码要按文本存储，避免丢失前导零；如果下游要求一键一行，先定义去重或聚合规则。配置见 [[#邮编 Seed]]。参考 [dbt seed](https://docs.getdbt.com/reference/commands/seed)。

### Snapshot：记录可变源表的历史版本

Snapshot 保存被观察到的行版本（SCD Type 2），不是数据库备份，也不是 CDC。选择稳定且非空、唯一的业务键；有可靠更新时间用 `timestamp`，没有可靠更新时间则考虑 `check` 并明确 `check_cols`。配置见 [[#工厂历史 Snapshot]]。

- 用 `dbt snapshot --select <资源名>` 运行指定快照；下游用 `ref()`。旧 SQL snapshot 可继续沿用，不要为同一名称同时保留 SQL 和 YAML 定义。
- 默认当前版本 `dbt_valid_to is null`。按业务时点查询使用左闭右开：`dbt_valid_from <= as_of` 且 `dbt_valid_to > as_of OR dbt_valid_to IS NULL`（将后半段括起来）；如配置 `dbt_valid_to_current`，按配置值识别当前版本。版本标识 `dbt_scd_id` 不等于业务键。
- 默认 `hard_deletes: ignore` 不关闭已消失的行；支持该配置时，`invalidate` 关闭版本，`new_record` 还记录删除版本，需要从当前在源清单中排除删除标记。已有历史表切换策略前先规划迁移。
- 安排在来源更新后、下游使用前；两次执行间发生的多次变更可能只观察到最后状态。需要逐次记录时用源系统 CDC 或审计日志。

参考 [快照](https://docs.getdbt.com/docs/build/snapshots) 和 [删除策略](https://docs.getdbt.com/reference/resource-configs/hard-deletes)。

## 7. 命令、选择器与文档

| 目的 | 命令示例 |
| --- | --- |
| 检查 profile、adapter 与连接 | `dbt debug --target dev` |
| 查看选择器命中哪些资源 | `dbt ls --select +factory_budget_summary` |
| 查看 Jinja 展开后的 SQL | `dbt compile --select factory`，看 `target/compiled/` |
| 只构建模型 / 只测试已建数据 | `dbt run --select factory` / `dbt test --select factory` |
| 选上游一起构建 | `dbt build --select +factory`，前置 `+` 是上游 |
| seed 和其下游一起构建 | `dbt build --select factory_reference+`，后置 `+` 是下游 |
| 排除特定目录 | `dbt build --exclude path:models/example`（会构建其他被选中的资源，先用 `dbt ls` 确认） |

`dbt build` 按 DAG 顺序处理选中的 seed、模型、快照和测试；前面的预算演示不包含快照。上游测试报错时，相关下游可能显示 `SKIP`，但已成功建立的对象不会因整个命令失败而统一回滚。它不是生产变更前先跑完所有测试，也不包含 `dbt source freshness` 或 `dbt docs generate`。参考 [dbt build](https://docs.getdbt.com/reference/commands/build)。

### dbt docs

```bash
dbt docs generate
dbt docs serve --host 127.0.0.1 --port 8080 --no-browser
```

本地打开 `http://127.0.0.1:8080`，查 `factory_budget_summary` 并打开血缘图。模型、YAML 或数据库结构改动后重新 `generate`，再刷新浏览器；`serve` 不自动重生成。模型说明应包括粒度、键、金额单位、筛选条件和适用场景，而不只抄列名。

- `target/index.html`：本地文档入口；`manifest.json`：项目资源、测试定义与依赖；`catalog.json`：数据库中实际表与列类型。
- 缺少实际列类型：检查 target、对象是否已建、元数据权限及是否用了 `--empty-catalog`。后者跳过 catalog 查询，不保证编译时完全不连库。
- `dbt docs generate --static` 生成 `target/static_index.html`；分享前检查 SQL、对象名和描述的敏感性。本地 `serve` 不用作公开发布。[文档命令](https://docs.getdbt.com/reference/commands/cmd-docs)

## 8. 调度、发布与排错

**推荐顺序**：Django 迁移与 SAP 同步完成 → 来源新鲜度检查 → 构建模型和必要快照（同一 DAG 可由 `dbt build` 排序）→ 核对行数、金额和消费端查询 → 发布或告警。早期可手动运行；需要定时与重试时由 Airflow 等外部工具编排，同一生产目标避免并发写入。保留 `target/run_results.json` 与日志，便于追查失败节点。涉及 ADS 列名、类型或粒度变更时，先与消费端确认兼容性；需要严格发布边界时，用隔离环境验收后再切换消费对象。

| 现象 | 先查什么 |
| --- | --- |
| 找不到 profile / 连不上 | 项目根目录、`profile: fpna`、`DBT_USER` / `DBT_PASSWORD`、主机和端口；再跑 `dbt debug` |
| schema 不符或权限不足 | `--target`、实际 schema 前缀、是否启用命名宏、来源读权限与目标写权限 |
| 找不到模型或 seed | 先 `dbt ls --select ...`；确认资源名不是 alias，且首次运行包含上游 |
| 找不到 source | 检查属性 YAML 的 `name`、`identifier`、schema 和物理表；声明 source 不会自动建表 |
| 测试 `FAIL` 或下游 `SKIP` | 从日志找到第一条 `FAIL` / `ERROR`，再看编译 SQL 返回的异常行；不要只盯最后一个跳过节点 |
| 汇总行数或金额偏离 | 对账 DWD → DWS → ADS，检查维度重复、未匹配编码、版本混算及币种转换 |

## 9. 实战示例

按顺序完成配置、工厂维度和预算汇总；后面的来源、测试、邮编及快照示例可按需查阅。

### 本地连接与项目配置

在本机 profile 文件中配置同名 `fpna` 条目；如已存在则合并，不要重复声明：

```yaml
fpna:
  target: dev
  outputs:
    dev:
      type: postgres
      host: localhost
      port: 5432
      dbname: analysis
      user: "{{ env_var('DBT_USER') }}"
      password: "{{ env_var('DBT_PASSWORD') }}"
      schema: "{{ env_var('DBT_DEV_SCHEMA', 'dbt_dev') }}"
      threads: 4
```

练习工厂和预算链路前，将以下片段合并到现有 `dbt_project.yml`，保留已配置的路径及 `models.fpna.example`；不要新增重复的顶层键。

```yaml
models:
  fpna:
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
  fpna:
    factory_reference:
      +schema: ods
    budget_reference:
      +schema: ods
```

可选：若生产 target 需要固定 schema，在 `macros/generate_schema_name.sql` 中配置以下规则；本地练习不要求添加该宏。

```sql
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}
        {{ target.schema }}
    {%- elif target.name == 'prod' -%}
        {{ custom_schema_name | trim }}
    {%- else -%}
        {{ target.schema }}_{{ custom_schema_name | trim }}
    {%- endif -%}
{%- endmacro %}
```

### 第一个可运行例子：工厂维度

目标：**一行一个当前工厂**，稳定业务键是 `factory_code`。F001、F002 都是演示数据。在项目根目录下按以下路径添加示例文件。

`seeds/factory_reference.csv`：

```csv
factory_code,factory_name,region_code
F001,工厂一,CN
F002,工厂二,CN
```

`macros/normalize_code.sql`：

```sql
{% macro normalize_code(column_sql) -%}
    nullif(upper(trim({{ column_sql }})), '')
{%- endmacro %}
```

`models/dim/factory.sql`：

```sql
select
    {{ normalize_code('factory_code') }} as factory_code,
    nullif(trim(factory_name), '') as factory_name,
    {{ normalize_code('region_code') }} as region_code
from {{ ref('factory_reference') }}
```

本例故意不丢弃空工厂编码，让测试暴露坏数据。若正式链路要隔离坏行，应额外产出异常清单，而不是无声过滤。

`models/dim/properties.yml`：

```yaml
version: 2
models:
  - name: factory
    description: 每个工厂一行，仅表示当前状态。
    columns:
      - name: factory_code
        description: 统一工厂编码。
        data_tests: [not_null, unique]
      - name: factory_name
        data_tests: [not_null]
```

```bash
dbt ls --select +factory
dbt build --select +factory --target dev
```

前置 `+` 把上游 seed 纳入构建；只执行 `dbt run --select factory` 不会加载 CSV 或跑测试。使用默认 `dbt_dev` 前缀时，在 PostgreSQL 中执行 `select * from dbt_dev_dim.factory order by factory_code;`，预期看到 F001、F002 两行。若命令没通过，不进入下一步，先看 [[#8. 调度、发布与排错]]。

### 再做一条 DWD → DWS → ADS 演示链路

`seeds/budget_reference.csv`：

```csv
budget_id,factory_code,budget_month,amount_cny
B001,F001,2026-01-01,1000.00
B002,F001,2026-01-01,2000.00
B003,F002,2026-01-01,1500.00
```

`models/dwd/budget_line.sql`：**一行一条预算明细**。演示仅有一个预算版本，金额统一为人民币，`budget_month` 用月初表示。

```sql
select
    budget_id,
    {{ normalize_code('factory_code') }} as factory_code,
    cast(date_trunc('month', cast(budget_month as timestamp)) as date) as budget_month,
    cast(amount_cny as numeric(18, 2)) as amount_cny
from {{ ref('budget_reference') }}
```

`models/dwd/properties.yml`，示例的 `arguments:` 写法适用于 dbt Core v1.10.5+；更早且已支持 `data_tests` 的版本将参数放在 `relationships:` 下：

```yaml
version: 2
models:
  - name: budget_line
    description: 演示预算明细，一行一个 budget_id，金额为人民币。
    columns:
      - name: budget_id
        data_tests: [not_null, unique]
      - name: factory_code
        data_tests:
          - not_null
          - relationships:
              arguments:
                to: ref('factory')
                field: factory_code
      - name: budget_month
        data_tests: [not_null]
      - name: amount_cny
        data_tests: [not_null]
```

`models/dws/factory_month_budget.sql`：**一行一个工厂 × 月份**。

```sql
select
    factory_code,
    budget_month,
    sum(amount_cny) as budget_amount_cny,
    count(*) as budget_line_count
from {{ ref('budget_line') }}
group by factory_code, budget_month
```

`models/ads/factory_budget_summary.sql`：粒度同 DWS，加上当前工厂名称供页面或 Cube 使用。

```sql
select
    monthly.factory_code,
    factory.factory_name,
    monthly.budget_month,
    monthly.budget_amount_cny,
    monthly.budget_line_count
from {{ ref('factory_month_budget') }} as monthly
join {{ ref('factory') }} as factory
    on monthly.factory_code = factory.factory_code
```

```bash
dbt build --select +factory_budget_summary --target dev
```

**验收**：DWD 应有三行，DWS 和 ADS 各两行：F001 为 3,000 元、2 条，F002 为 1,500 元、1 条；ADS 合计应与 DWD 的 4,500 元、3 条一致。开发环境查询 `dbt_dev_ads.factory_budget_summary`，固定生产 schema 的查询名才是 `ads.factory_budget_summary`。工厂编码缺失会让内连接丢行，维度键重复会放大金额；因此既检查引用完整性，也检查维度唯一性和金额对账。

### 接入 Django 与 SAP 的 Source

`models/staging/sources.yml` 示意，换成同步和应用迁移之后的真实表名、列名。`name` 是 dbt 资源名，`identifier` 仅在物理表名不同时配置。

```yaml
version: 2
sources:
  - name: django_app
    schema: core
    tables:
      - name: budget_line
  - name: sap
    schema: ods
    tables:
      - name: factory
        identifier: sap_factory
        columns:
          - name: factory_code
            data_tests: [not_null]
```

先由应用迁移和 ingestion 交付来源表，再从 `{{ source('django_app', 'budget_line') }}` 读取预算、从 `{{ source('sap', 'factory') }}` 读取工厂。两者可先进入 staging，再替换演示链路的 seed 引用；尽量保持已被下游消费的业务键、列名和粒度稳定。

### 检查工厂月度预算的复合粒度

例如 `tests/factory_month_budget_grain.sql` 验证 DWS 的复合粒度；也应分别检查参与粒度的列是否为空：

```sql
select factory_code, budget_month
from {{ ref('factory_month_budget') }}
group by factory_code, budget_month
having count(*) > 1
```

可通过 `dbt test --select factory_month_budget_grain` 单跑这条测试，或用 `dbt test --select budget_line` 检查已建模型。

### 邮编 Seed

当前文件是 `seeds/zipcodes.cn.csv`；如果决定将其改名为 `zipcodes_cn.csv`，下面的示例才适用。不改名时先用 `dbt ls --resource-type seed` 确认 dbt 识别的资源名。把配置加在 `seeds/properties.yml`：

```yaml
version: 2
seeds:
  - name: zipcodes_cn
    description: 邮编和地点对照，同一邮编可能对应多个地点。
    config:
      schema: lookup
      alias: ref_zipcodes_cn
      column_types:
        country_code: varchar(2)
        zipcode: varchar(6)
        state_code: varchar(20)
        province_code: varchar(20)
        community_code: varchar(20)
    columns:
      - name: zipcode
        data_tests: [not_null]
```

开发 target 的物理表名为 `dbt_dev_lookup.ref_zipcodes_cn`，但模型引用仍是 `{{ ref('zipcodes_cn') }}`。邮编与行政区码按文本储存以保留前导零；配置不能补回 CSV 中已经丢失的零。不要对原表邮编列直接加唯一性测试或按邮编直接连接事实表；若要求一邮编一行，先定义选择或聚合规则。参考 [dbt seed](https://docs.getdbt.com/reference/commands/seed)。

### 工厂历史 Snapshot

例如未来已声明 `source('sap', 'factory')`，且来源有可信 `updated_at`，可在 `snapshots/factory_history.yml` 定义（dbt Core v1.9+）：

```yaml
snapshots:
  - name: factory_history
    relation: source('sap', 'factory')
    config:
      schema: snapshots
      unique_key: factory_code
      strategy: timestamp
      updated_at: updated_at
```

`dbt snapshot --select factory_history` 仅运行该快照；下游用 `ref('factory_history')`。

## 10. 开发与生产常用 dbt 命令

以下命令在 `fpna/warehouse/fpna/`（含 `dbt_project.yml`）下执行。开发显式指定 `--target dev`，并写入个人 schema；生产使用独立凭证和已配置的 `--target prod`。target 名只是配置名称，真正的隔离靠数据库权限。选择器语法与本地文档预览见 [[#7. 命令、选择器与文档]]。

### 开发：先看范围，再构建和验证

下表示例使用前一章的 `factory` 和 `factory_reference`，需先定义相应资源。

| 场景          | 命令                                                 | 用途                                                 |
| ----------- | -------------------------------------------------- | -------------------------------------------------- |
| 检查环境        | `dbt --version`、`dbt debug --target dev`           | 确认版本、profile 与数据库连接。                               |
| 安装项目依赖      | `dbt deps`                                         | 项目声明了包依赖时执行；生产使用已提交的 `package-lock.yml`，不在发布时临时升级。 |
| 预览构建范围      | `dbt ls --target dev --select +factory`            | 列出模型及其上游等命中节点，不执行构建。                               |
| 排查 Jinja 或宏 | `dbt compile --target dev --select factory`        | 查看 `target/compiled/` 下的 SQL；不物化模型，但编译可能访问数据库。     |
| 构建并测试一条链路   | `dbt build --target dev --select +factory`         | 首次运行或上游有变化时使用，按依赖顺序处理选中的资源和测试。                     |
| 快速迭代单个模型    | `dbt run --target dev --select factory`            | 上游已就绪时使用；只运行选中的模型，不加载 seed 或执行测试。                  |
| 单独验证已建数据    | `dbt test --target dev --select factory`           | 运行选中的测试，不重建模型。                                     |
| 仅重载参考数据     | `dbt seed --target dev --select factory_reference` | 重载 CSV，不追加，也不自动更新下游模型。                             |

### 生产：限定范围，按顺序调度

以下为**配置示例，不是现成作业**：先在生产 profile 中配置 `prod`，并在 `selectors.yml` 中定义经评审的 `prod_nightly`，纳入必要的上游、模型和快照，排除演示资源。仅在 `sap` 来源和新鲜度规则已配置时执行示例中的 freshness 命令；实际作业应覆盖所需来源。

| 阶段 | 命令 | 执行要点 |
| --- | --- | --- |
| 发布预检 | `dbt debug --target prod` | 首次部署或连接配置变更时，确认连的是预期生产库。 |
| 核对发布范围 | `dbt ls --target prod --selector prod_nightly` | 首次发布或选择器变更时，核对必要节点都在，且未选中演示资源。 |
| 检查来源新鲜度 | `dbt source freshness --target prod --select source:sap` | 在同步完成后、构建之前单独执行；达到 `error_after` 时让调度器停止后续构建并告警。 |
| 执行日常构建 | `dbt build --target prod --selector prod_nightly` | 构建后核对关键行数、金额及消费端查询；不要把无选择器的全项目构建当作默认。 |
| 从失败处重试 | `dbt retry` | 排除根因后，在同一作业环境中使用原运行的 `target/run_results.json`；它沿用原命令参数，不是全量重跑。没有可重试节点时，修复后重跑原作业。 |

> [!warning] 生产全量重建不是常规动作
> 例如 `dbt build --target prod --select my_incremental_model --full-refresh` 会请求全量重建指定增量模型（将 `my_incremental_model` 替换为真实模型名，资源的 `full_refresh` 配置可覆盖此标志）。先在开发环境验证，再评估历史数据是否可重放、重建成本、下游影响和恢复方案；不要用无选择器的全量刷新来处理单表问题。

官方参考：[命令总览](https://docs.getdbt.com/reference/dbt-commands)、[命名选择器](https://docs.getdbt.com/reference/node-selection/yaml-selectors)、[来源新鲜度](https://docs.getdbt.com/reference/commands/source)、[重试](https://docs.getdbt.com/reference/commands/retry)、[全量刷新](https://docs.getdbt.com/reference/resource-configs/full_refresh)。
