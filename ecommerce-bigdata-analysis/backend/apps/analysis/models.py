# -*- coding: utf-8 -*-
"""
分析模块数据模型。
存储大数据分析产生的各类分析结果数据，每个分析记录关联所属数据集。
"""

from django.db import models


class DailyBehaviorStats(models.Model):
    """
    每日行为统计模型。
    记录每天各行为类型的统计数据，通过 dataset FK 与具体数据集关联。
    """
    dataset = models.ForeignKey(
        'import.Dataset', on_delete=models.CASCADE,
        null=True, blank=True, db_index=True,
        verbose_name='所属数据集',
    )
    date = models.DateField(verbose_name='统计日期')
    behavior_type = models.CharField(max_length=50, verbose_name='行为类型',
                                     help_text='如: browse, add_cart, purchase, favorite')
    count = models.IntegerField(default=0, verbose_name='行为次数')
    user_count = models.IntegerField(default=0, verbose_name='参与用户数')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'daily_behavior_stats'
        verbose_name = '每日行为统计'
        verbose_name_plural = '每日行为统计'
        unique_together = ['dataset', 'date', 'behavior_type']
        ordering = ['-date', 'behavior_type']

    def __str__(self):
        return f'[{self.dataset_id}] {self.date} - {self.behavior_type}: {self.count}'


class UserPortrait(models.Model):
    """
    用户画像模型。
    存储用户的标签画像数据，通过 dataset FK 与具体数据集关联。
    """
    dataset = models.ForeignKey(
        'import.Dataset', on_delete=models.CASCADE,
        null=True, blank=True, db_index=True,
        verbose_name='所属数据集',
    )
    user_id = models.IntegerField(verbose_name='用户ID')
    tag = models.CharField(max_length=100, verbose_name='用户标签',
                           help_text='如: 高消费用户、美妆爱好者、母婴人群')
    score = models.FloatField(default=0.0, verbose_name='标签置信度',
                              help_text='0~1之间的评分，越高越匹配')
    last_active = models.DateTimeField(verbose_name='最近活跃时间')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'user_portrait'
        verbose_name = '用户画像'
        verbose_name_plural = '用户画像'
        unique_together = ['dataset', 'user_id', 'tag']
        indexes = [
            models.Index(fields=['dataset', 'user_id']),
            models.Index(fields=['dataset', 'tag']),
        ]
        ordering = ['-score']

    def __str__(self):
        return f'[DS{self.dataset_id}] User {self.user_id} - {self.tag}: {self.score}'


class ProductHotness(models.Model):
    """
    商品热度排名模型。
    记录商品在一定时间内的热度指数，通过 dataset FK 与具体数据集关联。
    """
    dataset = models.ForeignKey(
        'import.Dataset', on_delete=models.CASCADE,
        null=True, blank=True, db_index=True,
        verbose_name='所属数据集',
    )
    product_id = models.IntegerField(verbose_name='商品ID')
    product_name = models.CharField(max_length=200, verbose_name='商品名称')
    category = models.CharField(max_length=100, blank=True, null=True, verbose_name='商品品类')
    heat_index = models.FloatField(default=0.0, verbose_name='热度指数',
                                   help_text='综合浏览、加购、购买等行为计算的指数')
    period = models.CharField(max_length=20, verbose_name='统计时段',
                              help_text='如: daily, weekly, monthly')
    stat_date = models.DateField(verbose_name='统计日期')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'product_hotness'
        verbose_name = '商品热度排名'
        verbose_name_plural = '商品热度排名'
        unique_together = ['dataset', 'product_id', 'period', 'stat_date']
        ordering = ['-heat_index']

    def __str__(self):
        return f'[DS{self.dataset_id}] {self.product_name} - {self.heat_index}'


class FunnelAnalysis(models.Model):
    """
    漏斗分析模型。
    记录转化漏斗各环节的数据，通过 dataset FK 与具体数据集关联。
    """
    dataset = models.ForeignKey(
        'import.Dataset', on_delete=models.CASCADE,
        null=True, blank=True, db_index=True,
        verbose_name='所属数据集',
    )
    category = models.CharField(max_length=100, blank=True, null=True, verbose_name='商品品类')
    stage_name = models.CharField(max_length=100, verbose_name='漏斗环节',
                                  help_text='如: 浏览 → 加购 → 下单 → 支付')
    user_count = models.IntegerField(default=0, verbose_name='环节用户数')
    conversion_rate = models.FloatField(default=0.0, verbose_name='转化率',
                                        help_text='当前环节到下一环节的转化率，百分比')
    stat_date = models.DateField(verbose_name='统计日期')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'funnel_analysis'
        verbose_name = '漏斗分析'
        verbose_name_plural = '漏斗分析'
        unique_together = ['dataset', 'stat_date', 'stage_name']
        ordering = ['stat_date', 'stage_name']

    def __str__(self):
        return f'[DS{self.dataset_id}] {self.stat_date} - {self.stage_name}'


class UserRetention(models.Model):
    """
    用户留存模型。
    记录用户在不同时间周期的留存率，通过 dataset FK 与具体数据集关联。
    """
    dataset = models.ForeignKey(
        'import.Dataset', on_delete=models.CASCADE,
        null=True, blank=True, db_index=True,
        verbose_name='所属数据集',
    )
    date = models.DateField(verbose_name='统计日期')
    retention_type = models.CharField(max_length=20, verbose_name='留存类型',
                                      help_text='如: day_1, day_3, day_7, day_30, week_1, month_1')
    retention_rate = models.FloatField(default=0.0, verbose_name='留存率',
                                       help_text='百分比值，如 45.5 表示45.5%')
    user_count = models.IntegerField(default=0, verbose_name='留存用户数')
    total_users = models.IntegerField(default=0, verbose_name='新增用户数')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'user_retention'
        verbose_name = '用户留存'
        verbose_name_plural = '用户留存'
        unique_together = ['dataset', 'date', 'retention_type']
        ordering = ['-date', 'retention_type']

    def __str__(self):
        return f'[DS{self.dataset_id}] {self.date} - {self.retention_type}: {self.retention_rate}%'

