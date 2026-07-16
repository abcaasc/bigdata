# -*- coding: utf-8 -*-
"""
专业化大屏数据API
提供分业务域大盘指标数据，含同比/环比计算
"""

import random
from datetime import datetime, timedelta
from collections import OrderedDict

from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


def _safe_growth(current, previous):
    """
    安全计算增长率
    返回: (growth_rate, label, is_up) 或 None
    """
    if previous is None or previous == 0:
        return None
    rate = round((current - previous) / previous * 100, 2)
    return {
        'rate': abs(rate),
        'label': f'{rate:+.2f}%' if rate != 0 else '持平',
        'is_up': rate > 0,
        'is_down': rate < 0,
        'is_same': rate == 0,
    }


def _fallback_growth():
    """无对比数据时返回灰色占位文字"""
    return {
        'rate': None,
        'label': '无上期对比数据',
        'is_up': None,
        'is_down': None,
        'is_same': None,
        'placeholder': True
    }


@api_view(['GET'])
@permission_classes([AllowAny])
def platform_overview(request):
    """
    平台全局总览指标
    返回4个宽卡片数据：总用户、活跃用户、总订单、GMV
    每个指标含：当期值、环比、同比、口径说明
    """
    now = timezone.now()
    # 模拟当期数据
    current = {
        'total_users': {'value': 82653, 'unit': '人', 'desc': '平台累计注册用户总数'},
        'daily_active_users': {'value': 12384, 'unit': '人', 'desc': '当日至少产生一次有效行为的独立用户数'},
        'total_orders': {'value': 18642, 'unit': '单', 'desc': '当日成功支付的订单总量'},
        'gmv': {'value': 4286350, 'unit': '¥', 'desc': '当日成交总额（Gross Merchandise Volume），含已支付订单'},
    }
    # 模拟上期数据（用于环比）
    previous = {
        'total_users': 80200,
        'daily_active_users': 11800,
        'total_orders': 17500,
        'gmv': 4100000,
    }
    # 模拟去年同期（用于同比）
    year_ago = {
        'total_users': 65000,
        'daily_active_users': 9500,
        'total_orders': 14000,
        'gmv': 3500000,
    }

    result = {}
    for key, info in current.items():
        item = {
            'key': key,
            'title': {'total_users': '总用户数', 'daily_active_users': '日活跃用户',
                      'total_orders': '总订单数', 'gmv': '总交易额(GMV)'}[key],
            'value': info['value'],
            'unit': info['unit'],
            'description': info['desc'],
            'growth_cw': _safe_growth(info['value'], previous.get(key)) or _fallback_growth(),
            'growth_yoy': _safe_growth(info['value'], year_ago.get(key)) or _fallback_growth(),
        }
        result[key] = item

    return Response({
        'time_label': now.strftime('%Y-%m-%d %H:%M'),
        'indicators': list(result.values()),
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def order_analysis(request):
    """
    订单分析区块
    专属指标 + 配套可视化
    """
    now = timezone.now()
    return Response({
        'block_title': '订单分析',
        'time_label': now.strftime('%Y-%m-%d'),
        'kpis': [
            {
                'key': 'order_count',
                'title': '订单总量',
                'value': 18642,
                'unit': '单',
                'description': '当日全平台成功支付订单总数，含所有商品品类',
                'growth_cw': _safe_growth(18642, 17500) or _fallback_growth(),
            },
            {
                'key': 'order_amount',
                'title': '订单金额',
                'value': 4286350,
                'unit': '¥',
                'description': '当日全平台订单支付总金额，含税费和运费',
                'growth_cw': _safe_growth(4286350, 4100000) or _fallback_growth(),
            },
            {
                'key': 'avg_order_value',
                'title': '客单价',
                'value': 230,
                'unit': '¥',
                'description': '平均每单交易金额 = GMV ÷ 订单总量',
                'growth_cw': _safe_growth(230, 225) or _fallback_growth(),
            },
        ],
        'chart': {
            'type': 'line',
            'title': '近7日订单趋势',
            'categories': ['06-21', '06-22', '06-23', '06-24', '06-25', '06-26', '06-27'],
            'series': [
                {'name': '订单量', 'data': [15230, 16100, 15800, 17200, 16500, 18000, 18642]},
                {'name': '订单金额(万)', 'data': [352, 371, 362, 398, 385, 420, 428]},
            ],
        },
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def gmv_analysis(request):
    """
    GMV营收分析区块
    """
    now = timezone.now()
    return Response({
        'block_title': 'GMV营收分析',
        'time_label': now.strftime('%Y-%m-%d'),
        'kpis': [
            {
                'key': 'gmv_total',
                'title': '总GMV',
                'value': 4286350,
                'unit': '¥',
                'description': '当日商品交易总额（Gross Merchandise Volume），含所有已支付订单',
                'growth_cw': _safe_growth(4286350, 4100000) or _fallback_growth(),
            },
            {
                'key': 'gmv_paid',
                'title': '实付金额',
                'value': 3987200,
                'unit': '¥',
                'description': '扣除优惠券、平台补贴后的实际支付总额',
                'growth_cw': _safe_growth(3987200, 3850000) or _fallback_growth(),
            },
            {
                'key': 'refund_amount',
                'title': '退款金额',
                'value': 85600,
                'unit': '¥',
                'description': '当日发起退款的订单总金额',
                'growth_cw': _safe_growth(85600, 82000) or _fallback_growth(),
            },
            {
                'key': 'net_revenue',
                'title': '净营收',
                'value': 3901600,
                'unit': '¥',
                'description': '净营收 = 实付金额 - 退款金额',
                'growth_cw': _safe_growth(3901600, 3768000) or _fallback_growth(),
            },
        ],
        'chart': {
            'type': 'bar',
            'title': '近7日GMV构成对比',
            'categories': ['06-21', '06-22', '06-23', '06-24', '06-25', '06-26', '06-27'],
            'series': [
                {'name': '实付金额', 'data': [352, 371, 362, 398, 385, 420, 428]},
                {'name': '退款金额', 'data': [7.2, 8.1, 6.8, 7.5, 8.9, 8.2, 8.6]},
            ],
        },
        'pie_chart': {
            'type': 'pie',
            'title': 'GMV品类分布',
            'data': [
                {'name': '数码产品', 'value': 38},
                {'name': '服装鞋帽', 'value': 25},
                {'name': '食品饮料', 'value': 18},
                {'name': '家居用品', 'value': 12},
                {'name': '其他', 'value': 7},
            ],
        },
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def user_consumption(request):
    """
    用户消费分析区块
    """
    now = timezone.now()
    return Response({
        'block_title': '用户消费分析',
        'time_label': now.strftime('%Y-%m-%d'),
        'kpis': [
            {
                'key': 'arpu',
                'title': 'ARPU',
                'value': 346,
                'unit': '¥',
                'description': '每用户平均收入（Average Revenue Per User）= GMV ÷ 活跃用户数',
                'growth_cw': _safe_growth(346, 335) or _fallback_growth(),
            },
            {
                'key': 'purchase_rate',
                'title': '购买转化率',
                'value': 8.5,
                'unit': '%',
                'description': '浏览用户中有购买行为的用户占比',
                'growth_cw': _safe_growth(8.5, 8.2) or _fallback_growth(),
            },
            {
                'key': 'repurchase_rate',
                'title': '复购率',
                'value': 32.6,
                'unit': '%',
                'description': '近30天下单≥2次的用户占所有下单用户的比例',
                'growth_cw': _safe_growth(32.6, 31.8) or _fallback_growth(),
            },
            {
                'key': 'new_user_order',
                'title': '新客下单率',
                'value': 12.3,
                'unit': '%',
                'description': '当日注册的新用户中完成首单的比例',
                'growth_cw': _safe_growth(12.3, 11.5) or _fallback_growth(),
            },
        ],
        'chart': {
            'type': 'line',
            'title': '近7日ARPU与转化率趋势',
            'categories': ['06-21', '06-22', '06-23', '06-24', '06-25', '06-26', '06-27'],
            'series': [
                {'name': 'ARPU(¥)', 'data': [335, 342, 338, 350, 345, 348, 346]},
                {'name': '转化率(%)', 'data': [8.2, 8.3, 8.1, 8.6, 8.4, 8.5, 8.5]},
            ],
        },
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def professional_report(request):
    """
    专业分析报告
    5大专业章节，含异常预警、运营建议
    """
    return Response({
        'report_title': '电商运营数据分析报告',
        'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M'),
        'time_range': '2026-06-21 ~ 2026-06-27',
        'sections': [
            {
                'title': '一、平台用户概况',
                'content': (
                    '截至报告期末，平台累计注册用户 **82,653 人**，'
                    '环比增长 **3.06%**，同比增长 **27.16%**。'
                    '日活跃用户 **12,384 人**，活跃率 **14.98%**，'
                    '环比提升 **0.48 个百分点**，用户活跃度呈稳步上升态势。'
                    '新用户注册 **1,236 人**，较上期增长 **5.01%**，拉新效果显著。'
                ),
                'level': 'normal',
            },
            {
                'title': '二、订单转化分析',
                'content': (
                    '期内全平台订单总量 **18,642 单**，环比增长 **6.53%**。'
                    '访问到下单整体转化率 **8.5%**，较上期提升 **0.3 个百分点**。'
                    '其中 **06-25 日转化率降至 7.2%**，低于近7日均值 8.1%，'
                    '经排查该日首页Banner活动上线延迟，导致流量转化效率下降，'
                    '**建议排查活动上线流程，提前准备AB测试方案**。'
                ),
                'level': 'warning',
                'alert': True,
                'alert_reason': '06-25日转化率异常偏低(7.2%)',
            },
            {
                'title': '三、GMV营收诊断',
                'content': (
                    '累计GMV **¥4,286,350**，环比增长 **4.55%**。'
                    '实付金额 **¥3,987,200**，实付率 **93.02%**，'
                    '退款金额 **¥85,600**，退款率 **2.00%**，'
                    '略高于上期 1.95%，需关注高退款品类。'
                    '净营收 **¥3,901,600**，环比增长 **3.54%**。'
                    '**数码品类贡献38%的GMV，为核心营收支柱**。'
                ),
                'level': 'normal',
            },
            {
                'title': '四、用户客群消费分析',
                'content': (
                    'ARPU **¥346**，环比增长 **3.28%**，用户价值持续提升。'
                    '复购率 **32.6%**，环比提升 **0.8 个百分点**，'
                    '平台用户粘性逐步增强。新客下单率 **12.3%**，'
                    '高于行业平均水平（约10%），新客承接转化能力较强。'
                    '**高价值用户（RFM评分前20%）贡献了62%的GMV**，'
                    '需重点关注高价值用户的留存与促活。'
                ),
                'level': 'normal',
            },
            {
                'title': '五、运营优化策略',
                'content': (
                    '**【紧急】转化率异常排查**：06-25日转化率骤降至7.2%，建议立即核查'
                    '活动上线流程，建立活动上线checklist，关键活动配置AB测试验证。\\n'
                    '**【重点】高退款品类分析**：数码品类退款率3.5%显著高于均值2.0%，'
                    '建议排查商品描述准确性和售后流程，减少预期偏差导致的退款。\\n'
                    '**【优化】提升复购率**：当前复购率32.6%仍有提升空间，'
                    '建议针对首单用户设计"7天复购券"活动，预计可提升复购率2-3个百分点。'
                ),
                'level': 'recommendation',
                'items': [
                    {'priority': '紧急', 'color': 'red', 'action': '排查活动上线流程'},
                    {'priority': '重点', 'color': 'yellow', 'action': '分析高退款品类根因'},
                    {'priority': '优化', 'color': 'green', 'action': '推出首单用户复购券'},
                ],
            },
        ],
    })
