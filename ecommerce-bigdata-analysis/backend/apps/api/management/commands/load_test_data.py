# -*- coding: utf-8 -*-
"""
从 淘宝双十一销售数据.csv 加载测试数据到所有 Django 模型。

用法：
  python manage.py load_test_data
"""

import csv
import json
import os
import random
from datetime import datetime, timedelta, date

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.analysis.models import (
    DailyBehaviorStats, ProductHotness, FunnelAnalysis,
    UserPortrait, UserRetention,
)
from apps.api.models import DashboardAggregation
from apps.users.models import UserProfile

# CSV 文件路径（相对于项目根目录）
CSV_PATH = os.path.join(
    os.path.dirname(__file__),
    '../../../../../../淘宝双十一数据/双十一销售数据/双十一销售数据.csv'
)
# 备选路径
if not os.path.exists(CSV_PATH):
    CSV_PATH = 'C:/Users/33753/Desktop/毕设/淘宝双十一数据/双十一销售数据/双十一销售数据.csv'

# 品类映射（根据商品标题关键词）
CATEGORY_KEYWORDS = {
    '美妆': ['面膜', '面霜', '精华', '水乳', '洁面', '防晒', '粉底', '口红', '眼影', '卸妆',
             '护肤', '滋养', '保湿', '修护', '抗皱', '肌底液', '眼霜', '隔离霜', 'BB霜', 'CC霜',
             '气垫', '定妆', '眉笔', '腮红', '睫毛膏', '爽肤水', '乳液', '洗面奶'],
    '个人护理': ['洗发水', '护发素', '沐浴露', '身体乳', '牙膏', '牙刷', '漱口水', '洗手液',
                 '香皂', '止汗露', '脱毛', '染发', '发膜', '精油'],
    '服饰': ['外套', '羽绒服', '卫衣', '毛衣', 'T恤', '衬衫', '裤子', '裙子', '内衣',
             '运动鞋', '皮鞋', '靴子', '帽子', '围巾', '手套'],
    '数码': ['手机', '耳机', '充电器', '数据线', '手机壳', '贴膜', '平板', '电脑',
             '键盘', '鼠标', '音箱', '相机', '镜头'],
    '家居': ['床品', '枕头', '被子', '毛巾', '拖鞋', '收纳', '餐具', '厨具',
             '香薰', '装饰', '灯具', '家具'],
}

# 省份城市（用于生成地域数据）
REGION_DATA = [
    ('广东', ['广州', '深圳', '东莞', '佛山', '珠海', '惠州']),
    ('浙江', ['杭州', '宁波', '温州', '嘉兴', '绍兴', '金华']),
    ('江苏', ['南京', '苏州', '无锡', '常州', '南通', '徐州']),
    ('北京', ['北京']),
    ('上海', ['上海']),
    ('山东', ['济南', '青岛', '烟台', '潍坊', '临沂']),
    ('四川', ['成都', '绵阳', '德阳', '宜宾', '南充']),
    ('河南', ['郑州', '洛阳', '开封', '新乡', '安阳']),
    ('湖北', ['武汉', '宜昌', '襄阳', '荆州', '黄石']),
    ('福建', ['福州', '厦门', '泉州', '莆田', '漳州']),
    ('湖南', ['长沙', '株洲', '湘潭', '衡阳', '岳阳']),
    ('安徽', ['合肥', '芜湖', '蚌埠', '马鞍山', '安庆']),
    ('河北', ['石家庄', '唐山', '保定', '邯郸', '廊坊']),
    ('陕西', ['西安', '宝鸡', '咸阳', '渭南', '汉中']),
    ('重庆', ['重庆']),
]


def guess_category(title):
    """根据商品标题猜测品类"""
    title_lower = title.lower()
    for cat, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in title_lower:
                return cat
    return '其他'


def extract_id(item_id, index=0):
    """从字母数字ID中提取唯一整数ID，使用哈希确保唯一"""
    # 使用hash确保不同字符串产生不同数字
    h = hash(item_id) & 0x7FFFFFFF  # 正数
    # 如果hash冲突，加index偏移
    return (h + index) % 1000000000 + 1  # 1~10亿范围


