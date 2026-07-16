# -*- coding: utf-8 -*-
"""
自定义中间件：全链路 Trace ID + 统一错误处理
"""
import uuid
import logging
import traceback
from django.http import JsonResponse
from django.conf import settings

logger = logging.getLogger(__name__)

# ====== 错误码体系 ======
ERROR_CODES = {
    # 参数校验
    40001: '参数校验错误',
    40002: '必填字段缺失',
    40003: '格式错误',
    # 认证
    40101: '未提供认证凭据',
    40102: '认证凭据已过期',
    40103: '认证凭据无效',
    # 权限
    40301: '无权限执行此操作',
    40302: '资源不属于当前用户',
    # 资源不存在
    40401: '资源不存在',
    # 服务器内部
    50001: '服务器内部错误',
    50002: '数据库错误',
    # 第三方服务
    50101: '第三方服务不可用',
    50102: 'AI 服务暂时不可用',
}


class TraceIDMiddleware:
    """为每个请求分配唯一 Trace ID，贯穿全链路"""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # 从请求头获取（上游透传）或新建
        trace_id = request.META.get('HTTP_X_TRACE_ID') or str(uuid.uuid4())[:8]
        request.trace_id = trace_id
        response = self.get_response(request)
        response['X-Trace-ID'] = trace_id
        return response


class UnifiedErrorMiddleware:
    """
    统一错误处理中间件：
    1. 捕获未处理的异常，返回统一 JSON 格式
    2. 自动注入 trace_id
    3. 敏感信息脱敏（不返回堆栈）
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            response = self.get_response(request)
            # 为 4xx/5xx 响应注入 trace_id
            if response.status_code >= 400 and hasattr(request, 'trace_id'):
                if hasattr(response, 'data'):
                    if isinstance(response.data, dict):
                        response.data['trace_id'] = request.trace_id
            return response
        except Exception as exc:
            return self._handle_exception(request, exc)

    def _handle_exception(self, request, exc):
        trace_id = getattr(request, 'trace_id', str(uuid.uuid4())[:8])
        # 记录详细日志
        logger.error(
            '[%s] Unhandled exception: %s\n%s',
            trace_id, str(exc), traceback.format_exc()
        )
        # 统一 JSON 响应
        body = {
            'code': 50001,
            'message': '服务器内部错误，请稍后重试',
            'trace_id': trace_id,
        }
        if settings.DEBUG:
            body['debug'] = str(exc)
        return JsonResponse(body, status=500)

