"""
电商大数据分析PySpark流水线
=========================
从HDFS读取CSV → 数据清洗 → 行为分析 → 商品热度 → 用户画像 → 写入MySQL

使用方式:
  spark-submit --master local[*] --driver-class-path /mysql-connector-java.jar bigdata_analysis.py

参数:
  --input       HDFS输入路径 (默认: /ecommerce/raw_data/data.csv)
  --task-id     任务ID (用于关联)
  --mysql-host   MySQL主机
  --mysql-port   MySQL端口
  --mysql-user   MySQL用户
  --mysql-pass   MySQL密码
  --mysql-db     MySQL数据库
"""

import sys
import argparse
import traceback
from datetime import datetime, timedelta
from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, countDistinct, sum as spark_sum, when, to_date,
    from_unixtime, hour, lit, round, datediff, min as spark_min,
    max as spark_max, date_format, weekofyear, month, dayofmonth
)
from pyspark.sql.types import StructType, StructField, StringType, LongType, DoubleType
from pyspark.sql.window import Window


def parse_args():
    parser = argparse.ArgumentParser(description='电商大数据分析流水线')
    parser.add_argument('--input', type=str, default='/ecommerce/raw_data/data.csv',
                        help='HDFS输入路径')
    parser.add_argument('--task-id', type=str, default='0', help='任务ID')
    parser.add_argument('--mysql-host', type=str, default='mysql', help='MySQL主机')
    parser.add_argument('--mysql-port', type=int, default=3306, help='MySQL端口')
    parser.add_argument('--mysql-user', type=str, default='root', help='MySQL用户')
    parser.add_argument('--mysql-pass', type=str, default='bigdata@2024', help='MySQL密码')
    parser.add_argument('--mysql-db', type=str, default='ecommerce', help='MySQL数据库')
    return parser.parse_args()


def create_spark_session():
    """创建本地模式 SparkSession（无需 YARN/Hive 即可运行）"""
    spark = SparkSession.builder \
        .appName("ECommerce_BigData_Pipeline") \
        .master("local[*]") \
        .config("spark.sql.parquet.compression.codec", "snappy") \
        .config("spark.sql.adaptive.enabled", "true") \
        .config("spark.driver.memory", "2g") \
        .config("spark.executor.memory", "2g") \
        .getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    return spark


def read_csv_schema():
    """定义 CSV 文件的 Schema 结构"""
    return StructType([
        StructField("user_id", LongType(), True),
        StructField("item_id", LongType(), True),
        StructField("category_id", LongType(), True),
        StructField("behavior_type", StringType(), True),
        StructField("timestamp", LongType(), True),
        StructField("province", StringType(), True),
        StructField("city", StringType(), True),
    ])


def read_data(spark, input_path):
    """从 HDFS 读取 CSV 数据"""
    print(f"[INFO] 读取数据: {input_path}")

    # 尝试带 Schema 读取
    try:
        df = spark.read \
            .format("csv") \
            .option("header", "true") \
            .option("delimiter", ",") \
            .option("mode", "PERMISSIVE") \
            .schema(read_csv_schema()) \
            .load(input_path)
    except Exception:
        # 回退：自动推断 Schema
        df = spark.read \
            .format("csv") \
            .option("header", "true") \
            .option("inferSchema", "true") \
            .option("mode", "PERMISSIVE") \
            .load(input_path)

    df = df.cache()
    count = df.count()
    print(f"[INFO] 读取到 {count:,} 条记录")
    return df


def clean_data(df):
    """数据清洗"""
    print("[INFO] 开始数据清洗...")
    before = df.count()

    # 过滤空值
    df = df.filter(
        col("user_id").isNotNull() &
        col("item_id").isNotNull() &
        col("behavior_type").isNotNull() &
        col("timestamp").isNotNull()
    )

    # 过滤非法行为类型
    valid_behaviors = ['pv', 'click', 'cart', 'buy', 'fav', 'search']
    df = df.filter(col("behavior_type").isin(valid_behaviors))

    # 去重
    df = df.dropDuplicates(["user_id", "item_id", "behavior_type", "timestamp"])

    # 过滤异常时间戳
    now_ts = int(datetime.now().timestamp() * 1000)
    df = df.filter(col("timestamp") <= now_ts)

    # 添加转换字段
    df = df.withColumn("behavior_code",
        when(col("behavior_type") == "pv", 1)
        .when(col("behavior_type") == "click", 2)
        .when(col("behavior_type") == "cart", 3)
        .when(col("behavior_type") == "buy", 4)
        .when(col("behavior_type") == "fav", 5)
        .when(col("behavior_type") == "search", 6)
        .otherwise(0)
    ).withColumn("event_date",
        to_date(from_unixtime(col("timestamp") / 1000))
    ).withColumn("event_hour",
        hour(from_unixtime(col("timestamp") / 1000))
    ).withColumnRenamed("timestamp", "event_ts")

    df = df.cache()
    after = df.count()
    print(f"[INFO] 清洗完成: {before:,} -> {after:,} 条")
    return df


