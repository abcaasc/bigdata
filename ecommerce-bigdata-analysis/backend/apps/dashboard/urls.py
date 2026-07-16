# -*- coding: utf-8 -*-
"""
Dashboard模块URL路由
"""

from django.urls import path
from . import views
from . import dashboard_api

urlpatterns = [
    # 原有动态大屏接口
    path('config/<int:dataset_id>/', views.dashboard_config, name='dashboard-config'),
    path('chart-data/<int:dataset_id>/<str:chart_id>/', views.chart_data, name='chart-data'),

    # 专业化大屏接口（分业务域）
    path('api/platform-overview/', dashboard_api.platform_overview, name='platform-overview'),
    path('api/order-analysis/', dashboard_api.order_analysis, name='order-analysis'),
    path('api/gmv-analysis/', dashboard_api.gmv_analysis, name='gmv-analysis'),
    path('api/user-consumption/', dashboard_api.user_consumption, name='user-consumption'),
    path('api/professional-report/', dashboard_api.professional_report, name='professional-report'),
]
