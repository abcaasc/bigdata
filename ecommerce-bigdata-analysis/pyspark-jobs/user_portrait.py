"""
用户画像构建PySpark任务
======================
功能说明：
  1. 基于RFM模型构建用户画像
  2. 标签体系：高价值用户/活跃用户/潜力用户/沉默用户/流失用户
  3. 计算用户行为的最近一次时间、频率、消费金额
  4. 输出用户画像标签到Hive ADS表

RFM模型说明：
  - R（Recency）：用户最近一次行为距今天数
  - F（Frequency）：用户在一定时间内的行为频率
  - M（Monetary）：用户消费金额（本场景中以购买次数作为近似）

运行方式：
  spark-submit --master yarn --deploy-mode cluster user_portrait.py

输入：Hive DWD层 dwd_user_behavior_detail 表
输出：Hive ADS层 ads_user_portrait 表
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, sum as spark_sum, when, datediff, current_date,
    max as spark_max, min as spark_min, round, lit, row_number,
    concat_ws, dayofweek
)
from pyspark.sql.window import Window
import sys
from datetime import datetime

# ==================== 配置参数 ====================
DWD_DATABASE = "ecommerce_dwd"
DWD_TABLE = "dwd_user_behavior_detail"
ADS_DATABASE = "ecommerce_ads"
ADS_TABLE = "ads_user_portrait"

# 用户标签判定阈值（可根据业务数据分布调整）
RFM_THRESHOLDS = {
    "high_value": {"r_score": 4, "f_score": 4, "m_score": 4},   # 高价值用户
    "active":     {"r_score": 3, "f_score": 3, "m_score": 3},   # 活跃用户
    "potential":  {"r_score": 3, "f_score": 2, "m_score": 2},   # 潜力用户
    "silent":     {"r_score": 1, "f_score": 1, "m_score": 1},   # 沉默用户
    "churned":    {"r_score": 0, "f_score": 0, "m_score": 0}    # 流失用户
}


def create_spark_session() -> SparkSession:
    """创建带Hive支持的SparkSession"""
    spark = SparkSession.builder \
        .appName("ECommerce_User_Portrait") \
        .config("spark.sql.parquet.compression.codec", "snappy") \
        .config("spark.sql.adaptive.enabled", "true") \
        .config("spark.dynamicAllocation.enabled", "true") \
        .config("spark.dynamicAllocation.minExecutors", "2") \
        .config("spark.dynamicAllocation.maxExecutors", "10") \
        .enableHiveSupport() \
        .getOrCreate()

    spark.sparkContext.setLogLevel("WARN")
    return spark


def read_dwd_data(spark: SparkSession):
    """从Hive DWD表读取数据"""
    print("[INFO] 读取DWD行为数据...")
    df = spark.sql(f"SELECT * FROM {DWD_DATABASE}.{DWD_TABLE}")
    count = df.count()
    print(f"[INFO] 读取到 {count:,} 条记录")
    return df


def compute_rfm_features(df):
    """
    计算RFM特征值
    R: 最近一次行为距今天数（越小越好）
    F: 总行为频率（越大越好）
    M: 购买次数（越大越好）
    """
    print("[INFO] 计算RFM特征...")

    rfm = df.groupBy("user_id") \
        .agg(
            # R: 最近一次行为日期距离今天的天数
            datediff(current_date(), spark_max(col("event_date"))).alias("recency_days"),
            # F: 总行为次数
            count("*").alias("frequency"),
            # M: 购买次数（行为类型为buy）
            spark_sum(when(col("behavior_type") == "buy", 1).otherwise(0)).alias("monetary")
        )

    print("RFM特征计算完成")
    return rfm


def compute_rfm_scores(rfm_df):
    """
    对RFM各维度进行打分（1-5分）
    使用分位数法确定分数区间
    """
    print("[INFO] 计算RFM评分...")

    # 获取各维度的分位数统计值
    stats = rfm_df.select(
        # Recency：值越小越好，所以取百分位数分段
        spark_max("recency_days").alias("max_recency"),
        # Frequency：取各分位数
        spark_max("frequency").alias("max_frequency"),
        # Monetary：取各分位数
        spark_max("monetary").alias("max_monetary")
    ).collect()[0]

    max_r = stats["max_recency"] if stats["max_recency"] > 0 else 1
    max_f = stats["max_frequency"] if stats["max_frequency"] > 0 else 1
    max_m = stats["max_monetary"] if stats["max_monetary"] > 0 else 1

    # 五分位数区间计算
    r_bins = [max_r * 0.2, max_r * 0.4, max_r * 0.6, max_r * 0.8]
    f_bins = [max_f * 0.2, max_f * 0.4, max_f * 0.6, max_f * 0.8]
    m_bins = [max_m * 0.2, max_m * 0.4, max_m * 0.6, max_m * 0.8]

    # 打分逻辑：
    # Recency：越近越好，recency越小分数越高
    # Frequency：越频繁越好，frequency越大分数越高
    # Monetary：消费越多越好，monetary越大分数越高
    scored_df = rfm_df \
        .withColumn("r_score",
            when(col("recency_days") <= r_bins[0], 5)
            .when(col("recency_days") <= r_bins[1], 4)
            .when(col("recency_days") <= r_bins[2], 3)
            .when(col("recency_days") <= r_bins[3], 2)
            .otherwise(1)
        ) \
        .withColumn("f_score",
            when(col("frequency") <= f_bins[0], 1)
            .when(col("frequency") <= f_bins[1], 2)
            .when(col("frequency") <= f_bins[2], 3)
            .when(col("frequency") <= f_bins[3], 4)
            .otherwise(5)
        ) \
        .withColumn("m_score",
            when(col("monetary") <= m_bins[0], 1)
            .when(col("monetary") <= m_bins[1], 2)
            .when(col("monetary") <= m_bins[2], 3)
            .when(col("monetary") <= m_bins[3], 4)
            .otherwise(5)
        )

    # RFM综合评分 = R*F*M 的加权组合
    scored_df = scored_df.withColumn(
        "rfm_score",
        round(col("r_score") * 0.3 + col("f_score") * 0.3 + col("m_score") * 0.4, 2)
    )

    print("RFM评分计算完成")
    return scored_df


def assign_user_labels(scored_df):
    """
    根据RFM评分给用户打标签
    标签分类：
      - 高价值用户：R/F/M均高分（近期活跃、频繁、高消费）
      - 活跃用户：R/F/M均中高
      - 潜力用户：R高但F/M低（活跃但消费少）
      - 沉默用户：R中低且F中低
      - 流失用户：R低且F低（很久没有行为）
    """
    print("[INFO] 用户标签分类...")

    labeled_df = scored_df.withColumn("user_level",
        # 高价值用户：RFM均高分
        when((col("r_score") >= 4) & (col("f_score") >= 4) & (col("m_score") >= 4), "高价值用户")
        # 活跃用户：RFM均中上
        .when((col("r_score") >= 3) & (col("f_score") >= 3) & (col("m_score") >= 2), "活跃用户")
        # 潜力用户：近期活跃但频率/消费不高
        .when((col("r_score") >= 3) & ((col("f_score") < 3) | (col("m_score") < 2)), "潜力用户")
        # 沉默用户：近期不太活跃
        .when((col("r_score") >= 1) & (col("r_score") < 3), "沉默用户")
        # 流失用户：很久没有行为
        .otherwise("流失用户")
    )

    # 统计各等级用户数量
    level_counts = labeled_df.groupBy("user_level").count().orderBy("user_level")
    print("用户等级分布:")
    level_counts.show()

    return labeled_df


def compute_additional_features(spark: SparkSession, df, labeled_df):
    """
    计算额外的用户画像特征：
    - 偏好品类
    - 最活跃时段
    - 购买转化率
    - 用户标签聚合
    """
    print("[INFO] 计算附加特征...")

    # 1. 偏好品类（行为最多的品类）
    preferred_cat = df.groupBy("user_id", "category_id") \
        .agg(count("*").alias("cat_action_count")) \
        .withColumn("rank", row_number().over(
            Window.partitionBy("user_id").orderBy(col("cat_action_count").desc())
        )) \
        .filter(col("rank") == 1) \
        .select("user_id", col("category_id").alias("preferred_cat"))

    # 2. 最活跃小时
    active_hour = df.groupBy("user_id", "event_hour") \
        .agg(count("*").alias("hour_count")) \
        .withColumn("rank", row_number().over(
            Window.partitionBy("user_id").orderBy(col("hour_count").desc())
        )) \
        .filter(col("rank") == 1) \
        .select("user_id", col("event_hour").alias("active_hour"))

    # 3. 最活跃星期（1=周日, 2=周一, ..., 7=周六）
    active_weekday = df.withColumn("weekday", dayofweek(col("event_date"))) \
        .groupBy("user_id", "weekday") \
        .agg(count("*").alias("weekday_count")) \
        .withColumn("rank", row_number().over(
            Window.partitionBy("user_id").orderBy(col("weekday_count").desc())
        )) \
        .filter(col("rank") == 1) \
        .select("user_id", col("weekday").alias("active_weekday"))

    # 4. 购买转化率（购买次数/总行为数）
    buy_to_pv = df.groupBy("user_id") \
        .agg(
            spark_sum(when(col("behavior_type") == "pv", 1).otherwise(0)).alias("pv_count"),
            spark_sum(when(col("behavior_type") == "buy", 1).otherwise(0)).alias("buy_count")
        ) \
        .withColumn(
            "buy_to_pv_rate",
            when(col("pv_count") > 0, round(col("buy_count") / col("pv_count"), 4))
            .otherwise(0)
        ) \
        .select("user_id", "buy_to_pv_rate")

    # 合并所有特征
    final_df = labeled_df \
        .join(preferred_cat, on="user_id", how="left") \
        .join(active_hour, on="user_id", how="left") \
        .join(active_weekday, on="user_id", how="left") \
        .join(buy_to_pv, on="user_id", how="left") \
        .withColumn("update_time", lit(datetime.now().strftime("%Y-%m-%d %H:%M:%S")))

    # 生成用户标签（将多个特征组合成标签字符串）
    final_df = final_df.withColumn(
        "tags",
        when(col("buy_to_pv_rate") > 0.1, concat_ws(",", col("user_level"), lit("高转化")))
        .when(col("buy_to_pv_rate") > 0.05, concat_ws(",", col("user_level"), lit("中转化")))
        .otherwise(col("user_level"))
    )

    print("附加特征计算完成")
    return final_df


def write_to_hive(spark_session, df):
    """
    写入用户画像结果到Hive ADS表
    """
    print(f"[INFO] 写入Hive表: {ADS_DATABASE}.{ADS_TABLE}")

    # 选择最终字段（含 active_weekday）
    final_df = df.select(
        "user_id", "recency_days", "frequency", "monetary",
        "rfm_score", "user_level", "preferred_cat",
        "active_hour", "active_weekday", "buy_to_pv_rate", "tags", "update_time"
    )

    final_df.write \
        .mode("overwrite") \
        .format("parquet") \
        .option("compression", "snappy") \
        .saveAsTable(f"{ADS_DATABASE}.{ADS_TABLE}")

    count = spark_session.sql(f"SELECT COUNT(*) FROM {ADS_DATABASE}.{ADS_TABLE}").collect()[0][0]
    print(f"[INFO] 用户画像写入完成，共 {count:,} 个用户")

    # 显示各等级用户统计
    print("\n用户等级分布统计:")
    spark_session.sql(f"""
        SELECT user_level, COUNT(*) AS user_count,
               ROUND(AVG(rfm_score), 2) AS avg_rfm_score
        FROM {ADS_DATABASE}.{ADS_TABLE}
        GROUP BY user_level
        ORDER BY avg_rfm_score DESC
    """).show()


def main():
    """主执行流程"""
    spark = create_spark_session()

    try:
        # 确保ADS数据库存在
        spark.sql(f"CREATE DATABASE IF NOT EXISTS {ADS_DATABASE}")

        # 步骤1: 读取数据
        df = read_dwd_data(spark)

        # 步骤2: 计算RFM特征
        rfm_df = compute_rfm_features(df)

        # 步骤3: RFM评分
        scored_df = compute_rfm_scores(rfm_df)

        # 步骤4: 用户标签分类
        labeled_df = assign_user_labels(scored_df)

        # 步骤5: 计算附加特征
        final_df = compute_additional_features(spark, df, labeled_df)

        # 步骤6: 写入Hive ADS表
        write_to_hive(spark, final_df)

        print("\n[完成] 用户画像构建任务执行成功!")

    except Exception as e:
        print(f"[ERROR] 任务执行失败: {str(e)}")
        sys.exit(1)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
