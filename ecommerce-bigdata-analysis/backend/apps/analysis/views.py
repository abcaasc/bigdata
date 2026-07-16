# -*- coding: utf-8 -*-
"""
分析模块视图。
提供每日行为统计、用户画像、商品热度、漏斗分析、用户留存等分析数据的查询接口。
所有视图集均支持分页、搜索、排序和查询参数过滤。
"""

from django_filters import rest_framework as filters
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.filters import SearchFilter, OrderingFilter

from .models import (
    DailyBehaviorStats,
    UserPortrait,
    ProductHotness,
    FunnelAnalysis,
    UserRetention,
)
from .serializers import (
    DailyBehaviorStatsSerializer,
    UserPortraitSerializer,
    ProductHotnessSerializer,
    FunnelAnalysisSerializer,
    UserRetentionSerializer,
)


# --------------------------------------------------
# 自定义过滤器
# --------------------------------------------------

class DailyBehaviorStatsFilter(filters.FilterSet):
    """每日行为统计过滤器：支持日期范围和行为类型筛选"""
    date_from = filters.DateFilter(field_name='date', lookup_expr='gte', label='开始日期')
    date_to = filters.DateFilter(field_name='date', lookup_expr='lte', label='结束日期')
    behavior_type = filters.CharFilter(field_name='behavior_type', lookup_expr='exact', label='行为类型')

    class Meta:
        model = DailyBehaviorStats
        fields = ['date_from', 'date_to', 'behavior_type']


class UserPortraitFilter(filters.FilterSet):
    """用户画像过滤器：支持标签筛选"""
    tag = filters.CharFilter(field_name='tag', lookup_expr='icontains', label='标签')

    class Meta:
        model = UserPortrait
        fields = ['tag']


class ProductHotnessFilter(filters.FilterSet):
    """商品热度过滤器：支持时间段和品类筛选"""
    date_from = filters.DateFilter(field_name='stat_date', lookup_expr='gte', label='开始日期')
    date_to = filters.DateFilter(field_name='stat_date', lookup_expr='lte', label='结束日期')
    category = filters.CharFilter(field_name='category', lookup_expr='icontains', label='商品品类')
    period = filters.CharFilter(field_name='period', lookup_expr='exact', label='统计时段')

    class Meta:
        model = ProductHotness
        fields = ['date_from', 'date_to', 'category', 'period']


class FunnelAnalysisFilter(filters.FilterSet):
    """漏斗分析过滤器：支持品类筛选"""
    category = filters.CharFilter(field_name='category', lookup_expr='icontains', label='商品品类')
    date_from = filters.DateFilter(field_name='stat_date', lookup_expr='gte', label='开始日期')
    date_to = filters.DateFilter(field_name='stat_date', lookup_expr='lte', label='结束日期')

    class Meta:
        model = FunnelAnalysis
        fields = ['category', 'date_from', 'date_to']


class UserRetentionFilter(filters.FilterSet):
    """用户留存过滤器：支持日期范围和留存类型筛选"""
    date_from = filters.DateFilter(field_name='date', lookup_expr='gte', label='开始日期')
    date_to = filters.DateFilter(field_name='date', lookup_expr='lte', label='结束日期')
    retention_type = filters.CharFilter(field_name='retention_type', lookup_expr='exact', label='留存类型')

    class Meta:
        model = UserRetention
        fields = ['date_from', 'date_to', 'retention_type']


# --------------------------------------------------
# 视图集
# --------------------------------------------------

class DailyBehaviorStatsViewSet(viewsets.ReadOnlyModelViewSet):
    """
    每日行为统计视图集。
    提供按日期范围和行为类型筛选的行为统计数据。
    """
    queryset = DailyBehaviorStats.objects.all()
    serializer_class = DailyBehaviorStatsSerializer
    permission_classes = [AllowAny]
    filter_backends = [filters.DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = DailyBehaviorStatsFilter
    search_fields = ['behavior_type']
    ordering_fields = ['date', 'count', 'user_count']
    ordering = ['-date', 'behavior_type']


class UserPortraitViewSet(viewsets.ReadOnlyModelViewSet):
    """
    用户画像视图集。
    提供按标签搜索和筛选的用户画像数据。
    """
    queryset = UserPortrait.objects.all()
    serializer_class = UserPortraitSerializer
    permission_classes = [AllowAny]
    filter_backends = [filters.DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = UserPortraitFilter
    search_fields = ['tag']
    ordering_fields = ['user_id', 'score', 'last_active']
    ordering = ['-score']


class ProductHotnessViewSet(viewsets.ReadOnlyModelViewSet):
    """
    商品热度排名视图集。
    提供按时间段、品类筛选和按热度排序的商品热度数据。
    """
    queryset = ProductHotness.objects.all()
    serializer_class = ProductHotnessSerializer
    permission_classes = [AllowAny]
    filter_backends = [filters.DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ProductHotnessFilter
    search_fields = ['product_name', 'category']
    ordering_fields = ['heat_index', 'stat_date']
    ordering = ['-heat_index']


class FunnelAnalysisViewSet(viewsets.ReadOnlyModelViewSet):
    """
    漏斗分析视图集。
    提供按品类筛选的转化漏斗数据。
    """
    queryset = FunnelAnalysis.objects.all()
    serializer_class = FunnelAnalysisSerializer
    permission_classes = [AllowAny]
    filter_backends = [filters.DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = FunnelAnalysisFilter
    search_fields = ['category', 'stage_name']
    ordering_fields = ['stat_date', 'conversion_rate', 'user_count']
    ordering = ['stat_date', 'stage_name']


class UserRetentionViewSet(viewsets.ReadOnlyModelViewSet):
    """
    用户留存视图集。
    提供按日期范围和留存类型筛选的留存率数据。
    """
    queryset = UserRetention.objects.all()
    serializer_class = UserRetentionSerializer
    permission_classes = [AllowAny]
    filter_backends = [filters.DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = UserRetentionFilter
    search_fields = ['retention_type']
    ordering_fields = ['date', 'retention_rate']
    ordering = ['-date', 'retention_type']