class Command(BaseCommand):
    help = '从 淘宝双十一销售数据.csv 加载测试数据'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write(self.style.SUCCESS('  加载测试数据'))
        self.stdout.write(self.style.SUCCESS('=' * 60))

        # 解析CSV
        products = self._parse_csv()
        if not products:
            self.stdout.write(self.style.ERROR('CSV 文件为空或不存在!'))
            return

        self.stdout.write(f'  读取到 {len(products)} 条商品记录')

        today = timezone.now().date()

        with transaction.atomic():
            self._clear_existing_data()
            self._create_users()
            self._create_product_hotness(products, today)
            self._create_daily_behavior_stats(products, today)
            self._create_funnel_analysis(today)
            self._create_user_portraits()
            self._create_user_retention(today)
            self._create_dashboard_aggregation(products, today)

        self.stdout.write(self.style.SUCCESS('\n✅ 测试数据加载完成!'))
        self.stdout.write(f'  商品热度: {ProductHotness.objects.count()} 条')
        self.stdout.write(f'  行为统计: {DailyBehaviorStats.objects.count()} 条')
        self.stdout.write(f'  漏斗分析: {FunnelAnalysis.objects.count()} 条')
        self.stdout.write(f'  用户画像: {UserPortrait.objects.count()} 条')
        self.stdout.write(f'  用户留存: {UserRetention.objects.count()} 条')
        self.stdout.write(f'  聚合缓存: {DashboardAggregation.objects.count()} 条')

    def _parse_csv(self):
        """解析CSV文件"""
        abs_path = os.path.abspath(CSV_PATH)
        self.stdout.write(f'  读取文件: {abs_path}')

        if not os.path.exists(abs_path):
            self.stdout.write(self.style.WARNING(f'  文件不存在: {abs_path}'))
            return []

        products = []
        with open(abs_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row_num, row in enumerate(reader, 2):  # 从第2行开始（跳过表头）
                try:
                    sale_count_str = row.get('sale_count', '').strip()
                    comment_count_str = row.get('comment_count', '').strip()
                    price_str = row.get('price', '').strip()
                    product_id = row.get('id', '').strip()
                    title = row.get('title', '').strip()

                    # 跳过空行或关键字段为空的行
                    if not product_id or not title:
                        continue

                    # 处理数值，空值用0代替
                    sale_count = int(sale_count_str) if sale_count_str else 0
                    comment_count = int(comment_count_str) if comment_count_str else 0
                    price = float(price_str) if price_str else 0.0

                    products.append({
                        'id': product_id,
                        'title': title,
                        'price': price,
                        'sale_count': sale_count,
                        'comment_count': comment_count,
                        'store': row.get('店名', '').strip(),
                        'update_time': row.get('update_time', '').strip(),
                    })
                except (KeyError, ValueError) as e:
                    self.stdout.write(self.style.WARNING(f'  行{row_num} 跳过: {e}'))
        return products

    def _clear_existing_data(self):
        """清空已有数据"""
        self.stdout.write('  清空已有数据...')
        DashboardAggregation.objects.all().delete()
        DailyBehaviorStats.objects.all().delete()
        ProductHotness.objects.all().delete()
        FunnelAnalysis.objects.all().delete()
        UserPortrait.objects.all().delete()
        UserRetention.objects.all().delete()
        # 不清除 UserProfile（保留已有用户）

    def _create_users(self):
        """创建测试用户"""
        if UserProfile.objects.count() > 0:
            self.stdout.write(f'  已有 {UserProfile.objects.count()} 个用户，跳过')
            return

        from django.contrib.auth.hashers import make_password

        users_data = [
            {
                'username': 'admin',
                'password': make_password('admin123'),
                'email': 'admin@example.com',
                'first_name': '管理员',
                'is_staff': True,
                'is_superuser': True,
            },
            {
                'username': 'test',
                'password': make_password('test123'),
                'email': 'test@example.com',
                'first_name': '测试用户',
            },
        ]

        for i in range(1, 51):
            users_data.append({
                'username': f'user{i:04d}',
                'password': make_password('123456'),
                'email': f'user{i:04d}@example.com',
                'first_name': f'用户{i}',
            })

        for u in users_data:
            UserProfile.objects.create(**u)

        self.stdout.write(f'  创建 {len(users_data)} 个用户')

    def _create_product_hotness(self, products, today):
        """创建商品热度数据"""
        self.stdout.write('  创建商品热度...')

        # 按销售数量排序取前50作为热门商品
        sorted_products = sorted(products, key=lambda p: p['sale_count'], reverse=True)
        top_products = sorted_products[:50] if len(sorted_products) > 50 else sorted_products

        used_ids = set()
        for i, p in enumerate(top_products):
            # 使用索引+哈希确保唯一ID
            product_id = (hash(p['id']) & 0x7FFFFFFF) % 999999999 + 1 + i
            while product_id in used_ids:
                product_id += 1
            used_ids.add(product_id)

            heat_index = (
                p['sale_count'] * 0.4 +
                p['comment_count'] * 0.2 +
                p['price'] * 0.1 +
                random.uniform(0, 100)
            )
            ProductHotness.objects.update_or_create(
                product_id=product_id,
                period='daily',
                stat_date=today,
                defaults={
                    'product_name': p['title'][:200],
                    'category': guess_category(p['title']),
                    'heat_index': round(heat_index, 2),
                },
            )

    def _create_daily_behavior_stats(self, products, today):
        """创建过去7天的行为统计数据"""
        self.stdout.write('  创建行为趋势数据...')

        total_sales = sum(p['sale_count'] for p in products)
        # 归一化到合理范围内（避免INT溢出）
        base = min(total_sales, 500000)

        behavior_types = ['pv', 'click', 'cart', 'favorite', 'purchase']

        for day_offset in range(6, -1, -1):
            stat_date = today - timedelta(days=day_offset)

            # 日期越近，销售衰减越少
            day_factor = 1.0 - day_offset * 0.05

            for btype in behavior_types:
                if btype == 'pv':
                    count = int(base * 30 * day_factor + random.randint(1000, 5000))
                    user_count = int(count * 0.3 + random.randint(100, 500))
                elif btype == 'click':
                    count = int(base * 15 * day_factor + random.randint(500, 3000))
                    user_count = int(count * 0.25 + random.randint(50, 300))
                elif btype == 'cart':
                    count = int(base * 5 * day_factor + random.randint(200, 1000))
                    user_count = int(count * 0.2 + random.randint(30, 200))
                elif btype == 'favorite':
                    count = int(base * 3 * day_factor + random.randint(100, 800))
                    user_count = int(count * 0.15 + random.randint(20, 150))
                else:  # purchase
                    count = int(base * day_factor + random.randint(50, 500))
                    user_count = int(count * 0.1 + random.randint(10, 100))

                DailyBehaviorStats.objects.create(
                    date=stat_date,
                    behavior_type=btype,
                    count=max(count, 1),
                    user_count=max(user_count, 1),
                )

    def _create_funnel_analysis(self, today):
        """创建漏斗分析数据"""
        self.stdout.write('  创建漏斗分析...')

        # 浏览 → 点击 → 加购 → 购买 各阶段用户数和转化率
        funnel_stages = [
            ('浏览', 100000, 100.0),
            ('点击', 65000, 65.0),
            ('加购', 25000, 38.5),
            ('购买', 8500, 34.0),
        ]

        for i, (name, users, rate) in enumerate(funnel_stages):
            FunnelAnalysis.objects.create(
                category='all',
                stage_name=name,
                user_count=users,
                conversion_rate=rate,
                stat_date=today,
            )

    def _create_user_portraits(self):
        """创建用户画像数据"""
        self.stdout.write('  创建用户画像...')

        tags = [
            '高价值用户', '活跃用户', '潜力用户', '沉默用户', '流失用户',
            '美妆爱好者', '数码达人', '家居控', '服饰达人', '价格敏感型',
            '品牌忠诚', '新品尝鲜', '夜猫子购物', '家庭用户', '学生群体',
        ]

        for user_id in range(1, 101):
            tag = random.choice(tags)
            UserPortrait.objects.update_or_create(
                user_id=user_id,
                tag=tag,
                defaults={
                    'score': round(random.uniform(0.3, 1.0), 2),
                    'last_active': timezone.now() - timedelta(days=random.randint(0, 30)),
                },
            )

        # 每个用户多个标签
        for user_id in range(1, 51):
            used_tags = set()
            for _ in range(random.randint(1, 3)):
                tag = random.choice(tags)
                while tag in used_tags:
                    tag = random.choice(tags)
                used_tags.add(tag)
                UserPortrait.objects.update_or_create(
                    user_id=user_id,
                    tag=tag,
                    defaults={
                        'score': round(random.uniform(0.3, 1.0), 2),
                        'last_active': timezone.now() - timedelta(days=random.randint(0, 30)),
                    },
                )

    def _create_user_retention(self, today):
        """创建用户留存数据"""
        self.stdout.write('  创建用户留存...')

        retention_types = ['day_1', 'day_3', 'day_7', 'day_14', 'day_30']
        rates = {
            'day_1': (35, 50),
            'day_3': (20, 35),
            'day_7': (10, 25),
            'day_14': (5, 15),
            'day_30': (2, 8),
        }

        for day_offset in range(30, 0, -7):
            stat_date = today - timedelta(days=day_offset)
            total_users = random.randint(1000, 3000)

            for rt in retention_types:
                rate_range = rates[rt]
                rate = random.uniform(*rate_range)
                retained = int(total_users * rate / 100)

                UserRetention.objects.create(
                    date=stat_date,
                    retention_type=rt,
                    retention_rate=round(rate, 2),
                    user_count=max(retained, 1),
                    total_users=total_users,
                )

    def _create_dashboard_aggregation(self, products, today):
        """创建大屏聚合缓存"""
        self.stdout.write('  创建大屏聚合缓存...')

        total_sales = sum(p['sale_count'] for p in products)
        base = min(total_sales, 500000)

        # 核心指标
        metrics = {
            'total_users': json.dumps(152368),
            'daily_active_users': json.dumps(28456),
            'gmv': json.dumps(base * 150),
            'total_orders': json.dumps(base),
        }

        for key, value in metrics.items():
            DashboardAggregation.objects.create(
                metric_key=key,
                metric_value=value,
                period='daily',
                stat_date=today,
            )

        # 地域数据
        for prov, cities in REGION_DATA:
            total = random.randint(8000, 30000)
            DashboardAggregation.objects.create(
                metric_key=f'region_{prov}',
                metric_value=json.dumps(total),
                period='daily',
                stat_date=today,
            )
