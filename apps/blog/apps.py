from django.apps import AppConfig


# STEP 04.02 define Python 模块路径
class BlogConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.blog' 
