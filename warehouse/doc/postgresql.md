---
created: 2026-11-29T21:44
updated: 2026-12-05T10:00
---
> [!summary] 一句话结论
> 在 Ubuntu 上安装 PostgreSQL 后，先分清「Linux Shell / psql 元命令 / SQL」三种输入环境，再创建角色和数据库，用命令行验证能登录，最后才配 DBeaver；DBeaver 连不上时优先检查连接配置和已保存的旧密码，不要先改 `pg_hba.conf`。

# PostgreSQL 入门与 MFOA 项目数据库配置

## 0. 全文路线图

按顺序做，每一步都能单独验证，出错时也容易定位在哪一步。

| 阶段  | 内容          | 完成标志                                      |
| --- | ----------- | ----------------------------------------- |
| 1   | 安装并启动服务     | `systemctl status` 显示 `active (running)`  |
| 2   | 认清提示符       | 能判断自己当前在 Shell 还是 psql                    |
| 3   | 创建练习角色和数据库  | `muqing` 能登录 `pg_learning`                |
| 4   | 命令行验证账号     | 输出 `muqing \| pg_learning`                |
| 5   | 理解对象层级      | 能说清实例、数据库、模式、表的区别                         |
| 6   | GUI 连接      | DBeaver 的 **Test Connection** 成功          |
| 7   | 日常操作与类型映射   | 能建表、查数，对得上 Django 字段                      |
| 8   | 项目实战（5.3.8） | 理清六个 schema、Django/dbt 账号和未来 Airflow 元数据库 |

## 1. 安装并确认服务在运行

```bash
# 刷新软件包索引，确保能取到最新版本
sudo apt update
# 安装 PostgreSQL 服务端与 contrib 附加扩展包（额外函数、工具等）
sudo apt install postgresql postgresql-contrib
# 检查服务状态，看到 active (running) 才算启动成功
sudo systemctl status postgresql
```

`active (running)` 表示服务正在运行。Ubuntu 通常已经创建了数据库超级用户 `postgres`，并为本机连接启用 `peer` 认证：操作系统用户 `postgres` 可以不输数据库密码进入 psql。

## 2. 先分清三种输入环境：Shell、psql 元命令、SQL

初学者最容易犯的错，是在错误的提示符下输入正确的命令。先看提示符判断位置：

| 你看到的提示符          | 你在哪里        | 能输入什么                         |
| ---------------- | ----------- | ----------------------------- |
| `postgres@主机:~$` | Linux Shell | `sudo`、`psql`、`systemctl` 等命令 |
| `postgres=#`     | psql        | SQL 语句，必须以分号 `;` 结束           |
| `postgres-#`     | psql，语句未结束  | 上一条 SQL 还没写完                  |

进入 psql 的方式：

```bash
sudo -i -u postgres       # Bash/Zsh：切换操作系统用户
psql                      # Shell：进入 psql
```

规则：

- SQL 必须以分号 `;` 结束，否则提示符会停在 `postgres-#`。
- `\q` 是 psql 元命令，用于退出 psql；不是 `/q`，也不是 Shell 命令。
- 若提示符变成 `postgres-#`，说明上一条 SQL 尚未结束。输入 `\r` 可清空当前未执行的 SQL，再重新输入。

## 3. 创建角色和数据库

以下是**独立练习库**的示例，可跳过并直接阅读 5.3.8 的项目方案。练习库命名为 `pg_learning`，避免占用项目的 `analysis`。以下命令在 `postgres=#` 提示符下执行；密码应使用密码管理器生成，不要写入笔记或脚本。已有同名角色或数据库时先检查，不要重复执行。

```sql
-- 创建普通登录角色 muqing，并设置密码
CREATE ROLE muqing LOGIN PASSWORD '替换为强密码';
-- 仅用于练习；正式项目另用 analysis
CREATE DATABASE pg_learning OWNER muqing;
```

数据库所有者已具备数据库级管理权限。若角色已存在且只需改密码，可执行：

```sql
-- 角色已存在：改密码
ALTER ROLE muqing WITH LOGIN PASSWORD '新的密码';
```

退出 psql：

```text
\q
```

## 4. 用命令行验证账号能否登录

从普通用户的 Shell 执行（不是 `postgres=#`）：

```bash
# 使用交互式密码提示，避免把密码留在 shell 历史中
psql -W -h localhost -p 5432 -U muqing -d pg_learning \
  -c 'SELECT current_user, current_database();'
```

成功时应看到 `muqing | pg_learning`。命令行验证成功而 DBeaver 失败，通常是 DBeaver 的连接配置或已保存密码问题；不要先修改 `pg_hba.conf`。

## 5. 理解对象层级：实例 → 数据库 → 模式 → 表

要区分两个概念：**逻辑对象**是 PostgreSQL 里看到的数据库、角色、模式和表；**物理文件**是 PostgreSQL 数据目录中的二进制文件。不要直接用文件管理器编辑或删除这些文件，必须通过 SQL 或 PostgreSQL 工具操作。

### 5.1 实例（cluster）

一个实例 = 一套 PostgreSQL 服务进程 + 一个数据目录，由「主机 + 端口」定位，本例是 `localhost:5432`。一个实例可以包含多个数据库，角色也是实例级的。

### 5.2 数据库和它的物理文件

**数据库（Database）**是数据隔离的主要边界：连接到练习库 `pg_learning` 后，普通 SQL 只能直接访问这个数据库中的对象；`\c pg_learning` 可以在 psql 中切换数据库。项目库 `analysis` 遵循相同规则。

查看当前实例里已经建了哪些数据库：

```text
\l          -- psql 元命令：列出所有数据库（所有者、编码、权限）
\l+         -- 同上，附带大小、表空间和描述
```

不进入 psql 也能从 Shell 列出：

```bash
# -d postgres 指定先连到 postgres 库，-l 表示列出数据库后退出
psql -h localhost -U muqing -d postgres -l
```

用 SQL 查更灵活，`pg_database` 是集群级系统目录，所有角色都能读：

```sql
-- 排除 template0/template1 两个模板库
SELECT datname AS 数据库,
       pg_get_userbyid(datdba) AS 所有者,
       pg_encoding_to_char(encoding) AS 编码,
       pg_size_pretty(pg_database_size(datname)) AS 大小
FROM pg_database
WHERE NOT datistemplate
ORDER BY datname;
```

几点注意：

- 能看到数据库 ≠ 能连上：连接还需要该库的 `CONNECT` 权限。
- `template0` 禁止连接（`datallowconn = false`），`template1` 是建库模板，平时不要改动。
- 知道库名后用 `\c 库名` 切换，别用 `USE`（那是 MySQL 的语法）。

查看当前所在的库，最直接的是 psql 元命令：

```text
\conninfo        -- 显示当前连接的主机、端口、用户、数据库
\c               -- 不带参数：只报告当前连接，不切换
```

SQL 方式（任何客户端都能用）：

```sql
SELECT current_database();   -- 当前数据库名
SELECT current_catalog;      -- 同义写法，SQL 标准名称
SELECT current_schema();     -- 当前搜索路径里的第一个模式，通常是 public
SELECT current_user, session_user;  -- 当前执行身份 / 登录身份
```

补充：

- psql 提示符本身带库名：`pg_learning=>` 就是在 `pg_learning` 库里（提示符末尾 `#` 通常表示超级用户，`>` 表示普通用户）。
- DBeaver：看编辑器顶部/状态栏的连接名，或直接执行 `SELECT current_database();`。
- `current_database()` 返回的是连接时选定的库，`SET ROLE` 只改 `current_user`，不会切库；要换库必须 `\c 库名` 或新建连接。

删除数据库用 `DROP DATABASE`，执行前要满足三个条件：

1. 不能删除自己当前正连着的库，先切到别的库；
2. 不能有其他会话连着目标库（PostgreSQL 13+ 可用 `WITH (FORCE)` 强制断开）；
3. 必须是该库的所有者或超级用户。

