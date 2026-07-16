"""
用户行为分析PySpark任务
======================
功能说明：
  1. 各行为类型占比统计
  2. 每日/每周/每月行为趋势分析
  3. DAU/WAU/MAU计算
  4. 留存率计算（次日/3日/7日/30日）
  5. 结果写入Hive ADS层和MySQL

运行方式：
  spark-submit --master yarn --deploy-mode cluster user_behavior_analysis.py

输入：Hive DWD层 dwd_user_behavior_detail 表
输出：Hive ADS层多个分析结果表
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, countDistinct, sum as spark_sum, when, datediff,
    to_date, lit, min as spark_min, max as spark_max, round, date_sub
)
from pyspark.sql.window import Window
import sys
from datetime import datetime, timedelta

# ==================== 配置参数 ====================
DWD_DATABASE = "ecommerce_dwd"
DWD_TABLE = "dwd_user_behavior_detail"
ADS_DATABASE = "ecommerce_ads"

# MySQL连接配置（用于同步结果到MySQL）
MYSQL_CONFIG = {
    "url": "jdbc:mysql://192.168.67.1:3306/ecommerce_analysis",
    "user": "root",
    "password": "20031202",
    "driver": "com.mysql.cj.jdbc.Driver"
}

# 留存率计算天数配置
RETENTION_DAYS = [1, 3, 7, 14, 30]


def create_spark_session() -> SparkSession:
    """创建带Hive支持的SparkSession"""
    spark = SparkSession.builder \
        .appName("ECommerce_User_Behavior_Analysis") \
        .config("spark.sql.parquet.compression.codec", "snappy") \
        .config("spark.sql.adaptive.enabled", "true") \
        .config("spark.dynamicAllocation.enabled", "true") \
        .config("spark.dynamicAllocation.minExecutors", "2") \
        .config("spark.dynamicAllocation.maxExecutors", "10") \
        .config("hive.exec.dynamic.partition", "true") \
        .config("hive.exec.dynamic.partition.mode", "nonstrict") \
        .enableHiveSupport() \
        .getOrCreate()

    spark.sparkContext.setLogLevel("WARN")
    return spark


def read_dwd_data(spark: SparkSession) -> object:
    """
    从Hive DWD表读取清洗后的行为明细数据
    """
    print("[INFO] 从DWD表读取行为明细数据...")
    df = spark.sql(f"SELECT * FROM {DWD_DATABASE}.{DWD_TABLE}")
    count = df.count()
    print(f"[INFO] 读取到 {count:,} 条明细记录")
    return df


def analyze_behavior_distribution(spark: SparkSession, df):
    """
    分析各行为类型的占比统计
    统计每种行为类型的数量和占比
    """
    print("\n========== 行为类型占比分析 ==========")

    # 计算各行为类型的数量
    behavior_stats = df.groupBy("behavior_type", "behavior_code") \
        .agg(count("*").alias("cnt")) \
        .orderBy("behavior_code")

    total = df.count()
    # 计算占比
    behavior_stats = behavior_stats.withColumn(
        "ratio",
        round(col("cnt") / total * 100, 2)
    )

    print("各行为类型分布:")
    behavior_stats.show(truncate=False)

    # 写入ADS层
    behavior_stats.select(
        lit(datetime.now().strftime("%Y-%m-%d")).alias("stat_date"),
        col("behavior_type"),
        col("cnt").alias("behavior_count"),
        col("ratio").alias("behavior_ratio")
    ).write \
        .mode("overwrite") \
        .format("parquet") \
        .saveAsTable(f"{ADS_DATABASE}.ads_behavior_distribution")

    print("[INFO] 行为类型分布结果已写入ADS层")


def analyze_daily_trend(spark: SparkSession, df):
    """
    分析每日/每周/每月行为趋势
    按不同时间粒度统计行为量
    """
    print("\n========== 行为趋势分析 ==========")

    # 每日趋势
    daily_trend = df.groupBy("event_date") \
        .agg(
            count("*").alias("total_actions"),
            countDistinct("user_id").alias("active_users"),
            countDistinct("item_id").alias("active_items")
        ) \
        .orderBy("event_date")

    print("每日行为趋势（前10天）:")
    daily_trend.show(10, truncate=False)

    # 每小时趋势
    hourly_trend = df.groupBy("event_hour") \
        .agg(count("*").alias("total_actions")) \
        .orderBy("event_hour")

    print("每小时行为分布:")
    hourly_trend.show(24, truncate=False)

    # 按行为类型+日期统计
    daily_behavior = df.groupBy("event_date", "behavior_type") \
        .agg(count("*").alias("cnt")) \
        .orderBy("event_date", "behavior_type")

    print("每日各行为类型统计（前10天）:")
    daily_behavior.show(20, truncate=False)

    # 写入ADS层
    daily_trend.write \
        .mode("overwrite") \
        .format("parquet") \
        .partitionBy("event_date") \
        .saveAsTable(f"{ADS_DATABASE}.ads_daily_trend")

    print("[INFO] 行为趋势结果已写入ADS层")


def compute_dau_wau_mau(spark: SparkSession, df):
    """
    计算DAU/WAU/MAU
    - DAU: 日活跃用户数 = 当天去重用户数
    - WAU: 周活跃用户数 = 过去7天去重用户数
    - MAU: 月活跃用户数 = 过去30天去重用户数

    注意：WAU/MAU 必须使用窗口内去重计数（COUNT DISTINCT），
    不能使用 DAU 求和，否则同一用户在多天活跃会被重复计算，
    导致指标严重虚高。
    """
    print("\n========== DAU/WAU/MAU计算 ==========")

    # 按天计算DAU
    dau_df = df.groupBy("event_date") \
        .agg(countDistinct("user_id").alias("dau")) \
        .orderBy("event_date")

    print("DAU（每日活跃用户数）:")
    dau_df.show(10, truncate=False)

    # --------------------------------------------------
    # 正确计算 WAU / MAU
    # 使用 Spark SQL 的窗口内去重计数方式：
    # 1. 获取所有活跃的 (user_id, event_date) 去重对
    # 2. 自关联查询：对于每个日期，统计过去N天内出现的去重用户数
    # --------------------------------------------------
    user_activity = df.select("user_id", "event_date").distinct()
    user_activity.createOrReplaceTempView("user_activity_tmp")

    # WAU = 过去7天内的去重用户数
    wau_df = spark.sql("""
        SELECT
            t.event_date,
            COUNT(DISTINCT u.user_id) AS wau
        FROM (SELECT DISTINCT event_date FROM user_activity_tmp) t
        LEFT JOIN user_activity_tmp u
            ON u.event_date >= date_add(t.event_date, -6)
            AND u.event_date <= t.event_date
        GROUP BY t.event_date
        ORDER BY t.event_date
    """)

    # MAU = 过去30天内的去重用户数
    mau_df = spark.sql("""
        SELECT
            t.event_date,
            COUNT(DISTINCT u.user_id) AS mau
        FROM (SELECT DISTINCT event_date FROM user_activity_tmp) t
        LEFT JOIN user_activity_tmp u
            ON u.event_date >= date_add(t.event_date, -29)
            AND u.event_date <= t.event_date
        GROUP BY t.event_date
        ORDER BY t.event_date
    """)

    # 合并 DAU + WAU + MAU
    wau_mau_df = dau_df \
        .join(wau_df, "event_date") \
        .join(mau_df, "event_date")

    print("DAU/WAU/MAU结果（正确计算：WAU=7天去重, MAU=30天去重）:")
    wau_mau_df.show(10, truncate=False)

    # 验证：WAU 不应超过 DAU 求和
    dau_sum = dau_df.agg(spark_sum("dau")).collect()[0][0]
    wau_max = wau_mau_df.agg(spark_max("wau")).collect()[0][0]
    print(f"[验证] 全量DAU求和={dau_sum:,}, WAU最大值={wau_max:,}")
    if wau_max > dau_sum:
        print("[WARN] WAU异常偏高，请检查数据")
    else:
        print("[OK] WAU在合理范围内")

    # 对齐DDL字段：重命名 event_date → stat_date，补充缺失字段
    wau_mau_df = wau_mau_df.withColumnRenamed("event_date", "stat_date") \
        .withColumn("new_users", lit(0)) \
        .withColumn("avg_session_len", lit(0.0)) \
        .withColumn("update_time", lit(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))) \
        .withColumn("dt", col("stat_date"))

    # 写入ADS层（对齐DDL: PARTITIONED BY (dt STRING)）
    wau_mau_df.select(
        "stat_date", "dau", "wau", "mau",
        "new_users", "avg_session_len", "update_time", "dt"
    ).write \
        .mode("overwrite") \
        .format("parquet") \
        .partitionBy("dt") \
        .saveAsTable(f"{ADS_DATABASE}.ads_dau_wau_mau")

    print("[INFO] DAU/WAU/MAU结果已写入ADS层")
    return wau_mau_df


def compute_retention(spark: SparkSession, df):
    """
    计算用户留存率
    使用Cohort分析方法：
    - 以用户的首次活跃日期作为群组
    - 计算该群组在后续N天的留存情况
    - 支持次日/3日/7日/14日/30日留存
    """
    print("\n========== 留存率分析 ==========")

    # 计算每个用户的首次活跃日期（注册/首次行为日期）
    user_first_active = df.groupBy("user_id") \
        .agg(spark_min("event_date").alias("first_active_date"))

    # 关联用户每次活跃日期与其首次活跃日期
    user_activity = df.select("user_id", "event_date").distinct()
    user_cohort = user_first_active.join(user_activity, on="user_id")

    # 计算每次活跃距离首次活跃的天数差
    user_cohort = user_cohort.withColumn(
        "day_diff",
        datediff(col("event_date"), col("first_active_date"))
    )

    # 按首次活跃日期分组，计算留存
    retention_results = []

    for days in RETENTION_DAYS:
        # 计算该天数的留存用户数
        retained = user_cohort.filter(col("day_diff") == days) \
            .groupBy("first_active_date") \
            .agg(countDistinct("user_id").alias(f"day_{days}_retained"))

        retention_results.append(retained)

    # 合并所有留存结果
    cohort_base = user_cohort.groupBy("first_active_date") \
        .agg(countDistinct("user_id").alias("cohort_size"))

    for i, days in enumerate(RETENTION_DAYS):
        cohort_base = cohort_base.join(
            retention_results[i].withColumnRenamed("first_active_date", "fad"),
            cohort_base["first_active_date"] == retention_results[i]["first_active_date"],
            "left"
        ).drop("fad")

    # 计算留存率
    for days in RETENTION_DAYS:
        cohort_base = cohort_base.withColumn(
            f"day_{days}_rate",
            round(col(f"day_{days}_retained") / col("cohort_size"), 4)
        )

    cohort_base = cohort_base.orderBy("first_active_date")
    cohort_base = cohort_base.withColumn(
        "update_time",
        lit(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    )

    print("留存率分析结果:")
    cohort_base.show(10, truncate=False)

    # 写入ADS层（列名对齐DDL: first_active_date → cohort_date, 补充calc_date）
    cohort_base = cohort_base.withColumnRenamed("first_active_date", "cohort_date") \
        .withColumn("calc_date", lit(datetime.now().strftime("%Y-%m-%d")))
    cohort_base.select(
        "calc_date", "cohort_date", "cohort_size",
        "day_1_retained", "day_3_retained", "day_7_retained",
        "day_14_retained", "day_30_retained",
        "day_1_rate", "day_3_rate", "day_7_rate",
        "day_14_rate", "day_30_rate", "update_time"
    ).write \
        .mode("overwrite") \
        .format("parquet") \
        .saveAsTable(f"{ADS_DATABASE}.ads_user_retention")

    print("[INFO] 留存率分析结果已写入ADS层")


def write_to_mysql(spark: SparkSession, table_name: str):
    """
    将ADS层结果同步到MySQL
    使用JDBC连接写入MySQL数据库
    """
    try:
        print(f"[INFO] 同步 {table_name} 到MySQL...")
        df = spark.table(f"{ADS_DATABASE}.{table_name}")

        df.write \
            .mode("overwrite") \
            .format("jdbc") \
            .option("url", MYSQL_CONFIG["url"]) \
            .option("dbtable", table_name) \
            .option("user", MYSQL_CONFIG["user"]) \
            .option("password", MYSQL_CONFIG["password"]) \
            .option("driver", MYSQL_CONFIG["driver"]) \
            .save()

        print(f"[INFO] {table_name} 同步到MySQL完成")
    except Exception as e:
        print(f"[WARN] MySQL同步失败（可能未配置MySQL连接）: {str(e)}")


def main():
    """
    主执行流程
    """
    spark = create_spark_session()

    try:
        # 确保ADS数据库存在
        spark.sql(f"CREATE DATABASE IF NOT EXISTS {ADS_DATABASE}")

        # 步骤1: 读取DWD数据
        df = read_dwd_data(spark)

        # 步骤2: 行为类型占比分析
        analyze_behavior_distribution(spark, df)

        # 步骤3: 行为趋势分析
        analyze_daily_trend(spark, df)

        # 步骤4: DAU/WAU/MAU计算
        compute_dau_wau_mau(spark, df)

        # 步骤5: 留存率计算
        compute_retention(spark, df)

        # 步骤6: 同步结果到MySQL（可选）
        # write_to_mysql(spark, "ads_dau_wau_mau")
        # write_to_mysql(spark, "ads_user_retention")

        print("\n[完成] 用户行为分析任务执行成功!")

    except Exception as e:
        print(f"[ERROR] 任务执行失败: {str(e)}")
        sys.exit(1)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
