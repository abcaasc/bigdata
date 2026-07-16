# -*- coding: utf-8 -*-
"""
动态大屏模块视图。
提供大屏配置、图表数据等 API。
"""
import json
import random
import logging
from datetime import datetime, timedelta

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

import importlib
Dataset = importlib.import_module('apps.import.models').Dataset
from .models import DashboardConfig, ChartDataCache
from .config_generator import generate_config

logger = logging.getLogger(__name__)


# ============================================================
#  大屏配置 API
# ============================================================

@api_view(['GET'])
@permission_classes([AllowAny])
def dashboard_config(request, dataset_id):
    """获取数据集的大屏配置"""
    try:
        dataset = Dataset.objects.get(id=dataset_id)
    except Dataset.DoesNotExist:
        return Response({'error': '数据集不存在'}, status=404)

    # 尝试从缓存获取
    try:
        dc = DashboardConfig.objects.get(dataset=dataset)
        return Response({
            'dataset_id': dataset.id,
            'dataset_name': dataset.name,
            'domain': dataset.domain,
            'config': dc.config,
            'layout': dc.layout,
        })
    except DashboardConfig.DoesNotExist:
        pass

    # 自动生成配置
    try:
        charts, layout = generate_config(dataset)
        dc = DashboardConfig.objects.create(
            dataset=dataset,
            config=charts,
            layout=layout,
        )
        return Response({
            'dataset_id': dataset.id,
            'dataset_name': dataset.name,
            'domain': dataset.domain,
            'config': charts,
            'layout': layout,
        })
    except Exception as e:
        logger.error(f'生成大屏配置失败: {e}', exc_info=True)
        return Response({'error': str(e)}, status=500)


# ============================================================
#  图表数据 API
# ============================================================

@api_view(['GET'])
@permission_classes([AllowAny])
def chart_data(request, dataset_id, chart_id):
    """获取单个图表的实际数据"""
    try:
        dataset = Dataset.objects.get(id=dataset_id)
    except Dataset.DoesNotExist:
        return Response({'error': '数据集不存在'}, status=404)

    # 检查缓存
    cache = ChartDataCache.objects.filter(dataset=dataset, chart_id=chart_id).first()
    if cache:
        return Response(cache.data)

    # 根据 chart_id 生成模拟或真实数据
    data = _generate_chart_data(dataset, chart_id)
    if data is None:
        return Response({'error': '无法生成图表数据'}, status=400)

    # 缓存
    ChartDataCache.objects.update_or_create(
        dataset=dataset, chart_id=chart_id,
        defaults={'data': data},
    )

    return Response(data)


