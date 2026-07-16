# -*- coding: utf-8 -*-
"""
用户模块数据模型。
包含扩展用户模型和行为日志模型。
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class UserProfile(AbstractUser):
    """
    扩展用户模型。
    继承Django内置的AbstractUser，添加电商系统所需的额外字段。
    """
    phone = models.CharField(max_length=20, blank=True, null=True, verbose_name='手机号')
    avatar = models.URLField(max_length=500, blank=True, null=True, verbose_name='头像URL')
    department = models.CharField(max_length=100, blank=True, null=True, verbose_name='部门')

    class Meta:
        db_table = 'user_profile'
        verbose_name = '用户信息'
        verbose_name_plural = '用户信息'

    def __str__(self):
        return self.username


class UserActivityLog(models.Model):
    """
    用户行为日志模型。
    记录用户在系统中的关键操作，用于后续行为分析。
    """
    # 行为类型枚举
    ACTION_CHOICES = [
        ('login', '登录'),
        ('logout', '登出'),
        ('register', '注册'),
        ('view_report', '查看报表'),
        ('export_data', '导出数据'),
        ('modify_config', '修改配置'),
    ]

    user = models.ForeignKey(
        UserProfile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='操作用户'
    )
    action = models.CharField(max_length=50, choices=ACTION_CHOICES, verbose_name='行为类型')
    ip_address = models.GenericIPAddressField(blank=True, null=True, verbose_name='IP地址')
    user_agent = models.CharField(max_length=500, blank=True, null=True, verbose_name='用户代理')
    device = models.CharField(max_length=100, blank=True, null=True, verbose_name='设备类型')
    detail = models.TextField(blank=True, null=True, verbose_name='操作详情')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='操作时间')

    class Meta:
        db_table = 'user_activity_log'
        verbose_name = '用户行为日志'
        verbose_name_plural = '用户行为日志'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user} - {self.get_action_display()} - {self.created_at}'
