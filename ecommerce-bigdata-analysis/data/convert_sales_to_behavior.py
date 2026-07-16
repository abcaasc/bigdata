#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将销售数据转换为模拟用户行为数据
输入：销售数据CSV (update_time, id, title, price, sale_count, comment_count, 店名)
输出：用户行为CSV (user_id, item_id, category_id, behavior_type, timestamp, province, city)
"""

import pandas as pd
import random
import glob
import os
from datetime import datetime, timedelta
import argparse

# 配置
BEHAVIOR_TYPES = ['pv', 'click', 'cart', 'buy', 'fav', 'search']
BEHAVIOR_WEIGHTS = [0.35, 0.25, 0.12, 0.08, 0.10, 0.10]

REGIONS = {
    "北京": ["北京"],
    "上海": ["上海"],
    "广东": ["广州", "深圳", "东莞", "佛山"],
    "浙江": ["杭州", "宁波", "温州"],
    "江苏": ["南京", "苏州", "无锡"],
    "四川": ["成都", "绵阳"],
    "湖北": ["武汉", "宜昌"],
    "山东": ["济南", "青岛"],
    "河南": ["郑州", "洛阳"],
    "其他": ["其他"]
}


def convert_sales_to_behavior(input_file, output_file, target_records=100000):
    """
    转换销售数据为用户行为数据
    
    策略：
    1. 每条销售记录根据 sale_count 生成多个购买行为
    2. 为每个商品生成浏览、点击等行为
    3. 模拟用户ID和时间戳
    """
    import glob as glob_mod
    import os as os_mod
    
    # 处理通配符
    if '*' in str(input_file) or '?' in str(input_file):
        files = glob_mod.glob(str(input_file))
        if not files:
            files = glob_mod.glob(os_mod.path.join(os_mod.getcwd(), str(input_file)))
        if files:
            input_file = files[0]
            print(f"  匹配到文件: {input_file}")
        else:
            raise FileNotFoundError(f"未找到匹配的文件: {input_file}")
    
    print(f"[1/4] 读取销售数据: {input_file}")
    df_sales = pd.read_csv(input_file, encoding='utf-8')
    print(f"  读取到 {len(df_sales)} 条商品销售记录")
    
    # 标准化列名（中英文映射）
    col_name_map = {
        'id': 'id',
        'sale_count': 'sale_count',
        'update_time': 'update_time',
        '商品id': 'id',
        '商品ID': 'id',
        '销量': 'sale_count',
        '更新时间': 'update_time',
        '店名': 'shop',
    }
    df_sales.rename(columns=col_name_map, inplace=True)
    df_sales.columns = df_sales.columns.str.strip().str.lower()

    # 确保必要列存在
    required_cols = ['id', 'sale_count', 'update_time']
    missing = [c for c in required_cols if c not in df_sales.columns]
    if missing:
        print(f"[WARN] 缺少必要列: {missing}")
        # 使用默认值填充
        for c in missing:
            df_sales[c] = 0 if c == 'id' or c == 'sale_count' else '2024-11-11'
    
    print(f"[2/4] 生成用户行为数据...")
    behaviors = []
    
    # 为每个商品生成行为
    for idx, row in df_sales.iterrows():
        if idx % 100 == 0:
            print(f"  处理第 {idx+1}/{len(df_sales)} 条商品...", end='\r')
        
        item_id = int(hash(str(row['id'])) % 10000000)  # 生成数字ID
        category_id = int(item_id % 100) + 1  # 模拟品类ID
        
        # 根据销量生成购买行为
        sale_count = int(row.get('sale_count', 10))
        
        # 生成购买行为 (buy)
        for _ in range(min(sale_count, 100)):  # 最多生成100条购买记录
            user_id = random.randint(1, 50000)
            timestamp = generate_timestamp(row.get('update_time', '2024-11-11'))
            province, city = random.choice(list(REGIONS.items()))
            city = random.choice(city)
            
            behaviors.append({
                'user_id': user_id,
                'item_id': item_id,
                'category_id': category_id,
                'behavior_type': 'buy',
                'timestamp': timestamp,
                'province': province,
                'city': city
            })
        
        # 根据销量推断浏览量（一般浏览量是销量的10-50倍）
        pv_count = sale_count * random.randint(10, 50)
        for _ in range(min(pv_count, 500)):  # 最多生成500条浏览
            user_id = random.randint(1, 50000)
            timestamp = generate_timestamp(row.get('update_time', '2024-11-11'))
            province, city = random.choice(list(REGIONS.items()))
            city = random.choice(city)
            
            behaviors.append({
                'user_id': user_id,
                'item_id': item_id,
                'category_id': category_id,
                'behavior_type': 'pv',
                'timestamp': timestamp,
                'province': province,
                'city': city
            })
        
        # 生成其他行为
        for behavior in ['click', 'cart', 'fav', 'search']:
            count = int(sale_count * random.uniform(0.5, 3))
            for _ in range(min(count, 50)):
                user_id = random.randint(1, 50000)
                timestamp = generate_timestamp(row.get('update_time', '2024-11-11'))
                province, city = random.choice(list(REGIONS.items()))
                city = random.choice(city)
                
                behaviors.append({
                    'user_id': user_id,
                    'item_id': item_id,
                    'category_id': category_id,
                    'behavior_type': behavior,
                    'timestamp': timestamp,
                    'province': province,
                    'city': city
                })
        
        # 如果数据量够了就停止
        if len(behaviors) >= target_records:
            break
    
    print(f"\n[3/4] 生成 {len(behaviors)} 条行为记录")
    
    # 转换为DataFrame并保存
    df_behavior = pd.DataFrame(behaviors)
    df_behavior.to_csv(output_file, index=False, encoding='utf-8')
    
    print(f"[4/4] 保存到: {output_file}")
    print(f"  文件大小: {df_behavior.memory_usage(deep=True).sum() / 1024 / 1024:.2f} MB")
    
    # 统计
    print("\n行为类型分布:")
    print(df_behavior['behavior_type'].value_counts())
    
    return output_file


def generate_timestamp(date_str):
    """根据日期字符串生成时间戳（毫秒）"""
    try:
        # 尝试多种日期格式
        for fmt in ['%Y/%m/%d', '%Y-%m-%d', '%Y/%m/%d %H:%M', '%Y-%m-%d %H:%M:%S']:
            try:
                dt = datetime.strptime(str(date_str).strip(), fmt)
                # 添加随机时间偏移
                dt = dt + timedelta(hours=random.randint(0, 23), minutes=random.randint(0, 59))
                return int(dt.timestamp() * 1000)
            except:
                continue
    except:
        pass
    
    # 默认返回双11时间
    dt = datetime(2024, 11, 11, random.randint(0, 23), random.randint(0, 59))
    return int(dt.timestamp() * 1000)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='销售数据转用户行为数据')
    parser.add_argument('--input', type=str, required=True, help='输入销售数据CSV')
    parser.add_argument('--output', type=str, default='user_behavior.csv', help='输出行为数据CSV')
    parser.add_argument('--records', type=int, default=100000, help='目标生成记录数')
    
    args = parser.parse_args()
    
    convert_sales_to_behavior(args.input, args.output, args.records)
    print("\n转换完成！")
