# -*- coding: utf-8 -*-
"""
API模块序列化器。
"""

from rest_framework import serializers
from .models import DashboardAggregation


class DashboardAggregationSerializer(serializers.ModelSerializer):
    """大屏聚合数据序列化器"""

    class Meta:
        model = DashboardAggregation
        fields = '__all__'
