#!/usr/bin/env python3
"""使用PySpark读取Hive并写入MySQL"""

from pyspark.sql import SparkSession
import pymysql

MYSQL_HOST = '192.168.67.1'

spark = SparkSession.builder.appName("ExportToMySQL").enableHiveSupport().getOrCreate()
print("========== Hive -> MySQL 导出 ==========\n")

# 1. 用户画像
print("[1] 导出用户画像...")
df = spark.sql("SELECT user_id, user_level, rfm_score FROM ecommerce_ads.ads_user_portrait")
count = df.count()
print(f"  读取到 {count} 条")
pdf = df.toPandas()

conn = pymysql.connect(host=MYSQL_HOST, port=3306, user='root', password='20031202', database='ecommerce_analysis', charset='utf8mb4')
cursor = conn.cursor()
cnt = 0
for _, r in pdf.iterrows():
    try:
        cursor.execute("INSERT INTO user_portrait (user_id, user_tag, rfm_score, last_active_date) VALUES (%s,%s,%s,'2024-11-11') ON DUPLICATE KEY UPDATE user_tag=%s, rfm_score=%s", [int(r['user_id']), str(r['user_level']), float(r['rfm_score']), str(r['user_level']), float(r['rfm_score'])])
        cnt += 1
    except: pass
conn.commit()
print(f"  成功导入 {cnt} 行\n")

# 2. 商品热度
print("[2] 导出商品热度...")
df2 = spark.sql("SELECT item_id, category_id, total_score, pv_score, buy_score FROM ecommerce_ads.ads_product_hotness LIMIT 100")
cnt2 = 0
for _, r in df2.toPandas().iterrows():
    try:
        cursor.execute("INSERT INTO product_hotness (product_id, category_id, heat_score, pv_count, buy_count) VALUES (%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE heat_score=%s, pv_count=%s, buy_count=%s", [int(r['item_id']), int(r['category_id']), float(r['total_score']), int(r['pv_score']), int(r['buy_score']), float(r['total_score']), int(r['pv_score']), int(r['buy_score'])])
        cnt2 += 1
    except: pass
conn.commit()
print(f"  成功导入 {cnt2} 行\n")

cursor.close(); conn.close(); spark.stop()
print(f"导出完成!")
