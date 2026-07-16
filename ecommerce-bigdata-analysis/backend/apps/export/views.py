# -*- coding: utf-8 -*-
"""
导出模块视图 v2 - 支持 PDF / Word / Markdown / HTML / Excel / CSV 全格式。
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from .exporters import (
    export_report_markdown, export_report_html, export_report_word,
    export_data_excel, export_data_csv,
)


@api_view(['GET'])
@permission_classes([AllowAny])
def export_report(request, dataset_id):
    """导出分析报告。fmt 参数：markdown / html / word / pdf；template 参数：simple / detail / report"""
    fmt = request.query_params.get('fmt', 'markdown').lower()
    template = request.query_params.get('template', 'detail').lower()

    content_type_map = {
        'markdown': ('text/markdown;charset=utf-8', 'md'),
        'html': ('text/html;charset=utf-8', 'html'),
        'word': ('application/msword', 'doc'),
        'pdf': ('text/html;charset=utf-8', 'html'),
    }

    exporter_map = {
        'markdown': export_report_markdown,
        'html': export_report_html,
        'word': export_report_word,
        'pdf': export_report_html,
    }

    exporter = exporter_map.get(fmt, export_report_markdown)
    content = exporter(dataset_id, template=template)
    content_type, ext = content_type_map.get(fmt, ('text/plain', 'txt'))

    if not content:
        return Response({'error': '数据集不存在'}, status=404)

    return Response({
        'content': content,
        'format': fmt,
        'content_type': content_type,
        'filename': f'报告_{dataset_id}.{ext}',
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def export_data(request, dataset_id):
    """导出数据报表。fmt 参数：xlsx / csv"""
    fmt = request.query_params.get('fmt', 'xlsx').lower()

    if fmt == 'csv':
        content = export_data_csv(dataset_id)
        if not content:
            return Response({'error': '数据集不存在'}, status=404)
        return Response({
            'filename': f'数据报表_{dataset_id}.csv',
            'format': 'csv',
            'content': content,
            'content_type': 'text/csv;charset=utf-8',
        })
    else:
        result = export_data_excel(dataset_id)
        if not result:
            return Response({'error': '数据集不存在'}, status=404)
        return Response({
            'filename': result['filename'],
            'format': 'xlsx',
            'sheets': result['sheets'],
            'domain': result.get('domain', ''),
            'row_count': result.get('row_count', 0),
        })
