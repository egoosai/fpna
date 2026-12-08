# MFOA Superset 安装、看板与 Django Admin 嵌入

> Superset 在 dbt 与 [Cube](cube.md) 的预算主题验证通过后接入，使用 Cube 的 SQL API 读取统一指标。先做独立看板，再按实际使用需求嵌入 Django Admin。

Superset 是开源 BI 服务，负责数据集、图表、筛选和看板。MFOA 继续在 Django 做预算录入、审批、用户和业务权限，由 dbt 整理 PostgreSQL 数据，由 Cube 管理动态指标。Superset 直接读取 PostgreSQL 的 `ads` 表或视图也可用于固定报表和对账。自托管 Superset 无软件订阅费，需要自行部署维护。[Apache Superset](https://superset.apache.org/)

## 1. 什么时候接入

先用 [Cube 指南](cube.md#5-验证-sql-api-和-rest-api)的 SQL 与 REST 查询验证 F001 和 F002 的预算。在同一批 seed 上确认按厂汇总金额分别为 3000 元与 1500 元，再接 Superset。实际费用数据准备好之后，再加预算差异和执行率图表。

| 连接 | 实施示例 | 用途 |
| --- | --- | --- |
| Superset → PostgreSQL 元数据库 | `127.0.0.1:5432/superset_meta` | 存用户、角色、图表、看板和数据源配置 |
| Superset → Cube SQL API | `127.0.0.1:15432/cube` | 查询 Cube 的预算和其他动态指标 |
| Cube → PostgreSQL 分析库 | `127.0.0.1:5432/analysis` | 读取 dbt 生成的表和视图 |

可以复用现有 PostgreSQL 实例。Superset 在这条链路里用自己的元数据库账号和 Cube SQL 账号。需要直连 `analysis.ads` 对账时，再给 Superset 单独建立分析库只读账号。[Superset 元数据库配置](https://superset.apache.org/admin-docs/configuration/configuring-superset/) · [项目数据库规划](postgresql.md)

## 2. 安装 Superset

以下是在 Linux 上运行的单容器起步方案，适用于当前项目开发环境。沿用 Cube 的 host 网络，Superset Web 绑定 `127.0.0.1:8088`。生产部署时再配置 HTTPS 反向代理、备份与恢复，根据需要加入 Redis、后台任务等组件。元数据库和 Superset 的 `SECRET_KEY` 应一并纳入恢复方案。[Superset Docker 镜像](https://superset.apache.org/admin-docs/installation/docker-builds/)

在 PostgreSQL 管理员的 `psql` 会话中运行：

```sql
CREATE ROLE superset_meta_user LOGIN;
\password superset_meta_user
CREATE DATABASE superset_meta OWNER superset_meta_user;
```

项目目录建议如下。镜像扩展安装 PostgreSQL 驱动，供元数据库和 Cube SQL 数据源使用。

```text
MFOA/superset/
├── compose.yaml
├── Dockerfile
├── superset_config.py
├── .env
└── exports/              可选，存审核过的看板导出
```

`Dockerfile`：

```dockerfile
FROM apache/superset:6.1.0
USER root
RUN uv pip install --python /app/.venv/bin/python psycopg2-binary
USER superset
```

`compose.yaml`：

```yaml
services:
  superset:
    build: .
    network_mode: host
    env_file: .env
    environment:
      SUPERSET_BIND_ADDRESS: "127.0.0.1"
      SUPERSET_PORT: "8088"
      SUPERSET_CONFIG_PATH: /app/mfoa/superset_config.py
    volumes:
      - ./superset_config.py:/app/mfoa/superset_config.py:ro
```

`superset_config.py`：

```python
import os

from sqlalchemy.engine import URL

SECRET_KEY = os.environ["SUPERSET_SECRET_KEY"]
SQLALCHEMY_DATABASE_URI = URL.create(
    "postgresql+psycopg2",
    username="superset_meta_user",
    password=os.environ["SUPERSET_META_PASSWORD"],
    host="127.0.0.1",
    port=5432,
    database="superset_meta",
).render_as_string(hide_password=False)
```

`.env` 写入刚才设置的元数据库密码，并用 `openssl rand -hex 32` 生成独立密钥。若值含有 `$` 或 `#` 等字符，可用单引号包裹，按 Docker Compose 的 env 文件语法处理。真实配置只保存在本地或密钥系统。

```dotenv
SUPERSET_SECRET_KEY=替换为随机密钥
SUPERSET_META_PASSWORD=替换为元数据库角色密码
```

在 `MFOA/superset/` 依次执行。首次创建管理员时使用交互式命令输入密码。

```bash
docker compose build
docker compose run --rm superset superset db upgrade
docker compose run --rm superset superset fab create-admin
docker compose run --rm superset superset init
docker compose up -d
docker compose logs --tail=80 superset
curl --fail http://127.0.0.1:8088/health
```

打开 <http://127.0.0.1:8088> 登录。升级 Superset 前先备份元数据库，再按目标版本执行迁移和初始化。

## 3. 连接 Cube 并做首张看板

在 Superset 创建 PostgreSQL 类型的数据源，连接 Cube 的 SQL API。SQLAlchemy URI 示例：

```text
postgresql+psycopg2://mfoa_bi:URL编码后的Cube_SQL密码@127.0.0.1:15432/cube?sslmode=disable&gssencmode=disable
```

使用 [Cube 指南](cube.md#3-启动-cube-core)设置的 `CUBEJS_SQL_PASSWORD`。URI 中密码的保留字符需要百分号编码。本机测试用上面的连接参数，跨主机部署时按实际网络和加密方式配置。若 Superset 改用桥接网络，将 `127.0.0.1` 换成容器能访问的 Cube 主机名。[Cube SQL API](https://docs.cube.dev/reference/core-data-apis/sql-api/index)

1. 在 **SQL Lab** 选择 Cube 数据源，运行下列查询。先确认每个工厂的结果与 Cube 直查一致。
2. 将查询保存为虚拟数据集，做工厂预算柱状图。当前查询输出每工厂每月一行，预算额和预算行数可以在该数据集上求和。添加工厂、月份筛选器，再用跨厂及跨月结果对账。
3. 接入实际费用后，执行率由 Cube 依据查询粒度计算。想在 Superset 自由改变分组时，检查图表生成的 SQL 是否仍由 Cube 计算相应指标，并用不同粒度的查询验证。固定粒度的执行率列只用于该粒度展示。

```sql
SELECT
    factory_code,
    factory_name,
    budget_month,
    MEASURE(budget_amount_cny) AS budget_amount,
    MEASURE(budget_line_count) AS line_count
FROM factory_budget
GROUP BY factory_code, factory_name, budget_month
```

如果连接测试通过，但数据集的自动探测或图表查询失败，先从 SQL Lab 验证同一 SQL，再检查 Superset 发出的列名、聚合函数与 Cube 支持的 SQL 语法。对于固定报表，也可直接使用 `analysis.ads` 的 dbt 表或视图。[Cube SQL 查询格式](https://docs.cube.dev/reference/core-data-apis/sql-api/query-format)

## 4. 独立使用与 BI 选型

先在 Django 菜单放 Superset 看板入口，给分析员与查看者配置相应的 Superset 角色。两边独立登录，后续按使用需求接入 SSO 或嵌入。Superset 适合 MFOA 自托管和嵌入 Django。若财务报表主要由已熟悉 Excel、Power Query 或 DAX 的同事维护，可保留 Power BI 作为消费工具，发布共享或嵌入的成本按 Microsoft 许可核算。Metabase 适合需要点选筛选和分组的内部用户，优先核对嵌入、SSO 和数据权限所需版本。[Power BI 许可](https://learn.microsoft.com/en-us/power-bi/fundamentals/service-features-license-type) · [Metabase 定价](https://www.metabase.com/pricing)

## 5. 嵌入 Django Admin

项目现有后台入口是 [ProjectAdminSite](../django/core/admin_site.py)。可以在这里加「预算执行看板」路由，复用项目后台模板和权限。建议先完成独立看板，再按以下顺序接入。

1. **在 Superset 开启嵌入。** 在 `superset_config.py` 设置 `FEATURE_FLAGS = {"EMBEDDED_SUPERSET": True}`，从环境变量读取专用的 `GUEST_TOKEN_JWT_SECRET`。重启后在看板菜单启用嵌入，记录嵌入 UUID，填入实际 Django 站点的 origin（协议、域名和端口）。如果代理或 CSP 限制 iframe，将 Django origin 加到 Superset 的 `frame-ancestors`，并允许 Django 页面加载指定 Superset 域。跨域时确保 Referrer Policy 能发送 Django origin。
2. **Django 服务端申请令牌。** 在 `ProjectAdminSite.get_urls()` 加看板和令牌路由，并用 `self.admin_view()` 包装。两个路由都要检查具体的看板查看权限。Django 使用具有 `can_grant_guest_token` 权限的 Superset 服务账号调用 `POST /api/v1/security/guest_token/`，请求中绑定看板嵌入 UUID，并按当前用户的工厂范围加入行级过滤（RLS）。服务账号凭证保存在后端，浏览器只收到短期 Guest Token。
3. **前端用 Embedded SDK 加载。** 安装 `@superset-ui/embedded-sdk`，在后台模板中提供挂载元素。把嵌入 UUID、Superset 的浏览器可访问地址和 Django 的令牌接口传给 `embedDashboard`。令牌接口应禁止缓存。若采用 POST 请求，按 Django 的 CSRF 机制发送令牌。[Superset Embedded SDK](https://github.com/apache/superset/tree/master/superset-embedded-sdk)

### 工厂权限验收

共享的 `mfoa_bi` SQL 账号不能区分不同 Django 用户。嵌入方式下，由 Django 从已保存的权限映射生成 Superset 的工厂过滤规则，例如 F001 厂长仅能看 `factory_code = 'F001'`。图表关联的数据集需要有可用于过滤的工厂字段。生成规则时使用已验证的工厂编码，并正确处理 SQL 字面量。用户没有任何工厂授权时拒绝发放令牌。为嵌入访客配置最小权限角色，限制访问范围。

用 F001、F002 和无权限三个测试账号验收。分别验证直接打开、修改筛选器、请求令牌和 CSV 导出（如已开放）时的数据范围，再确认汇总值与 Cube 一致。独立访问 Superset 看板的用户和 Django REST API 也要各自落实工厂权限。

## 6. 日常维护

变更先在 dbt 验证数据，再验证 Cube 查询，最后验证 Superset 图表与权限。图表和看板保存在 `superset_meta` 中。需要版本管理时，可将看板导出存入 `superset/exports/`，提交前检查连接 URI、内网地址及凭证。生产环境定期备份元数据库，并记录使用的镜像版本与配置。
