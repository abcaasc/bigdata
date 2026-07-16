# -*- coding: utf-8 -*-
"""
统一异常处理器 — 所有 API 错误返回标准化 JSON 格式
"""
import uuid
import logging
from rest_framework.views import exception_handler
from rest_framework.response import Response
from .exceptions import BusinessException, ErrorCode

logger = logging.getLogger(__name__)


def custom_exception_handler(exc, context):
    """统一异常处理器"""
    request = context.get('request')
    trace_id = getattr(request, 'trace_id', str(uuid.uuid4())[:8]) if request else ''

    # 业务异常
    if isinstance(exc, BusinessException):
        data = {
            'code': exc.error_code,
            'message': exc.detail,
            'details': exc.details_data,
            'trace_id': trace_id,
        }
        logger.warning('[%s] BusinessException code=%s msg=%s', trace_id, exc.error_code, exc.detail)
        return Response(data, status=exc.status_code)

    # DRF 标准异常 (ValidationError, NotAuthenticated, PermissionDenied, NotFound, etc.)
    response = exception_handler(exc, context)
    if response is not None:
        code_map = {
            400: ErrorCode.PARAM_INVALID,
            401: ErrorCode.TOKEN_INVALID,
            403: ErrorCode.PERMISSION_DENIED,
            404: ErrorCode.NOT_FOUND,
            405: ErrorCode.PARAM_INVALID,
            429: 42901,
            500: ErrorCode.SERVER_ERROR,
        }
        error_code = code_map.get(response.status_code, ErrorCode.SERVER_ERROR)
        detail = response.data
        message = detail
        if isinstance(detail, dict):
            # 提取第一个错误信息
            first_key = list(detail.keys())[0] if detail else ''
            first_val = detail[first_key]
            message = str(first_val[0]) if isinstance(first_val, list) and first_val else str(first_val)
        elif isinstance(detail, list) and detail:
            message = str(detail[0])

        data = {
            'code': error_code,
            'message': message,
            'details': detail if isinstance(detail, dict) else {},
            'trace_id': trace_id,
        }
        logger.warning('[%s] APIError status=%s code=%s msg=%s', trace_id, response.status_code, error_code, message)
        return Response(data, status=response.status_code)

    # 未捕获异常
    logger.error('[%s] UnhandledException: %s', trace_id, str(exc), exc_info=True)
    return Response({
        'code': ErrorCode.SERVER_ERROR,
        'message': '服务暂时不可用，请稍后重试',
        'details': {},
        'trace_id': trace_id,
    }, status=500)
