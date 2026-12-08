---
created: 2026-11-17T14:21
updated: 2026-12-08T12:03
---
> 本页记录项目规划。当前仓库中的 Django 仍使用 SQLite；下述 PostgreSQL、dbt 与 Airflow 方案是实施目标，不代表已经完成部署。

## 需求名称
降低企业信息收集，处理，分析的工作量，让企业可以缩短报表周期，增加分析深度，加强异常跟踪，持续改善，承担更多的业务范围。

## 目标用户
### 用户背景
所在集团为一家注塑，模具的全球领先企业。全球有多家工厂，员工超3万人。

### 用户规模
500人左右

### 用户角色
集团财务、工厂财务、工厂总经理、经营分析人员、系统管理员

## 用户目标
**降低信息收集，处理，分析的工作量**

企业后勤、财务、经营分析和中层管理人员，有大量时间用于：

- 收集和催办数据；
- 核对口径；
- 整理 Excel；
- 制作重复报表；
- 解释数据差异；
- 在不同部门之间传递信息。

如果能把这些工作减少 50%，价值会很高。企业可以：

- 缩短报表和预算周期；
- 增加分析深度；
- 加强异常跟踪和经营改善；
- 承担更多业务范围；
- 减少加班、外包和重复招聘；
- 降低关键人员离职后的知识损失

## 项目拆分
基于以上的背景，项目可以拆分成三个：信息采集，信息集成，信息分析。

### 信息采集
有些信息和业务逻辑未被系统收集，将这部分信息采集到系统中，方便后续的数据集成和分析。
分两个阶段进行：
- 财务预算信息采集
- 其他场景信息采集

### 信息集成
把不同系统中（SAP,MES,OA等）的数据集成到一起，方便后续的分析。

### 信息分析
使用bi和系统动力学工具对集成后的信息进行分析，发现经营问题和风险，提高决策质量

## 总体项目规划
分四个阶段，先做单体工厂的财务预算信息采集
- Phase 1 Financial Budget Information Collection System
- Phase 2 Other scene information collection systems
- Phase 3 information integration system
- Phase 4 information analysis system

## 开发人员
我自己一个人，拥有多年大型制造业财务分析经验和sap用户。
目标是成为财务，供应链，sap，内部工具制作(web开发和数据集成)的综合型角色,正在学习django.

## 技术选型

| 技术选型                                                             | 项目阶段          | 主要职责                                  |
| ---------------------------------------------------------------- | ------------- | ------------------------------------- |
| Python                                                           | 阶段1、2、3、4     | 整个平台的主要开发语言                           |
| Django                                                           | 阶段1、2、3       | 后端框架，负责业务逻辑、权限、数据管理                   |
| Django Admin                                                     | 阶段1、2、3       | 后台数据管理、基础配置                           |
| Unfold                                                           | 阶段1、2、3       | Django Admin UI 美化                    |
| Django Templates                                                 | 阶段1、2、3       | 页面渲染                                  |
| HTMX                                                             | 阶段1、2、3       | 局部刷新、异步交互、动态表单                        |
| django-treebeard                                                 | 阶段1、2         | 组织架构、财务科目、成本中心等树形结构                   |
| Django Auth / Groups / Permissions/                              | 阶段1、2、3       | 用户、角色、权限管理                            |
| 自建 DataScope                                                     | 阶段1、2、3       | 集团、区域、工厂、部门的数据访问控制                    |
| Service Layer                                                    | 阶段1、2、3、4     | 业务编排、指标计算（是否可以转移到yaml配置，然后解析消费？）、查询逻辑 |
| Django Forms                                                     | 阶段1、2         | 数据录入、表单验证                             |
| django-import-export                                             | 阶段1、2         | 标准化 Excel/CSV 数据导入导出                  |
| openpyxl                                                         | 阶段1、2         | Excel 模板生成、格式、公式、数据验证                 |
| pandas                                                           | 阶段1、2、3、4     | 数据清洗、转换、批量计算、分析                       |
| PostgreSQL                                                       | 阶段1、2、3、4     | 业务数据、集成数据、分析数据存储                      |
| SQLAlchemy / Python 数据库连接工具                                      | 阶段3           | 独立 ETL 程序访问数据库                        |
| Python OData / REST API 客户端                                      | 阶段3           | 从 SAP、MES、OA 提取数据                     |
| Celery                                                           | Django 任务按需引入 | 异步导入、通知等应用任务；未来数据流水线由 Airflow 编排      |
| Redis                                                            | 随 Celery 按需引入 | Celery Broker、缓存                      |
| dbt                                                              | 当前优先          | 建立 DWD、DIM、DWS、ADS 模型和数据测试            |
| Airflow                                                          | 后续接入外部数据时     | 编排 ingestion 和 dbt，使用独立元数据库           |
| Apache Superset/Power BI                                         | 阶段4           | 重复分析工作交给平台，个人只保留不重复的                  |
| BPTK-Py                                                          | 阶段4           | 系统动力学、情景模拟、经营策略分析                     |
| Git                                                              | 全阶段           | 代码版本管理                                |
| pytest                                                           | 全阶段           | 自动化测试                                 |
| mypy                                                             | 全阶段           | Python 静态类型检查                         |
| logging                                                          | 全阶段           | 操作日志、异常日志、ETL 日志                      |
| Gunicorn + Nginx                                                 | 部署阶段          | Django Web 服务                         |
| Docker                                                           | 部署阶段按需评估      | 各服务的运行环境与部署                           |
| django-simple-history                                            | 根据需要          | 变更留痕、版本追踪                             |
| django-fsm 或 viewflow                                            | 阶段1           | 预算提交/审核/驳回/锁定状态流转                     |
| JSONField + 配置化字段定义                                              | 阶段1,2         | 应对多变的采集场景，避免频繁改表）（自定义配置表或JSON Schema） |
| django-auth-ldap / OIDC                                          | 根据需要          | （对接集团 AD/SSO）                         |
| pythondlt/Airbyte                                                |               | 用于抽sap odata                          |
| dbt semantic layer，cube，Malloy + Publisher，Boring Semantic Layer | 语义层           |                                       |

