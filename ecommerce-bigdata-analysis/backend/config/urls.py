# -*- coding: utf-8 -*-
"""
根URL配置文件。
将请求路由到Django管理后台、API接口和JWT认证端点。
"""

from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView,
)

urlpatterns = [
    # Django管理后台
    path('admin/', admin.site.urls),

    # API接口（用户、分析、大屏等）
    path('api/', include('apps.api.urls')),

    # 文件导入与数据集管理
    path('api/', include('apps.import.urls')),

    # 智能分析
    path('api/', include('apps.insights.urls')),

    # 动态大屏
    path('api/dashboard/', include('apps.dashboard.urls')),

    # 导出
    path('api/', include('apps.export.urls')),

    # JWT认证接口
    path('auth/login/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/verify/', TokenVerifyView.as_view(), name='token_verify'),
]
