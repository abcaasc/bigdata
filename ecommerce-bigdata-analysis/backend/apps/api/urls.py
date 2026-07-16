# -*- coding: utf-8 -*-
"""
API模块URL路由。
聚合用户、分析、大屏等所有API路由，作为根URL配置的/api/入口。
"""

from django.urls import path, include

urlpatterns = [
    # 用户模块路由
    path('', include('apps.users.urls')),

    # 分析模块路由
    path('', include('apps.analysis.urls')),

    # 推荐系统路由
    path('', include('apps.recommend.urls')),

    # 大屏API接口已在 config/urls.py 中注册
]
