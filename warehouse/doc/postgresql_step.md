---
created: 2026-11-30T16:14
updated: 2026-12-05T17:19
---





<!-- STEP pg01.01 install -->
```SHELL
# 刷新软件包索引，确保能取到最新版本
sudo apt update
# 安装 PostgreSQL 服务端与 contrib 附加扩展包（额外函数、工具等）
sudo apt install postgresql postgresql-contrib
# 检查服务状态，看到 active (running) 才算启动成功
sudo systemctl status postgresql

sudo -i -u postgres       # Bash/Zsh：切换操作系统用户
psql                      # Shell：进入 psql
```
<!-- STEP pg01.02 create roles-->

| 层级                            | 核心权限                                      | 作用说明                                | 关键注意点                                                        |
| ----------------------------- | ----------------------------------------- | ----------------------------------- | ------------------------------------------------------------ |
| **数据库 (Database)**            | `CONNECT`                                 | 允许用户连接到该数据库。这是进入数据库的“门票”。           | 默认通常授予 `PUBLIC`，即所有用户都能连接。                                   |
|                               | `CREATE`                                  | 允许在该数据库中创建新的 Schema。                | 默认不授予普通用户，只有所有者或超级用户能做。                                      |
| **模式 (Schema)**               | `USAGE`                                   | 允许“查找”并访问 Schema 内的对象。              | **关键：** 仅有表权限但无 `USAGE`，查询会报错。它不显示内容，只是让你能“摸到”里面的东西。         |
|                               | `CREATE`                                  | 允许在该 Schema 中创建新对象（如表、函数）。          | 默认新建的 Schema 不授予 `PUBLIC` 此权限。                               |
| **表 / 序列 (Table / Sequence)** | `SELECT` / `INSERT` / `UPDATE` / `DELETE` | 对表内**数据**进行查询、插入、修改、删除。             | `UPDATE`/`DELETE` 在实际执行时，通常隐式依赖 `SELECT` 权限来定位行。             |
|                               | `USAGE` (针对序列)                            | 允许使用 `currval` 和 `nextval` 函数获取序列值。 | 如果你用 `SERIAL` 或 `IDENTITY` 自增列，应用通常需要序列的 `USAGE` 权限才能拿到新 ID。 |
| **列 (Column)**                | `SELECT` / `INSERT` / `UPDATE`            | 权限可以精细到列级别。                         | 如果用户拥有整张表的权限，再单独撤销某一列的权限是**无效的**（表级授权会覆盖列级撤销）。               |

| PostgreSQL 角色                  | 连接 `fpna` | `django`                            | `ods`、`dwd`、`dws`    | `dim`、`ads`               |
| ------------------------------ | ------------- | --------------------------------- | -------------------- | ------------------------- |
| `postgres`（管理员）                | 超级用户          | 管理全部对象                            | 管理全部对象               | 管理全部对象                    |
| `fpna_migrator`（Django 迁移） | 数据库所有者        | schema 所有者，创建并管理 Django 迁移生成的表和序列 | —                    | —                         |
| `fpna_django`（Django 运行） | `CONNECT`     | `USAGE`，表可读写，序列可用                 | —                    | `USAGE` + `SELECT`，只读表和视图 |
| `fpna_dbt_user`（dbt）       | `CONNECT`     | `USAGE` + `SELECT`，只读表和视图         | schema 所有者，管理自己创建的对象 | schema 所有者，管理自己创建的对象      |

```sql
CREATE ROLE fpna_migrator LOGIN PASSWORD 'fpna_migrator';
CREATE ROLE fpna_django LOGIN PASSWORD 'fpna_django';
CREATE ROLE fpna_dbt_user LOGIN PASSWORD 'fpna_dbt_user';

CREATE DATABASE fpna OWNER fpna_migrator;
-- 新库默认允许 PUBLIC 连接，先收回，避免任何角色都能连进来
REVOKE CONNECT ON DATABASE fpna FROM PUBLIC;
-- 再把连接权只发给两个业务角色；owner 的隐式连接权不受 REVOKE 影响
GRANT CONNECT ON DATABASE fpna TO fpna_django, fpna_dbt_user;
```

<!-- STEP pg01.03 create schema-->

| schema       | 用途               |               |
| ------------ | ---------------- | ------------- |
| django       | 业务系统数据           |               |
| ods_sap      | sap数据            |               |
| dwd          | 对ods的清洗          |               |
| dws          | 根据主题，对dwd的多表join |               |
| ads          | 对dws的聚合          |               |