```sql
-- 1) 先切到另一个库，例如维护库 postgres
\c postgres

-- 2) 删除；IF EXISTS 避免库不存在时报错
DROP DATABASE pg_learning;

-- 3) 若有活动连接，强制断开后删除（PostgreSQL 13+）
DROP DATABASE pg_learning WITH (FORCE);
```

命令行等价操作：

```bash
# dropdb 底层就是 DROP DATABASE，同样要求没有其他连接
dropdb -h localhost -p 5432 -U muqing pg_learning
# 强制断开连接（PostgreSQL 13+）
dropdb -h localhost -p 5432 -U muqing --force pg_learning
```

GUI 里也能删：DBeaver 右键数据库 → **Drop Database**；pgAdmin 右键数据库 → **Drop**，勾选 Force 可断开连接。

删不掉时，先查出还在连接的会话：

```sql
-- 看谁还连着目标库
SELECT pid, usename, application_name, state
FROM pg_stat_activity
WHERE datname = 'pg_learning';

-- 终止指定会话（需要超级用户或 pg_signal_backend 成员；确认对方不是在跑重要任务）
SELECT pg_terminate_backend(12345);
```

注意：

- `DROP DATABASE` 不能在事务块里执行。DBeaver 若关闭了自动提交，会报 `cannot run inside a transaction block`，执行前确认 Auto-commit 是开启的。
- 删除不可恢复；重要数据先备份：`pg_dump pg_learning > pg_learning.sql`。本节删除命令仅适用于练习库，不要对项目库或 Odoo 库执行。
- 不要用 `rm -rf` 删 `base/` 下的目录来代替 `DROP DATABASE`：系统目录不会同步，可能损坏整个集群；`DROP DATABASE` 会自己清理物理文件。
- `template0` 不能删；`template1` 和 `postgres` 是系统默认库，不要删。

Ubuntu 默认集群目录通常是 `/var/lib/postgresql/18/main`；版本、安装方式或自定义配置可能不同。用 SQL 查询实际位置：

```sql
SHOW data_directory;   -- 数据目录
SHOW config_file;      -- 主配置文件路径
```

常见内容如下：

| 目录/文件                           | 作用                               |
| ------------------------------- | -------------------------------- |
| `base/`                         | 每个普通数据库的数据文件；每个数据库对应一个数字 OID 子目录 |
| `global/`                       | 整个集群共享的系统目录，例如角色和数据库目录           |
| `pg_wal/`                       | 预写式日志（WAL），用于崩溃恢复和复制             |
| `pg_tblspc/`                    | 额外表空间的链接入口（如果配置过）                |
| `postgresql.conf`、`pg_hba.conf` | 服务参数和客户端认证规则                     |

数据库不是同名文件夹。例如 `pg_learning` 在 `pg_database` 系统目录中有一条记录，并以数据库 OID 作为 `base/` 下的目录名：

```sql
-- 查看练习库的 OID 和实际占用大小
SELECT oid, datname, pg_size_pretty(pg_database_size(oid)) AS size
FROM pg_database
WHERE datname = 'pg_learning';
```

从逻辑层到物理层的对应关系：

```text
PostgreSQL 集群（/var/lib/postgresql/18/main）
├─ 角色：postgres、muqing        ← 集群级身份和权限
├─ 数据库：pg_learning            ← 对应 base/<database_oid>/
│  ├─ 模式：public
│  │  └─ 表、索引、序列           ← 对应数字命名的数据文件
│  └─ 系统目录：pg_class 等
└─ 共享目录：global/、pg_wal/
```

表文件名通常是数字 OID，不能靠文件名判断表名。需要时，在目标数据库中执行：

```sql
-- 查出某张表对应的物理文件路径
SELECT pg_relation_filepath('public.表名');
```

学习阶段只需通过 DBeaver/psql 管理对象；备份使用 `pg_dump`/`pg_restore`，不要复制、移动或手工删除 `base/` 中的文件。

### 5.3 角色（“用户”）存在哪里

PostgreSQL 的“用户”实际上是**集群级角色（role）**，不是 Ubuntu 的操作系统用户。`muqing` 可以连接同一集群中获得 `CONNECT` 权限的多个数据库，并不只属于 `pg_learning`。

角色是集群级对象：在任意数据库里执行 `CREATE ROLE`，所有数据库都能看到它；不能在 A 库建一个 `muqing`、在 B 库再建一个权限不同的 `muqing`。

#### 5.3.1 只有一种实体：角色

PostgreSQL 没有 MySQL 那种分开的“用户表”和“用户组表”，只有角色。区别只在使用方式：

| 用法 | 创建方式 | 说明 |
|---|---|---|
| 登录角色（常说的“用户”） | `CREATE ROLE x LOGIN ...` | 能连接数据库，通常给人或应用使用 |
| 组角色（角色组） | `CREATE ROLE x NOLOGIN`（不写 `LOGIN` 就是默认值） | 不能登录，只用来打包一组权限，再授予其他角色 |

这个划分不是绝对的：一个登录角色也可以作为其他角色的成员，既自己登录，又继承组角色的权限。**推荐做法是“登录角色只负责登录，组角色只负责装权限”**，见 5.3.8。

#### 5.3.2 按权限来源分四类

| 类别       | 判定方式                                              | 权限从哪来                 | 典型用途                     |
| -------- | ------------------------------------------------- | --------------------- | ------------------------ |
| 超级用户     | `rolsuper = true`                                 | 绕过几乎所有权限检查            | `postgres`；只用于安装、建库、救急   |
| 带特殊属性的角色 | `CREATEDB`、`CREATEROLE`、`REPLICATION`、`BYPASSRLS` | 属性本身给的能力，加上被授予的对象权限   | 运维、备份、复制账号               |
| 对象所有者    | 对象的 owner                                         | 对自己的对象默认拥有全部权限，并能转授别人 | `analysis_migrator`、`analysis_dbt_user` |
| 普通角色     | 以上都不是                                             | 只能靠 `GRANT` 获得权限      | 应用连接账号、只读报表账号            |

应用账号应该是第 4 类，最多再加对象所有权；**不要为了省事给应用 `SUPERUSER`**。

#### 5.3.3 角色属性（集群级开关）

角色属性写在 `pg_roles` 里，`CREATE ROLE` / `ALTER ROLE` 时用 `WITH` 指定：

| 属性 | 含义 | 默认 | 风险 / 备注 |
|---|---|---|---|
| `LOGIN` / `NOLOGIN` | 能否连接数据库 | `NOLOGIN` | 组角色保持 `NOLOGIN` |
| `SUPERUSER` / `NOSUPERUSER` | 绕过所有权限检查 | `NOSUPERUSER` | 权限过大，应用禁止使用 |
| `CREATEDB` / `NOCREATEDB` | 能否创建数据库 | `NOCREATEDB` | 通常只给运维角色 |
| `CREATEROLE` / `NOCREATEROLE` | 能否创建、修改、删除其他角色 | `NOCREATEROLE` | 能管理角色，接近管理权限 |
| `REPLICATION` / `NOREPLICATION` | 能否做流复制、开复制槽 | `NOREPLICATION` | 只给复制账号 |
| `BYPASSRLS` / `NOBYPASSRLS` | 是否绕过行级安全（RLS） | `NOBYPASSRLS` | 有 RLS 时才相关 |
| `INHERIT` / `NOINHERIT` | 是否自动使用所属组角色的权限 | `INHERIT` | 见 5.3.6 |
| `CONNECTION LIMIT n` | 该角色最多同时几个连接 | `-1`（不限） | 防止一个账号占满连接数 |
| `VALID UNTIL '时间'` | 密码/角色有效期 | `infinity` | 临时账号、外包账号适用 |
| `PASSWORD '...'` | 登录密码 | 无 | 默认用 SCRAM-SHA-256 存哈希 |

示例：

