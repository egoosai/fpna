from django.contrib import admin
from apps.blog import models
# Register your models here.
# STEP 04.04 创建一个自定义的 Admin 站点
class BlogAdminArea(admin.AdminSite):
    site_header = 'Blog Admin'

blog_site = BlogAdminArea(name='blog_admin')# 实例化BookstoreAdminSite类
# STEP 04.07 注册模型
admin.site.register(models.Post)
blog_site.register(models.Post)