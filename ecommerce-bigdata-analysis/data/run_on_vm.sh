#!/bin/bash
# =============================================
# 在虚拟机上运行数据生成和PySpark作业
# 在 hadoop 用户下执行
# =============================================

set -e

PROJECT_DIR=~/ecommerce-bigdata-analysis
echo "=========================================="
echo "  大数据分析作业运行脚本"
echo "=========================================="

# -------- 1. 配置 Hadoop 环境 --------
source ~/.bashrc

# -------- 2. 创建 Hive 数据库和表 --------
echo "[1/5] 在 Hive 中创建数据库和表..."
# 检查 HDFS 是否启动
hdfs dfsadmin -report &>/dev/null || { echo "错误: HDFS 未启动"; exit 1; }

hive -e "CREATE DATABASE IF NOT EXISTS ecommerce_ods;"
hive -e "CREATE DATABASE IF NOT EXISTS ecommerce_dwd;"
hive -e "CREATE DATABASE IF NOT EXISTS ecommerce_dws;"
hive -e "CREATE DATABASE IF NOT EXISTS ecommerce_ads;"

# 导入 Hive DDL 建表
hive -f $PROJECT_DIR/hadoop-scripts/hive-ddl/01_ods_tables.sql
hive -f $PROJECT_DIR/hadoop-scripts/hive-ddl/02_dwd_tables.sql
hive -f $PROJECT_DIR/hadoop-scripts/hive-ddl/03_dws_tables.sql
hive -f $PROJECT_DIR/hadoop-scripts/hive-ddl/04_ads_tables.sql

echo "  Hive 表创建完成"

# -------- 3. 生成模拟数据 --------
echo "[2/5] 生成 100 万条模拟数据..."
cd $PROJECT_DIR/data
python3 generate_data.py --output /tmp/ecommerce_data 2>&1 | tail -5

