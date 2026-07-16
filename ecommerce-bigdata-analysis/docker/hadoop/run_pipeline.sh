#!/bin/bash
# ===== Hadoop 大数据分析流水线启动脚本 =====
# 由后端通过 SSH 调用，在 Hadoop 容器中执行
#
# 参数:
#   $1: task_id        (任务ID)
#   $2: hdfs_path      (HDFS 上的文件路径)
#   $3: original_filename (原始文件名)
#   $4: mysql_host
#   $5: mysql_port
#   $6: mysql_user
#   $7: mysql_pass
#   $8: mysql_db
#
# 运行流程:
#   1. 通过 HDFS CLI 确保文件已上传
#   2. 运行 PySpark 分析作业（bigdata_analysis.py）
#   3. 结果写入 MySQL
# ============================================

set -e

TASK_ID="${1:-unknown}"
HDFS_PATH="${2:-/ecommerce/raw_data/data.csv}"
FILENAME="${3:-data.csv}"
MYSQL_HOST="${4:-mysql}"
MYSQL_PORT="${5:-3306}"
MYSQL_USER="${6:-root}"
MYSQL_PASS="${7:-bigdata@2024}"
MYSQL_DB="${8:-ecommerce}"

echo "========================================"
echo " Hadoop 大数据分析流水线"
echo "========================================"
echo "任务ID:      $TASK_ID"
echo "HDFS路径:    $HDFS_PATH"
echo "文件名:      $FILENAME"
echo "MySQL:       $MYSQL_HOST:$MYSQL_PORT/$MYSQL_DB"
echo "========================================"

# 0. 设置环境变量
export JAVA_HOME=/usr/lib/jvm/java-8-openjdk-amd64
export HADOOP_HOME=/opt/hadoop
export PATH=$PATH:$JAVA_HOME/bin:$HADOOP_HOME/bin:$HADOOP_HOME/sbin

# 1. 验证 HDFS 上文件存在
echo ""
echo "[步骤 1/4] 验证 HDFS 文件..."
if hdfs dfs -test -f "$HDFS_PATH" 2>/dev/null; then
    FILE_SIZE=$(hdfs dfs -du "$HDFS_PATH" | awk '{print $1}')
    echo "  ✅ 文件已存在: $HDFS_PATH (${FILE_SIZE} bytes)"
else
    echo "  ❌ 文件不存在: $HDFS_PATH"
    echo "  ⏳ 尝试从共享卷上传..."
    SHARED_FILE="/data/upload/${TASK_ID}_${FILENAME}"
    if [ -f "$SHARED_FILE" ]; then
        hdfs dfs -mkdir -p $(dirname "$HDFS_PATH")
        hdfs dfs -put -f "$SHARED_FILE" "$HDFS_PATH"
        echo "  ✅ 已从共享卷上传"
    else
        echo "  ❌ 共享卷中也没有文件: $SHARED_FILE"
        echo "  📋 列出共享卷内容:"
        ls -la /data/upload/ 2>/dev/null || echo "      (目录为空)"
    fi
fi

# 2. 检查 PySpark 是否可用
echo ""
echo "[步骤 2/4] 检查 PySpark 环境..."
if command -v spark-submit &> /dev/null; then
    echo "  ✅ spark-submit 可用"
elif [ -f /usr/local/bin/spark-submit ]; then
    export PATH=$PATH:/usr/local/bin
    echo "  ✅ spark-submit 已找到"
elif python3 -c "import pyspark" 2>/dev/null; then
    echo "  ✅ PySpark Python 包可用 (使用 python3 -m pyspark)"
else
    echo "  ⚠️  PySpark 未安装，尝试安装..."
    pip3 install pyspark pandas pymysql --quiet 2>&1 | tail -1
fi

# 3. 运行 PySpark 分析作业
echo ""
echo "[步骤 3/4] 运行 PySpark 分析..."
PYSPARK_SCRIPT="/pyspark-jobs/bigdata_analysis.py"
if [ ! -f "$PYSPARK_SCRIPT" ]; then
    echo "  ⚠️  脚本不存在: $PYSPARK_SCRIPT"
    # 尝试从其他位置查找
    find / -name "bigdata_analysis.py" 2>/dev/null | head -3
fi

# 使用 python3 直接运行 PySpark（比 spark-submit 更稳定）
cd /pyspark-jobs
echo "  📋 工作目录: $(pwd)"
echo "  📋 Python: $(which python3)"
echo ""

# 先尝试用 python3 + findspark 运行
# 如果不行，用 spark-submit 运行
if command -v spark-submit &> /dev/null; then
    echo "  使用 spark-submit 提交..."
    spark-submit \
        --master "local[*]" \
        --driver-memory 2g \
        "$PYSPARK_SCRIPT" \
        --input "$HDFS_PATH" \
        --task-id "$TASK_ID" \
        --mysql-host "$MYSQL_HOST" \
        --mysql-port "$MYSQL_PORT" \
        --mysql-user "$MYSQL_USER" \
        --mysql-pass "$MYSQL_PASS" \
        --mysql-db "$MYSQL_DB" 2>&1
    SPARK_EXIT=$?
else
    echo "  使用 python3 直接运行..."
    python3 "$PYSPARK_SCRIPT" \
        --input "hdfs://localhost:9000$HDFS_PATH" \
        --task-id "$TASK_ID" \
        --mysql-host "$MYSQL_HOST" \
        --mysql-port "$MYSQL_PORT" \
        --mysql-user "$MYSQL_USER" \
        --mysql-pass "$MYSQL_PASS" \
        --mysql-db "$MYSQL_DB" 2>&1
    SPARK_EXIT=$?
fi

if [ $SPARK_EXIT -ne 0 ]; then
    echo ""
    echo "❌ PySpark 分析执行失败 (exit code: $SPARK_EXIT)"
    exit $SPARK_EXIT
fi

echo ""
echo "[步骤 4/4] 验证 MySQL 写入结果..."
python3 -c "
import pymysql
try:
    conn = pymysql.connect(host='$MYSQL_HOST', port=$MYSQL_PORT, user='$MYSQL_USER', password='$MYSQL_PASS', database='$MYSQL_DB', charset='utf8mb4')
    cursor = conn.cursor()
    for table in ['daily_behavior_stats', 'product_hotness', 'user_portrait']:
        cursor.execute(f'SELECT COUNT(*) FROM {table}')
        cnt = cursor.fetchone()[0]
        print(f'  📊 {table}: {cnt} 条记录')
    cursor.close()
    conn.close()
    print('  ✅ MySQL 写入验证通过')
except Exception as e:
    print(f'  ⚠️  MySQL 验证失败: {e}')
"

echo ""
echo "========================================"
echo " ✅ 流水线执行完成!"
echo "========================================"
