## 需求名称
单体工厂'ABC' 降低全面预算的工作量50%

## 目标用户与权限设计


## 技术选型
| 技术选型                            | 主要职责                                                               |
|-------------------------------------|------------------------------------------------------------------------|
| Python                              | 整个平台的主要开发语言                                                 |
| Django                              | 后端框架，负责业务逻辑、权限、数据管理                                 |
| Django Admin                        | 后台数据管理、基础配置                                                 |
| Unfold                              | Django Admin UI 美化                                                   |
| Django Templates                    | 页面渲染                                                               |
| HTMX                                | 局部刷新、异步交互、动态表单                                           |
| django-treebeard                    | 组织架构、财务科目、成本中心等树形结构                                 |
| Django Auth / Groups / Permissions/ | 用户、角色、权限管理                                                   |
| 自建 DataScope                      | 集团、区域、工厂、部门的数据访问控制                                   |
| Service Layer                       | 业务编排、指标计算（是否可以转移到yaml配置，然后解析消费？）、查询逻辑 |
| Django Forms                        | 数据录入、表单验证                                                     |
| django-import-export                | 标准化 Excel/CSV 数据导入导出                                          |
| openpyxl                            | Excel 模板生成、格式、公式、数据验证                                   |
| pandas                              | 数据清洗、转换、批量计算、分析                                         |
| PostgreSQL                          | 业务数据、集成数据、分析数据存储                                       |
| SQLAlchemy / Python 数据库连接工具  | 独立 ETL 程序访问数据库                                                |
| Python OData / REST API 客户端      | 从 SAP、MES、OA 提取数据                                               |
| Celery                              | 异步执行 Excel 导入、ETL、模拟计算                                     |
| Redis                               | Celery Broker、缓存                                                    |
| Apache Superset/Power BI            | 重复分析工作交给平台，个人只保留不重复的                               |
| BPTK-Py                             | 系统动力学、情景模拟、经营策略分析                                     |
| Git                                 | 代码版本管理                                                           |
| pytest                              | 自动化测试                                                             |
| mypy                                | Python 静态类型检查                                                    |
| logging                             | 操作日志、异常日志、ETL 日志                                           |
| Gunicorn + Nginx + Docker           | 部署                                                                   |
| django-simple-history               | 变更留痕、版本追踪                                                     |
| django-fsm 或 viewflow              | 预算提交/审核/驳回/锁定状态流转                                        |
| JSONField + 配置化字段定义          | 应对多变的采集场景，避免频繁改表）（自定义配置表或JSON Schema）        |
