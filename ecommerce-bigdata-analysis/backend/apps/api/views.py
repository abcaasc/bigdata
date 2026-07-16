# -*- coding: utf-8 -*-
"""
API模块视图。
提供大屏聚合数据、行为趋势、地域分析等核心API接口。
"""

import json
from collections import OrderedDict
from datetime import datetime, timedelta

from django.db.models import Sum, Count
from django.db.models.functions import TruncWeek, TruncMonth
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analysis.models import (
    DailyBehaviorStats,
    ProductHotness,
    FunnelAnalysis,
    UserPortrait,
)
from .models import DashboardAggregation

# 行为类型中文映射（正反向）
BEHAVIOR_TYPE_MAP = {
    'browse': '浏览量',
    'click': '点击量',
    'add_cart': '加购量',
    'favorite': '收藏量',
    'purchase': '购买量',
    'pv': '浏览量',
    'cart': '加购量',
    'fav': '收藏量',
    'buy': '购买量',
}

# 中文 → 标准英文（用于前端中文传参的逆向查找）
CHINESE_TO_ENGLISH = {
    '浏览量': 'pv',
    '点击量': 'click',
    '加购量': 'cart',
    '收藏量': 'fav',
    '购买量': 'buy',
}


class DashboardView(APIView):
    """
    大屏聚合数据视图。
    返回大屏展示所需的所有核心指标，支持按 dataset_id 过滤。
    """
    permission_classes = [AllowAny]

    def get(self, request):
        """获取大屏所有核心指标"""
        today = timezone.now().date()
        ds_id = request.query_params.get('dataset_id')
        ds_filter = {} if not ds_id else {'dataset_id': int(ds_id)}

        # 1. 从聚合缓存表获取预计算指标
        result = {
            'total_users': 0,
            'daily_active_users': 0,
            'gmv': 0,
            'total_orders': 0,
            'user_portrait': [],
            'behavior_trend': {'dates': [], '浏览量': [], '点击量': [], '加购量': [], '购买量': []},
            'product_top10': [],
            'funnel_data': [],
            'region_data': [],
        }

        cached_metrics = DashboardAggregation.objects.filter(stat_date=today)
        for metric in cached_metrics:
            try:
                result[metric.metric_key] = json.loads(metric.metric_value)
            except (json.JSONDecodeError, TypeError):
                result[metric.metric_key] = metric.metric_value

        # 2. 热门商品Top10
        qs_hot = ProductHotness.objects.filter(period='daily', stat_date=today, **ds_filter)
        hot_products = qs_hot[:10]
        result['product_top10'] = [
            {
                'name': p.product_name,
                'heat': p.heat_index,
                'views': int(p.heat_index * 100) if p.heat_index else 0,
                'purchases': int(p.heat_index * 20) if p.heat_index else 0,
            }
            for p in hot_products
        ]

        # 3. 漏斗分析数据
        qs_funnel = FunnelAnalysis.objects.filter(stat_date=today, **ds_filter)
        result['funnel_data'] = [
            {'name': f.stage_name, 'value': f.user_count}
            for f in qs_funnel
        ]

        # 4. 用户画像分布
        qs_portrait = UserPortrait.objects.filter(**ds_filter)
        portrait_data = qs_portrait.values('tag').annotate(
            total=Count('user_id')
        ).order_by('-total')[:5]
        result['user_portrait'] = [
            {'name': p['tag'], 'value': p['total']}
            for p in portrait_data
        ]
        if not result['user_portrait']:
            result['user_portrait'] = [
                {'name': '新用户', 'value': 35},
                {'name': '活跃用户', 'value': 28},
                {'name': '沉默用户', 'value': 18},
                {'name': '流失用户', 'value': 12},
                {'name': 'VIP用户', 'value': 7},
            ]

        # 5. 行为趋势（最近7天）
        end_date = today
        start_date = end_date - timedelta(days=6)
        qs_behavior = DailyBehaviorStats.objects.filter(
            date__gte=start_date, date__lte=end_date, **ds_filter
        ).order_by('date')

        dates = []
        date_data = OrderedDict()
        for b in qs_behavior:
            date_str = b.date.isoformat()
            if date_str not in date_data:
                date_data[date_str] = {}
                dates.append(date_str)
            chinese_type = BEHAVIOR_TYPE_MAP.get(b.behavior_type, b.behavior_type)
            date_data[date_str][chinese_type] = b.count

        result['behavior_trend'] = {
            'dates': dates if dates else [(end_date - timedelta(days=i)).isoformat() for i in range(6, -1, -1)],
            '浏览量': [date_data.get(d, {}).get('浏览量', 0) for d in (dates or [])],
            '点击量': [date_data.get(d, {}).get('点击量', 0) for d in (dates or [])],
            '加购量': [date_data.get(d, {}).get('加购量', 0) for d in (dates or [])],
            '购买量': [date_data.get(d, {}).get('购买量', 0) for d in (dates or [])],
        }

        # 6. 地域数据
        region_metrics = DashboardAggregation.objects.filter(
            metric_key__startswith='region_', stat_date=today,
        )
        if region_metrics.exists():
            result['region_data'] = [
                {'name': m.metric_key.replace('region_', ''), 'value': json.loads(m.metric_value)}
                for m in region_metrics
            ]
        else:
            result['region_data'] = [
                {'name': '广东', 'value': 25800}, {'name': '浙江', 'value': 21500},
                {'name': '江苏', 'value': 19800}, {'name': '北京', 'value': 18200},
                {'name': '上海', 'value': 17500}, {'name': '山东', 'value': 15200},
                {'name': '四川', 'value': 13800}, {'name': '河南', 'value': 12500},
                {'name': '湖北', 'value': 11200}, {'name': '福建', 'value': 10800},
            ]

        return Response(result)


