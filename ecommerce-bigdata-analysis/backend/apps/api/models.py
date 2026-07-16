# -*- coding: utf-8 -*-
"""
API模块数据模型。
包含大屏聚合数据缓存等模型，用于存储经过聚合计算后的结果。
"""

from django.db import models


class DashboardAggregation(models.Model):
    """
    大屏聚合数据缓存模型。
    存储从Hive/PySpark计算好的大屏核心指标，减少实时计算压力。
    """
    metric_key = models.CharField(max_length=100, unique=True, verbose_name='指标键名',
                                  help_text='如: total_users, total_orders, daily_active_users')
    metric_value = models.TextField(verbose_name='指标值',
                                    help_text='JSON格式存储的指标值')
    period = models.CharField(max_length=20, verbose_name='统计时段',
                              help_text='如: realtime, daily, weekly, monthly')
    stat_date = models.DateField(verbose_name='统计日期')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'dashboard_aggregation'
        verbose_name = '大屏聚合数据'
        verbose_name_plural = '大屏聚合数据'
        indexes = [
            models.Index(fields=['metric_key']),
            models.Index(fields=['stat_date']),
        ]
        ordering = ['-stat_date', 'metric_key']

    def __str__(self):
        return f'{self.stat_date} - {self.metric_key}'