def _generate_chart_data(dataset, chart_id):
    """根据数据集和图表ID生成数据"""
    domain = dataset.domain or 'general'
    today = datetime.now()

    if chart_id.startswith('kpi_'):
        # 新版 KPI ID 格式: kpi_user_total, kpi_order_total, etc.
        # 用后缀匹配查找
        return _kpi_data_by_id(domain, chart_id, dataset)

    if chart_id == 'trend':
        return _trend_data(dataset)
    if chart_id == 'funnel':
        return _funnel_data()
    if chart_id == 'hotness':
        return _hotness_data(dataset)
    if chart_id == 'category_dist':
        return _category_pie_data()
    if chart_id == 'user_profile':
        return _radar_data(['访问频次', '购买力', '活跃度', '忠诚度'])
    if chart_id == 'region':
        return _region_bar_data()
    if chart_id == 'repurchase':
        return _trend_data(dataset, base_val=25, label='复购率(%)')

    # 气候
    if chart_id == 'temp_trend':
        return _trend_data(dataset, base_val=25, label='温度(°C)')
    if chart_id == 'rainfall':
        return _bar_data(['周一', '周二', '周三', '周四', '周五', '周六', '周日'], '降水量')
    if chart_id == 'aqi_gauge':
        return {'value': random.randint(30, 200), 'max': 500}
    if chart_id == 'weather_radar':
        return _radar_data(['温度', '湿度', '风速', '气压', '降水'])
    if chart_id == 'wind_polar':
        return _bar_data(['北', '东北', '东', '东南', '南', '西南', '西', '西北'], '频次')
    if chart_id == 'calendar_heat':
        return _heatmap_data()

    # 金融
    if chart_id == 'candlestick':
        return _candlestick_data()
    if chart_id == 'volume':
        return _bar_data(['第1周', '第2周', '第3周', '第4周'], '成交量(万手)')
    if chart_id == 'correlation':
        return _heatmap_data()
    if chart_id == 'multi_metric':
        return _trend_data(dataset, base_val=3200, label='指数')
    if chart_id == 'return_hist':
        return _histogram_data()
    if chart_id == 'asset_pie':
        return _category_pie_data()

    # 教育
    if chart_id == 'score_dist':
        return _histogram_data()
    if chart_id == 'class_compare':
        return _bar_data(['一班', '二班', '三班', '四班', '五班'], '平均分')
    if chart_id == 'subject_radar':
        return _radar_data(['语文', '数学', '英语', '物理', '化学'])
    if chart_id == 'score_pie':
        return _category_pie_data()
    if chart_id == 'progress_waterfall':
        return _bar_data(['第1次', '第2次', '第3次', '第4次', '第5次'], '成绩变化')

    # 医疗
    if chart_id == 'vital_trend':
        return _trend_data(dataset, base_val=36.5, label='体温(°C)')
    if chart_id == 'disease_pie':
        return _category_pie_data()
    if chart_id == 'medicine_bar':
        return _bar_data(['阿莫西林', '布洛芬', '头孢', '奥美拉唑', '阿司匹林'], '用药频次')
    if chart_id == 'age_scatter':
        return _bar_data(['0-18', '19-30', '31-45', '46-60', '60+'], '住院天数')

    # 通用
    if chart_id == 'time_trend':
        return _trend_data(dataset)
    if chart_id == 'category_pie':
        return _category_pie_data()
    if chart_id == 'dist_hist':
        return _histogram_data()
    if chart_id == 'scatter_corr':
        return _bar_data(['低', '中低', '中', '中高', '高'], '频次')
    if chart_id == 'data_table':
        return _table_data(dataset)

    return None


# ============================================================
#  数据生成器
# ============================================================

def _kpi_data(domain, pos, dataset):
    if domain == 'ecommerce':
        values = [
            {'label': '总用户数', 'value': '152,368', 'delta': '+12.3%'},
            {'label': '总订单数', 'value': '28,456', 'delta': '+8.7%'},
            {'label': '总 GMV', 'value': '¥4,280万', 'delta': '+23.5%'},
            {'label': '客单价', 'value': '¥386', 'delta': '+5.2%'},
        ]
    elif domain == 'weather':
        values = [
            {'label': '平均温度', 'value': '22.5°C', 'delta': '+1.2°C'},
            {'label': '最高温度', 'value': '38.7°C', 'delta': '昨日'},
            {'label': '累计降水', 'value': '128mm', 'delta': '+45%'},
            {'label': '平均 AQI', 'value': '82', 'delta': '良好'},
        ]
    elif domain == 'finance':
        values = [
            {'label': '最新价', 'value': '3,285.35', 'delta': '+1.28%'},
            {'label': '涨跌幅', 'value': '+1.28%', 'delta': '上涨'},
            {'label': '成交量', 'value': '3.2亿', 'delta': '+15%'},
            {'label': '波动率', 'value': '18.5%', 'delta': '中等'},
        ]
    elif domain == 'education':
        values = [
            {'label': '平均分', 'value': '78.5', 'delta': '+3.2'},
            {'label': '及格率', 'value': '92.3%', 'delta': '+2.1%'},
            {'label': '优秀率', 'value': '35.8%', 'delta': '+5.4%'},
            {'label': '出勤率', 'value': '96.2%', 'delta': '+1.0%'},
        ]
    elif domain == 'medical':
        values = [
            {'label': '就诊人数', 'value': '2,386', 'delta': '+8.5%'},
            {'label': '平均年龄', 'value': '42.3', 'delta': '-'},
            {'label': '常见病种', 'value': '12', 'delta': '↑ 呼吸道'},
            {'label': '平均住院', 'value': '5.2天', 'delta': '-0.8天'},
        ]
    else:
        values = [
            {'label': '数据总量', 'value': str(dataset.row_count or 'N/A'), 'delta': ''},
            {'label': '字段数量', 'value': str(dataset.column_count or '-'), 'delta': ''},
            {'label': '数据质量', 'value': f'{int(dataset.quality_score or 0)}分', 'delta': ''},
            {'label': '数据领域', 'value': dict(dataset.DOMAIN_CHOICES).get(dataset.domain, '通用'), 'delta': ''},
        ]

    idx = min(pos - 1, len(values) - 1)
    return {'cards': values, 'single': values[idx] if idx < len(values) else values[0]}


