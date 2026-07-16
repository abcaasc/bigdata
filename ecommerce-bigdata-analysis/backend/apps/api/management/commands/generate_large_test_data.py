# -*- coding: utf-8 -*-
"""
生成大规模测试数据（~20万条级别）。
覆盖所有 Django 模型，构造可支撑大屏展示和性能测试的完整数据集。

用法：
  python manage.py generate_large_test_data [--rows 200000]
"""

import json
import random
import math
from datetime import datetime, timedelta, date

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.analysis.models import (
    DailyBehaviorStats, ProductHotness, FunnelAnalysis,
    UserPortrait, UserRetention,
)
from apps.api.models import DashboardAggregation
from apps.users.models import UserProfile, UserActivityLog

# 品类关键词
CATEGORIES = [
    '美妆', '个人护理', '服饰', '数码', '家居',
    '食品', '母婴', '运动户外', '图书', '乐器',
]

# 省份城市（15省）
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

# 用户标签
USER_TAGS = [
    '高价值用户', '活跃用户', '潜力用户', '沉默用户', '流失用户',
    '美妆爱好者', '数码达人', '家居控', '服饰达人', '价格敏感型',
    '品牌忠诚', '新品尝鲜', '夜猫子购物', '家庭用户', '学生群体',
    '白领精英', '银发族', 'Z世代', '健身达人', '宠物主',
]

# 商品名称模板
PRODUCT_TEMPLATES = [
    '{brand}{product}',
    '{product}{type}版',
    '新款{product}',
    '热销{product}{color}',
    '{brand}旗舰{product}',
    '超值{product}套装',
    '进口{product}',
    '{product}Pro',
    '{product}升级版',
    '{brand}{product}限量款',
]

BRANDS = ['A级', '优品', '精选', '品质', '潮流', '悦享', '尚品', '臻选', '轻奢', '名品']
PRODUCTS = ['面膜', '精华液', '面霜', '洗面奶', '防晒霜', '眼影盘', '口红', '粉底液',
            '洗发水', '护发素', '沐浴露', '身体乳', '羽绒服', '卫衣', '运动鞋', '连衣裙',
            '蓝牙耳机', '充电宝', '手机壳', '数据线', '四件套', '枕头', '毛巾', '收纳盒',
            '坚果礼盒', '巧克力', '茶叶', '咖啡', '奶粉', '纸尿裤',
            '瑜伽垫', '哑铃', '羽毛球拍', '露营灯', '编程入门', '英语词典']
COLORS = ['黑色', '白色', '蓝色', '红色', '粉色', '金色', '银色', '渐变', '透明']

# 省份加权（用于用户地域分布）
PROV_WEIGHTS = [20, 15, 15, 10, 10, 8, 7, 5, 5, 5, 5, 5, 5, 3, 2]


def generate_product_name(category, idx):
    """生成商品名称"""
    brand = random.choice(BRANDS)
    product = random.choice(PRODUCTS)
    color = random.choice(COLORS)
    template = random.choice(PRODUCT_TEMPLATES)
    name = template.format(brand=brand, product=product, color=color, type='无线' if random.random() < 0.3 else '')
    return name[:200]


def weighted_choice(items, weights):
    """加权随机选择"""
    total = sum(weights)
    r = random.uniform(0, total)
    upto = 0
    for item, w in zip(items, weights):
        upto += w
        if r <= upto:
            return item
    return items[-1]


