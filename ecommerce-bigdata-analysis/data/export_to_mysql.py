#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将 Hive ADS 层分析结果导出到宿主机 MySQL（Django 后端数据库）

功能：
  - 从 Hive ADS 表查询分析结果
  - 字段名映射为 Django 模型所定义的字段
  - 写入宿主机 MySQL（Django 的 ecommerce_analysis 库）

用法：
  在虚拟机上以 hadoop 用户执行：
    python3 export_to_mysql.py

Hive ADS 表 → Django Model 映射关系：
  ads_user_portrait    → UserPortrait (user_id, tag, score, last_active)
  ads_product_hotness    → ProductHotness (product_id, product_name, category, heat_index, period, stat_date)
  ads_funnel_analysis    → FunnelAnalysis (category, stage_name, user_count, conversion_rate, stat_date)
"""

import subprocess
import pymysql
from datetime import datetime

# ==================== 配置 ====================
MYSQL_HOST = '192.168.67.1'     # 宿主机 IP（虚拟机网关）
MYSQL_PORT = 3306
MYSQL_USER = 'root'
MYSQL_PASS = '20031202'
MYSQL_DB = 'ecommerce_analysis'  # Django backend 使用的数据库


def connect_mysql():
    """连接宿主机 MySQL"""
    try:
        conn = pymysql.connect(
            host=MYSQL_HOST, port=MYSQL_PORT,
            user=MYSQL_USER, password=MYSQL_PASS,
            database=MYSQL_DB, charset='utf8mb4'
        )
        print(f"[OK] MySQL 连接成功: {MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}")
        return conn
    except Exception as e:
        print(f"[ERROR] MySQL 连接失败: {e}")
        print("请确保宿主机已授权虚拟机访问:")
        print("  GRANT ALL PRIVILEGES ON ecommerce_analysis.* TO 'root'@'192.168.67.%' IDENTIFIED BY '20031202'; FLUSH PRIVILEGES;")
        return None


def run_hive_query(sql):
    """执行 Hive 查询，返回解析后的行列表"""
    print(f"  [Hive] 执行查询...")
    result = subprocess.run(
        ['hive', '-e', sql],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        universal_newlines=True, timeout=120
    )
    if result.returncode != 0:
        print(f"  [WARN] Hive 查询失败: {result.stderr[:200]}")
        return []

    lines = result.stdout.strip().split('\n')
    # 过滤 Hive 输出中的信息行
    data_lines = []
    for line in lines:
        stripped = line.strip()
        if (not stripped or stripped.startswith('OK')
                or stripped.startswith('Time taken')
                or stripped.startswith('WARN')
                or stripped.startswith('Logging')):
            continue
        data_lines.append(stripped)

    if not data_lines:
        print(f"  [INFO] 无数据返回")
        return []

    print(f"  [OK] 查询到 {len(data_lines)} 行数据")
    return data_lines


# ============================================================
# 1. 导出 user_portrait → UserPortrait
#    Hive 列: user_id, recency_days, frequency, monetary,
#              rfm_score, user_level, preferred_cat, active_hour,
#              active_weekday, buy_to_pv_rate, tags, update_time
#    Django :  user_id, tag, score, last_active
# ============================================================
EXPORT_USER_PORTRAIT = {
    'hive_sql': """
        SELECT user_id, rfm_score, user_level, tags, update_time
        FROM ecommerce_ads.ads_user_portrait
    """,
    'mysql_insert': """
        INSERT INTO user_portrait (user_id, tag, score, last_active)
        VALUES (%s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE tag=VALUES(tag), score=VALUES(score), last_active=VALUES(last_active)
    """,
    'parse': lambda r: (
        int(r[0]),                    # user_id
        r[2] or r[3] or '普通用户',    # tag ← user_level, fallback tags, fallback '普通用户'
        float(r[1]),                   # score ← rfm_score
        r[4] if len(r) > 4 else datetime.now().strftime('%Y-%m-%d %H:%M:%S')  # last_active ← update_time
    ),
}


# ============================================================
# 2. 导出 product_hotness → ProductHotness
#    Hive 列: item_id, category_id, product_name, total_score,
#              pv_score, click_score, cart_score, buy_score,
#              fav_score, search_score, hot_rank, category_rank,
#              trend_direction, update_time, dt
#    Django :  product_id, product_name, category, heat_index,
#              period, stat_date
# ============================================================
EXPORT_PRODUCT_HOTNESS = {
    'hive_sql': """
        SELECT item_id, category_id, product_name, total_score, dt
        FROM ecommerce_ads.ads_product_hotness
    """,
    'mysql_insert': """
        INSERT INTO product_hotness (product_id, product_name, category, heat_index, period, stat_date)
        VALUES (%s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            product_name=VALUES(product_name),
            category=VALUES(category),
            heat_index=VALUES(heat_index),
            period=VALUES(period),
            stat_date=VALUES(stat_date)
    """,
    'parse': lambda r: (
        int(r[0]),                # product_id ← item_id
        r[2] or f'商品{r[0]}',     # product_name
        str(r[1]),                 # category ← category_id (转为字符串)
        float(r[3]),               # heat_index ← total_score
        'daily',                   # period（固定为 daily）
        r[4] if len(r) > 4 else datetime.now().strftime('%Y-%m-%d')  # stat_date ← dt
    ),
}


# ============================================================
# 3. 导出 funnel_analysis → FunnelAnalysis
#    Hive 行（dimension_type='overall'）包含 pv/click/cart/buy 各阶段用户数
#    需拆分为 4 行插入 Django（每阶段一行）
#    Django :  category, stage_name, user_count, conversion_rate, stat_date
# ============================================================
EXPORT_FUNNEL_ANALYSIS = {
    'hive_sql': """
        SELECT funnel_date, pv_users, click_users, cart_users, buy_users,
               pv_to_click_rate, click_to_cart_rate, cart_to_buy_rate, pv_to_buy_rate
        FROM ecommerce_ads.ads_funnel_analysis
        WHERE dimension_type = 'overall'
    """,
    'mysql_insert': """
        INSERT INTO funnel_analysis (category, stage_name, user_count, conversion_rate, stat_date)
        VALUES (%s, %s, %s, %s, %s)
    """,
    # 返回多行：从一条 Hive 数据生成 4 条漏斗阶段行
    'parse_multi': lambda r: [
        (
            'all',                                           # category
            '浏览',                                           # stage_name
            int(r[1]),                                       # user_count ← pv_users
            100.0,                                           # conversion_rate（初始阶段为 100%）
            r[0],                                            # stat_date ← funnel_date
        ),
        (
            'all',
            '点击',
            int(r[2]),                                       # click_users
            float(r[5]) * 100 if r[5] else 0.0,              # conversion_rate ← pv_to_click_rate（转百分比）
            r[0],
        ),
        (
            'all',
            '加购',
            int(r[3]),                                       # cart_users
            float(r[6]) * 100 if r[6] else 0.0,              # conversion_rate ← click_to_cart_rate
            r[0],
        ),
        (
            'all',
            '购买',
            int(r[4]),                                       # buy_users
            float(r[7]) * 100 if r[7] else 0.0,              # conversion_rate ← cart_to_buy_rate
            # Hive 列: r[5]=pv_to_click, r[6]=click_to_cart, r[7]=cart_to_buy, r[8]=pv_to_buy
            r[0],
        ),
    ],
}


def export_table(conn, table_name, config):
    """导出单张表：Hive 查询 → 字段映射 → MySQL 写入"""
    print(f"\n{'='*50}")
    print(f"  [导出] {table_name}")
    print(f"{'='*50}")

    rows = run_hive_query(config['hive_sql'])
    if not rows:
        return 0

    cursor = conn.cursor()
    inserted = 0

    for line in rows:
        parts = line.split('\t')
        try:
            if 'parse_multi' in config:
                # 一条 Hive 数据生成多条 MySQL 行
                for values in config['parse_multi'](parts):
                    cursor.execute(config['mysql_insert'], values)
                    inserted += 1
            else:
                values = config['parse'](parts)
                cursor.execute(config['mysql_insert'], values)
                inserted += 1
        except Exception as e:
            line_preview = line[:60]
            print(f"  [WARN] 行解析失败: {line_preview}... | {e}")

    conn.commit()
    cursor.close()
    print(f"  [OK] 成功导出 {inserted} 行")
    return inserted


def main():
    """主流程：依次导出各表"""
    print("=" * 60)
    print("   Hive ADS → MySQL（Django）数据导出工具")
    print(f"   执行时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    conn = connect_mysql()
    if not conn:
        return

    total = 0

    # 按顺序导出各表
    total += export_table(conn, 'user_portrait', EXPORT_USER_PORTRAIT)
    total += export_table(conn, 'product_hotness', EXPORT_PRODUCT_HOTNESS)
    total += export_table(conn, 'funnel_analysis', EXPORT_FUNNEL_ANALYSIS)

    conn.close()

    print(f"\n{'='*60}")
    print(f"   导出完成！共 {total} 行数据导入 MySQL ({MYSQL_DB})")
    print(f"{'='*60}")


if __name__ == '__main__':
    main()
