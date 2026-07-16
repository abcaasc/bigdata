# -*- coding: utf-8 -*-
"""
用户模块URL路由。
使用DefaultRouter自动生成标准RESTful路由。
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

# 创建路由器并注册视图集
router = DefaultRouter()
router.register(r'users', views.UserViewSet, basename='user')

urlpatterns = [
    # 用户注册和登录接口（不需要认证）
    path('register/', views.UserRegisterView.as_view(), name='user_register'),
    path('login/', views.UserLoginView.as_view(), name='user_login'),
    # 包含router生成的标准CRUD路由
    path('', include(router.urls)),
]
