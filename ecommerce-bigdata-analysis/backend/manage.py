#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Django命令行管理工具"""

import os
import sys


def main():
    """运行管理任务"""
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "无法导入Django，请确保已安装Django并在虚拟环境中运行"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
