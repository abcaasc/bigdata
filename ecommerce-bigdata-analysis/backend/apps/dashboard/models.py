# -*- coding: utf-8 -*-
"""
动态大屏模块数据模型。
"""
from django.db import models
from django.conf import settings


class DashboardConfig(models.Model):
    """
    数据集大屏配置模型。
    每个数据集导入后自动生成，定义了大屏上展示哪些图表及布局。
    """
    dataset = models.OneToOneField(
        'import.Dataset', on_delete=models.CASCADE,
        related_name='dashboard_config', verbose_name='关联数据集'
    )
    config = models.JSONField(default=list, blank=True, verbose_name='大屏配置(JSON)',
                               help_text='图表列表：chart_type, title, size, position, data_source, mapping')
    layout = models.JSONField(default=dict, blank=True, verbose_name='布局配置',
                              help_text='如: {"cols": 2, "gap": 16}')
    is_active = models.BooleanField(default=True, verbose_name='是否启用')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'dashboard_config'
        verbose_name = '大屏配置'
        verbose_name_plural = '大屏配置'

    def __str__(self):
        return f'DashboardConfig({self.dataset.name})'


class ChartDataCache(models.Model):
    """
    图表数据缓存模型。
    缓存已计算的图表数据，避免重复计算。
    """
    dataset = models.ForeignKey('import.Dataset', on_delete=models.CASCADE, verbose_name='数据集')
    chart_id = models.CharField(max_length=100, verbose_name='图表ID')
    data = models.JSONField(default=dict, verbose_name='图表数据')
    computed_at = models.DateTimeField(auto_now_add=True, verbose_name='计算时间')

    class Meta:
        db_table = 'chart_data_cache'
        unique_together = ['dataset', 'chart_id']
        verbose_name = '图表数据缓存'