```sql
-- 建一个只能登录、最多 5 个连接的普通账号
CREATE ROLE report_user LOGIN PASSWORD '强密码'
  CONNECTION LIMIT 5 VALID UNTIL '2027-12-31';

-- 收紧权限：确保不是超级用户、不能建库建角色
ALTER ROLE report_user WITH NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;

-- 给这个角色设置会话默认参数（登录后自动生效）
ALTER ROLE report_user SET statement_timeout = '30s';
```

#### 5.3.4 内置角色与 `PUBLIC`

除了自己建的角色，还有系统自带和特殊角色：

| 角色 | 说明 |
|---|---|
| `postgres` | `initdb` 时以运行它的操作系统用户创建的超级用户；Ubuntu 包安装后就是 `postgres` |
| `pg_*` 预定义角色 | 系统内置的“权限套餐”，把一组只读/监控权限打包，直接 `GRANT` 给普通角色即可 |
| `PUBLIC` | 伪角色，**所有角色都隐含是它的成员**；不能登录、不能 `DROP`，默认权限大多通过它发放 |
| `pg_database_owner` | 每个数据库里的特殊角色，代表“当前数据库的所有者”，让权限自动跟随 owner 变化 |

常用的 `pg_*` 预定义角色：

| 角色 | 能做什么 |
|---|---|
| `pg_monitor` | 读监控视图和统计信息（包含后面三个角色的权限） |
| `pg_read_all_settings` | 读取所有配置参数，包括普通用户看不到的 |
| `pg_read_all_stats` | 读取所有会话的统计信息 |
| `pg_stat_scan_tables` | 允许监控函数对表加轻度锁 |
| `pg_read_all_data` | 读取所有表的数据（相当于全局只读） |
| `pg_write_all_data` | 写入所有表的数据 |
| `pg_signal_backend` | 取消/终止其他会话（不能动超级用户） |
| `pg_checkpoint` | 手动执行 CHECKPOINT |
| `pg_create_subscription` | 创建逻辑复制订阅 |
| `pg_maintain` | 对表执行 VACUUM、ANALYZE、REINDEX 等维护（PostgreSQL 17+） |

`PUBLIC` 的默认权限是最容易忽视的安全点：

| 对象 | 默认授予 `PUBLIC` 的权限 |
|---|---|
| 新建数据库 | `CONNECT`、`TEMPORARY` |
| `public` 模式 | `USAGE`（PostgreSQL 15 起不再默认给 `CREATE`） |
| 函数 | `EXECUTE` |
| 类型、域 | `USAGE` |

含义是：任何能连上库的角色，默认就能调用所有函数。安全要求高的环境通常执行 `REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA public FROM PUBLIC;` 再按需授权。

#### 5.3.5 权限分两层：角色属性 + 对象权限

第一层是 5.3.3 的角色属性，决定“这个角色在集群层面能做什么”。

第二层是对象权限，决定“这个角色能对哪些对象做什么”：

| 对象   | 常用权限                                                                             | 说明                                  |
| ---- | -------------------------------------------------------------------------------- | ----------------------------------- |
| 数据库  | `CONNECT`、`CREATE`、`TEMPORARY`                                                   | 没有 `CONNECT` 就连不上；`CREATE` 允许在库内建模式 |
| 模式   | `USAGE`、`CREATE`                                                                 | 没有 `USAGE` 就看不到模式里的对象               |
| 表    | `SELECT`、`INSERT`、`UPDATE`、`DELETE`、`TRUNCATE`、`REFERENCES`、`TRIGGER`、`MAINTAIN` | `MAINTAIN` 是 PostgreSQL 17+ 的维护权限   |
| 列    | `SELECT(列名)`、`UPDATE(列名)`                                                        | 可以细到“只能看手机号后四位”这种程度                 |
| 序列   | `USAGE`、`SELECT`、`UPDATE`                                                        | 有 `serial`/`identity` 自增列的表，插入时通常需要 |
| 函数   | `EXECUTE`                                                                        | 默认 `PUBLIC` 就有                      |
| 类型、域 | `USAGE`                                                                          | 默认 `PUBLIC` 就有                      |
| 表空间  | `CREATE`                                                                         | 很少单独授权                              |

权限是**累加**的，判定顺序大致是：

1. 超级用户 → 直接通过；
2. 对象所有者 → 默认拥有全部权限；
3. 直接授予该角色的权限；
4. 通过成员关系从组角色继承的权限（`INHERIT` 为真时自动生效，否则要 `SET ROLE`）；
5. 授予 `PUBLIC` 的权限。

所以“给了表权限却还是报 permission denied”，通常是漏了数据库的 `CONNECT` 或模式的 `USAGE`。可以直接用内置函数逐层检查：

```sql
-- 三个都为 true，才真正能读这张表
SELECT has_database_privilege('analysis', 'CONNECT');
SELECT has_schema_privilege('public', 'USAGE');
SELECT has_table_privilege('public.orders', 'SELECT');
```

这些函数不写角色名时检查当前角色；也可以显式传入，例如 `has_table_privilege('muqing', 'public.orders', 'SELECT')`。

#### 5.3.6 成员关系：组角色怎么用

```sql
-- read_user 成为 read_group 的成员，从而获得 read_group 的全部权限
GRANT read_group TO read_user;
-- 收回成员关系
REVOKE read_group FROM read_user;
```

- `INHERIT`（默认）：成员自动获得组角色权限，不用切换身份。
- `NOINHERIT`：成员身份存在，但必须先 `SET ROLE` 才能使用这些权限。
- `SET ROLE` 只改变当前会话的 `current_user`，`session_user` 仍是登录时的角色：

```sql
SET ROLE read_group;      -- 临时以 read_group 的身份执行
SELECT current_user, session_user;
RESET ROLE;               -- 回到登录身份
```

PostgreSQL 16 起，授予成员关系时可以分别控制三种能力：

```sql
GRANT read_group TO read_user
  WITH INHERIT TRUE    -- 自动继承权限
       SET TRUE        -- 允许 SET ROLE 切换过去
       ADMIN FALSE;    -- 不允许 read_user 再把 read_group 转授别人
```

老版本只有 `WITH ADMIN OPTION`，等价于允许对方继续转授。

#### 5.3.7 常用管理命令

```sql
-- 查询角色属性（排除系统内置的 pg_* 角色）
SELECT rolname, rolsuper, rolcanlogin, rolcreatedb, rolcreaterole,
       rolreplication, rolbypassrls, rolconnlimit, rolvaliduntil
FROM pg_roles
WHERE rolname !~ '^pg_'
ORDER BY rolname;

-- 查看成员关系（PostgreSQL 16+ 有 inherit_option、set_option 两列）
SELECT r.rolname AS role, m.rolname AS member,
       a.admin_option, a.inherit_option, a.set_option
FROM pg_auth_members a
JOIN pg_roles r ON r.oid = a.roleid
JOIN pg_roles m ON m.oid = a.member;

-- 改密码
ALTER ROLE muqing WITH PASSWORD '新的密码';

-- 重命名
ALTER ROLE muqing RENAME TO muqing_new;

-- 删除（前提：它不拥有对象、也没有残留权限）
DROP ROLE muqing;
```

psql 里更常用的快捷方式：

| 元命令 | 作用 |
|---|---|
| `\du` | 列出角色及属性 |
| `\du+` | 同上，附带角色描述 |
| `\dp 表名` | 查看表的权限 |
| `\dn+` | 查看模式及权限 |

删除角色经常失败，因为它还拥有对象或持有授权。正确顺序是在**每个它参与过的数据库**中执行：

```sql
-- 把它拥有的对象转给接手角色
REASSIGN OWNED BY old_role TO new_role;
-- 回收它在当前数据库里的权限和成员关系
DROP OWNED BY old_role;
-- 最后才能删除
DROP ROLE old_role;
```

注意：`REASSIGN OWNED` / `DROP OWNED` 只作用于当前连接的数据库，所以要先 `\c` 到每个相关库分别执行。

