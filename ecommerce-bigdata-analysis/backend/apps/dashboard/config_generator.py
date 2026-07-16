# -*- coding: utf-8 -*-
"""
大屏配置生成器 v2 - 根据数据领域和字段特征自动生成 DashboardConfig。
遵循需求文档：12列网格、分领域专属图表组合、动态字段匹配。
"""
import random
import json


def generate_config(dataset):
    """
    根据数据集领域自动生成大屏配置。
    返回 (charts_list, layout_dict)
    """
    domain = dataset.domain or 'general'
    field_schema = dataset.field_schema or []
    field_names = [f.get('name', '') for f in field_schema]
    numeric_fields = [f for f in field_schema if any(
        t in str(f.get('type', '')).lower() for t in ['int', 'float', 'double', 'decimal']
    )]

    # 自动检测字段角色
    time_fields = [f for f in field_names if any(k in f.lower() for k in
                   ['date', 'time', 'timestamp', '日期', '时间', '年', '月', '日'])]
    cat_fields = [f for f in field_names if f not in time_fields and
                  f not in [nf.get('name', '') for nf in numeric_fields]]

    generator_map = {
        'ecommerce': _ecommerce_config,
        'weather': _weather_config,
        'finance': _finance_config,
        'education': _education_config,
        'medical': _medical_config,
        'general': _general_config,
    }
    generator = generator_map.get(domain, _general_config)
    charts = generator(dataset, field_names, numeric_fields, time_fields, cat_fields)

    # 去重 + 排序
    seen = set()
    unique = []
    for c in charts:
        cid = c.get('id', '')
        if cid not in seen:
            seen.add(cid)
            unique.append(c)
    for i, c in enumerate(unique):
        c['position'] = i + 1

    layout = {'cols': 12, 'gap': 16}
    return unique, layout


def _kpi_card(title, kpi_id, position=1):
    """KPI 卡片配置"""
    return {
        'id': f'kpi_{kpi_id}',
        'title': title,
        'chart_type': 'kpi_cards',
        'size': 'full',
        'position': position,
        'data_source': {'chart_id': f'kpi_{kpi_id}'},
        'mapping': {'value': f'kpi_{kpi_id}'},
        'options': {'animate': True},
    }


def _chart(chart_id, title, chart_type, size, position, mapping, options=None):
    """通用图表配置"""
    return {
        'id': chart_id,
        'title': title,
        'chart_type': chart_type,
        'size': size,
        'position': position,
        'data_source': {'chart_id': chart_id},
        'mapping': mapping,
        'options': options or {},
    }


# ==============================
#  1. 电商领域
# ==============================

def _ecommerce_config(dataset, fields, numeric_fields, time_fields, cat_fields):
    charts = []

    # KPI 卡片: 总用户/订单/GMV/客单价
    kpi_list = [('总用户数', 'user_total'), ('总订单数', 'order_total'),
                ('总GMV', 'gmv_total'), ('客单价', 'avg_price')]
    for i, (title, kid) in enumerate(kpi_list):
        charts.append(_kpi_card(title, kid))

    # 主图: 行为趋势折线 (large, 6列)
    charts.append(_chart('trend', '行为趋势分析', 'line', 'large', 0, {
        'x_axis': {'field': time_fields[0] if time_fields else 'date', 'label': '日期'},
        'y_axis': [
            {'field': 'pv_count', 'label': '浏览量', 'color': '#5470c6'},
            {'field': 'buy_count', 'label': '购买量', 'color': '#fac858'},
        ],
    }, {'show_legend': True, 'show_data_zoom': True, 'area': True}))

    # 主图: 转化漏斗 (medium, 3列)
    charts.append(_chart('funnel', '转化漏斗', 'funnel', 'medium', 0, {
        'category': 'stage_name', 'value': 'user_count',
    }))

    # 辅图: 商品TOP10 (medium, 3列)
    charts.append(_chart('hotness', '商品热度 TOP10', 'bar', 'medium', 0, {
        'category': 'product_name', 'value': 'heat_index',
    }, {'horizontal': True}))

    # 辅图: 品类分布玫瑰图 (medium, 3列)
    charts.append(_chart('category_dist', '品类分布（玫瑰图）', 'pie', 'medium', 0, {
        'category': 'category', 'value': 'count', 'rose_type': 'radius',
    }))

    # 辅图: 用户画像雷达 (medium, 3列)
    charts.append(_chart('user_profile', '用户画像', 'radar', 'medium', 0, {
        'indicators': [{'name': '访问频次'}, {'name': '购买力'}, {'name': '活跃度'}, {'name': '忠诚度'}],
    }))

    # 辅图: 地域分布 (medium, 3列)
    charts.append(_chart('region', '地域分布', 'bar', 'medium', 0, {
        'category': 'province', 'value': 'count',
    }))

    # 辅图: 复购率 (medium, 3列)
    charts.append(_chart('repurchase', '复购率分析', 'line', 'medium', 0, {
        'x_axis': {'field': 'month'}, 'y_axis': [{'field': 'repurchase_rate', 'label': '复购率(%)'}],
    }))

    return charts