| 层级           | Schema 划分依据 | 设计原则          |
| ------------ | ----------- | ------------- |
| Raw          | 数据来源        | 尽量保留源系统原貌     |
| Staging      | 数据来源        | 清洗、标准化        |
| Intermediate | 业务逻辑        | 跨系统整合、业务转换    |
| Marts        | 业务主题        | 事实表、维度表、主题数据集 |
| Analytics    | 分析场景        | 综合经营分析、管理报表   |
| `snapshots`  | 必选          | dbt追踪数据历史变化   |
| dbt_test     | 可选          | 存放测试结果        |
| dbt_audit    | 可选          | 存放审计结果        |

PostgreSQL
│
├── raw_sap
| ------ raw_mes
├── staging_sap
|-------staging_mes
├── intermediate
│ ├── int_finance_revenue
│ ├── int_sales_order
│ └── int_production_cost
│
├── finance
│ ├── fct_revenue
│ ├── fct_cost
│ ├── fct_budget
│ ├── dim_account
│ └── dim_revenue_basis
│
├── production
│ ├── fct_production
│ └── dim_work_center
│
└── analytics
    ├── mart_profit_analysis
    ├── mart_factory_performance
    └── mart_budget_variance

| cube | 使用指标定义模型写，查询时编译成sql，对ads，dws进行分析 |
| ---- | -------------------------------- |

```SHELL
\c fpna
```


```SQL
CREATE SCHEMA django AUTHORIZATION fpna_migrator;
CREATE SCHEMA raw_sap AUTHORIZATION fpna_dbt_user;
CREATE SCHEMA staging_sap AUTHORIZATION fpna_dbt_user;
CREATE SCHEMA intermediate AUTHORIZATION fpna_dbt_user;
CREATE SCHEMA finance AUTHORIZATION fpna_dbt_user;

-- 收回 public schema 的建表权：所有角色都建在 public 里会让分层和授权失效
-- PostgreSQL 15+ 已默认不授予 PUBLIC；PG 14 及更早必须显式收回，重复执行无副作用
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA django TO fpna_django, fpna_dbt_user;
-- 语法是 GRANT 权限 ON 对象 TO 角色：这里的 TO 是关键字，不是 "T0"（字母 O，非数字零）
-- 运行账号对 dim/ads 只要 USAGE 定位对象，读表权限在步骤 4 授予，不给建表权
GRANT USAGE ON SCHEMA dim, ads TO fpna_django;

```

<!-- STEP pg01.04 Set permissions for existing and future objects-->
设置已有对象与未来对象的权限。** 仍在 `fpna` 库执行。`ON ALL TABLES` 只覆盖现在已经存在的表/视图；`ALTER DEFAULT PRIVILEGES` 只覆盖指定**创建角色以后新建**的对象。一定在 `migrate` 和首次 `dbt run` 之前配置默认权限。

```sql
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA django TO fpna_django;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA django TO fpna_django;
GRANT SELECT ON ALL TABLES IN SCHEMA django TO fpna_dbt_user;
GRANT SELECT ON ALL TABLES IN SCHEMA dim, ads TO fpna_django;

-- 以后只要 `fpna_migrator` 在 `django` 里**新建了表**，数据库就自动把这张表的增删改查权限授给 `fpna_django`，不用你再手动跑 `GRANT`。
ALTER DEFAULT PRIVILEGES FOR ROLE fpna_migrator IN SCHEMA django
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO fpna_django;
-- 以后 `fpna_migrator` 在 `django` 里**新建了序列**（比如自增主键用的 sequence），数据库就自动把 `USAGE` 和 `SELECT` 权限授给 `fpna_django`。如果没有这个权限，应用往表里插数据时，一旦用到自增主键，就会因为无权访问序列而报错。
ALTER DEFAULT PRIVILEGES FOR ROLE fpna_migrator IN SCHEMA django
  GRANT USAGE, SELECT ON SEQUENCES TO fpna_django;

ALTER DEFAULT PRIVILEGES FOR ROLE fpna_migrator IN SCHEMA django
  GRANT SELECT ON TABLES TO fpna_dbt_user;
ALTER DEFAULT PRIVILEGES FOR ROLE fpna_dbt_user IN SCHEMA dim, ads
  GRANT SELECT ON TABLES TO fpna_django;
```

<!-- STEP pg02.01 把 Django 从 SQLite 指向 PostgreSQL-->
```shell
python -m pip install "psycopg[binary]"
```

<!-- STEP pg02.04 执行迁移-->
```shell
# `makemigrations` 默认用 `django.settings`，需要 `DB_APP_PASSWORD`。`migrate` 会用 `fpna_migrator` 修改表结构，当前配置需要同时提供 `DB_APP_PASSWORD` 和 `DB_MIGRATOR_PASSWORD`，因为迁移配置会先加载基础配置
python manage.py makemigrations

# 不写settings=django.settings_migrate会默认使用django.settings,没有fpna_migrator的权限
python manage.py migrate --settings=django.settings_migrate
python manage.py createsuperuser # muqing,111
```

