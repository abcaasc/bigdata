import os
from django.db import models
from django.conf import settings


class Dataset(models.Model):
    """数据集模型"""
    DOMAIN_CHOICES = [
        ('ecommerce', '电商'),
        ('weather', '气候'),
        ('finance', '金融'),
        ('education', '教育'),
        ('medical', '医疗'),
        ('general', '通用'),
    ]
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('importing', '导入中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ]

    name = models.CharField(max_length=200, verbose_name='数据集名称')
    domain = models.CharField(max_length=50, choices=DOMAIN_CHOICES, default='general', db_index=True, verbose_name='所属领域')
    file_type = models.CharField(max_length=20, verbose_name='文件格式')
    file_path = models.CharField(max_length=500, blank=True, verbose_name='存储路径')
    row_count = models.IntegerField(default=0, verbose_name='数据行数')
    column_count = models.IntegerField(default=0, verbose_name='列数')
    field_schema = models.JSONField(default=list, blank=True, verbose_name='字段结构定义')
    quality_score = models.FloatField(default=0, verbose_name='数据质量评分')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', db_index=True, verbose_name='状态')
    tags = models.JSONField(default=list, blank=True, verbose_name='标签')
    description = models.TextField(blank=True, verbose_name='描述')
    created_at = models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        db_table = 'import_dataset'
        verbose_name = '数据集'
        verbose_name_plural = '数据集'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} ({self.get_domain_display()})'


class ImportTask(models.Model):
    """导入任务模型"""
    STATUS_CHOICES = [
        ('uploading', '上传中'),
        ('parsing', '解析中'),
        ('mapping', '字段映射'),
        ('importing', '导入中'),
        ('completed', '已完成'),
        ('failed', '失败'),
        ('cancelled', '已取消'),
    ]

    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name='import_tasks', verbose_name='数据集')
    original_filename = models.CharField(max_length=300, verbose_name='原始文件名')
    file_size = models.BigIntegerField(default=0, verbose_name='文件大小(字节)')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='uploading', verbose_name='状态')
    progress = models.FloatField(default=0, verbose_name='进度(0-100)')
    success_count = models.IntegerField(default=0, verbose_name='成功行数')
    error_count = models.IntegerField(default=0, verbose_name='失败行数')
    skip_count = models.IntegerField(default=0, verbose_name='跳过行数')
    quality_report = models.JSONField(default=dict, blank=True, verbose_name='质量报告')
    error_log = models.TextField(default='', blank=True, verbose_name='错误日志')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    completed_at = models.DateTimeField(null=True, blank=True, verbose_name='完成时间')

    class Meta:
        db_table = 'import_task'
        verbose_name = '导入任务'
        verbose_name_plural = '导入任务'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.original_filename} ({self.get_status_display()})'


class FieldMapping(models.Model):
    """字段映射配置"""
    task = models.ForeignKey(ImportTask, on_delete=models.CASCADE, related_name='field_mappings', verbose_name='导入任务')
    source_field = models.CharField(max_length=200, verbose_name='源字段名')
    target_field = models.CharField(max_length=200, verbose_name='目标字段名')
    data_type = models.CharField(max_length=50, default='string', verbose_name='数据类型')
    is_skipped = models.BooleanField(default=False, verbose_name='是否跳过')

    class Meta:
        db_table = 'import_field_mapping'
        verbose_name = '字段映射'
        verbose_name_plural = '字段映射'


class AnalysisReport(models.Model):
    """分析报告模型"""
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('running', '分析中'),
        ('completed', '已完成'),
        ('failed', '失败'),
    ]

    dataset = models.ForeignKey(Dataset, on_delete=models.CASCADE, related_name='analysis_reports', verbose_name='数据集')
    domain = models.CharField(max_length=50, verbose_name='分析领域')
    title = models.CharField(max_length=300, verbose_name='报告标题')
    summary = models.TextField(blank=True, verbose_name='分析摘要')
    findings = models.JSONField(default=list, blank=True, verbose_name='核心发现')
    recommendations = models.JSONField(default=list, blank=True, verbose_name='决策建议')
    anomalies = models.JSONField(default=list, blank=True, verbose_name='异常检测')
    charts_config = models.JSONField(default=list, blank=True, verbose_name='图表配置')
    report_markdown = models.TextField(default='', blank=True, verbose_name='完整报告(Markdown)')
    quality_score = models.FloatField(default=0, verbose_name='分析质量评分')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name='状态')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        db_table = 'insights_report'
        verbose_name = '分析报告'
        verbose_name_plural = '分析报告'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} ({self.get_status_display()})'
