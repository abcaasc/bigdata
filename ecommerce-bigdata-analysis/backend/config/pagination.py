# -*- coding: utf-8 -*-
"""
自定义分页器。
支持前端通过 `page` 和 `page_size` 参数控制分页。
"""

from rest_framework.pagination import PageNumberPagination


class CustomPageNumberPagination(PageNumberPagination):
    """支持前端自定义每页条数的分页器"""
    page_size_query_param = 'page_size'
    max_page_size = 100
