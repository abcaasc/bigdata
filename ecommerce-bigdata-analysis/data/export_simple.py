#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""简化的数据导出脚本"""

import subprocess
import pymysql

MYSQL_CONFIG = {
    'host': '192.168.67.1',
    'port': 3306,
    'user': 'root',
    'password': '20031202',
    'database': 'ecommerce_analysis',
    'charset': 'utf8mb4'
}

def export_table(table_name, hive_sql, mysql_sql, parse_func):
    print(f"\n[导出] {table_name}...")
    try:
        # Hive查询
        proc = subprocess.Popen(
            ['hive', '-e', hive_sql],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            universal_newlines=True
        )
        stdout, stderr = proc.communicate(timeout=120)
        
        lines = stdout.strip().split('\n')
        if len(lines) <= 1:
            print(f"  [INFO] 无数据")
            return 0
        
        # 连接MySQL
        conn = pymysql.connect(**MYSQL_CONFIG)
        cursor = conn.cursor()
        
        rows_inserted = 0
        for line in lines[1:]:
            if not line.strip() or line.startswith('OK') or line.startswith('Time'):
                continue
            parts = line.split('\t')
            try:
                values = parse_func(parts)
                cursor.execute(mysql_sql, values)
                rows_inserted += 1
            except Exception as e:
                # 跳过错误行，不打印警告避免刷屏
                continue
        
        conn.commit()
        cursor.close()
        conn.close()
        print(f"  [OK] 导出 {rows_inserted} 行")
        return rows_inserted
        
    except Exception as e:
        print(f"  [ERROR] {e}")
        return 0

# 只导出用户画像（最关键的数据）
print("=" * 50)
print("  Hive -> MySQL 数据导出（简化版）")
print("=" * 50)

total = export_table(
    'user_portrait',
    'SELECT user_id, user_level, rfm_score FROM ecommerce_ads.ads_user_portrait',
    """INSERT INTO user_portrait (user_id, user_tag, rfm_score, last_active_date)
        VALUES (%s, %s, %s, '2024-11-11')
        ON DUPLICATE KEY UPDATE user_tag=%s, rfm_score=%s""",
    lambda r: (int(float(r[0])), str(r[1]), float(r[2]), str(r[1]), float(r[2]))
)

export_table(
    'product_hotness',
    'SELECT item_id, category_id, total_score, pv_score, buy_score FROM ecommerce_ads.ads_product_hotness LIMIT 100',
    """INSERT INTO product_hotness (product_id, category_id, heat_score, pv_count, buy_count)
        VALUES (%s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE heat_score=%s, pv_count=%s, buy_count=%s""",
    lambda r: (int(float(r[0])), int(float(r[1])), float(r[2]), int(float(r[3])), int(float(r[4])),
               float(r[2]), int(float(r[3])), int(float(r[4])))
)

print(f"\n{'=' * 50}")
print(f"  导出完成！")
print(f"{'=' * 50}")
