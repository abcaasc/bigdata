"""
数据清洗PySpark任务
====================
功能说明：
  1. 从HDFS读取原始CSV数据
  2. 清洗：去重、过滤空值、标准化时间戳、过滤行为类型
  3. 转换：行为类型编码（pv=1,click=2,cart=3,buy=4,fav=5,search=6）
  4. 写入清洗后数据到HDFS parquet格式并加载到Hive DWD表

运行方式：
  spark-submit --master yarn --deploy-mode cluster data_cleaning.py

输入：HDFS上的CSV文件（由generate_data.py生成）
输出：Hive DWD层 dwd_user_behavior_detail 表（Parquet格式，按日期分区）
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import col, when, to_date, from_unixtime, hour, lit
from pyspark.sql.types import StructType, StructField, StringType, LongType
import sys
import argparse
import traceback
from datetime import datetime

# ==================== 配置参数 ====================
HDFS_INPUT_PATH = "/ecommerce/raw_data/user_behavior.csv"   # HDFS上原始CSV路径
HIVE_DATABASE = "ecommerce_dwd"                             # Hive DWD数据库名
HIVE_TABLE = "dwd_user_behavior_detail"                     # Hive DWD表名

# 合法的行为类型列表
VALID_BEHAVIORS = ['pv', 'click', 'cart', 'buy', 'fav', 'search']


def create_spark_session() -> SparkSession:
    """
    创建SparkSession，启用Hive支持
    配置Hive元数据存储和Parquet压缩
    """
    spark = SparkSession.builder \
        .appName("ECommerce_Data_Cleaning") \
        .config("spark.sql.parquet.compression.codec", "snappy") \
        .config("spark.sql.adaptive.enabled", "true") \
        .config("spark.sql.adaptive.coalescePartitions.enabled", "true") \
        .config("spark.sql.adaptive.coalescePartitions.parallelismFirst", "false") \
        .config("spark.dynamicAllocation.enabled", "true") \
        .config("spark.dynamicAllocation.minExecutors", "2") \
        .config("spark.dynamicAllocation.maxExecutors", "10") \
        .config("hive.exec.dynamic.partition", "true") \
        .config("hive.exec.dynamic.partition.mode", "nonstrict") \
        .enableHiveSupport() \
        .getOrCreate()

    spark.sparkContext.setLogLevel("WARN")
    return spark


def define_csv_schema():
    """
    定义CSV文件的Schema结构
    显式定义Schema可以提升读取性能并避免类型推断错误
    """
    return StructType([
        StructField("user_id", LongType(), True),        # 用户ID
        StructField("item_id", LongType(), True),         # 商品ID
        StructField("category_id", LongType(), True),     # 品类ID
        StructField("behavior_type", StringType(), True), # 行为类型
        StructField("timestamp", LongType(), True),       # 时间戳(毫秒)
        StructField("province", StringType(), True),      # 省份
        StructField("city", StringType(), True)           # 城市
    ])


def read_raw_data(spark: SparkSession, input_path: str):
    """
    从HDFS读取原始CSV数据
    跳过表头行，使用预定义的Schema
    """
    print(f"[INFO] 读取原始数据: {input_path}")
    df = spark.read \
        .format("csv") \
        .option("header", "true") \
        .option("delimiter", ",") \
        .option("mode", "PERMISSIVE") \
        .schema(define_csv_schema()) \
        .load(input_path)

    # 缓存数据避免后续多次触发全表扫描
    df = df.cache()
    record_count = df.count()
    print(f"[INFO] 读取到 {record_count:,} 条原始记录")
    return df


def clean_data(df):
    """
    数据清洗主函数
    清洗步骤：
      1. 过滤空值（user_id, item_id, behavior_type, timestamp 任一为空则过滤）
      2. 过滤非法行为类型（仅保留预定义的6种行为）
      3. 去重（基于 user_id + item_id + behavior_type + timestamp 去重）
      4. 过滤异常时间戳（超出合理范围的数据）
    性能优化：使用缓存避免多次 count() 触发重复全表扫描
    """
    print("[INFO] 开始数据清洗...")
    before_count = df.count()

    # 步骤1: 过滤空值
    df_clean = df.filter(
        col("user_id").isNotNull() &
        col("item_id").isNotNull() &
        col("behavior_type").isNotNull() &
        col("timestamp").isNotNull()
    )
    after_null = df_clean.count()
    print(f"[INFO] 过滤空值: 移除 {before_count - after_null} 条")

    # 步骤2: 过滤非法行为类型
    df_clean = df_clean.filter(col("behavior_type").isin(VALID_BEHAVIORS))
    after_behavior = df_clean.count()
    print(f"[INFO] 过滤非法行为: 移除 {after_null - after_behavior} 条")

    # 步骤3: 去重
    df_clean = df_clean.dropDuplicates(["user_id", "item_id", "behavior_type", "timestamp"])
    # 缓存清洗后的数据，避免下游多次触发计算
    df_clean = df_clean.cache()
    after_dedup = df_clean.count()
    print(f"[INFO] 去重: 移除 {after_behavior - after_dedup} 条重复记录")

    # 步骤4: 过滤异常时间戳（以当前时间为基准，过滤未来时间戳）
    current_ts = int(datetime.now().timestamp() * 1000)
    df_clean = df_clean.filter(col("timestamp") <= current_ts)
    after_ts = df_clean.count()
    print(f"[INFO] 过滤异常时间戳: 移除 {after_dedup - after_ts} 条")

    print(f"[INFO] 清洗完成: {before_count} -> {after_ts} 条记录")
    return df_clean


def transform_data(df):
    """
    数据转换
    转换操作：
      1. 添加行为类型编码列（behavior_code）
      2. 转换时间戳为日期字符串（event_date）
      3. 提取小时信息（event_hour）
      4. 添加ETL处理时间
    """
    print("[INFO] 开始数据转换...")

    # 使用when链式调用实现行为类型编码
    df_transformed = df \
        .withColumn("behavior_code",
            when(col("behavior_type") == "pv", 1)
            .when(col("behavior_type") == "click", 2)
            .when(col("behavior_type") == "cart", 3)
            .when(col("behavior_type") == "buy", 4)
            .when(col("behavior_type") == "fav", 5)
            .when(col("behavior_type") == "search", 6)
            .otherwise(0)
        ) \
        .withColumn("event_date",
            to_date(from_unixtime(col("timestamp") / 1000))
        ) \
        .withColumn("event_hour",
            hour(from_unixtime(col("timestamp") / 1000))
        ) \
        .withColumn("etl_time", lit(datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

    # 重命名原字段以符合DWD表规范
    df_transformed = df_transformed \
        .withColumnRenamed("timestamp", "event_ts")

    print(f"[INFO] 转换完成，新增字段: behavior_code, event_date, event_hour, etl_time")
    return df_transformed


def write_to_hive(spark_session, df, database: str, table: str):
    """
    写入清洗转换后的数据到Hive DWD表
    按event_date分区，Parquet格式存储

    参数：
        spark_session: SparkSession实例
        df: 待写入的DataFrame
        database: Hive数据库名
        table: Hive表名
    """
    print(f"[INFO] 写入Hive表: {database}.{table}")

    # 确保数据库存在
    spark_session.sql(f"CREATE DATABASE IF NOT EXISTS {database}")

    # 选择最终输出的字段
    # 添加 dt 列与 event_date 内容一致，但用作分区列名以对齐DDL
    df_final = df.select(
        "user_id", "item_id", "category_id",
        "behavior_type", "behavior_code",
        "event_ts", "event_date", "event_hour",
        "province", "city", "etl_time"
    ).withColumn("dt", col("event_date"))

    # 写入Hive表，按dt动态分区（对齐DDL: PARTITIONED BY (dt STRING)）
    df_final.write \
        .mode("overwrite") \
        .format("parquet") \
        .partitionBy("dt") \
        .option("compression", "snappy") \
        .saveAsTable(f"{database}.{table}")

    # 验证写入结果
    result_count = spark_session.sql(f"SELECT COUNT(*) FROM {database}.{table}").collect()[0][0]
    print(f"[INFO] Hive表 {database}.{table} 写入完成，共 {result_count:,} 条记录")

    # 显示数据样例
    print("[INFO] DWD表数据样例:")
    spark_session.sql(f"SELECT * FROM {database}.{table} LIMIT 10").show()


def main():
    """
    主执行流程
    支持命令行参数：--input HDFS输入路径, --output HDFS/Hive输出路径
    """
    parser = argparse.ArgumentParser(description='电商数据清洗 PySpark 作业')
    parser.add_argument('--input', type=str, default=HDFS_INPUT_PATH,
                        help=f'HDFS输入路径 (默认: {HDFS_INPUT_PATH})')
    parser.add_argument('--output', type=str, default=f'/ecommerce/dwd',
                        help=f'输出路径 (默认: /ecommerce/dwd)')
    args = parser.parse_args()

    input_path = args.input
    output_path = args.output

    print(f"[配置] 输入路径: {input_path}")
    print(f"[配置] 输出路径: {output_path}")

    spark = create_spark_session()

    try:
        # 步骤1: 读取原始数据
        raw_df = read_raw_data(spark, input_path)

        # 步骤2: 数据清洗（已包含 cache 优化）
        clean_df = clean_data(raw_df)

        # 步骤3: 数据转换
        transformed_df = transform_data(clean_df)

        # 步骤4: 写入Hive DWD表（显式传入spark，避免全局变量依赖）
        write_to_hive(spark, transformed_df, HIVE_DATABASE, HIVE_TABLE)

        # 步骤5: 统计信息输出（利用cache，避免重复全表扫描）
        clean_count = clean_df.count()
        raw_count = raw_df.count()
        print("\n========== 数据清洗统计报告 ==========")
        print(f"原始数据量: {raw_count:,}")
        print(f"清洗后数据量: {clean_count:,}")
        print(f"清洗比例: {(1 - clean_count / raw_count) * 100:.2f}%")
        print(f"输出表: {HIVE_DATABASE}.{HIVE_TABLE}")

        # 按行为类型统计
        print("\n各行为类型分布:")
        spark.sql(f"""
            SELECT behavior_type, behavior_code, COUNT(*) AS cnt
            FROM {HIVE_DATABASE}.{HIVE_TABLE}
            GROUP BY behavior_type, behavior_code
            ORDER BY behavior_code
        """).show()

        print("[完成] 数据清洗任务执行成功!")

    except Exception as e:
        print(f"[ERROR] 任务执行失败: {str(e)}")
        traceback.print_exc()
        sys.exit(1)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
