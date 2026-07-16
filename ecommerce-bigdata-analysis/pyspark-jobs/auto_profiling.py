#!/usr/bin/env python3
"""
自动数据画像 - 统计摘要/分布/相关性
对数据集自动生成描述性统计、分布分析和相关性矩阵
"""
import sys
import json
from pyspark.sql import SparkSession
from pyspark.sql.functions import count, mean, stddev, min as spark_min, max as spark_max
from pyspark.sql.functions import approx_count_distinct, col, when


def auto_profile(input_path, output_path, data_format='parquet'):
    """自动数据画像"""
    spark = SparkSession.builder \
        .appName('AutoProfiling') \
        .config('spark.sql.adaptive.enabled', 'true') \
        .getOrCreate()

    try:
        # 读取数据
        if data_format == 'parquet':
            df = spark.read.parquet(input_path)
        else:
            df = spark.read.format('csv').option('header', 'true') \
                .option('inferSchema', 'true').load(input_path)

        total_rows = df.count()
        total_cols = len(df.columns)

        summary = {
            'dataset': input_path.split('/')[-1],
            'total_rows': total_rows,
            'total_columns': total_cols,
            'columns': {},
        }

        # 逐列分析
        for cname in df.columns:
            col_data = df.select(cname)
            non_null = col_data.filter(col(cname).isNotNull()).count()
            null_count = total_rows - non_null
            unique_count = col_data.select(approx_count_distinct(cname)).collect()[0][0]
            dtype = str(df.schema[cname].dataType)

            col_info = {
                'type': dtype,
                'non_null': non_null,
                'null_count': null_count,
                'null_ratio': round(null_count / max(total_rows, 1), 4),
                'unique_count': unique_count,
                'unique_ratio': round(unique_count / max(non_null, 1), 4),
            }

            # 数值列统计
            if 'int' in dtype.lower() or 'double' in dtype.lower() or 'float' in dtype.lower():
                stats = df.select(
                    mean(cname).alias('mean'),
                    stddev(cname).alias('stddev'),
                    spark_min(cname).alias('min'),
                    spark_max(cname).alias('max'),
                ).collect()[0]
                col_info.update({
                    'mean': round(float(stats['mean']), 4) if stats['mean'] is not None else None,
                    'stddev': round(float(stats['stddev']), 4) if stats['stddev'] is not None else None,
                    'min': float(stats['min']) if stats['min'] is not None else None,
                    'max': float(stats['max']) if stats['max'] is not None else None,
                })

            summary['columns'][cname] = col_info

        # 保存画像结果
        result_json = json.dumps(summary, ensure_ascii=False, indent=2)
        sc = spark.sparkContext
        sc.parallelize([result_json]).saveAsTextFile(output_path)

        print(f'[AutoProfiling] 画像完成: {total_rows}行 x {total_cols}列')
        print(f'[AutoProfiling] 输出: {output_path}')
    finally:
        spark.stop()


if __name__ == '__main__':
    input_path = sys.argv[1] if len(sys.argv) > 1 else '/ecommerce/cleaned_data'
    output_path = sys.argv[2] if len(sys.argv) > 2 else '/ecommerce/profile_result'
    data_format = sys.argv[3] if len(sys.argv) > 3 else 'parquet'
    auto_profile(input_path, output_path, data_format)
