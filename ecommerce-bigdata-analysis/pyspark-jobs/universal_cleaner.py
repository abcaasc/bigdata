#!/usr/bin/env python3
"""
通用数据清洗脚本 - 支持多领域数据
根据领域识别结果，自动应用对应的清洗规则
"""
import sys
import json
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, lower, trim, when, lit
from pyspark.sql.types import *


def clean_ecommerce(df):
    """电商领域清洗：过滤异常价格、标准化行为类型"""
    price_cols = [c for c in df.columns if 'price' in c.lower()]
    for pc in price_cols:
        df = df.filter(col(pc).isNull() | (col(pc) >= 0))
    # 标准行为类型
    behavior_cols = [c for c in df.columns if 'behavior' in c.lower() or 'type' in c.lower()]
    for bc in behavior_cols:
        valid_types = ['pv', 'click', 'cart', 'buy', 'fav', '浏览', '点击', '加购', '购买', '收藏']
        df = df.withColumn(bc, lower(trim(col(bc))))
    return df


def clean_weather(df):
    """气候领域清洗：温度范围校验(-90~60)、AQI范围校验"""
    temp_cols = [c for c in df.columns if any(k in c.lower() for k in ['temp', '温度', '气温'])]
    for tc in temp_cols:
        df = df.filter(col(tc).isNull() | ((col(tc) >= -90) & (col(tc) <= 60)))
    aqi_cols = [c for c in df.columns if 'aqi' in c.lower()]
    for ac in aqi_cols:
        df = df.filter(col(ac).isNull() | ((col(ac) >= 0) & (col(ac) <= 500)))
    return df


def clean_finance(df):
    """金融领域清洗：OHLC一致性校验"""
    cols_lower = {c.lower(): c for c in df.columns}
    if 'open' in cols_lower and 'high' in cols_lower and 'low' in cols_lower and 'close' in cols_lower:
        o, h, l_, c_ = cols_lower['open'], cols_lower['high'], cols_lower['low'], cols_lower['close']
        df = df.filter(col(h) >= col(o))
        df = df.filter(col(h) >= col(c_))
        df = df.filter(col(l_) <= col(o))
        df = df.filter(col(l_) <= col(c_))
    return df


def clean_education(df):
    """教育领域清洗：成绩范围校验(0~100)"""
    score_cols = [c for c in df.columns if any(k in c.lower() for k in ['score', '成绩', '分数', 'grade'])]
    for sc in score_cols:
        df = df.filter(col(sc).isNull() | ((col(sc) >= 0) & (col(sc) <= 100)))
    return df


def clean_medical(df):
    """医疗领域清洗：生命体征范围校验"""
    vital_ranges = {
        'heart': (0, 300), '心率': (0, 300),
        'blood': (0, 300), '血压': (0, 300),
        'temperature': (35, 43), '体温': (35, 43),
        'bmi': (10, 60),
    }
    for cname in df.columns:
        ckey = cname.lower().replace('_', '').replace(' ', '')
        for key, (lo, hi) in vital_ranges.items():
            if key in ckey:
                df = df.filter(col(cname).isNull() | ((col(cname) >= lo) & (col(cname) <= hi)))
                break
    return df


def clean_universal(input_path, output_path, domain='general', field_mapping=None):
    """通用数据清洗主入口"""
    spark = SparkSession.builder \
        .appName('UniversalCleaner') \
        .config('spark.sql.adaptive.enabled', 'true') \
        .getOrCreate()

    try:
        df = spark.read.format('csv') \
            .option('header', 'true') \
            .option('inferSchema', 'true') \
            .option('multiLine', 'true') \
            .load(input_path)

        # 通用清洗
        original_count = df.count()
        df = df.dropDuplicates()
        df = df.dropna(how='all')

        # 字段映射
        if field_mapping:
            for src, tgt in field_mapping.items():
                if src in df.columns and src != tgt:
                    df = df.withColumnRenamed(src, tgt)

        # 领域特定清洗
        domain_cleaners = {
            'ecommerce': clean_ecommerce,
            'weather': clean_weather,
            'finance': clean_finance,
            'education': clean_education,
            'medical': clean_medical,
        }
        if domain in domain_cleaners:
            df = domain_cleaners[domain](df)

        cleaned_count = df.count()
        print(f'[UniversalCleaner] 原始行数: {original_count}, 清洗后: {cleaned_count}, 过滤: {original_count - cleaned_count}')

        df.write.mode('overwrite').parquet(output_path)
        print(f'[UniversalCleaner] 清洗完成，输出: {output_path}')
    finally:
        spark.stop()


if __name__ == '__main__':
    input_path = sys.argv[1] if len(sys.argv) > 1 else '/ecommerce/raw_data'
    output_path = sys.argv[2] if len(sys.argv) > 2 else '/ecommerce/cleaned_data'
    domain = sys.argv[3] if len(sys.argv) > 3 else 'general'
    mapping_json = sys.argv[4] if len(sys.argv) > 4 else '{}'
    field_mapping = json.loads(mapping_json)
    clean_universal(input_path, output_path, domain, field_mapping)
