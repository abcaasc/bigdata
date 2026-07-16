"""
商品热度分析PySpark任务
======================
功能说明：
  1. 商品热度评分（综合浏览量、加购、收藏、购买等多维度加权）
  2. 品类偏好排行
  3. TopN热门商品
  4. 结果写入Hive ADS层

热度评分公式：
  hot_score = pv * 0.1 + click * 0.15 + cart * 0.25 + buy * 0.35 + fav * 0.2 + search * 0.05

运行方式：
  spark-submit --master yarn --deploy-mode cluster product_hotness.py

输入：Hive DWD层 dwd_user_behavior_detail 表
输出：Hive ADS层 ads_product_hotness 表
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, countDistinct, sum as spark_sum, when, round, lit,
    row_number, desc, rank as spark_rank
)
from pyspark.sql.window import Window
import sys
from datetime import datetime

# ==================== 配置参数 ====================
DWD_DATABASE = "ecommerce_dwd"
DWD_TABLE = "dwd_user_behavior_detail"
ADS_DATABASE = "ecommerce_ads"
ADS_TABLE = "ads_product_hotness"

# 热度评分权重配置
# 不同行为类型对商品热度的贡献权重
HOTNESS_WEIGHTS = {
    "pv": 0.10,      # 浏览：基础曝光权重
    "click": 0.15,   # 点击：表达兴趣
    "cart": 0.25,    # 加购：购买意向强
    "buy": 0.35,     # 购买：最高权重
    "fav": 0.20,     # 收藏：长期关注
    "search": 0.05   # 搜索：主动查找
}

# TopN热门商品数量
TOP_N = 100


def create_spark_session() -> SparkSession:
    """创建带Hive支持的SparkSession"""
    spark = SparkSession.builder \
        .appName("ECommerce_Product_Hotness") \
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


def compute_product_hotness(df):
    """
    计算商品热度评分
    综合各行为类型的加权得分
    """
    print("[INFO] 计算商品热度评分...")

    # 按商品聚合各行为类型的数量
    product_stats = df.groupBy("item_id", "category_id") \
        .agg(
            # 各行为类型计数
            spark_sum(when(col("behavior_type") == "pv", 1).otherwise(0)).alias("pv_count"),
            spark_sum(when(col("behavior_type") == "click", 1).otherwise(0)).alias("click_count"),
            spark_sum(when(col("behavior_type") == "cart", 1).otherwise(0)).alias("cart_count"),
            spark_sum(when(col("behavior_type") == "buy", 1).otherwise(0)).alias("buy_count"),
            spark_sum(when(col("behavior_type") == "fav", 1).otherwise(0)).alias("fav_count"),
            spark_sum(when(col("behavior_type") == "search", 1).otherwise(0)).alias("search_count"),
            # 互动用户数
            countDistinct("user_id").alias("unique_users")
        )

    # 计算综合热度评分
    product_stats = product_stats.withColumn(
        "total_score",
        round(
            col("pv_count") * HOTNESS_WEIGHTS["pv"] +
            col("click_count") * HOTNESS_WEIGHTS["click"] +
            col("cart_count") * HOTNESS_WEIGHTS["cart"] +
            col("buy_count") * HOTNESS_WEIGHTS["buy"] +
            col("fav_count") * HOTNESS_WEIGHTS["fav"] +
            col("search_count") * HOTNESS_WEIGHTS["search"],
            4
        )
    )

    # 各维度得分明细
    product_stats = product_stats.withColumn(
        "pv_score", round(col("pv_count") * HOTNESS_WEIGHTS["pv"], 4)
    ).withColumn(
        "click_score", round(col("click_count") * HOTNESS_WEIGHTS["click"], 4)
    ).withColumn(
        "cart_score", round(col("cart_count") * HOTNESS_WEIGHTS["cart"], 4)
    ).withColumn(
        "buy_score", round(col("buy_count") * HOTNESS_WEIGHTS["buy"], 4)
    ).withColumn(
        "fav_score", round(col("fav_count") * HOTNESS_WEIGHTS["fav"], 4)
    ).withColumn(
        "search_score", round(col("search_count") * HOTNESS_WEIGHTS["search"], 4)
    )

    print(f"[INFO] 商品热度评分计算完成，共 {product_stats.count():,} 个商品")
    return product_stats


def compute_rankings(product_stats):
    """
    计算商品排名
    - 全局热度排名
    - 品类内排名
    """
    print("[INFO] 计算商品排名...")

    # 全局热度排名
    global_window = Window.orderBy(col("total_score").desc())
    ranked_df = product_stats.withColumn("hot_rank", spark_rank().over(global_window))

    # 品类内排名
    category_window = Window.partitionBy("category_id").orderBy(col("total_score").desc())
    ranked_df = ranked_df.withColumn("category_rank", spark_rank().over(category_window))

    # 判断趋势方向（基于排名百分比粗略判断）
    # 这里简化处理，实际场景可基于历史排名变化计算
    ranked_df = ranked_df.withColumn("trend_direction",
        when(col("category_rank") <= 10, lit("up"))
        .when(col("category_rank") <= 30, lit("stable"))
        .otherwise(lit("stable"))
    )

    print("Top 10 热门商品:")
    ranked_df.filter(col("hot_rank") <= 10) \
        .select("item_id", "category_id", "total_score", "hot_rank", "category_rank") \
        .orderBy("hot_rank") \
        .show()

    return ranked_df


def compute_category_preference(df):
    """
    分析品类偏好排行
    统计各品类的总行为量和热度
    """
    print("[INFO] 计算品类偏好排行...")

    category_stats = df.groupBy("category_id") \
        .agg(
            count("*").alias("total_actions"),
            countDistinct("user_id").alias("user_count"),
            countDistinct("item_id").alias("item_count"),
            spark_sum(when(col("behavior_type") == "buy", 1).otherwise(0)).alias("buy_count")
        ) \
        .withColumn(
            "buy_conversion_rate",
            when(col("total_actions") > 0,
                 round(col("buy_count") / col("total_actions"), 4))
            .otherwise(0)
        ) \
        .orderBy(col("total_actions").desc())

    print("品类偏好排行（Top 10）:")
    category_stats.show(10, truncate=False)

    return category_stats


def compute_daily_hotness(df):
    """
    计算每日商品热度（用于时间序列分析）
    """
    print("[INFO] 计算每日商品热度...")

    daily_hotness = df.groupBy("item_id", "event_date") \
        .agg(
            count("*").alias("daily_actions"),
            countDistinct("user_id").alias("daily_users")
        ) \
        .orderBy("item_id", "event_date")

    return daily_hotness


def write_to_hive(spark_session, ranked_df, category_stats):
    """
    写入结果到Hive ADS表
    """
    print(f"[INFO] 写入Hive表: {ADS_DATABASE}.{ADS_TABLE}")

    # 准备最终输出数据
    today = datetime.now().strftime("%Y-%m-%d")

    # product_name 在DWD源数据中不存在，使用占位符
    final_df = ranked_df.select(
        "item_id", "category_id",
        lit("").alias("product_name"),
        "total_score", "pv_score", "click_score", "cart_score",
        "buy_score", "fav_score", "search_score",
        "hot_rank", "category_rank", "trend_direction",
        lit(today).alias("update_time")
    ).withColumn("dt", lit(today))

    # 写入Hive ADS表
    final_df.write \
        .mode("overwrite") \
        .format("parquet") \
        .option("compression", "snappy") \
        .partitionBy("dt") \
        .saveAsTable(f"{ADS_DATABASE}.{ADS_TABLE}")

    count = spark_session.sql(f"SELECT COUNT(*) FROM {ADS_DATABASE}.{ADS_TABLE}").collect()[0][0]
    print(f"[INFO] 商品热度表写入完成，共 {count:,} 条记录")

    # 写入品类偏好表
    cat_table = f"{ADS_DATABASE}.ads_category_preference"
    category_stats.withColumn("update_time", lit(today)) \
        .write \
        .mode("overwrite") \
        .format("parquet") \
        .saveAsTable(cat_table)

    cat_count = spark_session.sql(f"SELECT COUNT(*) FROM {cat_table}").collect()[0][0]
    print(f"[INFO] 品类偏好表写入完成，共 {cat_count:,} 条记录")


def main():
    """
    主执行流程
    """
    spark = create_spark_session()

    try:
        # 确保ADS数据库存在
        spark.sql(f"CREATE DATABASE IF NOT EXISTS {ADS_DATABASE}")

        # 步骤1: 读取数据
        df = read_dwd_data(spark)

        # 步骤2: 计算商品热度评分
        product_stats = compute_product_hotness(df)

        # 步骤3: 计算排名
        ranked_df = compute_rankings(product_stats)

        # 步骤4: 品类偏好分析
        category_stats = compute_category_preference(df)

        # 步骤5: 写入Hive ADS表
        write_to_hive(spark, ranked_df, category_stats)

        # 步骤6: 输出统计摘要
        print("\n========== 商品热度分析报告 ==========")
        print(f"分析商品总数: {product_stats.count():,}")
        print(f"分析品类总数: {category_stats.count():,}")

        # Top10热门商品
        print("\nTop 10 热门商品:")
        spark.sql(f"""
            SELECT hot_rank, item_id, category_id, total_score
            FROM {ADS_DATABASE}.{ADS_TABLE}
            WHERE hot_rank <= 10
            ORDER BY hot_rank
        """).show()

        print("[完成] 商品热度分析任务执行成功!")

    except Exception as e:
        print(f"[ERROR] 任务执行失败: {str(e)}")
        sys.exit(1)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