密码本身也存在系统目录里：密码哈希位于受保护的 `pg_authid`，普通角色读不到；不要直接修改系统目录，用 `ALTER ROLE ... PASSWORD`。另外，能否用密码登录还取决于 `pg_hba.conf`——本机 `peer` 认证根本不看数据库密码。

#### 5.3.8 实战：MFOA 的两个数据库和六个 schema

本节是**拟实施步骤**，不是已执行记录。当前 `django/core/settings.py` 仍用 SQLite，`warehouse/` 还没有 dbt 项目。以下 SQL 适用于新建的 `analysis` 数据库，已存在的数据和角色需先核查，不能直接覆盖。业务数据允许舍弃时，可以在新库重新运行 Django migrations；自定义用户模型的代码和迁移文件要保留，旧 SQLite 用户和密码不会自动过来。

一个 PostgreSQL 实例可有多个数据库：本项目 Django、dbt、未来 ingestion 共用 `analysis`，未来 Airflow **元数据库**用独立的 `airflow_meta`。若 Odoo 也运行在此实例，其数据库仍独立。Airflow DAG 执行业务任务时可以连接 `analysis`，但 Airflow 自身表只放 `airflow_meta`。数据库角色是服务身份；Django 的 `AUTH_USER_MODEL = 'core_users.User'` 是业务用户身份，两者不会冲突。

本期在 `analysis` 建立六个业务 schema（`core`、`ods`、`dwd`、`dim`、`dws`、`ads`）。PostgreSQL 的 `public` 保留为默认 schema。

| schema | 内容                             | 谁建表、更新                        |
| ------ | ------------------------------ | ----------------------------- |
| `core` | Django 用户、权限、预算填报、审批等业务表       | Django migrations 和 Django 应用 |
| `ods`  | 来源数据。需根据来源分层                   | dbt 创建参考表，ingestion 装载外部来源表   |
| `dwd`  | 清洗后且粒度明确的明细事实（对ods清洗）          | dbt                           |
| `dim`  | 工厂、科目、成本中心、日期等共享分析维度           | dbt                           |
| `dws`  | 多场景复用的主题汇总（对dwd汇总，跨表join）      | dbt                           |
| `ads`  | Django 页面、BI、模拟分析可读取的结果（面向消费端） | dbt                           |


| schema    | 内容                             | 谁建表、更新                        |
| --------- | ------------------------------ | ----------------------------- |
| `django`  | Django 用户、权限、预算填报、审批等业务表       | Django migrations 和 Django 应用 |
| `ods_sap` | 来源数据。需根据来源分层                   | dbt 创建参考表，ingestion 装载外部来源表   |
| `dwd`     | 清洗后且粒度明确的明细事实（对ods清洗）          | dbt                           |
| `dim`     | 工厂、科目、成本中心、日期等共享分析维度           | dbt                           |
| `dws`     | 多场景复用的主题汇总（对dwd汇总，跨表join）      | dbt                           |
| `ads`     | Django 页面、BI、模拟分析可读取的结果（面向消费端） | dbt                           |
|           |                                |                               |




dbt 读取 `core` 的业务数据和 `ods` 的来源数据。初期先用 `ods.factory_reference`，接入 SAP 后可读取 `ods.sap_factory`。按需要做 `dwd` + `dim` → `dws` → `ads`，不必为凑层数复制数据。`dwd` 是可追溯的业务明细，`dws` 是固定粒度的共享汇总，`ads` 是面向消费场景的稳定输出。视图、物化视图、表是**存储/查询形式**，不是分层名称；物化视图需安排刷新，初期优先普通表或视图。

##### 角色与 schema 权限一览

下表对应步骤 2–4 在 `analysis` 中配置的权限。Django 执行 `migrate` 时用迁移账号，Web 和 Admin 处理请求时用运行账号。

| PostgreSQL 角色                  | 连接 `analysis` | `core`                            | `ods`、`dwd`、`dws`    | `dim`、`ads`               |
| ------------------------------ | ------------- | --------------------------------- | -------------------- | ------------------------- |
| `postgres`（管理员）                | 超级用户          | 管理全部对象                            | 管理全部对象               | 管理全部对象                    |
| `analysis_migrator`（Django 迁移） | 数据库所有者        | schema 所有者，创建并管理 Django 迁移生成的表和序列 | —                    | —                         |
| `analysis_app_user`（Django 运行） | `CONNECT`     | `USAGE`，表可读写，序列可用                 | —                    | `USAGE` + `SELECT`，只读表和视图 |
| `analysis_dbt_user`（dbt）       | `CONNECT`     | `USAGE` + `SELECT`，只读表和视图         | schema 所有者，管理自己创建的对象 | schema 所有者，管理自己创建的对象      |

- **怎么读权限**：`CONNECT` 用于连接数据库，`USAGE` 用于访问 schema 内的对象名。读取数据还需要对象上的 `SELECT`。Django 运行账号对 `core` 表有 `SELECT`、`INSERT`、`UPDATE`、`DELETE`，对序列有 `USAGE`、`SELECT`。创建表需要 schema 上的 `CREATE`，修改或删除已有表通常需要该表的所有权。
- **表中的 `—`** 表示本方案未在该 schema 上授予访问权限。数据库所有权、schema 所有权与表所有权分别计算。例如 `analysis_migrator` 拥有数据库，可以创建 schema，但不会因此成为 dbt 表的所有者。
- **`public` schema** 保留。步骤 3 从 `PUBLIC`（所有角色）收回普遍的 `CREATE` 权限。默认分工是 Django 在 `core` 建表，dbt 在数仓 schema 建表。
- **后续 ingestion** 使用独立角色，获得 `analysis` 的 `CONNECT`、`ods` 的 `USAGE` 和指定来源表的写权限。**Airflow 元数据库账号** 用于 `airflow_meta`，详见步骤 7。

以下密码均为占位符，执行时用不同强密码替换，且不提交到 Git。

**步骤 1：检查实例和已有对象。** 以下是 Shell 命令：

```bash
sudo -u postgres psql -c 'SHOW server_version;'
sudo -u postgres psql -c '\l'
sudo -u postgres psql -c '\du'
```

若 `analysis` 已存在，先核对其 owner、schema 和表，不要直接覆盖或删除。第 3 节的练习库是 `pg_learning`；以下方案假设以**全新项目库 `analysis`**开始。若现有 `analysis` 有数据，应先制定迁移方案，不能照抄建库语句。

**步骤 2：创建服务角色与业务数据库。** 在 Shell 执行 `sudo -u postgres psql` 进入 psql，在 `postgres=#` 提示符下执行：

```sql
CREATE ROLE analysis_migrator LOGIN PASSWORD 'analysis_migrator';
CREATE ROLE analysis_app_user LOGIN PASSWORD 'analysis_app_user';
CREATE ROLE analysis_dbt_user LOGIN PASSWORD 'analysis_dbt_user';

-- 建项目库，owner 指定为迁移账号：owner 自带全部库级权限和 CONNECT，不必再单独授权
-- 注意：CREATE DATABASE 不能放在事务块里，且库已存在时会报错，执行前先用 \l 核对
CREATE DATABASE analysis OWNER analysis_migrator;
-- 新库默认允许 PUBLIC 连接，先收回，避免任何角色都能连进来
REVOKE CONNECT ON DATABASE analysis FROM PUBLIC;
-- 再把连接权只发给两个业务角色；owner 的隐式连接权不受 REVOKE 影响
GRANT CONNECT ON DATABASE analysis TO analysis_app_user, analysis_dbt_user;
```

数据库 owner `analysis_migrator` 也拥有连接权。为简化初次部署，迁移账号是库 owner；日常 Web 不使用它。之后需要更严格的权限隔离时，再把库 owner 拆成不能登录的角色。

**步骤 3：切换到 `analysis` 并建立 schema。** 在同一个 psql 会话输入 `\c analysis`（这是 psql 命令，没有分号），再执行：