# ==============================
#  2. 气候领域
# ==============================

def _weather_config(dataset, fields, numeric_fields, time_fields, cat_fields):
    charts = []
    kpi_list = [('平均温度', 'temp_avg'), ('最高温度', 'temp_max'),
                ('累计降水', 'rainfall'), ('平均AQI', 'aqi_avg')]
    for i, (title, kid) in enumerate(kpi_list):
        charts.append(_kpi_card(title, kid))

    # 主图: 温度面积折线 (large, 6列)
    charts.append(_chart('temp_trend', '温度趋势', 'line', 'large', 0, {
        'x_axis': {'field': time_fields[0] if time_fields else 'date'},
        'y_axis': [{'field': 'temperature', 'label': '温度(°C)'}],
    }, {'area': True, 'show_data_zoom': True}))

    # 主图: 降水量柱状 (medium, 3列)
    charts.append(_chart('rainfall', '降水量', 'bar', 'medium', 0, {
        'category': 'date', 'value': 'rainfall',
    }))

    # 辅图: AQI 仪表盘 (medium, 3列)
    charts.append(_chart('aqi_gauge', '空气质量', 'gauge', 'medium', 0, {
        'value': 'aqi', 'max': 500,
    }))

    # 辅图: 气象雷达 (medium, 3列)
    charts.append(_chart('weather_radar', '气象指标雷达', 'radar', 'medium', 0, {
        'indicators': [{'name': '温度'}, {'name': '湿度'}, {'name': '风速'}, {'name': '气压'}, {'name': '降水'}],
    }))

    # 辅图: 风向极坐标 (medium, 3列)
    charts.append(_chart('wind_polar', '风向频率分布', 'bar', 'medium', 0, {
        'category': 'wind_direction', 'value': 'count',
    }))

    # 辅图: 日历热力 (medium, 3列)
    charts.append(_chart('calendar_heat', '全年温度日历', 'heatmap', 'medium', 0, {
        'x': 'day', 'y': 'month', 'value': 'temperature',
    }))

    return charts


# ==============================
#  3. 金融领域
# ==============================

def _finance_config(dataset, fields, numeric_fields, time_fields, cat_fields):
    charts = []
    kpi_list = [('最新价', 'price'), ('涨跌幅', 'change_pct'),
                ('成交量(万手)', 'volume'), ('波动率(%)', 'volatility')]
    for i, (title, kid) in enumerate(kpi_list):
        charts.append(_kpi_card(title, kid))

    # 主图: K线 (large, 6列)
    charts.append(_chart('candlestick', 'K线走势', 'candlestick', 'large', 0, {
        'time': 'date', 'open': 'open', 'high': 'high', 'low': 'low', 'close': 'close',
    }))

    # 主图: 成交量柱状 (medium, 3列)
    charts.append(_chart('volume', '成交量', 'bar', 'medium', 0, {
        'category': 'date', 'value': 'volume',
    }))

    # 辅图: 多指标对比折线 (medium, 3列)
    charts.append(_chart('multi_metric', '多指标对比', 'line', 'medium', 0, {
        'x_axis': {'field': 'date'},
        'y_axis': [{'field': 'ma5', 'label': 'MA5'}, {'field': 'ma20', 'label': 'MA20'}],
    }, {'show_legend': True}))

    # 辅图: 收益率直方图 (medium, 3列)
    charts.append(_chart('return_hist', '收益率分布', 'histogram', 'medium', 0, {
        'value': 'daily_return', 'bins': 20,
    }))

    # 辅图: 相关性热力 (large, 6列)
    charts.append(_chart('correlation', '资产相关性热力图', 'heatmap', 'large', 0, {
        'x': 'col1', 'y': 'col2', 'value': 'correlation',
    }))

    # 辅图: 资产配置饼图 (medium, 3列)
    charts.append(_chart('asset_pie', '资产配置占比', 'pie', 'medium', 0, {
        'category': 'asset_name', 'value': 'weight',
    }))

    return charts


# ==============================
#  4. 教育领域
# ==============================

