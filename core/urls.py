"""
URL configuration for core project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from apps.bookstore.admin import bookstore_admin_site
from apps.blog.admin import blog_site

urlpatterns = [
    path('admin/', admin.site.urls),# STEP 03.03 此时默认的admin已经不再使用，替换为自定义的admin
    path('bookstore_admin/', bookstore_admin_site.urls),# STEP 04.06 URLCONF
    path('blog_admin/', blog_site.urls),# STEP 04.06 URLCONF
]