```sql
CREATE SCHEMA core AUTHORIZATION analysis_migrator;
CREATE SCHEMA ods AUTHORIZATION analysis_dbt_user;
CREATE SCHEMA dwd AUTHORIZATION analysis_dbt_user;
CREATE SCHEMA dim AUTHORIZATION analysis_dbt_user;
CREATE SCHEMA dws AUTHORIZATION analysis_dbt_user;
CREATE SCHEMA ads AUTHORIZATION analysis_dbt_user;

-- 收回 public schema 的建表权：所有角色都建在 public 里会让分层和授权失效
-- PostgreSQL 15+ 已默认不授予 PUBLIC；PG 14 及更早必须显式收回，重复执行无副作用
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE ON SCHEMA core TO analysis_app_user, analysis_dbt_user;
-- 语法是 GRANT 权限 ON 对象 TO 角色：这里的 TO 是关键字，不是 "T0"（字母 O，非数字零）
-- 运行账号对 dim/ads 只要 USAGE 定位对象，读表权限在步骤 4 授予，不给建表权
GRANT USAGE ON SCHEMA dim, ads TO analysis_app_user;
```

schema 所有者可以在其 schema 建表，单独的 `USAGE` 只允许定位对象。dbt owner 还需读 `core` 表；Django 运行账号不应有 `dim` 的写入/建表权限。

**步骤 4：设置已有对象与未来对象的权限。** 仍在 `analysis` 库执行。`ON ALL TABLES` 只覆盖现在已经存在的表/视图；`ALTER DEFAULT PRIVILEGES` 只覆盖指定**创建角色以后新建**的对象。一定在 `migrate` 和首次 `dbt run` 之前配置默认权限。

```sql
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA core TO analysis_app_user;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA core TO analysis_app_user;
GRANT SELECT ON ALL TABLES IN SCHEMA core TO analysis_dbt_user;
GRANT SELECT ON ALL TABLES IN SCHEMA dim, ads TO analysis_app_user;

-- 以后只要 `analysis_migrator` 在 `core` 里**新建了表**，数据库就自动把这张表的增删改查权限授给 `analysis_app_user`，不用你再手动跑 `GRANT`。
ALTER DEFAULT PRIVILEGES FOR ROLE analysis_migrator IN SCHEMA core
  GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO analysis_app_user;
-- 以后 `analysis_migrator` 在 `core` 里**新建了序列**（比如自增主键用的 sequence），数据库就自动把 `USAGE` 和 `SELECT` 权限授给 `analysis_app_user`。如果没有这个权限，应用往表里插数据时，一旦用到自增主键，就会因为无权访问序列而报错。
ALTER DEFAULT PRIVILEGES FOR ROLE analysis_migrator IN SCHEMA core
  GRANT USAGE, SELECT ON SEQUENCES TO analysis_app_user;

ALTER DEFAULT PRIVILEGES FOR ROLE analysis_migrator IN SCHEMA core
  GRANT SELECT ON TABLES TO analysis_dbt_user;
ALTER DEFAULT PRIVILEGES FOR ROLE analysis_dbt_user IN SCHEMA dim, ads
  GRANT SELECT ON TABLES TO analysis_app_user;
```

PostgreSQL 中视图也受 `ON TABLES` 的授权管理。dbt 初期用表或视图；如果将来使用 `materialized_view`，需核对其创建、刷新和查询授权，不应只假设默认授权一定覆盖所有情况。dbt 的建表角色必须固定为 `analysis_dbt_user`，否则该角色的默认权限不会生效。

**步骤 5：把 Django 从 SQLite 指向 PostgreSQL。** 以下是将来要做的**代码示例**，此文档没有修改项目代码。在 `MFOA/django` 的虚拟环境安装 PostgreSQL 驱动：

```bash
python -m pip install "psycopg[binary]"
```

在 `django/core/settings.py` 中导入 `os`，把现有 `DATABASES` 换成运行配置。运行账号只需应用密码（从进程环境读取，不写在仓库）：

```python
import os

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "analysis",
        "USER": "analysis_app_user",
        "PASSWORD": os.environ["DB_APP_PASSWORD"],
        "HOST": "localhost",
        "PORT": "5432",
		# 强制数据库连接在建立后，将搜索路径设置为 core, public
		# 这样你的代码在查表时，会优先查 core 库，再查 public 库
        "OPTIONS": {"options": "-c search_path=core,public"},
    }
}
```

为迁移单独建立 `django/core/settings_migrate.py`：

```python
import os
from .settings import *

# 迁移，表结构的变更权限要单独设置；CURD用普通权限
DATABASES["default"] = {
    **DATABASES["default"],
    "USER": "analysis_migrator",
    "PASSWORD": os.environ["DB_MIGRATOR_PASSWORD"],
}
```

这里继承的 `search_path=core,public` 会把 Django 不带 schema 前缀的表名落到 `core`。由于 `settings_migrate.py` 导入 `settings.py`，运行迁移时也要提供 `DB_APP_PASSWORD`，否则导入会因环境变量缺失失败。先在 Shell 提供两个变量，再从 `MFOA/django` 目录执行：

```bash
python manage.py makemigrations
python manage.py migrate --settings=core.settings_migrate
python manage.py check
python manage.py createsuperuser
```

`migrate` 使用迁移账号，`createsuperuser` 和 Web 使用应用账号。现有自定义用户表名是 `core_user`，因此迁移后应看到 `core.core_user`。不导入 SQLite 数据时，旧用户需要重新创建。`search_path` 只决定不带前缀的表名去哪里找，**不会授予权限**。

当 dbt 建好 `dim.factory` 后，Django 可以用一个只读 model 查询它，字段名和类型要与实际 dbt 表一致。例如放在合适的 Django app 的 `models.py` 中：

```python
from django.db import models

class FactoryReference(models.Model):
    factory_code = models.CharField(max_length=32, primary_key=True)
    factory_name = models.TextField()
    region_code = models.TextField()

    class Meta:
        managed = False
        db_table = '"dim"."factory"'
```

`managed = False` 表示 Django migrations 不创建、修改或删除这张 dbt 表；若注册进 Admin，还要禁用新增、修改和删除操作。初期在 `core` 表保存稳定工厂编码，并在表单或服务层校验，避免给可能被 dbt 重建的维度表加数据库外键。dbt 尚未运行时，访问此 model 会报“表不存在”；先建维度，再启用相关页面。

**步骤 6：验证实际连接与授权。** 在 psql 的 `analysis` 库查询：

```sql
SELECT to_regclass('core.core_user'); -- 迁移后应为 core.core_user
SELECT has_schema_privilege('analysis_app_user', 'core', 'USAGE'); -- true
SELECT has_table_privilege('analysis_app_user', 'core.core_user', 'INSERT'); -- true
SELECT has_table_privilege('analysis_dbt_user', 'core.core_user', 'SELECT'); -- true
SELECT has_schema_privilege('analysis_app_user', 'dim', 'CREATE'); -- false
SELECT has_schema_privilege('analysis_app_user', 'dim', 'USAGE'); -- true
```

第一张 `dim` 表建成后，检查应用账号对它只有 `SELECT`。也用各账号实际登录确认；权限函数不能替代连接测试。`warehouse/` 的 dbt 建模和执行步骤见 [dbt 入门指南](dbt.md)。

**步骤 7：未来接入 ingestion 与 Airflow。** `ods` 在步骤 3 已创建。接入外部来源时，为 ingestion 建专用登录角色，授予 `analysis` 的 `CONNECT`、`ods` 的 `USAGE` 和指定来源表的写权限。若来源表由其他角色创建，向 dbt 角色授予相应的 `SELECT`。源数据保留来源系统、源主键、提取时间和批次号。Airflow 的元数据库单独建，示例：

```sql
-- 在 postgres 数据库中由管理员执行；名称及密码均是示例
CREATE ROLE airflow_meta_user LOGIN PASSWORD '替换为Airflow元数据库密码';
CREATE DATABASE airflow_meta OWNER airflow_meta_user;
```

