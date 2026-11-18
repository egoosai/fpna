# django==5.2.1
# django-import-export
# openpyxl
# pandas
# django-unfold
# bptk_py
# celery
# Redis

unfold + service层（编排，指标，查询） +django-treebeard + view + HTMLX + powerbi + celery + redis + bptk + django-import-export + openpyxl + pandas


models 放单模型逻辑，只依赖自身模型的业务逻辑
- 字段级校验、clean()、save() 里的自身一致性维护
- 该模型自己的派生属性（@property）、状态判断（is_overdue()）
- 该模型自身的查询便捷方法（Model.objects 之外的 classmethod / QuerySet 方法，如 Book.objects.published()）

services/
  order.py        # 编排：事务、多步流程
  metrics.py      # 纯计算：良率、工时，业务领域逻辑
  selectors.py    # 复杂查询：跨表聚合、报表数据源

service 层返回纯数据（dict/list），不返回 QuerySet 或模板上下文。这样 View 渲染模板、HTMX 返回片段、将来 API 返回 JSON，都调同一个 service。
View 保持薄：参数解析 → 调 service/selector → 渲染。不要在处理函数里写业务。这样加 HTMX 时只改模板和少量视图分支。


my_project/
│
├── manage.py
├── my_project/                 # Django 项目的主配置目录
│   ├── __init__.py
│   ├── settings.py             # 全局配置文件
│   ├── urls.py                 # 全局路由分发
│   └── wsgi.py / asgi.py
│
├── apps/                       # 【核心】统一存放所有 App 的文件夹
│   ├── __init__.py
│   │
│   ├── core_users/            # 1. 用户与权限体系域（用户、角色、权限）
│   │   ├── models.py
│   │   └── admin.py
│   ├── core_common/            # 1. 通用基类域（时间戳、逻辑删除、全局常量）
│   │   ├── models.py
│   │   └── admin.py
│   │
│   ├── core_org/               # 2. 组织架构域（公司、部门、成本中心）
│   │   ├── models/             # 若模型较多，内部也可采用 models/ 文件夹拆分
│   │   │   ├── __init__.py
│   │   │   ├── company.py
│   │   │   └── department.py
│   │   └── admin.py
│   │
│   ├── core_subject/           # 3. 财务主数据域（预算科目、费用大类）
│   │   ├── models.py
│   │   └── admin.py
│   │
│   └── budget/                 # 4. 具体业务 App（你的制造业预算收集与导入模块）
│       ├── models.py           # 依赖 core_org 和 core_subject
│       ├── services.py         # 存放 Excel 导入、校验等业务逻辑
│       └── admin.py
│
└── requirements.txt            # 依赖包管理