## 项目结构与分阶段实施

```text
MFOA/
├── django/          Django Web、Admin、用户权限和业务信息收集
├── warehouse/       dbt 项目：维度、明细、汇总和应用指标
├── ingestion/       后续接入 SAP、Odoo 等来源，抽取和装载源数据
├── orchestration/   后续引入 Airflow DAG，编排 ingestion 与 dbt
└── doc/             设计和操作文档
```

现在先推进 **Django + PostgreSQL + dbt**：Django 负责可编辑的业务流程与录入；dbt 读取已有的业务数据或少量手工参考数据，建立第一批维度和分析模型。`ingestion/`、`orchestration/` 先保留目录，等外部接口和跨任务调度确有需求时接入。当前不需要为四个目录分别启动服务，也不必现在引入 Docker。

当前数据路径：人工核对的 CSV → `dbt seed` → `ods.factory_reference` → `dim.factory`。Django 在 `core` 保存录入数据，dbt 也可直接读取这些业务表。后续由 `ingestion/` 抽取 SAP、Odoo 等来源的数据并写入 `ods`，Airflow 按顺序运行抽取、装载和 `dbt build`。Django 的异步导入和通知仍可按需使用 Celery。

开发环境按组件管理依赖：Django 使用自己的 Python 环境，dbt 使用 `warehouse/` 下独立环境；将来 ingestion 和 Airflow 再分别配置依赖。生产环境可以部署为多个进程或容器；同一仓库不等于同一运行环境。

## PostgreSQL 数据库与 schema

计划在**同一个 PostgreSQL 实例**内使用两个项目数据库：`analysis` 保存应用和数仓数据；未来 Airflow 使用独立的 `airflow_meta` 作为元数据库。Django、dbt 和未来 ingestion 通过各自数据库账号连接 `analysis`；Airflow 的任务也可以用专用业务账号访问 `analysis`，但 Airflow 自身的调度状态只写入 `airflow_meta`。Odoo 保持它现有的独立数据库；若它也在同一实例中，并不意味着可以直接跨库 JOIN。

`analysis` 规划六个业务 schema。

| schema | 责任与示例                                    | 管理者                              |
| ------ | ---------------------------------------- | -------------------------------- |
| `core` | Django 用户、权限、录入、审批和业务主数据                 | Django migrations                |
| `ods`  | 来源数据落地。初期放人工核对的参考表，后续放 SAP、Odoo 等系统的原始数据 | 初期 dbt seed，后续由 ingestion 装载外部来源 |
| `dwd`  | 统一口径的业务明细事实                              | dbt                              |
| `dim`  | 工厂、科目、成本中心、日期等分析维度及历史版本                  | dbt                              |
| `dws`  | 可复用的主题汇总，如工厂月度实际与预算                      | dbt                              |
| `ads`  | 面向页面、BI、后续模拟分析的指标输出                      | dbt                              |

`ods` 中的外部来源表应保留源主键、提取时间和批次号，便于追溯。Django、dbt 和 Airflow 的执行日志留在各自的日志系统。系统动力学可先读取 `ads`，等模拟结果需要独立存储时再评估 `sim`。普通视图、物化视图和表都可以位于 `dwd/dim/dws/ads`，所在层由数据用途决定。

## Django 与分析维度的边界