Airflow 的 `sql_alchemy_conn` 指向 `airflow_meta`。DAG 调用 ingestion/dbt 任务时，任务进程各用自己的业务账号访问 `analysis`；Airflow 元数据库账号不直接读写 `analysis`。Airflow 版本对 PostgreSQL 驱动和初始化命令有要求，安装时按选定版本官方文档配置。Odoo 数据如果在另一个数据库，普通 SQL 不能直接跨库查询，应经 ingestion/API/导出或明确配置 FDW。

#### 5.3.9 本项目的维度建模与关系建模

下面是建表前的设计方法，不代表当前项目已经实现这些表。先选一个具体业务过程（如预算填报、订单、产量），再写出**一行的粒度**、业务键、时间口径、指标单位和更新频率；粒度不清楚时，先不要建事实表。源系统的业务键应连同来源标识保存，避免 Odoo、SAP、MES 的同名编号冲突。正式落表时要根据实际业务字段和数据量补主键、外键或校验、索引与去重规则。

**维度：自然键、代理键与一致口径**

- 自然键是源系统标识，例如 `(source_system, source_factory_code)`；它用于识别和匹配来源对象，但可能改名、复用或跨系统重复。
- 代理键是数仓内部标识，例如 `factory_sk`。事实表保存与事件发生时版本相匹配的代理键；同一自然键的不同历史版本有不同代理键。
- `dim.factory` 可以保存集团统一工厂编码、名称、区域、所属组织等。统一编码与源代码的对应关系可在映射模型中维护。`dim.date` 可做日历、财年、会计期间等通用日期维度；日期维度本身通常静态维护，不需要 SCD Type 2。
- 同一个维度被多个事实表使用时，要统一键和口径。例如预算事实、订单事实、产量事实都使用相同的工厂定义；如果一个源系统暂时无法匹配，先记录“未知/待映射”维度及异常，不要静默丢行或把它误归入某个工厂。

**缓慢变化维度（SCD）**

| 类型     | 更新方式        | 本项目示例                    | 适用情况             |
| ------ | ----------- | ------------------------ | ---------------- |
| Type 1 | 覆盖旧值        | 修正工厂名称拼写、错误电话            | 不需要追溯旧属性，且是数据纠错  |
| Type 2 | 关闭旧版本、插入新版本 | 工厂从区域 A 调整到区域 B；成本中心归属变化 | 需要按事件当时的组织归属复算历史 |
| Type 0 | 保留原值        | 工厂首次投产日期                 | 属性不应被常规更新        |

Type 2 历史模型 `dim.factory_history` 至少要有：`factory_sk`（版本代理键）、统一工厂业务键、`valid_from`、`valid_to`、`is_current`，以及需要追溯的属性。建议时间区间采用 **`[valid_from, valid_to)`**，即起点包含、终点不包含；当前版本的 `valid_to` 可为 `NULL`，查询时视作无穷远。对同一业务键，只允许一个当前版本，历史区间不能重叠；可用部分唯一索引约束当前版本，并在 dbt 测试中验证时间重叠。

以下是说明关键约束的概念 SQL；实际历史模型应由 dbt 维护。它与前文当前清单 `dim.factory` 分开命名；不要将示例直接执行到正式库：

```sql
CREATE TABLE dim.factory_history (
    factory_sk bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    factory_code text NOT NULL,
    factory_name text NOT NULL,
    region_code text NOT NULL,
    valid_from timestamptz NOT NULL,
    valid_to timestamptz,
    is_current boolean NOT NULL,
    CHECK (valid_to IS NULL OR valid_to > valid_from),
    CHECK (is_current = (valid_to IS NULL)),
    UNIQUE (factory_code, valid_from)
);
CREATE UNIQUE INDEX uq_factory_history_current
    ON dim.factory_history (factory_code) WHERE is_current;
```

这两个唯一约束仍**不能阻止两个非当前版本的时间区间重叠**；dbt 测试或数据质量检查必须验证。需要数据库强制保证不重叠时，再评估 `tstzrange` 排他约束及其扩展依赖。历史版本更新应在同一事务中完成：关闭旧版本、插入新版本、校验同一业务键只剩一个当前版本。

例如工厂于 2026-07-01 改属区域：旧版本截至该日零时，新版本从该日零时生效。2026-06 的订单应关联旧 `factory_sk`，2026-08 的订单关联新 `factory_sk`。按事件时间而非导入时间匹配；迟到的源记录或事后更正可能要求重算受影响的事实与汇总。还要事先决定报表看“当时组织”还是“当前组织”：前者用历史版本，后者需另外映射到当前维度，二者结果可能不同。

**事实表：先定粒度，再选类型**

| 类型     | 一行的粒度               | 本项目可能的用途                                          | 更新特点                |
| ------ | ------------------- | ------------------------------------------------- | ------------------- |
| 事务事实   | 一笔订单行、一次产量记录、一次预算调整 | `dwd.fact_order_line`、`dwd.fact_production_event` | 以新增为主；源数据更正需有回补规则   |
| 周期快照事实 | 每工厂每月的库存、产能、预算余额    | `dws.fact_factory_month_snapshot`                 | 每个周期生成或重算一行         |
| 累积快照事实 | 一张订单从创建到交付的全流程      | `dwd.fact_order_lifecycle`                        | 同一行随里程碑推进而更新，含多个日期键 |
| 无度量事实  | 某生产计划覆盖某产品与工厂       | `dwd.fact_plan_coverage`                          | 记录“发生或存在”，可用行数统计    |

金额、数量通常可在相同单位与口径下求和；库存余额等**半可加**指标可跨工厂汇总，但不能把不同日期余额简单相加；比率、完成率等**不可加**指标应保留分子与分母，在目标粒度重新计算。预算与实际比较前，先统一币种、单位、科目、工厂、期间和版本。事实表可以保留订单号等**退化维度**，用于追溯单据，但不必为只有编号、没有其他属性的对象单建维度表。

**角色扮演维度（role-playing dimension）**：同一张维度表可在一个事实中承担多个角色。例如 `dim.date` 同时被 `order_date_key`、`planned_delivery_date_key`、`actual_delivery_date_key` 引用；`dim.factory` 可分别表示生产工厂与销售归属工厂。物理维度只维护一份，列名和查询别名明确角色；不要因角色不同复制三张几乎相同的日期表。若一笔事实对应多个工厂/成本中心，先判断是否有可定义的分摊比例；需要多对多时用**桥接表**保存关系及权重，并校验同一事实的权重合计，避免 JOIN 后金额重复计算。

**关系结构：tree、DAG 与一般图**

| 结构         | 规则                   | 本项目示例                             | 建模建议                                  |
| ---------- | -------------------- | --------------------------------- | ------------------------------------- |
| Tree（树）    | 每个节点在同一版本中最多一个父节点，无环 | 组织层级、财务科目、成本中心层级                  | 业务侧可用 Django/treebeard；分析侧保存层级版本或派生路径 |
| DAG（有向无环图） | 一个节点可有多个上游节点，但不能成环   | 多来源指标依赖、产品/组件多级用量关系（若允许同一组件被多处引用） | 节点表 + 带关系类型的边表；写入时检测环                 |
| 一般图        | 可多对多，可能有环            | 工厂间物料流转或系统动力学的反馈回路                | 明确边的方向、类型、有效期；不要强行当作树                 |

组织树例如“集团 → 区域 → 工厂 → 部门”，适合单父节点的邻接表 `parent_id`；频繁查全部后代时可用递归 CTE、物化路径或闭包表。组织改组后要区分**当前树**与**历史树**：`core` 的树供当前业务操作和 DataScope 使用，分析历史归属由 `dim` 的生效版本或带有效期的层级关系提供，避免用现任上级改写过去报表。