class Command(BaseCommand):
    help = '生成大规模测试数据（~20万条级别）'

    def add_arguments(self, parser):
        parser.add_argument('--rows', type=int, default=200000,
                            help='目标数据总量（默认 200000）')
        parser.add_argument('--clear', action='store_true',
                            help='清空已有数据后再生成')

    def handle(self, *args, **options):
        target_rows = options['rows']
        do_clear = options['clear']

        self.stdout.write(self.style.SUCCESS('=' * 60))
        self.stdout.write(self.style.SUCCESS(f'  生成大规模测试数据（目标 {target_rows:,} 条）'))
        self.stdout.write(self.style.SUCCESS('=' * 60))

        today = timezone.now().date()
        start_time = timezone.now()

        with transaction.atomic():
            if do_clear:
                self._clear_data()

            # 1. 先统计现有用户数
            existing_users = UserProfile.objects.count()

            # 2. 按比例分配数据量：重点放 UserActivityLog（行为日志占大头）
            plan = self._build_plan(target_rows, existing_users)

            # 3. 分阶段生成
            users_created = self._create_users_bulk(plan['users'], existing_users)
            total_users = existing_users + users_created

            logs_created = self._create_activity_logs(plan['logs'], total_users)
            portraits_created = self._create_user_portraits_bulk(plan['portraits'], total_users)
            hotness_created = self._create_product_hotness_bulk(plan['hotness'], today)
            behavior_created = self._create_behavior_stats_bulk(plan['behavior'], today)
            funnel_created = self._create_funnel_bulk(plan['funnel'], today)
            retention_created = self._create_retention_bulk(plan['retention'], today)
            agg_created = self._create_aggregation_bulk(plan['aggregation'], today)

        # 统计
        elapsed = (timezone.now() - start_time).total_seconds()
        total = (logs_created + portraits_created + hotness_created +
                 behavior_created + funnel_created + retention_created + agg_created)

        self.stdout.write(self.style.SUCCESS('\n✅ 测试数据生成完成!'))
        self.stdout.write(f'  耗时: {elapsed:.1f} 秒')
        self.stdout.write(f'  总数据量: {total:,} 条')
        self.stdout.write('─' * 40)
        self.stdout.write(f'  用户:            {total_users:,} 人')
        self.stdout.write(f'  行为日志:        {logs_created:,} 条')
        self.stdout.write(f'  用户画像:        {portraits_created:,} 条')
        self.stdout.write(f'  商品热度:        {hotness_created:,} 条')
        self.stdout.write(f'  行为统计:        {behavior_created:,} 条')
        self.stdout.write(f'  漏斗分析:        {funnel_created:,} 条')
        self.stdout.write(f'  用户留存:        {retention_created:,} 条')
        self.stdout.write(f'  聚合缓存:        {agg_created:,} 条')

    def _build_plan(self, target, existing_users):
        """分配各表的数据量"""
        # 行为日志占大头（约70%）
        logs = int(target * 0.70)
        # 用户画像（约15%）
        portraits = int(target * 0.13)
        # 商品热度（约8%）
        hotness = int(target * 0.07)
        # 行为统计（约4%）
        behavior = int(target * 0.04)
        # 其它（约6%）
        funnel = int(target * 0.02)
        retention = int(target * 0.02)
        aggregation = int(target * 0.02)
        # 用户数单独计算
        users = max(5000 - existing_users, 0)

        return {
            'users': max(users, 0),
            'logs': max(logs, 0),
            'portraits': max(portraits, 0),
            'hotness': max(hotness, 0),
            'behavior': max(behavior, 0),
            'funnel': max(funnel, 0),
            'retention': max(retention, 0),
            'aggregation': max(aggregation, 0),
        }

    def _clear_data(self):
        """清空已有数据"""
        self.stdout.write('  清空已有数据...')
        UserActivityLog.objects.all().delete()
        DashboardAggregation.objects.all().delete()
        DailyBehaviorStats.objects.all().delete()
        ProductHotness.objects.all().delete()
        FunnelAnalysis.objects.all().delete()
        UserPortrait.objects.all().delete()
        UserRetention.objects.all().delete()
        # 保留 admin 用户
        UserProfile.objects.exclude(username='admin').delete()

    def _create_users_bulk(self, count, existing):
        """批量创建用户"""
        if count <= 0:
            self.stdout.write(f'  用户: 已有 {existing} 人，跳过')
            return 0

        from django.contrib.auth.hashers import make_password

        created = 0
        batch_size = 1000
        self.stdout.write(f'  创建 {count} 个用户...')

        users_batch = []
        for i in range(1, count + 1):
            users_batch.append(UserProfile(
                username=f'user_{existing + i:06d}',
                password=make_password('123456'),
                email=f'user_{existing + i:06d}@example.com',
                first_name=f'用户{existing + i}',
                is_active=True,
            ))
            if len(users_batch) >= batch_size:
                UserProfile.objects.bulk_create(users_batch, ignore_conflicts=True)
                created += len(users_batch)
                users_batch = []
                if created % 5000 == 0:
                    self.stdout.write(f'    ...已创建 {created} 个用户')

        if users_batch:
            UserProfile.objects.bulk_create(users_batch, ignore_conflicts=True)
            created += len(users_batch)

        self.stdout.write(f'    ✓ 共创建 {created} 个用户')
        return created

    def _create_activity_logs(self, count, total_users):
        """批量创建行为日志（占数据量主体）"""
        if count <= 0:
            return 0

        actions = [a[0] for a in UserActivityLog.ACTION_CHOICES]
        created = 0
        batch_size = 5000
        self.stdout.write(f'  创建 {count:,} 条行为日志...')

        logs_batch = []
        base_time = timezone.now() - timedelta(days=60)

        # 预生成用户ID列表
        user_ids = list(UserProfile.objects.values_list('id', flat=True)[:total_users])
        if not user_ids:
            user_ids = [1]

        for i in range(count):
            user_id = random.choice(user_ids)
            action = random.choice(actions)
            timestamp = base_time + timedelta(
                seconds=random.randint(0, 60 * 24 * 3600)
            )

            logs_batch.append(UserActivityLog(
                user_id=user_id,
                action=action,
                ip_address=f'{random.randint(10, 223)}.{random.randint(0, 255)}.{random.randint(0, 255)}.{random.randint(1, 254)}',
                detail=f'操作日志 #{i + 1}: {action}',
                created_at=timestamp,
            ))

            if len(logs_batch) >= batch_size:
                UserActivityLog.objects.bulk_create(logs_batch)
                created += len(logs_batch)
                logs_batch = []
                if created % 30000 == 0:
                    pct = created / count * 100
                    self.stdout.write(f'    ...{created:,} / {count:,} ({pct:.0f}%)')

        if logs_batch:
            UserActivityLog.objects.bulk_create(logs_batch)
            created += len(logs_batch)

        self.stdout.write(f'    ✓ 共创建 {created:,} 条行为日志')
        return created

    def _create_user_portraits_bulk(self, count, total_users):
        """批量创建用户画像"""
        if count <= 0:
            return 0

        created = 0
        batch_size = 2000
        self.stdout.write(f'  创建 {count:,} 条用户画像...')

        user_ids = list(UserProfile.objects.values_list('id', flat=True)[:total_users])
        if not user_ids:
            user_ids = [1]

        portraits_batch = []
        assigned = set()

        for i in range(count):
            user_id = random.choice(user_ids)
            tag = random.choice(USER_TAGS)

            key = (user_id, tag)
            if key in assigned:
                continue
            assigned.add(key)

            portraits_batch.append(UserPortrait(
                user_id=user_id,
                tag=tag,
                score=round(random.uniform(0.3, 1.0), 2),
                last_active=timezone.now() - timedelta(days=random.randint(0, 60)),
            ))

            if len(portraits_batch) >= batch_size:
                UserPortrait.objects.bulk_create(portraits_batch, ignore_conflicts=True)
                created += len(portraits_batch)
                portraits_batch = []

        if portraits_batch:
            UserPortrait.objects.bulk_create(portraits_batch, ignore_conflicts=True)
            created += len(portraits_batch)

        self.stdout.write(f'    ✓ 共创建 {created:,} 条用户画像')
        return created

    def _create_product_hotness_bulk(self, count, today):
        """批量创建商品热度"""
        if count <= 0:
            return 0

        created = 0
        batch_size = 2000
        self.stdout.write(f'  创建 {count:,} 条商品热度...')

        # 计算商品数（每个商品在多个时段有记录）
        num_days = max(1, count // 200)
        num_products = max(1, count // num_days)
        # 确保单次不超
        num_products = min(num_products, 3000)
        num_days = min(num_days, 90)
        self.stdout.write(f'    商品数: {num_products}, 天数: {num_days}')

        hotness_batch = []
        for day_offset in range(num_days):
            stat_date = today - timedelta(days=day_offset)
            for pid in range(1, num_products + 1):
                category = random.choice(CATEGORIES)
                heat = random.uniform(10, 1000) * (1 - day_offset * 0.01)
                hotness_batch.append(ProductHotness(
                    product_id=pid + day_offset * 1000,
                    product_name=generate_product_name(category, pid)[:200],
                    category=category,
                    heat_index=round(heat, 2),
                    period='daily',
                    stat_date=stat_date,
                ))
                if len(hotness_batch) >= batch_size:
                    ProductHotness.objects.bulk_create(hotness_batch, ignore_conflicts=True)
                    created += len(hotness_batch)
                    hotness_batch = []

        if hotness_batch:
            ProductHotness.objects.bulk_create(hotness_batch, ignore_conflicts=True)
            created += len(hotness_batch)

        self.stdout.write(f'    ✓ 共创建 {created:,} 条商品热度')
        return created

    def _create_behavior_stats_bulk(self, count, today):
        """批量创建行为统计"""
        if count <= 0:
            return 0

        behavior_types = ['pv', 'click', 'cart', 'favorite', 'purchase']
        # 计算天数
        num_days = max(1, count // len(behavior_types))
        num_days = min(num_days, 500)
        self.stdout.write(f'  创建行为统计: {num_days} 天 × {len(behavior_types)} 类型...')

        created = 0
        batch = []

        for day_offset in range(num_days - 1, -1, -1):
            stat_date = today - timedelta(days=day_offset)
            day_factor = 1.0 - day_offset * 0.002  # 越近越活跃

            for btype in behavior_types:
                base_count = int(50000 * day_factor + random.randint(1000, 10000))
                base_users = int(base_count * (0.1 + random.uniform(0, 0.3)))
                batch.append(DailyBehaviorStats(
                    date=stat_date,
                    behavior_type=btype,
                    count=max(base_count, 1),
                    user_count=max(base_users, 1),
                ))
                if len(batch) >= 1000:
                    DailyBehaviorStats.objects.bulk_create(batch, ignore_conflicts=True)
                    created += len(batch)
                    batch = []

        if batch:
            DailyBehaviorStats.objects.bulk_create(batch, ignore_conflicts=True)
            created += len(batch)

        self.stdout.write(f'    ✓ 共创建 {created:,} 条行为统计')
        return created

    def _create_funnel_bulk(self, count, today):
        """批量创建漏斗分析"""
        if count <= 0:
            return 0

        stages = ['浏览', '点击', '加购', '购买']
        # 按品类×天数分配
        num_cats = min(len(CATEGORIES), max(1, count // (len(stages) * 10)))
        num_days = max(1, count // (num_cats * len(stages)))
        num_days = min(num_days, 365)

        self.stdout.write(f'  创建漏斗分析: {num_cats}品类 × {num_days}天 × {len(stages)}阶段')

        created = 0
        batch = []
        for day_offset in range(num_days - 1, -1, -1):
            stat_date = today - timedelta(days=day_offset)
            cats = CATEGORIES[:num_cats] + ['all']
            for cat in cats:
                base_users = random.randint(5000, 50000)
                for stage_i, stage in enumerate(stages):
                    users = int(base_users * (0.9 ** stage_i))
                    rate = 90.0 * (0.7 ** stage_i) + random.uniform(-3, 3)
                    batch.append(FunnelAnalysis(
                        category=cat,
                        stage_name=stage,
                        user_count=max(users, 1),
                        conversion_rate=round(max(rate, 1), 1),
                        stat_date=stat_date,
                    ))
                    if len(batch) >= 1000:
                        FunnelAnalysis.objects.bulk_create(batch, ignore_conflicts=True)
                        created += len(batch)
                        batch = []

        if batch:
            FunnelAnalysis.objects.bulk_create(batch, ignore_conflicts=True)
            created += len(batch)

        self.stdout.write(f'    ✓ 共创建 {created:,} 条漏斗分析')
        return created

    def _create_retention_bulk(self, count, today):
        """批量创建用户留存数据"""
        if count <= 0:
            return 0

        retention_types = ['day_1', 'day_3', 'day_7', 'day_14', 'day_30']
        rates_map = {
            'day_1': (35, 55), 'day_3': (18, 35), 'day_7': (8, 25),
            'day_14': (4, 15), 'day_30': (1, 8),
        }
        num_days = max(1, count // len(retention_types))
        num_days = min(num_days, 365)

        created = 0
        batch = []

        for day_offset in range(num_days - 1, -1, -1):
            stat_date = today - timedelta(days=day_offset)
            total_users = random.randint(800, 5000)

            for rt in retention_types:
                lo, hi = rates_map[rt]
                rate = random.uniform(lo, hi)
                retained = int(total_users * rate / 100)
                batch.append(UserRetention(
                    date=stat_date,
                    retention_type=rt,
                    retention_rate=round(rate, 2),
                    user_count=max(retained, 1),
                    total_users=total_users,
                ))
                if len(batch) >= 1000:
                    UserRetention.objects.bulk_create(batch, ignore_conflicts=True)
                    created += len(batch)
                    batch = []

        if batch:
            UserRetention.objects.bulk_create(batch, ignore_conflicts=True)
            created += len(batch)

        self.stdout.write(f'    ✓ 共创建 {created:,} 条用户留存')
        return created

    def _create_aggregation_bulk(self, count, today):
        """批量创建大屏聚合缓存"""
        if count <= 0:
            return 0

        metric_templates = [
            'total_users', 'daily_active_users', 'gmv', 'total_orders',
            'avg_order_value', 'conversion_rate', 'new_users',
        ]
        # 地域指标
        region_metrics = [f'region_{prov}' for prov, _ in REGION_DATA]
        all_metrics = metric_templates + region_metrics

        num_days = max(1, count // len(all_metrics))
        num_days = min(num_days, 365)

        created = 0
        batch = []

        for day_offset in range(num_days - 1, -1, -1):
            stat_date = today - timedelta(days=day_offset)
            for metric_key in all_metrics:
                if metric_key.startswith('region_'):
                    value = random.randint(5000, 50000)
                elif metric_key == 'total_users':
                    value = random.randint(100000, 200000)
                elif metric_key == 'daily_active_users':
                    value = random.randint(15000, 40000)
                elif metric_key == 'gmv':
                    value = random.randint(5000000, 20000000)
                elif metric_key == 'total_orders':
                    value = random.randint(5000, 20000)
                else:
                    value = round(random.uniform(10, 500), 2)

                batch.append(DashboardAggregation(
                    metric_key=metric_key,
                    metric_value=json.dumps(value),
                    period='daily',
                    stat_date=stat_date,
                ))
                if len(batch) >= 1000:
                    DashboardAggregation.objects.bulk_create(batch, ignore_conflicts=True)
                    created += len(batch)
                    batch = []

        if batch:
            DashboardAggregation.objects.bulk_create(batch, ignore_conflicts=True)
            created += len(batch)

        self.stdout.write(f'    ✓ 共创建 {created:,} 条聚合缓存')
        return created
