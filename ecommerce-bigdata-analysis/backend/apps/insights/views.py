"""智能分析视图 — 升级版：异常检测+维度下钻+根因推理+建议排序"""
import logging
import importlib
import pandas as pd
import numpy as np
from datetime import datetime
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

_import_models = importlib.import_module('apps.import.models')
_import_serializers = importlib.import_module('apps.import.serializers')
Dataset = _import_models.Dataset
AnalysisReport = _import_models.AnalysisReport
AnalysisReportListSerializer = _import_serializers.AnalysisReportListSerializer
AnalysisReportDetailSerializer = _import_serializers.AnalysisReportDetailSerializer
from .engines.domain_engines import (
    EcommerceAnalysisEngine, WeatherAnalysisEngine,
    FinanceAnalysisEngine, EducationAnalysisEngine,
    MedicalAnalysisEngine, GeneralAnalysisEngine,
)
from .services.report_generator import ReportGenerator
from .services.statistical_analysis import (
    batch_anomaly_detection, detect_fluctuation, analyze_trend,
    descriptive_stats, correlation_matrix,
)
from .services.recommendation import match_and_rank

logger = logging.getLogger(__name__)

ENGINE_MAP = {
    'ecommerce': EcommerceAnalysisEngine,
    'weather': WeatherAnalysisEngine,
    'finance': FinanceAnalysisEngine,
    'education': EducationAnalysisEngine,
    'medical': MedicalAnalysisEngine,
    'general': GeneralAnalysisEngine,
}


@api_view(['POST'])
@permission_classes([AllowAny])
def generate_insights(request):
    """触发智能分析（升级版）"""
    dataset_id = request.data.get('dataset_id')
    if not dataset_id:
        return Response({'error': '需要 dataset_id'}, status=400)

    try:
        dataset = Dataset.objects.get(id=dataset_id)
    except Dataset.DoesNotExist:
        return Response({'error': '数据集不存在'}, status=404)

    report = AnalysisReport.objects.create(
        dataset=dataset, domain=dataset.domain,
        title=f'{dataset.name} 智能分析报告', status='running',
    )

    try:
        # 加载数据
        data_summary = {'name': dataset.name, 'rows': dataset.row_count}
        df = None
        try:
            df = pd.read_csv(dataset.file_path, encoding='utf-8')
            data_summary['dataframe'] = df
            numeric_cols = df.select_dtypes(include=[np.number])
            if len(numeric_cols.columns) > 0:
                data_summary['numeric_stats'] = {
                    col: descriptive_stats(numeric_cols[col])
                    for col in numeric_cols.columns[:10]
                }
        except Exception:
            data_summary['dataframe'] = None

        # ===== 阶段1: 异常检测 =====
        metrics_for_detection = []
        if df is not None:
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            for col in numeric_cols[:8]:
                values = df[col].dropna().tolist()
                if len(values) >= 3:
                    metric_type = 'ratio' if col in ('转化率', '留存率', '复购率') else 'absolute'
                    metrics_for_detection.append({
                        'name': col, 'values': values,
                        'type': metric_type,
                        'current_value': values[-1] if values else None,
                        'previous_value': values[-2] if len(values) > 1 else None,
                    })

        anomaly_results = batch_anomaly_detection(metrics_for_detection) if metrics_for_detection else []

        # ===== 阶段2: 领域引擎分析 =====
        engine_class = ENGINE_MAP.get(dataset.domain, GeneralAnalysisEngine)
        engine = engine_class()
        findings, _ = engine.analyze(dataset, data_summary)

        # 合并异常检测发现
        for ar in anomaly_results:
            if ar.get('severity') in ('critical', 'warning'):
                findings.append({
                    'title': f'{ar["metric"]}异常检测',
                    'description': ar.get('fluctuation', {}).get('change_label', ''),
                    'value': str(ar.get('current_value', '')),
                    'comparison': ar.get('fluctuation', {}).get('change_label', ''),
                    'severity': ar['severity'],
                    'is_anomaly': True,
                    'details': f"异常评分: {ar.get('severity_score', 0)}",
                })

        # ===== 阶段3: 建议匹配与排序 =====
        recommendations = match_and_rank(
            anomaly_results,
            industry=dataset.domain or 'general',
            top_n=5,
        )

        # ===== 阶段4: 生成结构化报告 =====
        generator = ReportGenerator()
        report_data = generator.generate_full_report(
            dataset, anomaly_results, recommendations,
            drill_results=None,
        )

        # 保存报告（复用现有字段）
        report.findings = findings
        report.recommendations = recommendations
        report.summary = report_data['json']['summary']
        report.report_markdown = report_data['markdown']
        report.charts_config = report_data['json']  # 暂存结构化JSON
        report.anomalies = anomaly_results
        report.status = 'completed'
        report.quality_score = dataset.quality_score
        report.save()

        # 分析完成后标记数据集状态为已完成
        try:
            dataset = Dataset.objects.get(id=dataset_id)
            dataset.status = 'completed'
            dataset.save(update_fields=['status'])
        except Exception:
            pass

        return Response({
            'report_id': report.id,
            'status': 'completed',
            'summary': report_data['json']['summary'],
            'findings_count': len(findings),
            'recommendations_count': len(recommendations),
        })

    except Exception as e:
        logger.error(f'智能分析失败: {e}', exc_info=True)
        report.status = 'failed'
        report.save()
        return Response({'error': str(e)}, status=500)


@api_view(['GET'])
@permission_classes([AllowAny])
def insights_result(request, report_id):
    """获取分析结果"""
    try:
        report = AnalysisReport.objects.get(id=report_id)
    except AnalysisReport.DoesNotExist:
        return Response({'error': '报告不存在'}, status=404)

    return Response({
        'id': report.id,
        'title': report.title,
        'domain': report.domain,
        'summary': report.summary,
        'findings': report.findings,
        'recommendations': report.recommendations,
        'anomalies': report.anomalies,
        'quality_score': report.quality_score,
        'status': report.status,
        'created_at': report.created_at,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def insights_report(request, report_id):
    """获取完整报告（含JSON结构化数据）"""
    try:
        report = AnalysisReport.objects.get(id=report_id)
    except AnalysisReport.DoesNotExist:
        return Response({'error': '报告不存在'}, status=404)

    # 返回结构化JSON报告（存于charts_config字段）
    if report.charts_config:
        return Response(report.charts_config)

    # 兼容旧报告：用DetailSerializer
    serializer = AnalysisReportDetailSerializer(report)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def insights_report_export(request, report_id):
    """导出报告（Markdown / HTML）"""
    fmt = request.query_params.get('format', 'markdown')
    try:
        report = AnalysisReport.objects.get(id=report_id)
    except AnalysisReport.DoesNotExist:
        return Response({'error': '报告不存在'}, status=404)

    if fmt == 'html':
        # 用新生成器生成HTML
        from .services.report_generator import ReportGenerator
        anomaly_results = getattr(report, 'anomaly_results', []) or []
        recommendations = report.recommendations or []
        generator = ReportGenerator()
        rd = generator.generate_full_report(report.dataset, anomaly_results, recommendations)
        return Response({'content': rd['html'], 'format': 'html', 'filename': f'{report.dataset.name}_分析报告.html'})

    return Response({
        'content': report.report_markdown,
        'format': 'markdown',
        'filename': f'{report.dataset.name}_分析报告.md',
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def insights_history(request):
    """历史报告列表"""
    reports = AnalysisReport.objects.all().order_by('-created_at')
    serializer = AnalysisReportListSerializer(reports, many=True)
    return Response(serializer.data)
