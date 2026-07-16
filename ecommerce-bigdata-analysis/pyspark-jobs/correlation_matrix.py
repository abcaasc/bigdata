#!/usr/bin/env python3
"""
相关性矩阵计算
对数据集的数值列计算 Pearson/Spearman 相关性矩阵
"""
import sys
import json
from pyspark.sql import SparkSession
from pyspark.sql.functions import col
from pyspark.ml.stat import Correlation
from pyspark.ml.feature import VectorAssembler
import pyspark.sql.functions as F


def compute_correlation(input_path, output_path, method='pearson'):
    """计算相关性矩阵"""
    spark = SparkSession.builder \
        .appName('CorrelationMatrix') \
        .config('spark.sql.adaptive.enabled', 'true') \
        .getOrCreate()

    try:
        # 读取数据
        try:
            df = spark.read.parquet(input_path)
        except Exception:
            df = spark.read.format('csv').option('header', 'true') \
                .option('inferSchema', 'true').load(input_path)

        # 获取数值列
        numeric_cols = [f.name for f in df.schema.fields
                        if 'int' in str(f.dataType).lower()
                        or 'double' in str(f.dataType).lower()
                        or 'float' in str(f.dataType).lower()
                        or 'decimal' in str(f.dataType).lower()]

        if len(numeric_cols) < 2:
            print(f'[CorrelationMatrix] 至少需要2个数值列，只有 {len(numeric_cols)} 个')
            result = {'error': '至少需要2个数值列', 'numeric_columns': numeric_cols}
            spark.sparkContext.parallelize([json.dumps(result)]).saveAsTextFile(output_path)
            return

        # 过滤空值
        df_clean = df.select(numeric_cols).dropna()
        print(f'[CorrelationMatrix] 数值列: {numeric_cols}, 有效行数: {df_clean.count()}')

        if df_clean.count() < 10:
            print('[CorrelationMatrix] 有效数据太少')
            return

        # 构建特征向量
        assembler = VectorAssembler(inputCols=numeric_cols, outputCol='features')
        vector_df = assembler.transform(df_clean).select('features')

        # 计算相关性
        corr_method = 'spearman' if method == 'spearman' else 'pearson'
        corr_matrix = Correlation.corr(vector_df, 'features', corr_method).collect()[0][0]
        corr_array = corr_matrix.toArray().tolist()

        # 构建结果
        result = {
            'method': corr_method,
            'columns': numeric_cols,
            'matrix': [[round(v, 4) for v in row] for row in corr_array],
        }

        # 高相关对
        high_pairs = []
        for i in range(len(numeric_cols)):
            for j in range(i + 1, len(numeric_cols)):
                val = corr_array[i][j]
                if abs(val) > 0.7:
                    high_pairs.append({
                        'col1': numeric_cols[i],
                        'col2': numeric_cols[j],
                        'correlation': round(val, 4),
                    })
        result['high_correlations'] = high_pairs

        # 保存
        result_json = json.dumps(result, ensure_ascii=False, indent=2)
        spark.sparkContext.parallelize([result_json]).saveAsTextFile(output_path)

        print(f'[CorrelationMatrix] 完成: {len(numeric_cols)}个数值列')
        print(f'[CorrelationMatrix] 高相关对: {len(high_pairs)}')
        print(f'[CorrelationMatrix] 输出: {output_path}')
    finally:
        spark.stop()


if __name__ == '__main__':
    input_path = sys.argv[1] if len(sys.argv) > 1 else '/ecommerce/cleaned_data'
    output_path = sys.argv[2] if len(sys.argv) > 2 else '/ecommerce/correlation_result'
    method = sys.argv[3] if len(sys.argv) > 3 else 'pearson'
    compute_correlation(input_path, output_path, method)
