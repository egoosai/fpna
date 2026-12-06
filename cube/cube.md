# MFOA Cube Core 安装与使用

> MFOA 第一阶段同时引入 dbt 和 Cube。dbt 在 PostgreSQL 的 `analysis` 库准备可对账的事实和维度，Cube 定义可按维度查询的指标。先用 REST API 和 SQL API 验证预算主题，随后接入 [Superset](superset.md)。

本文是实施指南。当前 `warehouse/` 仍为空，下面复用 [dbt 指南的预算演示](dbt.md#再做一条-dwd--dws--ads-演示链路)。Cube Core 开源，可自行用 Docker 部署，运维成本由项目承担。Cube Cloud 是商业托管服务。[Cube Core](https://docs.cube.dev/cube-core/index)

## 1. 职责与目录

```text
MFOA/
├── django/           业务录入、审批、用户权限和应用 API
├── warehouse/        dbt 模型、测试与参考数据
├── cube/
│   ├── compose.yaml
│   ├── .env          本地连接配置和密钥
│   └── model/
│       └── factory_budget.yml
└── superset/         后续加入
```

Django 将业务数据写入 `core`，SAP、Odoo 等数据以后落到 `ods`。dbt 负责统一工厂和科目编码、期间、币种与粒度。Cube 读取 dbt 的表或视图，根据所选维度在查询时汇总。等 Superset 接入后，Superset 走 SQL API，Django 需要查询动态指标时走 REST API。`ads` 仍可发布固定报表或用于对账。

## 2. 建好 dbt 模型并授权

按 [PostgreSQL 指南](postgresql.md) 创建 `analysis` 和 dbt 角色，再按 [dbt 指南](dbt.md) 建立项目。在 `warehouse/` 的独立 Python 环境中运行 `dbt debug` 和 `dbt build`。本示例使用 `ads.factory_budget_summary`，它已有工厂名称、预算月份与预算金额，粒度为每工厂每月一行。

用 PostgreSQL 管理账号创建 Cube 的独立登录角色。以下命令在 `psql` 中执行，`\password` 会提示输入密码。

```sql
CREATE ROLE analysis_cube_user LOGIN;
\password analysis_cube_user
GRANT CONNECT ON DATABASE analysis TO analysis_cube_user;
\connect analysis
GRANT USAGE ON SCHEMA ads TO analysis_cube_user;
GRANT SELECT ON ads.factory_budget_summary TO analysis_cube_user;
```

以后改读 `dwd`、`dim` 或其他模型时，按需授权对应 schema 和对象。dbt 重建对象时可能丢失手工授予的 `SELECT`。把 Cube 的授权纳入相关 dbt 模型的 [grants 配置](https://docs.getdbt.com/reference/resource-configs/grants)或部署授权步骤，保留 Django 等现有消费者所需权限，并在 `dbt build` 后用 Cube 账号复查。数据库角色分工见 [PostgreSQL 指南](postgresql.md#角色与-schema-权限一览)。

## 3. 启动 Cube Core

以下用 Linux Docker Engine 与 Docker Compose v2。当前项目的 PostgreSQL 配置指向本机 `localhost:5432`，所以示例用 Linux host 网络，让容器能通过 `127.0.0.1` 访问宿主机 PostgreSQL。请在可信开发机上运行，限制外部网络访问 Cube 的 HTTP `4000` 和 SQL `15432` 端口。部署到独立容器网络时，把数据库主机改为服务名或内网地址。[Cube 部署指南](https://docs.cube.dev/cube-core/deployment)

在 `MFOA/cube/compose.yaml` 写入：

```yaml
services:
  cube:
    image: cubejs/cube:v1.8.35
    network_mode: host
    env_file: .env
    volumes:
      - ./model:/cube/conf/model:ro
```

在同目录的 `.env` 写入以下内容，将密码和密钥替换为各自的实际值。API 密钥可用 `openssl rand -hex 32` 生成。项目的 Git 忽略规则已覆盖 `.env`。

```dotenv
CUBEJS_DB_TYPE=postgres
CUBEJS_DB_HOST=127.0.0.1
CUBEJS_DB_PORT=5432
CUBEJS_DB_NAME=analysis
CUBEJS_DB_USER=analysis_cube_user
CUBEJS_DB_PASS=替换为PostgreSQL角色密码
CUBEJS_DEV_MODE=false
CUBEJS_CACHE_AND_QUEUE_DRIVER=memory
CUBEJS_API_SECRET=替换为随机JWT签名密钥
CUBEJS_PG_SQL_PORT=15432
CUBEJS_SQL_USER=mfoa_bi
CUBEJS_SQL_PASSWORD=替换为独立的Cube_SQL密码
```

`analysis_cube_user` 是 Cube 访问 PostgreSQL 的账号，`mfoa_bi` 是 BI 访问 Cube SQL API 的账号。这里用单实例内存队列和缓存，容器重启后缓存会重建。REST API 使用 JWT，Django 应将签名密钥保存在服务端。开发时若临时打开 Playground，`CUBEJS_DEV_MODE=true` 会关闭 REST 和 GraphQL 的 JWT 校验，限隔离开发环境使用。[环境变量](https://docs.cube.dev/reference/configuration/environment-variables) · [JWT 认证](https://docs.cube.dev/embedding/authentication/jwt)

## 4. 定义第一个预算指标

在 `MFOA/cube/model/factory_budget.yml` 写入：

```yaml
cubes:
  - name: factory_budget
    sql_table: ads.factory_budget_summary

    dimensions:
      - name: factory_code
        sql: factory_code
        type: string
      - name: factory_name
        sql: factory_name
        type: string
      - name: budget_month
        sql: budget_month
        type: time

    measures:
      - name: budget_amount_cny
        sql: budget_amount_cny
        type: sum
      - name: budget_line_count
        sql: budget_line_count
        type: sum
```

`budget_line_count` 汇总的是底层每厂每月已经统计的预算明细数。使用 `count` 会得到汇总表行数。[Cube 指标定义](https://docs.cube.dev/reference/data-modeling/measures)

在 `MFOA/cube/` 启动服务并检查日志。

```bash
docker compose up -d
docker compose logs --tail=80 cube
```

## 5. 验证 SQL API 和 REST API

用 `psql` 连接 Cube 的 SQL 端口。命令会提示输入 `CUBEJS_SQL_PASSWORD`。

```bash
psql "host=127.0.0.1 port=15432 dbname=cube user=mfoa_bi sslmode=disable gssencmode=disable" -W
```

```sql
SELECT
    factory_code,
    MEASURE(budget_amount_cny) AS budget_amount,
    MEASURE(budget_line_count) AS line_count
FROM factory_budget
GROUP BY factory_code
ORDER BY factory_code;
```

按 [dbt 指南的示例 seed](dbt.md#再做一条-dwd--dws--ads-演示链路)，结果应为 F001 的 3000 元、2 条，F002 的 1500 元、1 条。去掉工厂分组后，总额应为 4500 元、3 条。[Cube SQL 查询格式](https://docs.cube.dev/reference/core-data-apis/sql-api/query-format)

REST API 用同一指标定义。在 `MFOA/cube/` 中运行以下命令。第一个命令使用容器内的 `CUBEJS_API_SECRET` 生成有效期 5 分钟的测试令牌。

```bash
CUBE_API_TOKEN=$(docker compose exec -T cube node -e '
  const { createHmac } = require("node:crypto");
  const encode = (value) => Buffer.from(JSON.stringify(value)).toString("base64url");
  const header = encode({ alg: "HS256", typ: "JWT" });
  const payload = encode({ exp: Math.floor(Date.now() / 1000) + 300 });
  const message = header + "." + payload;
  const signature = createHmac("sha256", process.env.CUBEJS_API_SECRET)
    .update(message).digest("base64url");
  process.stdout.write(message + "." + signature);
')
curl --fail-with-body --get 'http://127.0.0.1:4000/cubejs-api/v1/load' \
  --header "Authorization: ${CUBE_API_TOKEN}" \
  --data-urlencode 'query={"measures":["factory_budget.budget_amount_cny","factory_budget.budget_line_count"],"dimensions":["factory_budget.factory_code"],"order":{"factory_budget.factory_code":"asc"}}'
unset CUBE_API_TOKEN
```

对比 SQL API 与 REST API 的结果。接 Django 时，在服务端生成短期令牌，只接受支持的指标和维度，并从当前用户的权限生成工厂范围。若由 Cube 统一执行工厂权限，用 JWT 安全上下文和访问规则落实。Superset 通过共享 SQL 账号连接时，Cube 不会自动收到 Django 用户的身份，嵌入看板的权限按 [Superset 指南](superset.md#5-嵌入-django-admin)配置。[REST API](https://docs.cube.dev/reference/core-data-apis/rest-api) · [安全上下文](https://docs.cube.dev/embedding/authentication/security-context)

## 6. 从演示扩到制造业指标

- 接入实际费用后，先在 dbt 对齐预算和实际的工厂、科目、期间与币种，并处理预算版本。Cube 再定义预算额、实际额、差异和执行率。按当前查询维度用 `SUM(实际额) / NULLIF(SUM(预算额), 0)` 计算，预算为零时返回空值。当前演示只有预算数据。
- 增加成本中心或供应商切片时，先确认预算和实际都支持该粒度。预算粒度更粗时，需要业务确认分摊规则，或者只允许实际费用按该维度切分。
- 生产和质量先明确按工单、批次、生产班次还是检验记录建事实。良率按总合格数除以总检验数，库存按指定时点取余额。跨主题透视前检查事实关联是否重复放大金额或数量。
- 优先用真实查询看 PostgreSQL 负载和响应时间。需要加速时再评估 Cube 预聚合、Cube Store 和刷新策略，并把刷新时点与 dbt 发布对齐。[预聚合](https://docs.cube.dev/reference/data-modeling/pre-aggregations)

选定 Cube 后，同一组对外指标集中写在 Cube 模型里，dbt 保持数据清洗、测试和对账职责。开源 MetricFlow 适合从 dbt YAML 定义指标并用 CLI 查询。这里使用 Cube 自带的 SQL 和 REST 服务，第一阶段无需额外引入 MetricFlow。[MetricFlow](https://github.com/dbt-labs/metricflow)
