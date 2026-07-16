# -*- coding: utf-8 -*-
"""
统一错误码与异常类
"""
from rest_framework.exceptions import APIException


class ErrorCode:
    """错误码枚举"""
    # 参数校验 400xx
    PARAM_REQUIRED = 40001
    PARAM_INVALID = 40002
    PARAM_TYPE = 40003
    FILE_EMPTY = 40010
    FILE_TYPE = 40011
    FILE_SIZE = 40012
    FILE_MAGIC = 40013

    # 认证 401xx
    TOKEN_EXPIRED = 40101
    TOKEN_INVALID = 40102
    LOGIN_FAILED = 40103
    PASSWORD_WEAK = 40104
    ACCOUNT_DISABLED = 40105

    # 权限 403xx
    PERMISSION_DENIED = 40301

    # 资源 404xx
    NOT_FOUND = 40401
    DATASET_NOT_FOUND = 40402
    TASK_NOT_FOUND = 40403

    # 服务器 500xx
    SERVER_ERROR = 50001
    IMPORT_FAILED = 50010
    ANALYSIS_FAILED = 50011
    EXPORT_FAILED = 50012

    # 第三方 501xx
    DB_ERROR = 50101
    SPARK_ERROR = 50102

    MSG = {
        PARAM_REQUIRED: "缺少必填参数",
        PARAM_INVALID: "参数值不合法",
        PARAM_TYPE: "参数类型错误",
        FILE_EMPTY: "文件内容为空",
        FILE_TYPE: "不支持的文件格式",
        FILE_SIZE: "文件大小超出限制",
        FILE_MAGIC: "文件格式校验失败",
        TOKEN_EXPIRED: "令牌已过期",
        TOKEN_INVALID: "令牌无效",
        LOGIN_FAILED: "用户名或密码错误",
        PASSWORD_WEAK: "密码强度不足",
        ACCOUNT_DISABLED: "账户已被禁用",
        PERMISSION_DENIED: "权限不足",
        NOT_FOUND: "资源不存在",
        DATASET_NOT_FOUND: "数据集不存在",
        TASK_NOT_FOUND: "任务不存在",
        SERVER_ERROR: "服务器内部错误",
        IMPORT_FAILED: "数据导入失败",
        ANALYSIS_FAILED: "分析执行失败",
        EXPORT_FAILED: "导出失败",
        DB_ERROR: "数据库异常",
        SPARK_ERROR: "Spark 计算异常",
    }


class BusinessException(APIException):
    """业务异常 — 携带 error_code 和 details"""

    def __init__(self, error_code, detail=None, status_code=400, details_data=None):
        self.error_code = error_code
        self.detail = detail or ErrorCode.MSG.get(error_code, "未知错误")
        self.status_code = status_code
        self.details_data = details_data or {}
        super().__init__(self.detail)
