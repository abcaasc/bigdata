# -*- coding: utf-8 -*-
"""
Django ORM模块配置。
设置MySQL驱动的默认使用方式。
"""
import pymysql

pymysql.install_as_MySQLdb()