def _education_config(dataset, fields, numeric_fields, time_fields, cat_fields):
    charts = []
    kpi_list = [('平均分', 'avg_score'), ('及格率', 'pass_rate'),
                ('优秀率', 'excellent_rate'), ('出勤率', 'attendance')]
    for i, (title, kid) in enumerate(kpi_list):
        charts.append(_kpi_card(title, kid))

    # 主图: 成绩分布直方图 (large, 6列)
    charts.append(_chart('score_dist', '成绩分布', 'histogram', 'large', 0, {
        'value': 'score', 'bins': 10,
    }))

    # 主图: 班级对比 (medium, 3列)
    charts.append(_chart('class_compare', '班级对比', 'bar', 'medium', 0, {
        'category': 'class_name', 'value': 'avg_score',
    }))

    # 辅图: 学科雷达 (medium, 3列)
    charts.append(_chart('subject_radar', '学科雷达', 'radar', 'medium', 0, {
        'indicators': [{'name': '语文'}, {'name': '数学'}, {'name': '英语'}, {'name': '物理'}, {'name': '化学'}],
    }))

    # 辅图: 分数段饼图 (medium, 3列)
    charts.append(_chart('score_pie', '分数段分布', 'pie', 'medium', 0, {
        'category': 'range', 'value': 'count',
    }))

    # 辅图: 进步瀑布图 (medium, 3列)
    charts.append(_chart('progress_waterfall', '成绩变化瀑布', 'bar', 'medium', 0, {
        'category': 'student', 'value': 'score_change',
    }))

    return charts


# ==============================
#  5. 医疗领域
# ==============================

def _medical_config(dataset, fields, numeric_fields, time_fields, cat_fields):
    charts = []
    kpi_list = [('就诊人数', 'patient_count'), ('平均年龄', 'avg_age'),
                ('常见病种', 'disease_types'), ('平均住院(天)', 'avg_stay')]
    for i, (title, kid) in enumerate(kpi_list):
        charts.append(_kpi_card(title, kid))

    # 主图: 生命体征趋势 (large, 6列)
    charts.append(_chart('vital_trend', '生命体征趋势', 'line', 'large', 0, {
        'x_axis': {'field': time_fields[0] if time_fields else 'date'},
        'y_axis': [{'field': 'value', 'label': '指标值'}],
    }, {'show_data_zoom': True}))

    # 辅图: 疾病谱分布 (medium, 3列)
    charts.append(_chart('disease_pie', '疾病谱分布', 'pie', 'medium', 0, {
        'category': 'disease', 'value': 'count',
    }))

    # 辅图: 用药排行 (medium, 3列)
    charts.append(_chart('medicine_bar', '用药频次排行', 'bar', 'medium', 0, {
        'category': 'medicine', 'value': 'count',
    }, {'horizontal': True}))

    # 辅图: 年龄散点 (medium, 3列)
    charts.append(_chart('age_scatter', '年龄-住院天数散点', 'bar', 'medium', 0, {
        'category': 'age_group', 'value': 'avg_days',
    }))

    return charts


# ==============================
#  6. 通用领域（自动检测字段）
# ==============================

def _general_config(dataset, fields, numeric_fields, time_fields, cat_fields):
    charts = []

    # KPI: 数据总量 + 前4个数值字段均值
    row_count = dataset.row_count or 'N/A'
    num_names = [nf.get('name', '') for nf in numeric_fields[:4]]
    charts.append(_kpi_card(f'数据总量: {row_count} 行', 'total_rows'))
    for i, nf in enumerate(num_names[:3]):
        charts.append(_kpi_card(f'{nf} 均值', f'mean_{i}'))

    pos = len(charts) + 1

    # 主图：时间折线
    if time_fields:
        charts.append(_chart('time_trend', f'{time_fields[0]} 趋势', 'line', 'large', pos, {
            'x_axis': {'field': time_fields[0]},
            'y_axis': [{'field': (num_names[0] if num_names else 'value'), 'label': num_names[0] if num_names else '值'}],
        }, {'area': True, 'show_data_zoom': True}))
        pos += 1

    # 分类饼图
    if cat_fields:
        charts.append(_chart('category_pie', f'{cat_fields[0]} 分布', 'pie', 'medium', pos, {
            'category': cat_fields[0], 'value': num_names[0] if num_names else 'count',
        }))
        pos += 1

    # 数值分布直方图
    if num_names:
        charts.append(_chart('dist_hist', f'{num_names[0]} 分布', 'histogram', 'medium', pos, {
            'value': num_names[0], 'bins': 10,
        }))
        pos += 1

    # 相关性散点（两个数值字段）
    if len(num_names) >= 2:
        charts.append(_chart('scatter_corr', f'{num_names[0]} vs {num_names[1]}', 'bar', 'medium', pos, {
            'category': num_names[1], 'value': num_names[0],
        }))
        pos += 1

    # 数据预览表
    charts.append(_chart('data_table', '原始数据预览', 'table', 'full', pos, {
        'fields': fields[:20],
    }))

    return charts
