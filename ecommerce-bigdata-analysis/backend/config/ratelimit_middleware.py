"""
登录限流中间件 — 基于 IP 的简单限流
"""
import time
from django.core.cache import cache
from django.http import JsonResponse


class LoginRateLimitMiddleware:
    """
    登录接口限流：同一 IP 5 次失败后锁定 30 分钟
    """
    def __init__(self, get_response):
        self.get_response = get_response
        self.login_paths = ['/auth/login/', '/api/login/']

    def __call__(self, request):
        if request.method == 'POST' and request.path in self.login_paths:
            ip = self._get_client_ip(request)
            cache_key = f'login_failures_{ip}'
            
            # 检查是否被锁定
            lock_key = f'login_locked_{ip}'
            if cache.get(lock_key):
                return JsonResponse({
                    'code': 42901,
                    'message': '登录失败次数过多，请 30 分钟后重试',
                    'details': {},
                    'trace_id': getattr(request, 'trace_id', ''),
                }, status=429)

            response = self.get_response(request)

            # 登录失败计数
            if response.status_code in (400, 401):
                failures = cache.get(cache_key, 0) + 1
                cache.set(cache_key, failures, 1800)  # 30分钟过期
                if failures >= 5:
                    cache.set(lock_key, True, 1800)  # 锁定30分钟
                    cache.delete(cache_key)
            # 登录成功清除计数
            elif response.status_code == 200:
                cache.delete(cache_key)
                cache.delete(lock_key)

            return response

        return self.get_response(request)

    def _get_client_ip(self, request):
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        if xff:
            return xff.split(',')[0].strip()
        return request.META.get('REMOTE_ADDR', '')
