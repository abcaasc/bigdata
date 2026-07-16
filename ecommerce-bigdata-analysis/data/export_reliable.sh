#!/bin/bash

echo "[1] 导出用户画像..."
mkdir -p /tmp/export
rm -f /tmp/export_portrait.csv /tmp/export_hotness.csv

hive -e "INSERT OVERWRITE LOCAL DIRECTORY '/tmp/export/portrait' ROW FORMAT DELIMITED FIELDS TERMINATED BY ',' SELECT user_id, user_level, rfm_score FROM ecommerce_ads.ads_user_portrait;" 2>/dev/null
for f in /tmp/export/portrait/*; do cat "$f" >> /tmp/export_portrait.csv 2>/dev/null; done

echo "[2] 导出商品热度..."
hive -e "INSERT OVERWRITE LOCAL DIRECTORY '/tmp/export/hotness' ROW FORMAT DELIMITED FIELDS TERMINATED BY ',' SELECT item_id, category_id, total_score, pv_score, buy_score FROM ecommerce_ads.ads_product_hotness LIMIT 100;" 2>/dev/null
for f in /tmp/export/hotness/*; do cat "$f" >> /tmp/export_hotness.csv 2>/dev/null; done

echo "[3] 导入MySQL..."
python3 -c "
import pymysql
conn = pymysql.connect(host='192.168.67.1', port=3306, user='root', password='20031202', database='ecommerce_analysis', charset='utf8mb4')
cur = conn.cursor()
cnt = 0
try:
    with open('/tmp/export_portrait.csv') as f:
        for line in f:
            line = line.strip()
            if not line: continue
            p = line.split(',')
            if len(p) >= 3:
                try:
                    cur.execute('INSERT INTO user_portrait (user_id, user_tag, rfm_score, last_active_date) VALUES (%s,%s,%s,\"2024-11-11\") ON DUPLICATE KEY UPDATE user_tag=%s, rfm_score=%s', [int(float(p[0])), p[1], float(p[2]), p[1], float(p[2])])
                    cnt += 1
                except: pass
    conn.commit()
    print(f'用户画像导入: {cnt} 行')
except: print('画像文件未找到')

cnt = 0
try:
    with open('/tmp/export_hotness.csv') as f:
        for line in f:
            line = line.strip()
            if not line: continue
            p = line.split(',')
            if len(p) >= 5:
                try:
                    cur.execute('INSERT INTO product_hotness (product_id, category_id, heat_score, pv_count, buy_count) VALUES (%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE heat_score=%s, pv_count=%s, buy_count=%s', [int(float(p[0])), int(float(p[1])), float(p[2]), int(float(p[3])), int(float(p[4])), float(p[2]), int(float(p[3])), int(float(p[4]))])
                    cnt += 1
                except: pass
    conn.commit()
    print(f'商品热度导入: {cnt} 行')
except: print('热度文件未找到')

cur.close(); conn.close()
print('完成!')
"
