"""
转化漏斗分析PySpark任务
======================
功能说明：
  1. 浏览->点击->加购->下单 转化漏斗计算
  2. 各阶段转化率、流失率
  3. 按品类、地域维度交叉分析
  4. 结果写入Hive ADS层

漏斗路径定义：
  浏览(pv) -> 点击(click) -> 加购(cart) -> 购买(buy)

关键指标：
  - 转化率 = 下一阶段用户数 / 当前阶段用户数
  - 流失率 = 1 - 转化率
  - 总转化率 = 最终阶段用户数 / 初始阶段用户数

运行方式：
  spark-submit --master yarn --deploy-mode cluster funnel_analysis.py

输入：Hive DWD层 dwd_user_behavior_detail 表
输出：Hive ADS层 ads_funnel_analysis 表
"""

from pyspark.sql import SparkSession
from pyspark.sql.functions import (
    col, count, countDistinct, when, round as spark_round, lit, coalesce, max as spark_max
)
from pyspark.sql.types import StructType, StructField, StringType, LongType, DoubleType
import sys
from datetime import datetime

# ==================== 配置参数 ====================
DWD_DATABASE = "ecommerce_dwd"
DWD_TABLE = "dwd_user_behavior_detail"
ADS_DATABASE = "ecommerce_ads"
ADS_TABLE = "ads_funnel_analysis"

# 漏斗阶段定义（有序列表）
FUNNEL_STAGES = ["pv", "click", "cart", "buy"]
STAGE_NAMES = {
    "pv": "浏览",
    "click": "点击",
    "cart": "加购",
    "buy": "购买"
}

# 漏斗阶段对应用户数指标名
STAGE_USER_FIELDS = {
    "pv": "pv_users",
    "click": "click_users",
    "cart": "cart_users",
    "buy": "buy_users"
}


def create_spark_session() -> SparkSession:
    """创建带Hive支持的SparkSession"""
    spark = SparkSession.builder \
        .appName("ECommerce_Funnel_Analysis") \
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


def compute_overall_funnel(df):
    """
    计算全局转化漏斗
    统计每个漏斗阶段的用户数，并计算转化率和流失率
    """
    print("\n========== 全局漏斗分析 ==========")

    # 统计每个阶段至少触发过一次行为的用户数
    funnel_data = {}
    for stage in FUNNEL_STAGES:
        stage_users = df.filter(col("behavior_type") == stage) \
            .select("user_id").distinct().count()
        funnel_data[stage] = stage_users
        print(f"  {STAGE_NAMES[stage]}用户数: {stage_users:,}")

    # 计算转化率和流失率
    results = []
    for i in range(len(FUNNEL_STAGES) - 1):
        current_stage = FUNNEL_STAGES[i]
        next_stage = FUNNEL_STAGES[i + 1]

        current_users = funnel_data[current_stage]
        next_users = funnel_data[next_stage]

        if current_users > 0:
            conversion_rate = round(next_users / current_users, 4)
            loss_rate = round(1 - conversion_rate, 4)
        else:
            conversion_rate = 0
            loss_rate = 0

        results.append({
            "from_stage": current_stage,
            "to_stage": next_stage,
            "from_users": current_users,
            "to_users": next_users,
            "conversion_rate": conversion_rate,
            "loss_rate": loss_rate
        })

        print(f"  {STAGE_NAMES[current_stage]} -> {STAGE_NAMES[next_stage]}: "
              f"转化率={conversion_rate*100:.2f}%, 流失率={loss_rate*100:.2f}%")

    # 计算总体转化率（浏览->购买）
    pv_users = funnel_data.get("pv", 0)
    buy_users = funnel_data.get("buy", 0)
    overall_rate = round(buy_users / pv_users, 4) if pv_users > 0 else 0
    print(f"\n  总体转化率(浏览->购买): {overall_rate*100:.2f}%")

    return funnel_data, results, overall_rate