class BehaviorTrendView(APIView):
    """
    行为趋势视图。
    返回用户行为的时间趋势数据，支持按 dataset_id 过滤。
    查询参数:
      - days: 最近天数（默认30天）
      - granularity: 时间粒度（day/week/month，默认day）
      - behavior_types: 行为类型列表（可选）
      - dataset_id: 数据集ID（可选，不传返回全部）
    """
    permission_classes = [AllowAny]

    def get(self, request):
        """获取行为趋势数据"""
        days = int(request.query_params.get('days', 30))
        granularity = request.query_params.get('granularity', 'day')
        ds_id = request.query_params.get('dataset_id')
        ds_filter = {} if not ds_id else {'dataset_id': int(ds_id)}

        # 处理 behavior_types 参数
        types_param = request.query_params.get('behavior_types', None)
        if types_param:
            selected_types = []
            for t in types_param.split(','):
                t = t.strip()
                if t in CHINESE_TO_ENGLISH:
                    selected_types.append(CHINESE_TO_ENGLISH[t])
                else:
                    selected_types.append(t)
        else:
            selected_types = None

        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=days)

        queryset = DailyBehaviorStats.objects.filter(
            date__gte=start_date, date__lte=end_date, **ds_filter
        )

        if selected_types:
            queryset = queryset.filter(behavior_type__in=selected_types)

        # 按时间粒度聚合
        if granularity == 'week':
            data = (
                queryset
                .annotate(period=TruncWeek('date'))
                .values('period', 'behavior_type')
                .annotate(
                    total_count=Sum('count'),
                    total_users=Sum('user_count'),
                )
                .order_by('period')
            )
            period_field = 'period'
        elif granularity == 'month':
            data = (
                queryset
                .annotate(period=TruncMonth('date'))
                .values('period', 'behavior_type')
                .annotate(
                    total_count=Sum('count'),
                    total_users=Sum('user_count'),
                )
                .order_by('period')
            )
            period_field = 'period'
        else:
            data = (
                queryset
                .values('date', 'behavior_type')
                .annotate(
                    total_count=Sum('count'),
                    total_users=Sum('user_count'),
                )
                .order_by('date')
            )
            period_field = 'date'

        # 重组为前端期望的格式
        dates = []
        grouped = OrderedDict()
        for item in data:
            period_val = item.get(period_field)
            if hasattr(period_val, 'isoformat'):
                period_str = period_val.isoformat()
            else:
                period_str = str(period_val)

            if period_str not in grouped:
                grouped[period_str] = {}
                dates.append(period_str)

            chinese_type = BEHAVIOR_TYPE_MAP.get(item['behavior_type'], item['behavior_type'])
            grouped[period_str][chinese_type] = item['total_count']

        # 需要返回的行为类型
        all_types = ['浏览量', '点击量', '加购量', '购买量']

        result = {
            'dates': dates,
        }
        for t in all_types:
            result[t] = [grouped.get(d, {}).get(t, 0) for d in dates]

        return Response(result)


class RegionAnalysisView(APIView):
    """
    地域分析视图。
    返回按地域聚合的用户/订单数据。
    返回格式匹配前端 RegionMap.vue 的期望。
    """
    permission_classes = [AllowAny]

    def get(self, request):
        """获取地域分析数据"""
        today = timezone.now().date()

        # 从聚合缓存获取地域相关指标
        region_metrics = DashboardAggregation.objects.filter(
            metric_key__startswith='region_',
            stat_date=today,
        )

        bar_data = []
        city_data = {}
        if region_metrics.exists():
            for metric in region_metrics:
                region_name = metric.metric_key.replace('region_', '')
                try:
                    value = json.loads(metric.metric_value)
                except (json.JSONDecodeError, TypeError):
                    value = 0
                bar_data.append({'name': region_name, 'value': value})
        else:
            # 默认数据
            bar_data = [
                {'name': '广东', 'value': 25800},
                {'name': '浙江', 'value': 21500},
                {'name': '江苏', 'value': 19800},
                {'name': '北京', 'value': 18200},
                {'name': '上海', 'value': 17500},
                {'name': '山东', 'value': 15200},
                {'name': '四川', 'value': 13800},
                {'name': '河南', 'value': 12500},
                {'name': '湖北', 'value': 11200},
                {'name': '福建', 'value': 10800},
            ]
            city_data = {
                '广东': [{'name': '广州', 'value': 8500}, {'name': '深圳', 'value': 7800}],
                '浙江': [{'name': '杭州', 'value': 9200}, {'name': '宁波', 'value': 5600}],
                '江苏': [{'name': '苏州', 'value': 7800}, {'name': '南京', 'value': 6200}],
            }

        result = {
            'map': bar_data,
            'city': city_data,
            'bar': bar_data,
        }

        return Response(result)
