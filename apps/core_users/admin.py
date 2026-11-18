from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

# Register your models here.

# STEP 02.06 在 Admin 中注册自定义的 User 模型,并自定义字段
@admin.register(User)
class CustomUserAdmin(UserAdmin):
  # 在后台列表页展示的字段
  list_display = ('username', 'email', 'employee_id', 'phone', 'is_staff')

  # 添加用户页面使用 add_fieldsets，而不是 fieldsets
  add_fieldsets = UserAdmin.add_fieldsets + (
      ("制造业业务扩展信息", {"fields": ("phone", "employee_id")}),
  )

  # 在后台编辑页增加我们自定义的字段分组
  fieldsets = UserAdmin.fieldsets + (
      ("制造业业务扩展信息", {"fields": ("phone", "employee_id")}),
  )
