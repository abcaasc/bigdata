"""
电商分析API接口
"""
import importlib
import logging
from datetime import datetime
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

logger = logging.getLogger(__name__)

# 安全导入：避免模块加载失败导致整个 insights 应用不可用
_import_models = importlib.import_module('apps.import.models')
Dataset = _import_models.Dataset

try:
    from .domain_ecommerce import EcommerceDomainAnalyzer
    _ecommerce_available = True
except ImportError as e:
    logger.warning(f'domain_ecommerce 导入失败: {e}')
    _ecommerce_available = False
    EcommerceDomainAnalyzer = None

try:
    from .ai_analyst import generate_ai_analysis
    _ai_available = True
except ImportError as e:
    logger.warning(f'ai_analyst 导入失败: {e}')
    _ai_available = False
    generate_ai_analysis = None


@api_view(['GET'])
@permission_classes([AllowAny])
def domain_analyze(request, dataset_id):
    """领域深度分析（带完整错误处理）"""
    try:
        dataset = Dataset.objects.get(id=dataset_id)
    except Dataset.DoesNotExist:
        return Response({
            "status": "error",
            "error": f"数据集(ID={dataset_id})不存在"
        }, status=404)

    try:
        if not _ecommerce_available or EcommerceDomainAnalyzer is None:
            # 回退到基础统计分析
            return Response(_fallback_analysis(dataset))

        analyzer = EcommerceDomainAnalyzer(dataset)
        result = analyzer.analyze_all()

        ai_report = None
        if _ai_available and generate_ai_analysis is not None:
            ai_report = generate_ai_analysis(result)

        return Response({
            "status": "success",
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "data_scale": result.get("data_scale", {}),
            "dimensions": result.get("dimensions", {}),
            "heatmap": result.get("heatmap", {}),
            "ai_analysis": ai_report or {},
            "anomaly_detection": result.get("anomaly_detection", []),
        })

    except Exception as e:
        logger.error(f'领域分析失败 dataset={dataset_id}: {e}', exc_info=True)
        return Response({
            "status": "error",
            "error": str(e),
            "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }, status=500)


def _fallback_analysis(dataset):
    """当电商分析引擎不可用时的回退方案"""
    import pandas as pd
    import numpy as np

    data_scale = {'rows': dataset.row_count or 0, 'cols': dataset.column_count or 0}
    dimensions = {}
    heatmap = {}

    # 尝试读取数据进行基础统计
    if dataset.file_path:
        try:
            df = pd.read_csv(dataset.file_path, nrows=5000)
            data_scale['rows'] = len(df)
            data_scale['cols'] = len(df.columns)

            num_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            for col in num_cols[:5]:
                s = df[col].dropna()
                if len(s) > 0:
                    dimensions[col] = {
                        'mean': float(s.mean()),
                        'std': float(s.std()),
                        'min': float(s.min()),
                        'max': float(s.max()),
                    }
        except Exception:
            pass

    return {
        "status": "success_fallback",
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "data_scale": data_scale,
        "dimensions": {"overview": {"total_records": data_scale['rows'], "columns": data_scale['cols']}},
        "heatmap": {},
        "ai_analysis": {"summary": "（分析引擎回退模式 - 基础统计）"},
        "anomaly_detection": [],
    }