def _kpi_data_by_id(domain, chart_id, dataset):
    """
    根据完整 KPI chart_id 查找数据
    新版 chart_id 格式: kpi_user_total, kpi_order_total, kpi_gmv_total, kpi_avg_price 等
    """
    # 定义各领域 KPI 数据映射
    domain_kpis = {
        'ecommerce': [
            {'id_suffix': 'user_total', 'label': '总用户数', 'value': '152,368', 'delta': '+12.3%'},
            {'id_suffix': 'order_total', 'label': '总订单数', 'value': '28,456', 'delta': '+8.7%'},
            {'id_suffix': 'gmv_total', 'label': '总 GMV', 'value': '¥4,280万', 'delta': '+23.5%'},
            {'id_suffix': 'avg_price', 'label': '客单价', 'value': '¥386', 'delta': '+5.2%'},
        ],
        'weather': [
            {'id_suffix': 'temp_avg', 'label': '平均温度', 'value': '22.5°C', 'delta': '+1.2°C'},
            {'id_suffix': 'temp_max', 'label': '最高温度', 'value': '38.7°C', 'delta': '昨日'},
            {'id_suffix': 'rainfall', 'label': '累计降水', 'value': '128mm', 'delta': '+45%'},
            {'id_suffix': 'aqi_avg', 'label': '平均 AQI', 'value': '82', 'delta': '良好'},
        ],
        'finance': [
            {'id_suffix': 'price', 'label': '最新价', 'value': '3,285.35', 'delta': '+1.28%'},
            {'id_suffix': 'change_pct', 'label': '涨跌幅', 'value': '+1.28%', 'delta': '上涨'},
            {'id_suffix': 'volume', 'label': '成交量', 'value': '3.2亿', 'delta': '+15%'},
            {'id_suffix': 'volatility', 'label': '波动率', 'value': '18.5%', 'delta': '中等'},
        ],
        'education': [
            {'id_suffix': 'avg_score', 'label': '平均分', 'value': '78.5', 'delta': '+3.2'},
            {'id_suffix': 'pass_rate', 'label': '及格率', 'value': '92.3%', 'delta': '+2.1%'},
            {'id_suffix': 'excellent_rate', 'label': '优秀率', 'value': '35.8%', 'delta': '+5.4%'},
            {'id_suffix': 'attendance', 'label': '出勤率', 'value': '96.2%', 'delta': '+1.0%'},
        ],
        'medical': [
            {'id_suffix': 'patient_count', 'label': '就诊人数', 'value': '2,386', 'delta': '+8.5%'},
            {'id_suffix': 'avg_age', 'label': '平均年龄', 'value': '42.3', 'delta': '-'},
            {'id_suffix': 'disease_types', 'label': '常见病种', 'value': '12', 'delta': '↑ 呼吸道'},
            {'id_suffix': 'avg_stay', 'label': '平均住院', 'value': '5.2天', 'delta': '-0.8天'},
        ],
    }

    kpis = domain_kpis.get(domain, [])
    if not kpis:
        # 通用领域：从 id 中提取后缀名或使用默认值
        suffix = chart_id.replace('kpi_', '')
        return {'cards': [
            {'label': f'{suffix}', 'value': str(dataset.row_count or 'N/A'), 'delta': ''}
        ]}

    # 按 id_suffix 匹配
    for kpi in kpis:
        if kpi['id_suffix'] in chart_id:
            return {'cards': kpis, 'single': kpi}

    # 默认返回全部
    return {'cards': kpis, 'single': kpis[0]}


