import os
import csv
import io
import json
import uuid
import time
import logging
import chardet
import threading
import pandas as pd
from datetime import datetime
from django.conf import settings
from django.http import JsonResponse
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.response import Response
from .models import Dataset, ImportTask, FieldMapping
from .serializers import (
    DatasetListSerializer, DatasetDetailSerializer, ImportTaskSerializer,
    UploadSerializer, PreviewSerializer, ConfirmImportSerializer
)
from .services.domain_classifier import DomainClassifier
from .services.data_quality import DataQualityReporter
from .services.cross_analysis import CrossAnalyzer
from .services.hdfs_service import (
    upload_file_to_hdfs, run_pyspark_pipeline,
    wait_for_mysql_results, check_mysql_has_results
)

logger = logging.getLogger(__name__)


# ============================================================
#  CSV 智能读取工具：自动检测编码+分隔符，多方案兜底
# ============================================================

def _smart_read_csv(file_path, nrows=None, encoding_hint=None):
    """
    智能读取 CSV/TSV/TXT 文件，自动检测编码和分隔符，多方案兜底。
    返回 (DataFrame, detected_encoding, detected_separator)
    如果所有方案失败返回 (None, None, None)
    """
    # 读取文件样本
    with open(file_path, 'rb') as f:
        raw_head = f.read(65536)

    # --- 编码检测 ---
    detected_encoding = 'utf-8'
    has_null = b'\x00' in raw_head[:1024]

    if has_null:
        enc_candidates = ['utf-16', 'utf-16-le', 'utf-16-be', 'utf-8-sig']
    else:
        enc_candidates = ['utf-8', 'utf-8-sig']

    if encoding_hint and encoding_hint not in enc_candidates:
        enc_candidates = [encoding_hint] + enc_candidates

    for enc in enc_candidates:
        try:
            txt = raw_head[:10000].decode(enc)
            if any(l.strip() for l in txt.splitlines()):
                detected_encoding = enc
                break
        except (UnicodeDecodeError, LookupError):
            continue
    else:
        # chardet 兜底
        result = chardet.detect(raw_head)
        detected_encoding = result.get('encoding', 'utf-8') or 'utf-8'
        if detected_encoding.lower() in ('ascii', 'ansi', 'windows-1252'):
            detected_encoding = 'utf-8'
        logger.info(f'chardet兜底编码: {detected_encoding} (置信度: {result.get("confidence",0):.0%})')

    # --- 分隔符检测 ---
    detected_separator = ','
    try:
        text_sample = raw_head.decode(detected_encoding)
    except (UnicodeDecodeError, LookupError):
        text_sample = raw_head.decode('utf-8', errors='replace')

    lines = [l for l in text_sample.splitlines() if l.strip()]
    if lines:
        sep_scores = {}
        for sep_candidate in [',', ';', '\t', '|']:
            score = sum(line.count(sep_candidate) for line in lines[:5])
            if score > 0:
                sep_scores[sep_candidate] = score
        if sep_scores:
            detected_separator = max(sep_scores, key=sep_scores.get)

    # --- 多方案读取 ---
    read_kwargs = dict(nrows=nrows, comment=None)
    schemes = [
        {'enc': detected_encoding, 'sep': detected_separator, 'engine': 'python',
         'on_bad_lines': 'skip'},
        {'enc': detected_encoding, 'sep': None, 'engine': 'python',
         'on_bad_lines': 'skip'},  # 自动分隔符
        {'enc': 'utf-16', 'sep': detected_separator, 'engine': 'python',
         'on_bad_lines': 'skip'},
        {'enc': 'utf-16-le', 'sep': detected_separator, 'engine': 'python',
         'on_bad_lines': 'skip'},
        {'enc': 'utf-8', 'sep': ',', 'engine': 'python',
         'on_bad_lines': 'skip'},  # 最简回退
    ]

    errors = []
    for scheme in schemes:
        try:
            df = pd.read_csv(file_path, encoding=scheme['enc'],
                             sep=scheme['sep'], engine=scheme['engine'],
                             on_bad_lines=scheme.get('on_bad_lines', 'warn'),
                             **read_kwargs)
            # 验证结果是否合理
            if df is not None and len(df.columns) > 1:
                logger.info(f'CSV智能读取成功: enc={scheme["enc"]}, sep={repr(scheme["sep"])}, '
                            f'cols={len(df.columns)}, rows={len(df)}')
                return df, scheme['enc'], scheme['sep']
            elif df is not None and len(df.columns) == 1 and len(df) > 0:
                # 只有1列时也接受（可能是单列数据）
                logger.info(f'CSV智能读取(单列): enc={scheme["enc"]}, sep={repr(scheme["sep"])}')
                return df, scheme['enc'], scheme['sep']
        except Exception as e:
            errors.append(f'{scheme["enc"]}/{repr(scheme.get("sep","?"))}: {e}')

    logger.error(f'所有CSV读取方案均失败: {" | ".join(errors)}')
    return None, None, None


