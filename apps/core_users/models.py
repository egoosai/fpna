from django.db import models
from django.contrib.auth.models import AbstractUser
# Create your models here.

# STEP 02.04 define a custom user model
# TODO 91 create a custom user model
class User(AbstractUser):
  # 扩展你业务需要的字段
  phone = models.CharField(
      max_length=20, blank=True, null=True, verbose_name="手机号"
  )
  employee_id = models.CharField(
      max_length=50, blank=True, null=True, unique=True, verbose_name="工号"
  )

  # 如果想直接关联前面拆出来的组织架构部门（假设在 core_org 中）
  # department = models.ForeignKey('core_org.Department', on_delete=models.SET_NULL, null=True, blank=True, verbose_name="所属部门")

  class Meta:
    verbose_name = "用户"
    verbose_name_plural = verbose_name

  def __str__(self):
    return self.username