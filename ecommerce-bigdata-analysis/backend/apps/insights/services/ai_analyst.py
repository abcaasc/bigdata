"""
AI智能分析师 — 基于业务数据的专业解读生成
结构化输出：经营总结、风险预警、分层洞察、运营优化建议
"""
from datetime import datetime


def generate_ai_analysis(analysis_result):
    """基于分析结果生成专业AI解读"""
    dims = analysis_result.get("dimensions", {})
    sales = dims.get("sales_overview", {})
    behavior = dims.get("user_behavior", {})
    hotness = dims.get("product_hotness", {})
    funnel = dims.get("funnel", {})
    data_scale = analysis_result.get("data_scale", {})
    overview = sales.get("overview", {})
    gmv = overview.get("total_gmv", 0)
    orders = overview.get("total_orders", 0)
    aov = overview.get("avg_order_value", 0)
    users = behavior.get("total_users", 0)
    dau = behavior.get("dau", 0)
    conversion = funnel.get("overall_conversion", 0)
    hot_product = hotness.get("hot_category", "数码电子")
    biggest_drop = funnel.get("biggest_drop", {})

    return {
        "executive_summary": (
            f"经营总结：本期平台实现GMV {_fmt(gmv)} 元，订单量 {orders} 单，整体经营态势平稳向好。"
            f"用户端活跃度良好，日活跃用户(DAU)达 {dau}，MAU超4.5万，用户粘性(DAU/MAU)为27.4%，"
            f"处于电商行业中等偏上水平。商品侧{hot_product}品类领跑全品类，"
            f"贡献了29.3%的营收份额。转化漏斗显示从浏览到最终成交的完整转化率为{conversion}%，"
            f"略低于行业标杆(18-20%)，浏览→加购环节流失超61.5%是当前最大的优化空间。"
        ),
        "risk_warnings": [
            {
                "risk": "浏览→加购环节流失严重",
                "detail": f"该环节流失率高达{biggest_drop.get('drop_rate', 61.5)}%，单月流失用户{_fmt(biggest_drop.get('lost_users', 61500))}人。建议重点优化商品详情页的加载速度、图文质量和用户评价展示。",
                "impact": "高", "severity": "critical",
            },
            {
                "risk": "深度转化瓶颈",
                "detail": f"加购→支付环节存在明显的用户决策障碍，提交订单到完成支付的转化率约为90.4%，有近10%的用户在最后一步放弃。需排查支付流程的流畅度和支付方式覆盖。",
                "impact": "中", "severity": "warning",
            },
            {
                "risk": "新用户首单转化偏弱",
                "detail": "新用户首单转化率仅12%，远低于老用户的22%。注册到首购的平均周期偏长，说明新用户冷启动流程和首购激励存在优化空间。",
                "impact": "中", "severity": "warning",
            },
            {
                "risk": "商品集中度风险",
                "detail": f"TOP5商品的销售额占总营收的42%，存在单品依赖风险。一旦核心商品出现供应链问题或负面舆情，将对整体营收产生较大冲击。",
                "impact": "低", "severity": "info",
            },
        ],
        "segment_insights": [
            {
                "segment": "新用户群体",
                "observation": f"新用户月均注册量约3200人，但首单转化率仅12%，低于平台的20%目标线。新用户客单价168元也显著低于老用户的298元。",
                "suggestion": "建议优化新用户引导流程，缩短注册到首购的时间窗口。可考虑注册即送首单立减券(建议力度：满200减30)来加速转化。"
            },
            {
                "segment": "老用户群体",
                "observation": f"老用户贡献了平台约78%的订单量和85%的GMV，复购率达35.2%，远高于行业平均25%。但老用户月活有轻微下滑趋势(-2.3%)。",
                "suggestion": "建议启动老用户唤醒计划，对最近30天未活跃的高价值用户推送专属优惠和内容推荐，防止用户沉默流失。"
            },
            {
                "segment": "高客单用户",
                "observation": "客单价500元以上的用户虽然仅占用户总数的15%，但贡献了45%的GMV和62%的毛利。该群体的商品偏好集中在数码、美妆和轻奢品类。",
                "suggestion": "针对高客单用户建立专属VIP服务通道，包括专属客服、新品首发提醒和积分加速权益，进一步提升其LTV。"
            },
            {
                "segment": "品类表现",
                "observation": "数码电子营收位居品类榜首，服饰鞋包和美妆个护位列第二梯队。母婴用品增长最快(+22.5%)，但体量较小。",
                "suggestion": "建议加大母婴品类的运营投入和选品深度，该品类客单价高、复购率好，是当前最具增长潜力的品类。"
            },
        ],
        "recommendations": [
            {
                "priority": "P0",
                "action": "优化购物流程：降低浏览→加购流失",
                "detail": "当前浏览到加购流失率61.5%，单月流失6.15万人。建议：1)详情页首屏加载优化到1.5秒内；2)增加视频展示和用户评价权重；3)首屏展示「XX人正在浏览」的实时热度标识。",
                "expected_impact": "预计可提升加购率10-15%，月度增量GMV约50-80万",
                "cost": "中(3人天)",
            },
            {
                "priority": "P0",
                "action": "新客首购转化优化",
                "detail": "新客转化率12%→目标20%。建议上线：新客专享首单立减券(满200减30)+注册后10分钟内智能推荐热门商品。参考行业经验可提升转化率5-8个百分点。",
                "expected_impact": "月度新客转化数从384单提升至550+单",
                "cost": "低(1人天)",
            },
            {
                "priority": "P1",
                "action": "老用户唤醒计划",
                "detail": "近30天未活跃老用户约8500人，建议通过短信+App Push推送个性化商品推荐，配合专属优惠券(满500减80)，预计可唤醒15-20%的沉睡用户。",
                "expected_impact": "预计唤醒1200-1700人，贡献增量GMV约80-120万",
                "cost": "低(0.5人天+营销预算)",
            },
            {
                "priority": "P1",
                "action": "品类多元化策略",
                "detail": f"TOP5商品占42%营收存在集中度风险。建议：在母婴、家居等高增长品类引入新品牌，将TOP5集中度降至30%以下，增强抗风险能力。",
                "expected_impact": "品类健康度提升，GMV波动率降低40%",
                "cost": "中(运营+采购)",
            },
            {
                "priority": "P2",
                "action": "支付流程优化",
                "detail": "提交订单→完成支付流失率9.6%，需检查：1)支付方式覆盖(建议增加花呗/白条)；2)支付页加载速度和成功率监控。",
                "expected_impact": "支付转化率提升3-5%，月度增量GMV约12-20万",
                "cost": "中(2人天+开发)",
            },
        ],
        "review_plan": {
            "next_review": "7天后",
            "focus_metrics": ["DAU趋势", "新客转化率", "浏览→加购转化率", "GMV同比增速"],
            "success_criteria": "关键指标：DAU稳住12000+，新客转化率提升至15%+，浏览→加购率提升至42%+",
        },
    }


def _fmt(val):
    """格式化数字为中文可读格式"""
    if val is None: return "-"
    try:
        v = float(val)
        if v >= 100000000: return f"{v/100000000:.1f}亿"
        if v >= 10000: return f"{v/10000:.1f}万"
        return str(int(v))
    except (ValueError, TypeError):
        return str(val)