def compute_category_funnel(df):
    """
    按品类维度分析转化漏斗
    计算每个品类的各阶段用户数和转化率
    """
    print("\n========== 按品类维度漏斗分析 ==========")

    # 按品类统计各阶段用户数
    category_funnel = df.groupBy("category_id") \
        .agg(
            countDistinct(when(col("behavior_type") == "pv", col("user_id"))).alias("pv_users"),
            countDistinct(when(col("behavior_type") == "click", col("user_id"))).alias("click_users"),
            countDistinct(when(col("behavior_type") == "cart", col("user_id"))).alias("cart_users"),
            countDistinct(when(col("behavior_type") == "buy", col("user_id"))).alias("buy_users")
        )

    # 计算各阶段转化率
    category_funnel = category_funnel.withColumn(
        "pv_to_click_rate",
        when(col("pv_users") > 0, spark_round(col("click_users") / col("pv_users"), 4)).otherwise(lit(0))
    ).withColumn(
        "click_to_cart_rate",
        when(col("click_users") > 0, spark_round(col("cart_users") / col("click_users"), 4)).otherwise(lit(0))
    ).withColumn(
        "cart_to_buy_rate",
        when(col("cart_users") > 0, spark_round(col("buy_users") / col("cart_users"), 4)).otherwise(lit(0))
    ).withColumn(
        "pv_to_buy_rate",
        when(col("pv_users") > 0, spark_round(col("buy_users") / col("pv_users"), 4)).otherwise(lit(0))
    ).orderBy(col("pv_users").desc())

    print("品类漏斗分析（Top 10）:")
    category_funnel.select(
        "category_id", "pv_users", "click_users", "cart_users", "buy_users",
        "pv_to_click_rate", "cart_to_buy_rate"
    ).show(10, truncate=False)

    return category_funnel


def compute_region_funnel(df):
    """
    按地域维度分析转化漏斗
    统计各省份的各阶段用户数和转化率
    """
    print("\n========== 按地域维度漏斗分析 ==========")

    region_funnel = df.groupBy("province") \
        .agg(
            countDistinct(when(col("behavior_type") == "pv", col("user_id"))).alias("pv_users"),
            countDistinct(when(col("behavior_type") == "click", col("user_id"))).alias("click_users"),
            countDistinct(when(col("behavior_type") == "cart", col("user_id"))).alias("cart_users"),
            countDistinct(when(col("behavior_type") == "buy", col("user_id"))).alias("buy_users")
        )

    region_funnel = region_funnel.withColumn(
        "pv_to_click_rate",
        when(col("pv_users") > 0, spark_round(col("click_users") / col("pv_users"), 4)).otherwise(lit(0))
    ).withColumn(
        "click_to_cart_rate",
        when(col("click_users") > 0, spark_round(col("cart_users") / col("click_users"), 4)).otherwise(lit(0))
    ).withColumn(
        "cart_to_buy_rate",
        when(col("cart_users") > 0, spark_round(col("buy_users") / col("cart_users"), 4)).otherwise(lit(0))
    ).withColumn(
        "pv_to_buy_rate",
        when(col("pv_users") > 0, spark_round(col("buy_users") / col("pv_users"), 4)).otherwise(lit(0))
    ).orderBy(col("pv_users").desc())

    print("地域漏斗分析:")
    region_funnel.show(truncate=False)

    return region_funnel