# -------- 4. 上传数据到 HDFS --------
echo "[3/5] 上传数据到 HDFS..."
hdfs dfs -mkdir -p /ecommerce/raw_data
hdfs dfs -put -f /tmp/ecommerce_data/*.csv /ecommerce/raw_data/
echo "  数据上传完成"

# -------- 5. 执行 PySpark 作业 --------
echo "[4/5] 执行 PySpark 作业..."

# 5.1 数据清洗
echo "  -> 数据清洗..."
spark-submit \
    --master yarn \
    --deploy-mode client \
    --num-executors 1 \
    --executor-memory 1g \
    --executor-cores 1 \
    $PROJECT_DIR/pyspark-jobs/data_cleaning.py \
    --input /ecommerce/raw_data \
    --output /ecommerce/dwd

# 5.2 行为分析
echo "  -> 用户行为分析..."
spark-submit \
    --master yarn \
    --deploy-mode client \
    --num-executors 1 \
    --executor-memory 1g \
    $PROJECT_DIR/pyspark-jobs/user_behavior_analysis.py \
    --input /ecommerce/dwd

# 5.3 用户画像
echo "  -> 用户画像构建..."
spark-submit \
    --master yarn \
    --deploy-mode client \
    --num-executors 1 \
    --executor-memory 1g \
    $PROJECT_DIR/pyspark-jobs/user_portrait.py \
    --input /ecommerce/dwd

# 5.4 商品热度
echo "  -> 商品热度分析..."
spark-submit \
    --master yarn \
    --deploy-mode client \
    --num-executors 1 \
    --executor-memory 1g \
    $PROJECT_DIR/pyspark-jobs/product_hotness.py \
    --input /ecommerce/dwd

# 5.5 漏斗分析
echo "  -> 转化漏斗分析..."
spark-submit \
    --master yarn \
    --deploy-mode client \
    --num-executors 1 \
    --executor-memory 1g \
    $PROJECT_DIR/pyspark-jobs/funnel_analysis.py \
    --input /ecommerce/dwd

# -------- 6. 导出结果到 MySQL --------
echo "[5/5] 导出分析结果到 MySQL (本机的 ecommerce_analysis 数据库)..."
echo "  请确保本机 MySQL 已开启远程连接权限"
echo "  MySQL: root / 20031202 @ 192.168.67.1(宿主机)"

# 将Hive查询结果导出为CSV，通过Python脚本写入MySQL
python3 << 'PYEOF'
import subprocess
import pymysql

# MySQL 连接配置（宿主机）
mysql_config = {
    'host': '192.168.67.1',  # 宿主机IP（虚拟机网关）
    'port': 3306,
    'user': 'root',
    'password': '20031202',
    'database': 'ecommerce_analysis',
    'charset': 'utf8mb4'
}

try:
    conn = pymysql.connect(**mysql_config)
    cursor = conn.cursor()
    print("  MySQL 连接成功!")
    
    # 1. 导入每日行为统计
    print("  导入每日行为统计...")
    result = subprocess.run([
        'hive', '-e', 
        "SELECT dt, behavior_type, behavior_count, user_count FROM ecommerce_ads.ads_daily_behavior"
    ], capture_output=True, text=True)
    
    rows = result.stdout.strip().split('\n')[1:-1]  # 跳过表头和分隔线
    for row in rows:
        parts = row.split('\t')
        if len(parts) >= 4:
            cursor.execute(
                "INSERT INTO daily_behavior_stats (date, behavior_type, behavior_count, user_count) "
                "VALUES (%s, %s, %s, %s) ON DUPLICATE KEY UPDATE behavior_count=%s, user_count=%s",
                (parts[0], parts[1], int(parts[2]), int(parts[3]), int(parts[2]), int(parts[3]))
            )
    
    # 2. 导入用户画像
    print("  导入用户画像...")
    result = subprocess.run([
        'hive', '-e', 
        "SELECT user_id, user_tag, rfm_score, last_active_date FROM ecommerce_ads.ads_user_portrait"
    ], capture_output=True, text=True)
    
    rows = result.stdout.strip().split('\n')[1:-1]
    for row in rows:
        parts = row.split('\t')
        if len(parts) >= 3:
            cursor.execute(
                "INSERT INTO user_portrait (user_id, user_tag, rfm_score, last_active_date) "
                "VALUES (%s, %s, %s, %s) ON DUPLICATE KEY UPDATE user_tag=%s, rfm_score=%s",
                (int(parts[0]), parts[1], float(parts[2]), parts[3] if len(parts) > 3 else None,
                 parts[1], float(parts[2]))
            )
    
    # 3. 导入商品热度
    print("  导入商品热度...")
    result = subprocess.run([
        'hive', '-e', 
        "SELECT item_id, category_id, heat_score, pv_count, buy_count FROM ecommerce_ads.ads_product_hotness"
    ], capture_output=True, text=True)
    
    rows = result.stdout.strip().split('\n')[1:-1]
    for row in rows:
        parts = row.split('\t')
        if len(parts) >= 4:
            cursor.execute(
                "INSERT INTO product_hotness (product_id, category_id, heat_score, pv_count, buy_count) "
                "VALUES (%s, %s, %s, %s, %s) ON DUPLICATE KEY UPDATE heat_score=%s, pv_count=%s, buy_count=%s",
                (int(parts[0]), int(parts[1]), float(parts[2]), int(parts[3]), int(parts[4]) if len(parts) > 4 else 0,
                 float(parts[2]), int(parts[3]), int(parts[4]) if len(parts) > 4 else 0)
            )
    
    # 4. 导入漏斗分析
    print("  导入漏斗分析...")
    result = subprocess.run([
        'hive', '-e', 
        "SELECT funnel_stage, user_count, conversion_rate, category_id FROM ecommerce_ads.ads_funnel_analysis"
    ], capture_output=True, text=True)
    
    rows = result.stdout.strip().split('\n')[1:-1]
    for row in rows:
        parts = row.split('\t')
        if len(parts) >= 3:
            cursor.execute(
                "INSERT INTO funnel_analysis (stage_name, user_count, conversion_rate, category_id) "
                "VALUES (%s, %s, %s, %s) ON DUPLICATE KEY UPDATE user_count=%s, conversion_rate=%s",
                (parts[0], int(parts[1]), float(parts[2]), parts[3] if len(parts) > 3 else 'all',
                 int(parts[1]), float(parts[2]))
            )
    
    # 5. 导入留存分析
    print("  导入留存分析...")
    result = subprocess.run([
        'hive', '-e', 
        "SELECT dt, retention_type, retention_rate FROM ecommerce_ads.ads_user_retention"
    ], capture_output=True, text=True)
    
    rows = result.stdout.strip().split('\n')[1:-1]
    for row in rows:
        parts = row.split('\t')
        if len(parts) >= 3:
            cursor.execute(
                "INSERT INTO user_retention (date, retention_type, retention_rate) "
                "VALUES (%s, %s, %s) ON DUPLICATE KEY UPDATE retention_rate=%s",
                (parts[0], parts[1], float(parts[2]), float(parts[2]))
            )
    
    conn.commit()
    cursor.close()
    conn.close()
    print("  数据导入 MySQL 完成!")
except Exception as e:
    print(f"  连接 MySQL 失败: {e}")
    print("  请手动配置 MySQL 远程访问后重试")
PYEOF

echo ""
echo "=========================================="
echo "  所有作业执行完成！"
echo "  数据已写入 Hive 表并同步到 MySQL"
echo "  现在可以启动 Django 后端和 Vue 前端查看结果"
echo "=========================================="