@api_view(['POST'])
@permission_classes([AllowAny])
@parser_classes([MultiPartParser, FormParser])
def upload_file(request):
    """文件上传（带安全校验）"""
    logger.info(f'Upload request received: method={request.method}, content_type={request.content_type}')
    logger.info(f'FILES keys: {list(request.FILES.keys())}')
    logger.info(f'POST keys: {list(request.POST.keys())}')
    
    file = request.FILES.get('file')
    if not file:
        logger.error(f'No file found in request.FILES. FILES={request.FILES}')
        return Response({'error': '请选择文件'}, status=status.HTTP_400_BAD_REQUEST)

    # --- 安全校验 ---
    # 1. 文件扩展名白名单
    ALLOWED_EXTENSIONS = {'csv', 'xlsx', 'xls', 'tsv', 'txt', 'json', 'parquet'}
    ext = os.path.splitext(file.name)[1].lower().lstrip('.')
    if ext not in ALLOWED_EXTENSIONS:
        return Response({'error': f'不支持的文件格式: .{ext}，仅支持 {", ".join(sorted(ALLOWED_EXTENSIONS))}'},
                        status=status.HTTP_400_BAD_REQUEST)

    # 2. 文件大小限制（5GB）
    MAX_FILE_SIZE = 5 * 1024 * 1024 * 1024  # 5GB
    if file.size > MAX_FILE_SIZE:
        return Response({'error': f'文件过大（{file.size/1024/1024/1024:.2f}GB），最大限制为 5GB'},
                        status=status.HTTP_400_BAD_REQUEST)

    # 3. 文件内容空校验
    if file.size == 0:
        return Response({'error': '文件内容为空'}, status=status.HTTP_400_BAD_REQUEST)

    # 4. Magic Number 校验
    #    CSV/TXT 跳过 null 字节检查（部分文件含大量 null 字节但仍为合法文本，
    #    由后续数据处理逻辑修复）
    MIN_CHECK_BYTES = 512
    check_bytes = file.read(MIN_CHECK_BYTES)
    file.seek(0)  # 重置文件指针
    if ext in ('xlsx', 'xls'):
        # Excel 文件头应为 PK\x03\x04 或 \xD0\xCF\x11\xE0
        if ext == 'xlsx' and check_bytes[:2] != b'PK':
            return Response({'error': '文件格式校验失败：.xlsx 文件头无效'}, status=400)
        elif ext == 'xls' and check_bytes[:4] not in (b'\xD0\xCF\x11\xE0',):
            return Response({'error': '文件格式校验失败：.xls 文件头无效'}, status=400)

    name = request.data.get('name', file.name)
    ext = os.path.splitext(file.name)[1].lower().lstrip('.')

    # 保存文件
    upload_dir = os.path.join(settings.MEDIA_ROOT, 'uploads')
    os.makedirs(upload_dir, exist_ok=True)

    file_id = str(uuid.uuid4())[:8]
    safe_name = f'{file_id}_{file.name}'
    file_path = os.path.join(upload_dir, safe_name)

    with open(file_path, 'wb+') as f:
        for chunk in file.chunks():
            f.write(chunk)

    file_size = os.path.getsize(file_path)

    # 创建数据集记录
    dataset = Dataset.objects.create(
        name=name,
        file_type=ext,
        file_path=file_path,
        status='pending',
    )

    # 创建导入任务
    task = ImportTask.objects.create(
        dataset=dataset,
        original_filename=file.name,
        file_size=file_size,
        status='uploading',
    )

    return Response({
        'task_id': task.id,
        'dataset_id': dataset.id,
        'filename': file.name,
        'file_size': file_size,
        'file_type': ext,
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def preview_data(request):
    """数据预览"""
    task_id = request.data.get('task_id')
    rows = request.data.get('rows', 100)

    try:
        task = ImportTask.objects.get(id=task_id)
    except ImportTask.DoesNotExist:
        return Response({'error': '任务不存在'}, status=status.HTTP_404_NOT_FOUND)

    file_path = task.dataset.file_path
    file_type = task.dataset.file_type

    detected_encoding = 'utf-8'
    detected_separator = ','

    try:
        if file_type in ('csv', 'tsv', 'txt'):
            df, detected_encoding, detected_separator = _smart_read_csv(file_path, nrows=rows)
            if df is None:
                return Response({'error': '文件解析失败：无法识别数据格式，请检查文件编码和分隔符'}, status=400)
        elif file_type in ('xlsx', 'xls'):
            df = pd.read_excel(file_path, nrows=rows)
        elif file_type == 'json':
            df = pd.read_json(file_path, lines=True, nrows=rows)
        elif file_type == 'parquet':
            df = pd.read_parquet(file_path)
        else:
            return Response({'error': f'不支持的文件格式: {file_type}'}, status=400)
    except Exception as e:
        logger.error(f'预览失败: {e}')
        return Response({'error': f'文件解析失败: {str(e)}'}, status=400)

    # 列信息
    columns = []
    for col in df.columns:
        dtype = str(df[col].dtype)
        if 'int' in dtype or 'float' in dtype:
            ctype = 'numeric'
        elif 'datetime' in dtype:
            ctype = 'datetime'
        else:
            ctype = 'text'
        null_count = int(df[col].isna().sum())
        columns.append({
            'name': col,
            'type': ctype,
            'non_null': int(len(df) - null_count),
            'null_count': null_count,
        })

    # 数据行
    data_rows = df.fillna('').head(rows).to_dict(orient='records')

    # 数据质量评估
    reporter = DataQualityReporter()
    quality = reporter.quick_assess(df)

    task.status = 'parsing'
    task.save(update_fields=['status'])

    return Response({
        'columns': columns,
        'rows': data_rows[:100],
        'total_preview': len(data_rows),
        'quality': quality,
        'file_type': file_type,
        'detected_encoding': detected_encoding,
        'detected_separator': detected_separator,
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def detect_fields(request):
    """字段智能检测与映射建议"""
    task_id = request.data.get('task_id')

    try:
        task = ImportTask.objects.get(id=task_id)
    except ImportTask.DoesNotExist:
        return Response({'error': '任务不存在'}, status=404)

    file_path = task.dataset.file_path
    file_type = task.dataset.file_type

    try:
        if file_type in ('csv', 'tsv', 'txt'):
            df, enc, sep = _smart_read_csv(file_path, nrows=100)
            if df is None:
                return Response({'error': '无法识别文件编码和格式'}, status=400)
        elif file_type in ('xlsx', 'xls'):
            df = pd.read_excel(file_path, nrows=100)
        else:
            df = pd.read_json(file_path, lines=True, nrows=100)
    except Exception as e:
        return Response({'error': str(e)}, status=400)

    # 智能字段检测
    suggestions = []
    for col in df.columns:
        suggestions.append({
            'source_field': col,
            'detected_type': str(df[col].dtype),
            'sample_values': df[col].dropna().head(3).tolist(),
            'unique_ratio': round(df[col].nunique() / max(len(df), 1), 4),
        })

    return Response({'fields': suggestions})


@api_view(['POST'])
@permission_classes([AllowAny])
def classify_domain(request):
    """领域自动识别"""
    task_id = request.data.get('task_id')

    try:
        task = ImportTask.objects.get(id=task_id)
    except ImportTask.DoesNotExist:
        return Response({'error': '任务不存在'}, status=404)

    file_path = task.dataset.file_path
    filename = task.dataset.name

    try:
        df, enc, sep = _smart_read_csv(file_path, nrows=200)
        if df is None:
            try:
                df = pd.read_excel(file_path, nrows=200)
            except Exception as e:
                return Response({'error': str(e)}, status=400)
    except Exception as e:
        return Response({'error': str(e)}, status=400)

    classifier = DomainClassifier()
    result = classifier.classify(df, filename)

    return Response(result)


@api_view(['POST'])
@permission_classes([AllowAny])
def confirm_import(request):
    """确认导入"""
    serializer = ConfirmImportSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=400)

    task_id = serializer.validated_data['task_id']
    domain = serializer.validated_data.get('domain', 'general')
    mappings = serializer.validated_data.get('field_mappings', [])

    try:
        task = ImportTask.objects.get(id=task_id)
    except ImportTask.DoesNotExist:
        return Response({'error': '任务不存在'}, status=404)

    dataset = task.dataset
    dataset.domain = domain
    dataset.status = 'importing'
    dataset.save(update_fields=['domain', 'status'])

    # 保存字段映射
    if mappings:
        FieldMapping.objects.filter(task=task).delete()
        for m in mappings:
            FieldMapping.objects.create(
                task=task,
                source_field=m.get('source_field'),
                target_field=m.get('target_field', m.get('source_field')),
                data_type=m.get('data_type', 'string'),
                is_skipped=m.get('is_skipped', False),
            )

    task.status = 'importing'
    task.save(update_fields=['status'])

    # 执行导入（同步简化版）
    try:
        result = _do_import(dataset, task, mappings)
        task.status = 'completed'
        task.progress = 100
        task.success_count = result['success']
        task.error_count = result['errors']
        task.completed_at = datetime.now()
        task.save()
        dataset.status = 'completed'
        dataset.row_count = result['success']
        dataset.save()
    except Exception as e:
        task.status = 'failed'
        task.error_log = str(e)
        task.save()
        dataset.status = 'failed'
        dataset.save()
        return Response({'error': str(e)}, status=500)

    return Response({
        'task_id': task.id,
        'dataset_id': dataset.id,
        'status': 'completed',
        'success_count': result['success'],
        'error_count': result['errors'],
    })


def _do_import(dataset, task, mappings):
    """执行数据导入（增强版：含统计分析和质量报告）"""
    file_path = dataset.file_path
    file_type = dataset.file_type

    logger.info(f'[导入] 开始导入: {file_path}, 类型={file_type}')

    try:
        if file_type in ('csv', 'tsv', 'txt'):
            df, enc, sep = _smart_read_csv(file_path)
            if df is None or len(df) == 0:
                raise ValueError('文件解析结果为空，请检查编码和格式')
        elif file_type in ('xlsx', 'xls'):
            df = pd.read_excel(file_path)
        else:
            df = pd.read_json(file_path, lines=True)

        success = int(len(df))
        errors = 0

        # ====== 增强字段分析 ======
        field_schema = []
        for col in df.columns:
            dtype_str = str(df[col].dtype)
            non_null = int(df[col].count())
            null_count = int(df[col].isna().sum())
            unique_count = int(df[col].nunique())
            
            # 数值列额外统计
            stats = {}
            if dtype_str in ('int64', 'float64', 'int32', 'float32'):
                stats['min'] = float(df[col].min()) if pd.notna(df[col].min()) else None
                stats['max'] = float(df[col].max()) if pd.notna(df[col].max()) else None
                stats['mean'] = float(df[col].mean()) if non_null > 0 else None
                stats['std'] = float(df[col].std()) if non_null > 1 else None
            
            field_schema.append({
                'name': col,
                'type': dtype_str,
                'count': non_null,
                'null_count': null_count,
                'unique_count': unique_count,
                'stats': stats,
            })

        # ====== 数据质量评分 ======
        total_cells = success * len(df.columns) if success > 0 and len(df.columns) > 0 else 1
        null_cells = int(df.isna().sum().sum())
        quality_score = round(max(0, (total_cells - null_cells * 2 - errors * 5) / total_cells * 100), 1)

        # 更新 Dataset
        dataset.field_schema = field_schema
        dataset.column_count = len(df.columns)
        dataset.row_count = success
        dataset.quality_score = quality_score
        dataset.save(update_fields=['field_schema', 'column_count', 'row_count', 'quality_score'])

        logger.info(f'[导入] 成功: {success} 行, {len(df.columns)} 列, 质量: {quality_score}')
        return {'success': success, 'errors': errors}

    except Exception as e:
        logger.error(f'[导入] 异常: {e}', exc_info=True)
        raise


@api_view(['GET'])
@permission_classes([AllowAny])
def task_status(request, task_id):
    """导入任务进度查询"""
    try:
        task = ImportTask.objects.get(id=task_id)
    except ImportTask.DoesNotExist:
        return Response({'error': '任务不存在'}, status=404)

    return Response(ImportTaskSerializer(task).data)


@api_view(['GET'])
@permission_classes([AllowAny])
def task_report(request, task_id):
    """导入质量报告"""
    try:
        task = ImportTask.objects.get(id=task_id)
    except ImportTask.DoesNotExist:
        return Response({'error': '任务不存在'}, status=404)

    report = task.quality_report or {}
    return Response({
        'task_id': task.id,
        'dataset': task.dataset.name,
        'quality_score': task.dataset.quality_score,
        'report': report,
        'success_count': task.success_count,
        'error_count': task.error_count,
        'skip_count': task.skip_count,
    })


# ============================================================
#  ML 数据分析接口
# ============================================================

@api_view(['GET'])
@permission_classes([AllowAny])
def ml_analyze(request):
    """ML 深度数据分析（无需确认导入，直接分析已上传文件）"""
    dataset_id = request.query_params.get('dataset_id')
    if not dataset_id:
        return Response({'error': '需要 dataset_id 参数'}, status=400)

    try:
        dataset = Dataset.objects.get(id=dataset_id)
    except Dataset.DoesNotExist:
        return Response({'error': '数据集不存在'}, status=404)

    file_path = dataset.file_path
    file_type = dataset.file_type

    # 读取文件
    try:
        if file_type in ('csv', 'tsv', 'txt'):
            df, enc, sep = _smart_read_csv(file_path)
            if df is None or len(df) == 0:
                return Response({'error': '无法解析文件'}, status=400)
        elif file_type in ('xlsx', 'xls'):
            df = pd.read_excel(file_path)
        else:
            return Response({'error': f'不支持的文件类型: {file_type}'}, status=400)
    except Exception as e:
        logger.error(f'[ML分析] 文件读取失败: {e}')
        return Response({'error': f'文件读取失败: {str(e)}'}, status=500)

    # 执行 ML 分析（基础 + 高级算法）
    try:
        from .services.ml_engine import MLEngine
        engine = MLEngine()
        result = engine.full_advanced_analysis(df)

        # 更新数据集质量评分
        if result.get('quality_score') is not None:
            Dataset.objects.filter(id=dataset_id).update(
                quality_score=result['quality_score'],
                row_count=result['shape']['rows'],
                column_count=result['shape']['cols'],
            )

        result['dataset_id'] = int(dataset_id)
        result['dataset_name'] = dataset.name

        # 分析完成后自动标记为已完成
        Dataset.objects.filter(id=dataset_id).update(
            status='completed',
        )

        return Response(result)
    except Exception as e:
        logger.error(f'[ML分析] 异常: {e}', exc_info=True)
        return Response({'error': f'ML分析失败: {str(e)}'}, status=500)


@api_view(['POST'])
@permission_classes([AllowAny])
def cross_analyze(request):
    """多数据集交叉关联分析"""
    dataset_ids = request.data.get('dataset_ids', [])
    if len(dataset_ids) < 2:
        return Response({'error': '至少需要两个数据集进行交叉分析'}, status=400)

    datasets = {}
    for dataset_id in dataset_ids:
        try:
            dataset = Dataset.objects.get(id=dataset_id)
        except Dataset.DoesNotExist:
            return Response({'error': f'数据集不存在: {dataset_id}'}, status=404)

        file_path = dataset.file_path
        file_type = dataset.file_type
        if not file_path or not os.path.exists(file_path):
            return Response({'error': f'数据集文件不存在: {dataset.name}'}, status=400)

        try:
            if file_type in ('csv', 'tsv', 'txt'):
                df, enc, sep = _smart_read_csv(file_path)
            elif file_type in ('xlsx', 'xls'):
                df = pd.read_excel(file_path)
            elif file_type == 'json':
                df = pd.read_json(file_path, lines=True)
            else:
                return Response({'error': f'不支持的文件类型: {file_type}'}, status=400)

            if df is None or len(df) == 0:
                return Response({'error': f'数据集为空或解析失败: {dataset.name}'}, status=400)
        except Exception as e:
            logger.error(f'[交叉分析] 读取数据集失败 {dataset.name}: {e}')
            return Response({'error': f'读取数据集 {dataset.name} 失败: {str(e)}'}, status=500)

        datasets[dataset.name] = df

    try:
        analyzer = CrossAnalyzer()
        result = analyzer.analyze(datasets)
        result['dataset_ids'] = dataset_ids
        return Response(result)
    except Exception as e:
        logger.error(f'[交叉分析] 异常: {e}', exc_info=True)
        return Response({'error': f'交叉分析失败: {str(e)}'}, status=500)


@api_view(['GET'])
@permission_classes([AllowAny])
def dataset_list(request):
    """数据集列表"""
    datasets = Dataset.objects.all()
    domain = request.query_params.get('domain')
    if domain:
        datasets = datasets.filter(domain=domain)
    serializer = DatasetListSerializer(datasets, many=True)
    return Response(serializer.data)


@api_view(['GET', 'DELETE'])
@permission_classes([AllowAny])
def dataset_detail(request, dataset_id):
    """数据集详情/删除"""
    try:
        dataset = Dataset.objects.get(id=dataset_id)
    except Dataset.DoesNotExist:
        return Response({'error': '数据集不存在'}, status=404)

    if request.method == 'GET':
        serializer = DatasetDetailSerializer(dataset)
        return Response(serializer.data)

    elif request.method == 'DELETE':
        # 删除文件
        if dataset.file_path and os.path.exists(dataset.file_path):
            os.remove(dataset.file_path)
        dataset.delete()
        return Response({'message': '已删除'})


# ============================================================
#  大数据模式：HDFS 上传 + PySpark 分析
# ============================================================

# 存储大数据任务的后台线程状态
_bigdata_tasks = {}
_bigdata_tasks_lock = threading.Lock()


@api_view(['POST'])
@permission_classes([AllowAny])
@parser_classes([MultiPartParser, FormParser])
def bigdata_upload(request):
    """大数据文件上传（带预览）：保存文件 + 返回预览数据

    不触发流水线，需调用 bigdata_start_pipeline 手动启动
    """
    file = request.FILES.get('file')
    if not file:
        return Response({'error': '请选择文件'}, status=status.HTTP_400_BAD_REQUEST)

    ALLOWED_EXTENSIONS = {'csv', 'tsv', 'txt'}
    ext = os.path.splitext(file.name)[1].lower().lstrip('.')
    if ext not in ALLOWED_EXTENSIONS:
        return Response({
            'error': f'大数据模式仅支持 CSV/TSV/TXT 格式，不支持 .{ext}'
        }, status=status.HTTP_400_BAD_REQUEST)

    GB = 1024 * 1024 * 1024
    if file.size < GB:
        return Response({
            'error': f'文件大小 ({file.size/GB:.2f}GB) 不足 1GB，请使用普通导入模式',
            'suggest_small_mode': True
        }, status=status.HTTP_400_BAD_REQUEST)

    MAX_BIG_FILE = 50 * GB
    if file.size > MAX_BIG_FILE:
        return Response({
            'error': f'文件过大 ({file.size/GB:.2f}GB)，最大限制 50GB'
        }, status=status.HTTP_400_BAD_REQUEST)

    name = request.data.get('name', file.name)

    upload_dir = os.path.join(settings.MEDIA_ROOT, 'bigdata_uploads')
    os.makedirs(upload_dir, exist_ok=True)

    task_id = str(uuid.uuid4())[:12]
    safe_name = f'bigdata_{task_id}_{file.name}'
    file_path = os.path.join(upload_dir, safe_name)

    with open(file_path, 'wb+') as f:
        for chunk in file.chunks():
            f.write(chunk)

    file_size = os.path.getsize(file_path)

    # 创建 Dataset 和 ImportTask 记录
    dataset = Dataset.objects.create(
        name=f'[大数据] {name}', file_type=ext,
        file_path=file_path, status='pending',
    )
    task = ImportTask.objects.create(
        dataset=dataset, original_filename=file.name,
        file_size=file_size, status='uploading',
    )

    # 读取前 100 行用于预览
    preview_columns = []
    preview_rows = []
    try:
        df_preview, enc, sep = _smart_read_csv(file_path, nrows=100)
        if df_preview is not None and len(df_preview) > 0:
            for col in df_preview.columns:
                dtype = str(df_preview[col].dtype)
                ctype = 'numeric' if any(t in dtype for t in ['int', 'float']) else ('datetime' if 'datetime' in dtype else 'text')
                preview_columns.append({
                    'name': col, 'type': ctype,
                    'non_null': int(len(df_preview) - int(df_preview[col].isna().sum())),
                    'null_count': int(df_preview[col].isna().sum()),
                })
            preview_rows = df_preview.fillna('').head(100).to_dict(orient='records')
    except Exception as e:
        logger.warning(f'大数据预览失败: {e}')

    # 初始化任务状态（等待用户确认启动）
    with _bigdata_tasks_lock:
        _bigdata_tasks[task.id] = {
            'status': 'preview_ready',
            'progress': 5,
            'message': '文件已上传，等待用户确认启动分析',
        }

    return Response({
        'task_id': task.id,
        'dataset_id': dataset.id,
        'filename': file.name,
        'file_size': file_size,
        'file_size_gb': round(file_size / GB, 2),
        'status': 'preview_ready',
        'preview': {
            'columns': preview_columns,
            'rows': preview_rows[:100],
            'total_preview': len(preview_rows),
        },
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def bigdata_start_pipeline(request):
    """启动大数据分析流水线（预览确认后调用）"""
    task_id = request.data.get('task_id')
    if not task_id:
        return Response({'error': '需要 task_id'}, status=400)

    try:
        task = ImportTask.objects.get(id=task_id)
        dataset = task.dataset
    except ImportTask.DoesNotExist:
        return Response({'error': '任务不存在'}, status=404)

    file_path = dataset.file_path
    filename = task.original_filename

    # 设置状态为 pipeline 准备中
    task.status = 'importing'
    task.save(update_fields=['status'])
    with _bigdata_tasks_lock:
        _bigdata_tasks[task.id] = {
            'status': 'hdfs_uploading',
            'progress': 10,
            'message': '正在上传文件到 HDFS...',
        }

    def _run_bigdata_pipeline(dataset_id, task_id_int, file_path, filename):
        """后台执行大数据流水线"""
        try:
            with _bigdata_tasks_lock:
                _bigdata_tasks[task_id_int] = {
                    'status': 'hdfs_uploading', 'progress': 15,
                    'message': '正在上传文件到 HDFS...',
                }

            hdfs_success, hdfs_path, hdfs_msg = upload_file_to_hdfs(
                task_id_int, file_path, filename
            )

            if not hdfs_success:
                with _bigdata_tasks_lock:
                    _bigdata_tasks[task_id_int] = {
                        'status': 'failed', 'progress': 0,
                        'message': f'HDFS 上传失败: {hdfs_msg}',
                    }
                ImportTask.objects.filter(id=task_id_int).update(
                    status='failed', error_log=hdfs_msg
                )
                Dataset.objects.filter(id=dataset_id).update(status='failed')
                return

            with _bigdata_tasks_lock:
                _bigdata_tasks[task_id_int] = {
                    'status': 'analyzing', 'progress': 30,
                    'message': '正在运行 PySpark 大数据分析...',
                }
            ImportTask.objects.filter(id=task_id_int).update(
                status='importing', progress=30
            )

            pipeline_success, pipeline_out, pipeline_err = run_pyspark_pipeline(
                task_id_int, hdfs_path, filename
            )

            if not pipeline_success:
                err_msg = pipeline_err[:500] if pipeline_err else 'PySpark 分析执行失败'
                with _bigdata_tasks_lock:
                    _bigdata_tasks[task_id_int] = {
                        'status': 'failed', 'progress': 0,
                        'message': f'PySpark 分析失败: {err_msg}',
                    }
                ImportTask.objects.filter(id=task_id_int).update(
                    status='failed', error_log=err_msg
                )
                Dataset.objects.filter(id=dataset_id).update(status='failed')
                return

            with _bigdata_tasks_lock:
                _bigdata_tasks[task_id_int] = {
                    'status': 'saving_results', 'progress': 70,
                    'message': '正在将分析结果写入数据库...',
                }

            has_results, result_msg = wait_for_mysql_results(task_id_int, timeout=600)

            if has_results:
                with _bigdata_tasks_lock:
                    _bigdata_tasks[task_id_int] = {
                        'status': 'completed', 'progress': 100,
                        'message': f'大数据分析完成！{result_msg}',
                    }
                Dataset.objects.filter(id=dataset_id).update(status='completed')
                ImportTask.objects.filter(id=task_id_int).update(
                    status='completed', progress=100,
                    completed_at=datetime.now()
                )
            else:
                with _bigdata_tasks_lock:
                    _bigdata_tasks[task_id_int] = {
                        'status': 'partial',
                        'progress': 90,
                        'message': f'分析可能已完成，但结果验证超时: {result_msg}',
                    }
                ImportTask.objects.filter(id=task_id_int).update(
                    status='completed', progress=90
                )

        except Exception as e:
            logger.error(f'大数据流水线异常: {e}')
            with _bigdata_tasks_lock:
                _bigdata_tasks[task_id_int] = {
                    'status': 'failed',
                    'progress': 0,
                    'message': f'系统错误: {str(e)}',
                }
            try:
                ImportTask.objects.filter(id=task_id_int).update(
                    status='failed', error_log=str(e)
                )
                Dataset.objects.filter(id=dataset_id).update(status='failed')
            except Exception:
                pass

    # 启动后台线程
    thread = threading.Thread(
        target=_run_bigdata_pipeline,
        args=(dataset.id, task.id, file_path, file.name),
        daemon=True
    )
    thread.start()

    return Response({
        'task_id': task.id,
        'dataset_id': dataset.id,
        'filename': task.original_filename,
        'file_size': task.file_size,
        'file_size_gb': round(task.file_size / (1024**3), 2),
        'status': 'uploading',
        'message': '正在启动大数据分析流水线...',
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def bigdata_task_status(request, task_id):
    """大数据任务状态轮询（含进度）"""
    try:
        task = ImportTask.objects.get(id=task_id)
    except ImportTask.DoesNotExist:
        return Response({'error': '任务不存在'}, status=404)

    # 从内存中获取实时进度
    with _bigdata_tasks_lock:
        task_info = _bigdata_tasks.get(task_id, {})
        if task_info:
            status_val = task_info.get('status', task.status)
            progress_val = task_info.get('progress', task.progress)
            message_val = task_info.get('message', '')
        else:
            status_val = task.status
            progress_val = task.progress
            message_val = ''

    # 检查 MySQL 结果（如果是完成状态）
    results_ready = False
    if status_val in ('completed', 'partial'):
        results_ready = check_mysql_has_results()

    return Response({
        'task_id': task.id,
        'dataset_id': task.dataset_id,
        'status': status_val,
        'progress': progress_val,
        'message': message_val,
        'results_ready': results_ready,
        'is_bigdata': True,
        'hdfs_url': 'http://localhost:9870',
        'yarn_url': 'http://localhost:8088',
    })


# ============================================================
#  原有数据集抽样
# ============================================================

def dataset_sample(request, dataset_id):
    """数据集抽样"""
    try:
        dataset = Dataset.objects.get(id=dataset_id)
    except Dataset.DoesNotExist:
        return Response({'error': '数据集不存在'}, status=404)

    rows = int(request.query_params.get('rows', 50))
    file_path = dataset.file_path
    file_type = dataset.file_type

    # 自动检测编码
    file_encoding = 'utf-8'
    if file_type in ('csv', 'tsv', 'txt'):
        try:
            with open(file_path, 'rb') as f:
                raw_h = f.read(10000)
            raw_h.decode('utf-8')
        except UnicodeDecodeError:
            enc_r = chardet.detect(raw_h)
            file_encoding = enc_r.get('encoding', 'utf-8') or 'utf-8'
        except Exception:
            pass

    try:
        if file_type in ('csv', 'tsv', 'txt'):
            sep = '\t' if file_type == 'tsv' else ','
            df = pd.read_csv(file_path, sep=sep, nrows=rows, encoding=file_encoding)
        elif file_type in ('xlsx', 'xls'):
            df = pd.read_excel(file_path, nrows=rows)
        else:
            df = pd.read_json(file_path, lines=True, nrows=rows)
    except Exception as e:
        return Response({'error': str(e)}, status=400)

    return Response({
        'columns': list(df.columns),
        'rows': df.fillna('').to_dict(orient='records'),
        'total_rows': dataset.row_count,
    })