def build_ads_result(spark, funnel_data, funnel_results, overall_rate,
                     category_funnel, region_funnel):
    """
    构建ADS层结果数据，整合各维度漏斗分析
    """
    print("[INFO] 构建ADS层结果...")

    today = datetime.now().strftime("%Y-%m-%d")
    update_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. 全局漏斗结果
    overall_rows = []
    pv_users = funnel_data.get("pv", 0)
    click_users = funnel_data.get("click", 0)
    cart_users = funnel_data.get("cart", 0)
    buy_users = funnel_data.get("buy", 0)

    # 计算转化率和流失率
    pv2click_rate = round(click_users / pv_users, 4) if pv_users > 0 else 0
    click2cart_rate = round(cart_users / click_users, 4) if click_users > 0 else 0
    cart2buy_rate = round(buy_users / cart_users, 4) if cart_users > 0 else 0

    overall_data = [(
        today, "overall", "全部",
        pv_users, click_users, cart_users, buy_users,
        pv2click_rate, click2cart_rate, cart2buy_rate,
        round(buy_users / pv_users, 4) if pv_users > 0 else 0,
        round(1 - pv2click_rate, 4),
        round(1 - click2cart_rate, 4),
        round(1 - cart2buy_rate, 4),
        update_time, today
    )]

    # 2. 品类维度结果
    category_rows = []
    cat_data = category_funnel.collect()
    for row in cat_data:
        category_rows.append((
            today, "category", str(row["category_id"]),
            row["pv_users"], row["click_users"], row["cart_users"], row["buy_users"],
            row["pv_to_click_rate"], row["click_to_cart_rate"], row["cart_to_buy_rate"],
            row["pv_to_buy_rate"],
            round(1 - row["pv_to_click_rate"], 4),
            round(1 - row["click_to_cart_rate"], 4),
            round(1 - row["cart_to_buy_rate"], 4),
            update_time, today
        ))

    # 3. 地域维度结果
    region_rows = []
    reg_data = region_funnel.collect()
    for row in reg_data:
        region_rows.append((
            today, "region", str(row["province"]),
            row["pv_users"], row["click_users"], row["cart_users"], row["buy_users"],
            row["pv_to_click_rate"], row["click_to_cart_rate"], row["cart_to_buy_rate"],
            row["pv_to_buy_rate"],
            round(1 - row["pv_to_click_rate"], 4),
            round(1 - row["click_to_cart_rate"], 4),
            round(1 - row["cart_to_buy_rate"], 4),
            update_time, today
        ))

    # 合并所有维度数据
    all_rows = overall_data + category_rows + region_rows

    # 创建DataFrame
    schema = StructType([
        StructField("funnel_date", StringType(), True),
        StructField("dimension_type", StringType(), True),
        StructField("dimension_value", StringType(), True),
        StructField("pv_users", LongType(), True),
        StructField("click_users", LongType(), True),
        StructField("cart_users", LongType(), True),
        StructField("buy_users", LongType(), True),
        StructField("pv_to_click_rate", DoubleType(), True),
        StructField("click_to_cart_rate", DoubleType(), True),
        StructField("cart_to_buy_rate", DoubleType(), True),
        StructField("pv_to_buy_rate", DoubleType(), True),
        StructField("loss_rate_pv2click", DoubleType(), True),
        StructField("loss_rate_click2cart", DoubleType(), True),
        StructField("loss_rate_cart2buy", DoubleType(), True),
        StructField("update_time", StringType(), True),
        StructField("dt", StringType(), True)
    ])

    result_df = spark.createDataFrame(all_rows, schema)
    return result_df


def write_to_hive(spark_session, result_df):
    """
    写入漏斗分析结果到Hive ADS表
    """
    print(f"[INFO] 写入Hive表: {ADS_DATABASE}.{ADS_TABLE}")

    result_df.write \
        .mode("overwrite") \
        .format("parquet") \
        .option("compression", "snappy") \
        .partitionBy("dt") \
        .saveAsTable(f"{ADS_DATABASE}.{ADS_TABLE}")

    count = spark_session.sql(f"SELECT COUNT(*) FROM {ADS_DATABASE}.{ADS_TABLE}").collect()[0][0]
    print(f"[INFO] 漏斗分析结果写入完成，共 {count:,} 条记录")

    # 显示汇总结果
    print("\n各维度漏斗分析汇总:")
    spark_session.sql(f"""
        SELECT dimension_type, dimension_value,
               pv_users, click_users, cart_users, buy_users,
               pv_to_click_rate, click_to_cart_rate, cart_to_buy_rate
        FROM {ADS_DATABASE}.{ADS_TABLE}
        WHERE funnel_date = '{datetime.now().strftime("%Y-%m-%d")}'
        ORDER BY dimension_type, pv_users DESC
    """).show(20, truncate=False)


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

        # 步骤2: 全局漏斗分析
        funnel_data, funnel_results, overall_rate = compute_overall_funnel(df)

        # 步骤3: 品类维度漏斗分析
        category_funnel = compute_category_funnel(df)

        # 步骤4: 地域维度漏斗分析
        region_funnel = compute_region_funnel(df)

        # 步骤5: 构建ADS结果并写入Hive
        result_df = build_ads_result(
            spark, funnel_data, funnel_results, overall_rate,
            category_funnel, region_funnel
        )
        write_to_hive(spark, result_df)

        print("\n========== 转化漏斗分析报告 ==========")
        print(f"分析日期: {datetime.now().strftime('%Y-%m-%d')}")
        print(f"全局漏斗 - 浏览用户: {funnel_data.get('pv', 0):,}")
        print(f"全局漏斗 - 购买用户: {funnel_data.get('buy', 0):,}")
        print(f"全局漏斗 - 总转化率: {overall_rate*100:.2f}%")

        print("\n[完成] 转化漏斗分析任务执行成功!")

    except Exception as e:
        print(f"[ERROR] 任务执行失败: {str(e)}")
        sys.exit(1)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
