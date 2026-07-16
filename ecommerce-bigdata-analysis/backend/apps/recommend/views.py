"""
推荐系统 API 视图
=================
商品关联规则挖掘 & 单品爆款预测
"""

import logging
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .services.association_rules import AssociationRuleMiner
from .services.sales_forecast import HotProductPredictor

logger = logging.getLogger(__name__)


@api_view(['GET'])
@permission_classes([AllowAny])
def association_rules(request):
    """商品关联规则挖掘 API

    GET /api/recommend/rules/?dataset_id=<id>&min_support=0.02&min_confidence=0.4
    """
    dataset_id = request.query_params.get('dataset_id')
    if not dataset_id:
        return Response({'error': '需要 dataset_id 参数'}, status=400)

    min_support = float(request.query_params.get('min_support', 0.02))
    min_confidence = float(request.query_params.get('min_confidence', 0.4))
    min_lift = float(request.query_params.get('min_lift', 1.2))

    miner = AssociationRuleMiner(
        min_support=min_support,
        min_confidence=min_confidence,
        min_lift=min_lift,
    )

    try:
        result = miner.analyze_dataset(int(dataset_id))
        return Response(result)
    except Exception as e:
        logger.error(f'关联规则挖掘失败: {e}', exc_info=True)
        return Response({'error': f'挖掘失败: {str(e)}'}, status=500)


@api_view(['GET'])
@permission_classes([AllowAny])
def hot_prediction(request):
    """单品爆款预测 API

    GET /api/recommend/hot-predict/?dataset_id=<id>&days=14
    """
    dataset_id = request.query_params.get('dataset_id')
    if not dataset_id:
        return Response({'error': '需要 dataset_id 参数'}, status=400)

    forecast_days = int(request.query_params.get('days', 14))

    predictor = HotProductPredictor(forecast_days=forecast_days)

    try:
        result = predictor.predict(int(dataset_id))
        return Response(result)
    except Exception as e:
        logger.error(f'爆款预测失败: {e}', exc_info=True)
        return Response({'error': f'预测失败: {str(e)}'}, status=500)
