# STEP 03.01 变更admin.site,使用自定义的ProjectAdminSite(AdminSite类并没有变化,变的只是AdminSite的实例)
from django.contrib.admin import AdminSite
from django.contrib.admin.apps import AdminConfig

class ProjectAdminSite(AdminSite):
    site_header = "Project Admin"
    site_title = "Project Admin Area"
    index_title = "Welcome to the Project Admin Area"

class ProjectAdminConfig(AdminConfig):
    default_site = "core.admin_site.ProjectAdminSite"