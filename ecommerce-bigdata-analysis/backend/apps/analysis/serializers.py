# -*- coding: utf-8 -*-
"""
分析模块序列化器。
为所有分析数据模型提供序列化和反序列化支持。
"""

from rest_framework import serializers
from .models import (
    DailyBehaviorStats,
    UserPortrait,
    ProductHotness,
    FunnelAnalysis,
    UserRetention,
)


class DailyBehaviorStatsSerializer(serializers.ModelSerializer):
    """每日行为统计序列化器"""

    class Meta:
        model = DailyBehaviorStats
        fields = '__all__'


class UserPortraitSerializer(serializers.ModelSerializer):
    """用户画像序列化器"""

    class Meta:
        model = UserPortrait
        fields = '__all__'


class ProductHotnessSerializer(serializers.ModelSerializer):
    """商品热度排名序列化器"""

    class Meta:
        model = ProductHotness
        fields = '__all__'


class FunnelAnalysisSerializer(serializers.ModelSerializer):
    """漏斗分析序列化器"""

    class Meta:
        model = FunnelAnalysis
        fields = '__all__'


class UserRetentionSerializer(serializers.ModelSerializer):
    """用户留存序列化器"""

    class Meta:
        model = UserRetention
        fields = '__all__'