BOM 或指标依赖若允许一个组件/指标被多个父节点引用，用 `node` + `edge(parent_id, child_id, relation_type, valid_from, valid_to)` 表达；一个父子关系可能还有用量、权重或版本。导入时检查自环和环，并记录关系生效期。系统动力学里的因果反馈可以有环，因此属于一般有向图；它是未来模拟模型中的关系，不应因为“DAG”一词而禁止合理的反馈回路。DAG 适合表达计算依赖与执行顺序，系统动力学的反馈模型是否允许环由模型语义决定。

关系表落地时至少约束：`parent_id <> child_id`；同一版本/有效期内避免重复边；父子节点必须存在；新增边前检查是否已存在从子节点回到父节点的路径。`CHECK (parent_id <> child_id)` 只能防自环，**不能防多步成环**，DAG 的无环性需要在写入事务或专门的校验流程中检查。树还要在同一版本内限制每个子节点最多一个父节点；若允许多父节点，它就不是树。

**落地顺序**：先挑一个主题（例如工厂月度预算与实际），列出事实粒度和 2–3 个共享维度；实现自然键映射与 Type 1，只有确实需要历史归属的属性再做 Type 2；随后建立事实、汇总与 ADS 输出。树/DAG 关系按真实业务规则选择，不需要为每张维度表都建层级表。

#### 5.3.10 常见误区

- **用 `postgres` 跑应用**：等于把超级用户交给应用，出问题就是全库级。
- **只 `GRANT` 表权限**：忘了数据库 `CONNECT` 或模式 `USAGE`，仍然连不上、看不到表。
- **以为角色属于某个数据库**：角色是集群级的，权限授予才是按库、按模式生效的。
- **以为密码对了就能登录**：`pg_hba.conf` 决定认证方式，`peer`/`trust` 下密码不起作用。
- **`DROP ROLE` 直接删**：先 `REASSIGN OWNED` / `DROP OWNED`，否则会一直报“role cannot be dropped”。
- **把 `CREATEROLE` 当成小权限**：它能创建角色、管理成员关系，接近管理权限，要严格控制。

### 5.4 模式和常见对象

**模式（Schema）**是数据库内部的命名空间，类似文件夹。`public` 是默认模式；表的完整名称通常写成 `public.orders`，不同模式可以有同名表。

数据库内常见的对象，以及初学阶段要不要管：

| 对象           | 一句话说明                              | 初学阶段                                                                               |
| ------------ | ---------------------------------- | ---------------------------------------------------------------------------------- |
| 表 Tables     | 真正保存业务行数据                          | 最常用：建表、导入 CSV、查询、授权                                                                |
| 视图 Views     | 只保存查询定义，不单独保存结果                    | 封装经常使用的查询                                                                          |
| 物化视图         | 保存查询结果，查询更快                        | 需要手动或定时 `REFRESH MATERIALIZED VIEW`                                                |
| 序列 Sequences | 生成递增编号，`serial`/`identity` 列依赖它    | 删除或迁移表时注意依赖关系                                                                      |
| 函数/过程        | 把计算或一组数据库操作放到服务器端                  | 先会调用函数和查看定义                                                                        |
| 索引 Indexes   | 加速 `WHERE`、`JOIN`、`ORDER BY`       | 占空间、拖慢写入；只为常用查询建，并用执行计划验证效果                                                        |
| 数据类型         | 决定列能存什么、如何比较                       | 常用的有 `integer`、`numeric`、`text`、`date`、`timestamp`、`boolean`、`jsonb`；金额用 `numeric` |
| 外部表          | 通过 Foreign Data Wrapper 映射外部数据库或文件 | 没有外部数据需求可以忽略                                                                       |
| 聚合函数         | `COUNT`、`SUM`、`AVG`、`MIN`、`MAX`    | 常与 `GROUP BY`、`HAVING` 一起用                                                         |
| 事件触发器        | 监听数据库级 DDL 事件，用于审计或治理              | 高级功能，了解即可                                                                          |

### 5.5 操作前先确认自己在哪一层

1. 先看自己选中的是**实例、数据库、模式还是表**，同名菜单在不同层级作用不同。
2. 创建表前确认目标模式；查询时可写全名 `模式.表`，避免误访问同名对象。
3. 看到对象但打不开，优先检查当前角色的 `CONNECT`、模式 `USAGE` 和表权限；不要直接修改 PostgreSQL 数据目录文件。

## 6. 用 GUI 连接：DBeaver

### 6.1 新建连接

新建 **PostgreSQL** 连接，在 **Main** 页填写：

| 字段 | 值 |
|---|---|
| Host | `localhost` |
| Port | `5432` |
| Database | `pg_learning`（练习连接） |
| Username | `muqing` |
| Password | 创建角色时设置的密码；不要写入文档或版本库 |

点击 **Test Connection**。URL 模式应为：

```text
jdbc:postgresql://localhost:5432/pg_learning
```

### 6.2 密码错误的排查顺序

现象 `FATAL: password authentication failed for user "muqing"` 表示服务器已收到连接请求，但密码校验失败。它不是数据库不存在、端口未监听或 PostgreSQL 服务未启动。

按这个顺序处理：

1. 先用第 4 节的命令行确认账号密码本身能用。
2. 回到 DBeaver 重新输入密码并保存。
3. 在 DBeaver 的密码保存/凭据管理处清除该连接的旧密码，再测试。
4. 确认没有选错连接配置（同名连接可能有多份）。

### 6.3 DBeaver 和 pgAdmin 用哪个

| 维度 | DBeaver | pgAdmin 4 |
|---|---|---|
| 定位 | 通用多数据库客户端 | PostgreSQL 官方专用管理工具 |
| 日常写 SQL、看数据 | 更顺手 | 够用，界面偏重 |
| 执行计划 | 有，可视化一般 | Explain 图形化更细 |
| 会话/锁/参数 | 需要自己查 `pg_stat_activity` | Dashboard 直接看 Sessions、Locks |
| 备份/恢复 | 调用 `pg_dump`，略绕 | 图形化 backup/restore、schema diff |
| ER 图、数据导入导出 | 强 | 一般 |

建议：**日常用 DBeaver**（学习 SQL、建表、导 CSV、连 Django 项目），**pgAdmin 留给专项运维**（看会话和锁、改参数、备份恢复、看图形执行计划）。两者底层是同一条 PostgreSQL 连接，学到的 SQL 和权限模型通用。

## 7. pgAdmin 左侧树形结构怎么读

`postgres localhost:5432` 是一个 **PostgreSQL 实例（cluster）连接**，不是某一个数据库。连接下面常见的几组节点：

```text
实例 postgres@localhost:5432
├─ Databases（数据库）
│  └─ analysis（一个数据库）
│     ├─ Schemas（模式）
│     │  ├─ core（Django 业务表）
│     │  ├─ ods（参考数据和外部来源原始数据）
│     │  ├─ dwd / dim / dws / ads（dbt 数仓分层）
│     │  └─ public（默认模式，本项目不放业务表）
│     │     ├─ Tables（表；其他 schema 下也有同类节点）
│     │     ├─ Foreign Tables（外部表）
│     │     ├─ Views / Materialized Views（视图 / 物化视图）
│     │     ├─ Indexes（索引）
│     │     ├─ Data Types（数据类型）
│     │     ├─ Sequences（序列）
│     │     ├─ Functions / Procedures（函数 / 过程）
│     │     ├─ Aggregate Functions（聚合函数）
│     │     └─ Event Triggers（事件触发器）
│     ├─ Extensions（扩展）
│     ├─ Storage（存储/表空间）
│     └─ System Info（数据库级系统信息）
├─ Roles（角色/用户，集群级）
├─ Administer（管理）
│  ├─ Jobs（定时或后台任务，是否出现取决于工具/插件）
│  ├─ Session Manager（当前连接和会话）
│  └─ Lock Manager（锁和阻塞关系）
└─ System Info（实例级信息）
   ├─ Access Methods（表/索引访问方法）
   ├─ Encodings（字符编码）
   ├─ Collations（排序规则）
   ├─ Languages（可用于函数的语言）
   └─ Available Extensions（可安装扩展列表）
```

