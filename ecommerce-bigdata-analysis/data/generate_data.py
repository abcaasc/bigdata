"""
电商用户行为数据模拟生成器
========================
功能：生成100万条电商用户行为模拟数据，写入CSV文件
特点：流式写入，不一次性加载全部数据到内存
输出格式：user_id,item_id,category_id,behavior_type,timestamp,province,city
"""

import csv
import random
import time
import argparse
from datetime import datetime, timedelta
import os

# ==================== 配置参数 ====================
OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "generated")  # 输出目录
USER_COUNT = 10000           # 用户数（模拟10000个不同用户）
ITEM_COUNT = 5000            # 商品数（模拟5000个不同商品）
CATEGORY_COUNT = 100         # 品类数（模拟100个商品品类）
RECORD_COUNT = 1000000       # 目标生成100万条记录
BEHAVIOR_TYPES = ['pv', 'click', 'cart', 'buy', 'fav', 'search']   # 行为类型列表
BEHAVIOR_WEIGHTS = [0.35, 0.25, 0.12, 0.08, 0.10, 0.10]           # 各行为类型概率权重

# 地域分布配置：省份 -> 城市列表
REGIONS = {
    "北京": ["北京"],
    "上海": ["上海"],
    "广东": ["广州", "深圳", "东莞", "佛山"],
    "浙江": ["杭州", "宁波", "温州"],
    "江苏": ["南京", "苏州", "无锡"],
    "四川": ["成都", "绵阳"],
    "湖北": ["武汉", "宜昌"],
    "其他": ["其他"]
}

# 时间范围：模拟最近30天的数据
END_DATE = datetime.now()
START_DATE = END_DATE - timedelta(days=30)


def generate_one_record(user_id: int, item_id: int, category_id: int,
                         timestamp: int, province: str, city: str,
                         behavior_type: str) -> list:
    """
    生成单条行为记录

    参数说明：
        user_id: 用户ID
        item_id: 商品ID
        category_id: 品类ID
        timestamp: 行为时间戳（毫秒）
        province: 省份
        city: 城市
        behavior_type: 行为类型

    返回：
        [user_id, item_id, category_id, behavior_type, timestamp, province, city]
    """
    return [str(user_id), str(item_id), str(category_id),
            behavior_type, str(timestamp), province, city]


def setup_output_directory() -> str:
    """
    创建输出目录（如果不存在）
    返回输出目录路径
    """
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
        print(f"[INFO] 已创建输出目录: {OUTPUT_DIR}")
    return OUTPUT_DIR


def generate_data():
    """
    主生成函数：生成100万条模拟数据并写入CSV文件
    使用流式写入方式，避免内存溢出
    """
    output_dir = setup_output_directory()
    output_file = os.path.join(output_dir, "user_behavior.csv")

    # 预生成区域列表，用于随机选择
    region_list = []
    for province, cities in REGIONS.items():
        for city in cities:
            region_list.append((province, city))

    print(f"[INFO] 开始生成 {RECORD_COUNT:,} 条模拟数据...")
    print(f"[INFO] 用户数: {USER_COUNT}, 商品数: {ITEM_COUNT}, 品类数: {CATEGORY_COUNT}")
    print(f"[INFO] 时间范围: {START_DATE.strftime('%Y-%m-%d')} ~ {END_DATE.strftime('%Y-%m-%d')}")
    print(f"[INFO] 输出文件: {output_file}")

    start_time = time.time()
    batch_size = 10000  # 每批写入10000条，然后flush

    with open(output_file, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        # 写入CSV表头
        writer.writerow(["user_id", "item_id", "category_id",
                         "behavior_type", "timestamp", "province", "city"])

        batch_buffer = []
        for i in range(1, RECORD_COUNT + 1):
            # 随机生成一条记录的各字段
            user_id = random.randint(1, USER_COUNT)
            item_id = random.randint(1, ITEM_COUNT)
            category_id = random.randint(1, CATEGORY_COUNT)

            # 按权重随机选择行为类型
            behavior_type = random.choices(BEHAVIOR_TYPES, weights=BEHAVIOR_WEIGHTS, k=1)[0]

            # 在30天时间范围内随机生成时间戳（毫秒）
            random_seconds = random.randint(0, int((END_DATE - START_DATE).total_seconds()))
            record_time = START_DATE + timedelta(seconds=random_seconds)
            timestamp = int(record_time.timestamp() * 1000)

            # 随机选择地域
            province, city = random.choice(region_list)

            # 生成记录
            record = generate_one_record(user_id, item_id, category_id,
                                         timestamp, province, city, behavior_type)
            batch_buffer.append(record)

            # 每batch_size条写入一次文件
            if len(batch_buffer) >= batch_size:
                writer.writerows(batch_buffer)
                batch_buffer = []

            # 每10万条输出一次进度
            if i % 100000 == 0:
                elapsed = time.time() - start_time
                rate = i / elapsed if elapsed > 0 else 0
                print(f"[进度] 已生成 {i:,}/{RECORD_COUNT:,} 条 | "
                      f"耗时 {elapsed:.2f}s | 速率 {rate:.0f} 条/s")

        # 写入剩余数据
        if batch_buffer:
            writer.writerows(batch_buffer)

    elapsed = time.time() - start_time
    print(f"\n[完成] 数据生成完毕！")
    print(f"[完成] 总记录数: {RECORD_COUNT:,}")
    print(f"[完成] 输出文件: {output_file}")
    print(f"[完成] 文件大小: {os.path.getsize(output_file) / 1024 / 1024:.2f} MB")
    print(f"[完成] 总耗时: {elapsed:.2f}s")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='生成电商用户行为模拟数据')
    parser.add_argument('--output', type=str, default=None,
                        help='输出目录（默认: ./generated）')
    parser.add_argument('--records', type=int, default=RECORD_COUNT,
                        help=f'生成记录数（默认: {RECORD_COUNT}）')
    args = parser.parse_args()

    if args.output:
        OUTPUT_DIR = args.output
    if args.records:
        RECORD_COUNT = args.records

    print(f"[配置] 输出目录: {OUTPUT_DIR}")
    print(f"[配置] 记录数: {RECORD_COUNT:,}")
    generate_data()
