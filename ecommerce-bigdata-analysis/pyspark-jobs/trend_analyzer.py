#!/usr/bin/env python3
"""
趋势分析 - 滑动窗口/变化率/周期性检测
对时序数据进行趋势分析，识别上升/下降/周期性模式
"""
import sys
import json
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, lag, avg, stddev
from pyspark.sql.window import Window
import pyspark.sql.functions as F


def analyze_trends(input_path, output_path, date_col='date', value_col='value', window_size=7):
    """趋势分析"""
    spark = SparkSession.builder \
        .appName('TrendAnalyzer') \
        .config('spark.sql.adaptive.enabled', 'true') \
        .getOrCreate()

    try:
        try:
            df = spark.read.parquet(input_path)
        except Exception:
            df = spark.read.format('csv').option('header', 'true') \
                .option('inferSchema', 'true').load(input_path)

        # 检查必要的列
        available_cols = [c.lower() for c in df.columns]
        actual_date_col = None
        actual_value_col = None

        for c in df.columns:
            cl = c.lower()
            if any(k in cl for k in ['date', 'time', 'day', '日期', '时间']):
                actual_date_col = c
            if any(k in cl for k in ['value', 'count', 'amount', 'price', '数值', '值']):
                actual_value_col = c

        if not actual_date_col or not actual_value_col:
            # 尝试第一个数值列用作 value
            numeric_cols = [f.name for f in df.schema.fields
                           if 'int' in str(f.dataType).lower()
                           or 'double' in str(f.dataType).lower()
                           or 'float' in str(f.dataType).lower()]
            if numeric_cols:
                actual_value_col = numeric_cols[0]

        if not actual_value_col:
            print('[TrendAnalyzer] 未找到合适的数值列')
            return

        report = {
            'input': input_path,
            'value_column': actual_value_col,
            'date_column': actual_date_col,
            'analysis': {},
        }

        # 排序
        if actual_date_col:
            df = df.orderBy(actual_date_col)

        w = Window.orderBy(actual_date_col) if actual_date_col else Window.orderBy(F.lit(1))

        # 滑动平均
        window_spec = w.rowsBetween(-window_size, 0)
        trend_df = df.withColumn(
            'rolling_avg',
            avg(col(actual_value_col)).over(window_spec)
        )

        # 变化率（环比）
        trend_df = trend_df.withColumn(
            'prev_value',
            lag(col(actual_value_col), 1).over(w)
        )
        trend_df = trend_df.withColumn(
            'change_rate',
            F.when(
                col('prev_value').isNotNull() & (col('prev_value') != 0),
                (col(actual_value_col) - col('prev_value')) / col('prev_value') * 100
            ).otherwise(F.lit(0))
        )

        # 统计趋势
        stats = trend_df.select(
            avg(col(actual_value_col)).alias('mean'),
            stddev(col(actual_value_col)).alias('stddev'),
            F.min(col(actual_value_col)).alias('min'),
            F.max(col(actual_value_col)).alias('max'),
            avg(col('change_rate')).alias('avg_change_rate'),
        ).collect()[0]

        # 检测趋势方向
        if trend_df.count() > window_size * 2:
            first_half = trend_df.limit(int(trend_df.count() / 2)) \
                .select(avg(col(actual_value_col))).collect()[0][0] or 0
            second_half = trend_df.orderBy(col(actual_date_col).desc() if actual_date_col else F.rand()) \
                .limit(int(trend_df.count() / 2)) \
                .select(avg(col(actual_value_col))).collect()[0][0] or 0

            change_pct = ((second_half - first_half) / abs(first_half)) * 100 if first_half != 0 else 0

            if abs(change_pct) < 5:
                direction = 'stable'
            elif change_pct > 0:
                direction = 'up'
            else:
                direction = 'down'
        else:
            direction = 'insufficient'
            change_pct = 0

        report['analysis'] = {
            'direction': direction,
            'change_pct': round(float(change_pct), 2),
            'mean': round(float(stats['mean']), 4) if stats['mean'] else 0,
            'stddev': round(float(stats['stddev']), 4) if stats['stddev'] else 0,
            'min': float(stats['min']) if stats['min'] else 0,
            'max': float(stats['max']) if stats['max'] else 0,
            'avg_change_rate': round(float(stats['avg_change_rate']), 4) if stats['avg_change_rate'] else 0,
            'total_points': trend_df.count(),
        }

        # 保存
        result_json = json.dumps(report, ensure_ascii=False, indent=2, default=str)
        spark.sparkContext.parallelize([result_json]).saveAsTextFile(output_path)
        print(f'[TrendAnalyzer] 趋势分析完成: {direction} ({change_pct:.1f}%)')
        print(f'[TrendAnalyzer] 输出: {output_path}')
    finally:
        spark.stop()


if __name__ == '__main__':
    input_path = sys.argv[1] if len(sys.argv) > 1 else '/ecommerce/cleaned_data'
    output_path = sys.argv[2] if len(sys.argv) > 2 else '/ecommerce/trend_result'
    date_col = sys.argv[3] if len(sys.argv) > 3 else ''
    value_col = sys.argv[4] if len(sys.argv) > 4 else ''
    window_size = int(sys.argv[5]) if len(sys.argv) > 5 else 7
    analyze_trends(input_path, output_path, date_col, value_col, window_size)