各节点什么时候用：

| 节点 | 用途 / 什么时候点它 |
|---|---|
| Schemas | 最常展开的节点。本项目的 Django 表在 `core → Tables`，数仓表分别在 `ods/dwd/dim/dws/ads → Tables` |
| Extensions | 为数据库增加能力，例如 `uuid-ossp`、`pgcrypto`、PostGIS。扩展是“安装到某个数据库”，不是整个实例 |
| 外部数据/发布订阅等高级对象 | 分别用于访问外部数据源、逻辑复制；没有明确需求时不用展开或修改 |
| Session Manager | 查看谁连着数据库、正在执行什么 SQL。慢查询或连接数异常时使用，可结合 `pg_stat_activity` 排查 |
| Lock Manager | 查看事务锁和阻塞。出现“SQL 一直不返回”时重点看这里；不要在不了解事务的情况下随意终止会话 |
| Access Methods、Encodings、Collations、Languages | 主要是实例/系统信息，日常建表和查询通常不用改；编码和排序规则在建库、中文排序或迁移出现异常时才检查 |
| Available Extensions | 服务器**可提供**的扩展，不等于已启用；启用通常要在目标数据库执行 `CREATE EXTENSION 扩展名;` |
| Storage | 表空间及其存储位置。只有需要特定磁盘或性能隔离时才配置，不要手工移动数据目录 |
| System Info | 当前数据库的编码、排序规则、连接信息等参数，遇到中文显示、排序或迁移问题再检查 |
| Roles | 集群级身份，包括登录用户和用户组。角色可以拥有数据库、模式、表，也可以通过 `GRANT`/`REVOKE` 管理权限；`postgres`、`muqing` 都在这里管理 |

	 ## 8. 日常操作

DBeaver：

- 右键连接 → **SQL Editor** → **New SQL Script**，`Ctrl+Enter` 执行当前语句。
- 本项目的 Django 表导航路径是 `analysis → Schemas → core → Tables`；数仓表按层进入 `ods`、`dwd`、`dim`、`dws`、`ads`。

psql 元命令（在 `postgres=#` 或 `analysis=#` 下输入，不需要分号）：

| 元命令 | 作用 |
|---|---|
| `\l` | 列出数据库 |
| `\c analysis` | 切换数据库 |
| `\dt` | 列出当前模式的表 |
| `\d 表名` | 查看表结构 |
| `\du` | 列出角色 |
| `\q` | 退出 psql |

## 9. 常用 PostgreSQL 类型与 Django ORM 字段

Django 模型字段由 ORM 映射到数据库列类型；下表以 PostgreSQL 为后端。具体 SQL 类型可能随 Django 版本、字段参数和迁移方式略有差异，`NULL`、默认值、索引等属于列约束/属性，不是数据类型本身。

| 用途 | PostgreSQL 类型 | Django 字段 | Python 值类型 | 说明 |
|---|---|---|---|---|
| 短文本、编号 | `varchar(n)` | `models.CharField(max_length=n)` | `str` | Django 要求 `max_length`；订单号、名称适用 |
| 长文本 | `text` | `models.TextField()` | `str` | 描述、备注；PostgreSQL 的 `varchar` 与 `text` 性能通常无显著差别 |
| 小整数 | `smallint` | `models.SmallIntegerField()` | `int` | 范围较小的计数或状态码 |
| 整数 | `integer` | `models.IntegerField()` | `int` | 常用数量、普通编号 |
| 大整数 | `bigint` | `models.BigIntegerField()` | `int` | 超出 `integer` 范围时使用 |
| 精确小数 | `numeric(p, s)` | `models.DecimalField(max_digits=p, decimal_places=s)` | `Decimal` | 金额、单价、精确测量值；不要用浮点字段表示金额 |
| 近似小数 | `double precision` | `models.FloatField()` | `float` | 科学计算、可容忍近似误差的数据 |
| 布尔值 | `boolean` | `models.BooleanField()` | `bool` | 是/否；可用 `default=False` 设默认值 |
| 日期 | `date` | `models.DateField()` | `datetime.date` | 不包含时刻 |
| 时间 | `time` | `models.TimeField()` | `datetime.time` | 不包含日期 |
| 时间戳 | `timestamp with time zone`（`timestamptz`） | `models.DateTimeField()` | `datetime.datetime` | `USE_TZ=True` 时 Django 通常使用带时区语义的 UTC 时间处理 |
| UUID | `uuid` | `models.UUIDField()` | `uuid.UUID` | 常用于分布式生成的标识；通常设 `default=uuid.uuid4` |
| JSON | `jsonb` | `models.JSONField()` | 通常为 `dict`、`list` 等 | PostgreSQL 后端通常映射到 `jsonb`，可索引查询；字段结构仍需应用层校验 |
| 二进制 | `bytea` | `models.BinaryField()` | `bytes` | 小型二进制值；大文件通常存文件系统/对象存储，数据库只存路径或键 |
| 自动递增主键 | `integer` / `bigint` + identity | `models.AutoField()` / `models.BigAutoField()` | `int` | 新项目通常使用 `BigAutoField`；Django 的默认主键策略可配置 |
| 外键关系 | 目标主键对应的整数或 UUID 类型 | `models.ForeignKey()` | 关联的模型实例或主键值 | 外键字段名通常在数据库列名后带 `_id`，并建立参照约束 |

补充注意：

- `DateTimeField` 是否按时区处理受 `USE_TZ` 等 Django 设置影响；不要把无时区本地时间与 UTC 时间混用。
- `models.FileField()` / `ImageField()` 通常在数据库中保存文件名或存储键，不会把文件内容直接作为 `bytea` 保存。
- PostgreSQL 的 `text[]` 数组没有 Django 通用数组字段；使用 PostgreSQL 后端时可选 `django.contrib.postgres.fields.ArrayField`，但会增加后端依赖。
- PostgreSQL 原生 `enum`、`serial` 等也不总是一一对应 Django 的专用字段。简单有限选项可用 `choices`，但它主要是模型/表单层校验，不等价于数据库原生枚举约束；自增主键优先使用 Django 的 `AutoField` / `BigAutoField`。
- `null=True` 控制数据库是否允许 `NULL`，`blank=True` 控制表单验证是否允许空值；二者语义不同。字符字段一般用空字符串表示空值，而不是轻易设置 `null=True`。

示例：

```python
from decimal import Decimal
import uuid

from django.db import models


class Product(models.Model):
    code = models.CharField(max_length=40, unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    stock = models.IntegerField(default=0)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    is_active = models.BooleanField(default=True)
    external_id = models.UUIDField(default=uuid.uuid4, unique=True)
    attributes = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
```

`DecimalField` 实例的 Python 值应使用 `Decimal`（例如 `Decimal("12.50")`），不要从二进制浮点数构造金额。

## 10. 远程连接（仅在确有需要时）

本机 DBeaver 连接不需要改下面配置。允许局域网访问前，应限制来源网段，不要直接开放给 `0.0.0.0/0`。

配置目录通常为 `/etc/postgresql/<版本>/main/`：

1. `postgresql.conf`：设置 `listen_addresses = 'localhost,局域网IP'`（或按需设置）。
2. `pg_hba.conf`：为明确网段添加类似 `host analysis muqing 192.168.1.0/24 scram-sha-256` 的规则。
3. 重启并检查：

```bash
# 重启服务让配置生效
sudo systemctl restart postgresql
# 确认 5432 端口在监听；rg 是 ripgrep，没装就换成 grep
sudo ss -ltnp | rg ':5432'
```

开放远程访问前还应配置防火墙、备份策略和强密码。

## 11. 本次问题结论

本机练习连接与项目运行账号要分开管理。DBeaver 连接失败时，先用 `psql -W` 验证主机、端口、数据库名、用户名和密码，再核对 DBeaver 已保存的连接配置；不要把真实密码留在文档中。项目正式连接和权限设计见 5.3.8。