`core` 中的 Django model 用于业务用户编辑、Admin 展示、表单校验和业务权限；`dim` 中的维度用于统一分析口径，可以先参考 SAP 的工厂、科目、成本中心编码建立，后续由 SAP 数据自动更新。Django 可以定义 **`managed = False` 的只读 model** 映射 `dim` 表，供 Admin 展示或录入校验；也可以只保存稳定业务编码并按需查询维度。不要让 Django migrations 建、改、删 dbt 管理的 `dim` 表。初期避免从 `core` 建数据库外键指向 dbt 会重建的维度表：dbt 重建表和 Django 迁移的生命周期不同，优先在应用层校验业务编码。

SAP 数据同步会有延迟，录入校验应显示维度数据更新时间，并为新工厂/新成本中心设置待映射处理流程。`core` 对录入数据的真实性和权限负责，`dim` 对分析编码、属性历史和跨来源一致性负责。Django 用户与 PostgreSQL 账号也分属两层：前者是业务身份，后者是服务连接及库对象权限。

实施细节见 [PostgreSQL 指南](postgresql.md) 和 [dbt 指南](dbt.md)。

## 四、几点额外建议

1. **口径管理放在最前面。** 你的问题核心是"信息解释权"，建议阶段1就设计好指标字典和主数据映射的数据模型，即使暂不使用，后续集成与分析会省大量返工。
2. **Celery + Redis 按应用需求引入。** Excel 大文件导入、提醒类任务出现后再接入；跨系统数据流水线后续由 Airflow 编排。
3. **阶段1 优先保证"模板 + 校验 + 留痕"。** 预算填报最常见的问题是模板被改动、数据口径不一致，导入时要做强校验并给出明确的错误定位（行/列/原因）。
4. **HTMX 的边界。** 复杂的预算填报表格（类 Excel 的大表格录入）HTMX 体验可能受限，可评估引入 **Handsontable / AG Grid Community** 作为局部组件，不需要整体引入前端框架。
5. **安全与合规。** 集团涉及全球工厂，需关注数据跨境、敏感财务数据加密和访问审计要求。


| 层级                   | 技术                              | 职责            |
| -------------------- | ------------------------------- | ------------- |
| Data Sources         | SAP / MES / OA / Excel / Django | 数据来源          |
| Data Ingestion       | Python / dlt / Django ORM       | 数据采集          |
| Database             | PostgreSQL                      | 统一数据存储        |
| Data Transformation  | dbt                             | 清洗、转换、维度建模    |
| Semantic Layer       | Cube                            | 公司级业务语义层      |
| BI                   | Apache Superset                 | Dashboard、报表  |
| Business Application | Django                          | 预算、填报、审批、经营分析 |
| Simulation           | Python / BPTK-Py / PySD         | 系统动力学         |
| Simulation           | Python / NumPy / SciPy          | 蒙特卡洛模拟        |
| AI                   | LLM + API                       | 辅助经营分析        |
| Task Execution       | Cron / Celery                   | 数据任务和异步任务     |
| Version Control      | Git                             | 代码、指标、模型版本管理  |

**Manufacturing Business Intelligence & Decision Support Platform（制造业商业智能与决策支持平台）。**

它包含三个层次：

1. **Descriptive Analytics（描述性分析）**：发生了什么？通过 Superset 分析实际经营数据。
2. **Diagnostic & Predictive Analytics（诊断与预测分析）**：为什么发生？未来可能怎样？通过 dbt、Cube、AI 和预测模型分析。
3. **Prescriptive Analytics（规范性分析）**：应该采取什么措施？通过系统动力学、蒙特卡洛模拟和经营情景分析辅助决策。


| 业务领域           | 数据来源        | dbt 建模方向      | 分析内容            |
| -------------- | ----------- | ------------- | --------------- |
| 财务 Finance     | SAP FI/CO   | 财务事实表、科目维度    | 利润、资产负债、现金流     |
| 采购 Procurement | SAP MM      | 采购订单、供应商、采购明细 | 采购价格、采购成本、供应商表现 |
| 销售 Sales       | SAP SD      | 销售订单、交货、收入事实表 | 销售额、毛利率、客户盈利能力  |
| 生产 Production  | MES、SAP PP  | 生产订单、工序、产量事实表 | OEE、良率、产能利用率    |
| 库存 Inventory   | SAP MM、MES  | 库存快照、库存移动事实表  | 库存周转、呆滞库存       |
| 成本 Costing     | SAP CO、MES  | 产品成本、工单成本事实表  | 标准成本、实际成本、差异分析  |
| 预算 Budget      | Django      | 预算事实表         | 预算执行率、预算差异      |
| 预测 Forecast    | Django、仿真平台 | 预测事实表         | 滚动预测、经营情景分析     |

```text
Dimensions
├── Dim_Date
├── Dim_Factory
├── Dim_Department
├── Dim_Product
├── Dim_Customer
├── Dim_Supplier
├── Dim_Account
└── Dim_Production_Line

Facts
├── Fact_GL
├── Fact_Sales
├── Fact_Purchase
├── Fact_Production
├── Fact_Inventory
├── Fact_Cost
├── Fact_Budget
└── Fact_Forecast
```
