from django.contrib import admin
from apps.blog import models
# Register your models here.
# STEP 94.04 创建一个自定义的 Admin 站点 Post 模型同时出现在两个后台站点中。,
class BlogAdminArea(admin.AdminSite):
    site_header = 'Blog Admin'

blog_site = BlogAdminArea(name='blog_admin')# 实例化BookstoreAdminSite类
# 注册后实例化一个ModelAdmin类
admin.site.register(models.Post) # admin.site.register([model.post, model.author])可以注册多个模型到一个站点
blog_site.register(models.Post)