def _trend_data(dataset, base_val=1000, label='值'):
    """生成趋势数据"""
    today = datetime.now()
    points = []
    for i in range(30, -1, -1):
        d = today - timedelta(days=i)
        val = base_val + random.randint(-200, 300) + int(i * 10)
        points.append({
            'date': d.strftime('%Y-%m-%d'),
            'value': max(val, 10),
        })

    return {
        'x_axis': [p['date'] for p in points],
        'series': [
            {'name': label, 'data': [p['value'] for p in points], 'type': 'line'},
        ],
        'total_points': len(points),
    }


def _funnel_data():
    stages = ['浏览', '点击', '加购', '购买']
    values = [100000, 65000, 25000, 8500]
    return {
        'stages': stages,
        'values': values,
        'rates': [100, 65.0, 38.5, 34.0],
    }


def _hotness_data(dataset):
    products = ['蓝牙耳机', '智能手表', '羽绒服', '精华液', '运动鞋',
                '充电宝', '面膜', '笔记本电脑', '咖啡机', '护手霜']
    return {
        'categories': products,
        'values': [random.randint(500, 5000) for _ in products],
    }


def _category_pie_data():
    cats = ['美妆', '数码', '服饰', '家居', '食品', '母婴']
    return {
        'categories': cats,
        'values': [random.randint(800, 5000) for _ in cats],
    }


def _radar_data(indicators):
    return {
        'indicators': [{'name': ind} for ind in indicators],
        'values': [random.randint(40, 100) for _ in indicators],
    }


def _region_bar_data():
    provinces = ['广东', '浙江', '江苏', '北京', '上海', '山东', '四川', '河南', '湖北', '福建']
    return {
        'categories': provinces,
        'values': [random.randint(5000, 30000) for _ in provinces],
    }


def _bar_data(categories, label):
    return {
        'categories': categories,
        'series': [{'name': label, 'data': [random.randint(100, 1000) for _ in categories]}],
    }


def _candlestick_data():
    data = []
    base = 3200
    for i in range(30):
        open_p = base + random.randint(-50, 50)
        close_p = open_p + random.randint(-30, 30)
        high_p = max(open_p, close_p) + random.randint(0, 20)
        low_p = min(open_p, close_p) - random.randint(0, 20)
        data.append({'date': f'2026-{6:02d}-{i+1:02d}', 'open': open_p, 'close': close_p, 'high': high_p, 'low': low_p})
        base = close_p
    return {'data': data, 'name': '股价'}


def _heatmap_data():
    fields = ['温度', '湿度', '降水量', '风速', '气压', 'AQI']
    data = []
    for i, f1 in enumerate(fields):
        for j, f2 in enumerate(fields):
            data.append({'col1': f1, 'col2': f2, 'correlation': round(random.uniform(-1, 1), 2)})
    return {'fields': fields, 'data': data}


def _histogram_data():
    import statistics
    scores = [random.gauss(75, 12) for _ in range(200)]
    scores = [max(min(s, 100), 0) for s in scores]
    bins = {f'{i*10}-{(i+1)*10}': 0 for i in range(10)}
    for s in scores:
        key = f'{int(s//10)*10}-{int(s//10+1)*10}'
        if key in bins:
            bins[key] += 1
    return {
        'categories': list(bins.keys()),
        'values': list(bins.values()),
        'mean': round(statistics.mean(scores), 1),
        'std': round(statistics.stdev(scores), 1),
    }


def _table_data(dataset):
    """生成表格预览数据"""
    columns = ['id', '名称', '数值', '状态']
    rows = [
        {'id': i, '名称': f'示例数据{i}', '数值': random.randint(1, 1000), '状态': random.choice(['正常', '异常', '待审核'])}
        for i in range(1, 21)
    ]
    return {'columns': columns, 'rows': rows, 'total': dataset.row_count or 20}