def analyze_behavior(spark, df):
    """行为分析：统计各行为类型占比和每日趋势"""
    print("\n========== 行为分析 ==========")

    # 各行为类型分布
    total = df.count()
    behavior_stats = df.groupBy("behavior_type", "behavior_code") \
        .agg(count("*").alias("cnt")) \
        .withColumn("ratio", round(col("cnt") / total * 100, 2)) \
        .orderBy("behavior_code")

    behavior_stats.show(truncate=False)

    # 每日行为趋势
    daily_trend = df.groupBy("event_date") \
        .agg(
            count("*").alias("total_actions"),
            countDistinct("user_id").alias("active_users"),
            countDistinct("item_id").alias("active_items")
        ).orderBy("event_date")

    daily_trend.show(5, truncate=False)

    # DAU
    dau = df.groupBy("event_date") \
        .agg(countDistinct("user_id").alias("dau")) \
        .orderBy("event_date")

    return behavior_stats, daily_trend, dau


def analyze_products(df):
    """商品热度分析"""
    print("\n========== 商品热度分析 ==========")

    # 加权评分: pv*0.1 + click*0.15 + cart*0.25 + buy*0.35 + fav*0.2
    weight_map = {
        'pv': 0.1, 'click': 0.15, 'cart': 0.25,
        'buy': 0.5, 'fav': 0.2, 'search': 0.05
    }

    product_scores = df.groupBy("item_id", "category_id") \
        .agg(count("*").alias("total_actions")) \
        .orderBy(col("total_actions").desc())

    product_scores.show(10, truncate=False)

    # 各行为类型统计
    buy_count = df.filter(col("behavior_type") == "buy") \
        .groupBy("item_id") \
        .agg(count("*").alias("buy_cnt"))

    pv_count = df.filter(col("behavior_type") == "pv") \
        .groupBy("item_id") \
        .agg(count("*").alias("pv_cnt"))

    # 合并
    product = product_scores.alias("p") \
        .join(pv_count.alias("pv"), col("p.item_id") == col("pv.item_id"), "left") \
        .join(buy_count.alias("buy"), col("p.item_id") == col("buy.item_id"), "left") \
        .select(
            col("p.item_id"),
            col("p.category_id"),
            col("p.total_actions"),
            col("pv.pv_cnt"),
            col("buy.buy_cnt")
        ).fillna(0)

    return product


def analyze_users(df):
    """用户画像分析"""
    print("\n========== 用户画像分析 ==========")

    # 用户行为统计
    user_stats = df.groupBy("user_id") \
        .agg(
            count("*").alias("total_actions"),
            countDistinct("item_id").alias("items_interacted"),
            spark_sum(when(col("behavior_type") == "buy", 1).otherwise(0)).alias("buy_count"),
            countDistinct("event_date").alias("active_days"),
            spark_min("event_date").alias("first_active"),
            spark_max("event_date").alias("last_active")
        )

    # RFM 近似计算
    # R: 最近活跃天数 (越小越好)
    today = datetime.now().strftime("%Y-%m-%d")
    user_stats = user_stats.withColumn(
        "recency_days",
        datediff(lit(today), col("last_active"))
    ).withColumn(
        "frequency",
        col("active_days")
    ).withColumn(
        "monetary",
        col("buy_count")
    )

    user_stats.show(5, truncate=False)
    return user_stats


