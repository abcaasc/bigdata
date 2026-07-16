#!/usr/bin/env python3
"""
异常检测 - Z-score / IQR 近似
对数据集中的数值列进行异常检测，输出异常报告
"""
import sys
import json
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, mean, stddev, expr
from pyspark.sql.window import Window
import pyspark.sql.functions as F


def detect_anomalies_zscore(df, num_col, threshold=3.0):
    """Z-score 异常检测"""
    stats = df.select(
        mean(col(num_col)).alias('mean'),
        stddev(col(num_col)).alias('stddev')
    ).collect()[0]

    m = stats['mean']
    s = stats['stddev']
    if m is None or s is None or s == 0:
        return None, 0

    anomaly_df = df.withColumn(
        'z_score',
        expr(f'ABS(({num_col} - {m}) / {s})')
    ).filter(col('z_score') > threshold)

    count = anomaly_df.count()
    return anomaly_df, count


def detect_anomalies_iqr(df, num_col, multiplier=1.5):
    """IQR 异常检测（基于近似分位数）"""
    quantiles = df.approxQuantile(num_col, [0.25, 0.75], 0.01)
    if len(quantiles) < 2:
        return None, 0

    q1, q3 = quantiles[0], quantiles[1]
    iqr = q3 - q1
    if iqr == 0:
        return None, 0

    lower = q1 - multiplier * iqr
    upper = q3 + multiplier * iqr

    anomaly_df = df.filter(
        (col(num_col) < lower) | (col(num_col) > upper)
    ).withColumn('anomaly_type',
                 when(col(num_col) < lower, F.lit('low'))
                 .when(col(num_col) > upper, F.lit('high'))
                 )

    count = anomaly_df.count()
    return anomaly_df, count


def detect_all(input_path, output_path, method='iqr', threshold=3.0):
    """全数据异常检测"""
    spark = SparkSession.builder \
        .appName('AnomalyDetector') \
        .config('spark.sql.adaptive.enabled', 'true') \
        .getOrCreate()

    try:
        # 尝试 parquet，否则 csv
        try:
            df = spark.read.parquet(input_path)
        except Exception:
            df = spark.read.format('csv').option('header', 'true') \
                .option('inferSchema', 'true').load(input_path)

        numeric_cols = [f.name for f in df.schema.fields
                        if 'int' in str(f.dataType).lower()
                        or 'double' in str(f.dataType).lower()
                        or 'float' in str(f.dataType).lower()]

        total_rows = df.count()
        report = {
            'input': input_path,
            'total_rows': total_rows,
            'numeric_columns_checked': len(numeric_cols),
            'anomalies': {},
        }

        for num_col in numeric_cols[:20]:  # 最多20列
            if method == 'zscore':
                anomaly_df, count = detect_anomalies_zscore(df, num_col, threshold)
            else:
                anomaly_df, count = detect_anomalies_iqr(df, num_col)

            if anomaly_df is not None and count > 0:
                sample_rows = anomaly_df.select(num_col, F.when(
                    F.lit(True), F.lit('anomaly')
                ).alias('tag')).limit(10).collect()

                report['anomalies'][num_col] = {
                    'count': count,
                    'ratio': round(count / max(total_rows, 1) * 100, 2),
                    'samples': [float(r[num_col]) for r in sample_rows if r[num_col] is not None][:5],
                }
                print(f'[AnomalyDetector] {num_col}: {count} 个异常 ({report["anomalies"][num_col]["ratio"]}%)')

        # 保存
        result_json = json.dumps(report, ensure_ascii=False, indent=2, default=str)
        spark.sparkContext.parallelize([result_json]).saveAsTextFile(output_path)
        print(f'[AnomalyDetector] 检测完成, 输出: {output_path}')
    finally:
        spark.stop()


if __name__ == '__main__':
    input_path = sys.argv[1] if len(sys.argv) > 1 else '/ecommerce/cleaned_data'
    output_path = sys.argv[2] if len(sys.argv) > 2 else '/ecommerce/anomaly_report'
    method = sys.argv[3] if len(sys.argv) > 3 else 'iqr'
    threshold = float(sys.argv[4]) if len(sys.argv) > 4 else 3.0
    detect_all(input_path, output_path, method, threshold)
