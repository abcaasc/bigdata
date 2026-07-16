# -*- coding: utf-8 -*-
"""
分析模块URL路由。
使用DefaultRouter自动注册所有分析相关的视图集路由。
"""

from django.urls import include, path
from rest_framework.routers import DefaultRouter
from . import views

# 创建路由器并注册所有分析视图集
router = DefaultRouter()
router.register(r'daily-behavior-stats', views.DailyBehaviorStatsViewSet, basename='daily-behavior-stats')
router.register(r'user-portraits', views.UserPortraitViewSet, basename='user-portrait')
router.register(r'product-hotness', views.ProductHotnessViewSet, basename='product-hotness')
router.register(r'funnel-analysis', views.FunnelAnalysisViewSet, basename='funnel-analysis')
router.register(r'user-retention', views.UserRetentionViewSet, basename='user-retention')

urlpatterns = [
    path('', include(router.urls)),
]