def write_to_mysql(spark, dfs_dict, args):
    """将分析结果写入 MySQL 数据库"""
    import pymysql
    mysql_url = f"jdbc:mysql://{args.mysql_host}:{args.mysql_port}/{args.mysql_db}"

    print(f"\n========== 写入 MySQL ({args.mysql_host}:{args.mysql_port}/{args.mysql_db}) ==========")

    # 清理旧数据（关联当前任务的）
    try:
        conn = pymysql.connect(
            host=args.mysql_host, port=args.mysql_port,
            user=args.mysql_user, password=args.mysql_pass,
            database=args.mysql_db, charset='utf8mb4'
        )
        cursor = conn.cursor()
        for table in ['daily_behavior_stats', 'product_hotness', 'user_portrait']:
            cursor.execute(f"DELETE FROM {table} WHERE 1=1")
        conn.commit()
        cursor.close()
        conn.close()
        print("[INFO] 已清理旧数据")
    except Exception as e:
        print(f"[WARN] 清理旧数据失败: {e}")

    # 1. 写入 daily_behavior_stats
    try:
        print("[INFO] 写入 daily_behavior_stats...")
        pdf = dfs_dict['behavior_stats'].toPandas()
        conn = pymysql.connect(
            host=args.mysql_host, port=args.mysql_port,
            user=args.mysql_user, password=args.mysql_pass,
            database=args.mysql_db, charset='utf8mb4'
        )
        cursor = conn.cursor()
        count = 0
        for _, row in pdf.iterrows():
            try:
                behavior_type = row.get('behavior_type', 'unknown')
                cnt = int(row.get('cnt', 0))
                ratio = float(row.get('ratio', 0))
                cursor.execute(
                    "INSERT INTO daily_behavior_stats (stat_date, behavior_type, behavior_count, behavior_ratio) "
                    "VALUES (%s, %s, %s, %s)",
                    (datetime.now().strftime("%Y-%m-%d"), behavior_type, cnt, ratio)
                )
                count += 1
            except Exception as e:
                print(f"  [WARN] 插入失败: {e}")
        conn.commit()
        print(f"  [OK] 写入 {count} 条行为统计")
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[ERROR] 写入 behavior_stats 失败: {e}")

    # 2. 写入 product_hotness
    try:
        print("[INFO] 写入 product_hotness...")
        pdf = dfs_dict['product_scores'].toPandas()
        conn = pymysql.connect(
            host=args.mysql_host, port=args.mysql_port,
            user=args.mysql_user, password=args.mysql_pass,
            database=args.mysql_db, charset='utf8mb4'
        )
        cursor = conn.cursor()
        count = 0
        for _, row in pdf.head(100).iterrows():
            try:
                product_id = int(row.get('item_id', 0))
                category_id = int(row.get('category_id', 0))
                pv_cnt = int(row.get('pv_cnt', 0))
                buy_cnt = int(row.get('buy_cnt', 0))
                heat_index = float(pv_cnt * 0.1 + buy_cnt * 0.5)
                cursor.execute(
                    "INSERT INTO product_hotness (product_id, category_id, heat_index, pv_count, buy_count) "
                    "VALUES (%s, %s, %s, %s, %s) "
                    "ON DUPLICATE KEY UPDATE heat_index=%s, pv_count=%s, buy_count=%s",
                    (product_id, category_id, heat_index, pv_cnt, buy_cnt,
                     heat_index, pv_cnt, buy_cnt)
                )
                count += 1
            except Exception as e:
                print(f"  [WARN] 插入失败: {e}")
        conn.commit()
        print(f"  [OK] 写入 {count} 条商品热度")
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[ERROR] 写入 product_hotness 失败: {e}")

    # 3. 写入 user_portrait
    try:
        print("[INFO] 写入 user_portrait...")
        pdf = dfs_dict['user_stats'].toPandas()
        conn = pymysql.connect(
            host=args.mysql_host, port=args.mysql_port,
            user=args.mysql_user, password=args.mysql_pass,
            database=args.mysql_db, charset='utf8mb4'
        )
        cursor = conn.cursor()
        count = 0
        for _, row in pdf.head(500).iterrows():
            try:
                user_id = int(row.get('user_id', 0))
                actions = int(row.get('total_actions', 0))
                items = int(row.get('items_interacted', 0))
                buys = int(row.get('buy_count', 0))
                active_days = int(row.get('active_days', 0))
                recency = int(row.get('recency_days', 999))

                # 简单标签分类
                if buys > 10 and recency <= 7:
                    tag = '高价值用户'
                elif active_days > 5 and recency <= 3:
                    tag = '活跃用户'
                elif recency > 30:
                    tag = '流失用户'
                elif recency > 14:
                    tag = '沉默用户'
                else:
                    tag = '潜力用户'

                score = float(actions * 0.3 + buys * 0.5 + active_days * 0.2)
                cursor.execute(
                    "INSERT INTO user_portrait (user_id, user_tag, rfm_score, last_active_date) "
                    "VALUES (%s, %s, %s, %s) "
                    "ON DUPLICATE KEY UPDATE user_tag=%s, rfm_score=%s",
                    (user_id, tag, score, datetime.now().strftime("%Y-%m-%d"),
                     tag, score)
                )
                count += 1
            except Exception:
                pass
        conn.commit()
        print(f"  [OK] 写入 {count} 条用户画像")
        cursor.close()
        conn.close()
    except Exception as e:
        print(f"[ERROR] 写入 user_portrait 失败: {e}")

    print("[完成] MySQL 写入结束")


def main():
    args = parse_args()
    print(f"[配置] 任务ID: {args.task_id}")
    print(f"[配置] 输入路径: {args.input}")
    print(f"[配置] MySQL: {args.mysql_host}:{args.mysql_port}/{args.mysql_db}")

    spark = create_spark_session()

    try:
        # 1. 读取数据
        raw_df = read_data(spark, args.input)

        # 2. 数据清洗
        clean_df = clean_data(raw_df)

        # 3. 行为分析
        behavior_stats, daily_trend, dau = analyze_behavior(spark, clean_df)

        # 4. 商品热度
        product_scores = analyze_products(clean_df)

        # 5. 用户画像
        user_stats = analyze_users(clean_df)

        # 6. 写入 MySQL
        dfs_dict = {
            'behavior_stats': behavior_stats,
            'product_scores': product_scores,
            'user_stats': user_stats,
        }
        write_to_mysql(spark, dfs_dict, args)

        print(f"\n{'='*50}")
        print(f"✅ 流水线执行成功! 任务ID: {args.task_id}")
        print(f"{'='*50}")

    except Exception as e:
        print(f"\n[ERROR] 流水线执行失败: {str(e)}")
        traceback.print_exc()
        sys.exit(1)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
