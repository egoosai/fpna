
# STEP pg02.03 为迁移单独创建migrator用户
import os
from .settings import *
# 目的是为了给django建立两个数据库连接，一个用于迁移，一个用于CURD
# 迁移，表结构的变更权限要单独设置；CURD用普通权限
DATABASES["default"] = {
    **DATABASES["default"],
    "USER": "fpna_migrator",
    "PASSWORD": os.environ["DB_MIGRATOR_PASSWORD"],
}