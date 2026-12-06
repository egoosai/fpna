from django.contrib import admin
from django.contrib.admin.sites import AdminSite
# Register your models here.

# STEP 94.04 创建一个自定义的 Admin 站点
class BookstoreAdminSite(AdminSite):
    site_header = 'The Bookstore Admin'
    site_title = 'Bookstore Admin Portal'
    index_title = 'The Bookstore'
# name是命名空间，可以反向解析后台url，如reverse('blogadmin:index')
bookstore_admin_site = BookstoreAdminSite(name='bookstore_admin') # 实例化BookstoreAdminSite类

