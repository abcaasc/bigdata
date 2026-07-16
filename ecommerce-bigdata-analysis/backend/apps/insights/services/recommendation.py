"""
智能建议推荐引擎 v2
基于：指标诊断结果 → 匹配动作库 → 优先级打分 → Top5推荐
"""
from .action_library import ACTIONS_DB, get_actions_by_industry


def match_and_rank(anomaly_results, industry='general', top_n=5):
    """
    核心推荐逻辑：匹配动作 → 优先级打分 → 排序
    anomaly_results: 来自批量异常检测的输出 [{metric, severity, fluctuation, ...}]
    """
    # 1. 获取行业动作库
    actions = list(get_actions_by_industry(industry).values())
    if industry == 'general' or not actions:
        actions = list(ACTIONS_DB.values())  # 回退到全部

    # 2. 匹配动作
    matched = []
    for action in actions:
        match_score = _calc_match_score(action, anomaly_results)
        if match_score > 0:
            matched.append((action, match_score))

    if not matched:
        return _generate_general_recommendations(anomaly_results)

    # 3. 优先级打分
    scored = []
    for action, match_score in matched:
        score = _priority_score(action, anomaly_results, match_score)
        scored.append((action, score))

    # 4. 排序取TopN
    scored.sort(key=lambda x: x[1], reverse=True)

    return _format_output(scored[:top_n], anomaly_results)


def _calc_match_score(action, anomaly_results):
    """计算动作与指标的匹配度 (0-1)"""
    condition = action.get('适用条件', {})
    target_metric = condition.get('指标', '')
    target_direction = condition.get('变化方向', '')
    target_threshold = condition.get('阈值', '')

    if not target_metric:
        return 0

    score = 0
    total_weight = 0

    for result in anomaly_results:
        metric = result.get('metric', '')
        fluctuation = result.get('fluctuation', {}) or {}
        severity = result.get('severity', '')

        # 指标名称匹配（模糊匹配）
        if target_metric in metric or metric in target_metric:
            score += 0.5
        total_weight += 0.5

        # 变化方向匹配
        direction = fluctuation.get('direction', '')
        if direction == target_direction:
            score += 0.3
        total_weight += 0.3

        # 严重程度加权
        if severity == 'critical':
            score += 0.2
        total_weight += 0.2

    return score / total_weight if total_weight > 0 else 0


def _priority_score(action, anomaly_results, match_score):
    """
    优先级打分公式
    综合：收益预估(0.35) + 实施成本(0.25) + 生效时效(0.15) + 置信度(0.15) + 紧急度(0.1)
    """
    impact = _parse_impact(action.get('预期收益', ''))  # 0-1
    effort = _parse_effort(action.get('实施成本', '中'))  # 0-1 (成本越低分越高)
    speed = _parse_speed(action.get('生效时效', '2周'))  # 0-1 (越快越高)
    urgency = _calc_urgency(anomaly_results)  # 0-1

    score = (
        impact * 0.35 +
        effort * 0.25 +
        speed * 0.15 +
        match_score * 0.15 +
        urgency * 0.10
    )
    return round(score, 3)


def _parse_impact(impact_str):
    """解析收益预估字符串为0-1分数"""
    impact_str = impact_str or ''
    if any(k in impact_str for k in ['%']):
        import re
        nums = re.findall(r'(\d+)', impact_str)
        if nums:
            v = max(int(n) for n in nums)
            return min(v / 100, 1.0)
    if '万' in impact_str or '倍' in impact_str:
        return 0.9
    return 0.5


def _parse_effort(cost_str):
    """解析实施成本"""
    cost_str = cost_str or '中'
    mapping = {'低': 0.9, '中': 0.6, '高': 0.3}
    for k, v in mapping.items():
        if k in cost_str:
            return v
    return 0.5


def _parse_speed(speed_str):
    """解析生效时效"""
    speed_str = speed_str or '2周'
    if '即时' in speed_str:
        return 1.0
    if '小时' in speed_str:
        return 0.9
    if '天' in speed_str:
        return 0.8
    if '周' in speed_str:
        return 0.6
    if '月' in speed_str:
        return 0.3
    return 0.5


def _calc_urgency(anomaly_results):
    """根据异常严重度计算紧急度"""
    critical = sum(1 for r in anomaly_results if r.get('severity') == 'critical')
    warning = sum(1 for r in anomaly_results if r.get('severity') == 'warning')
    score = min(1.0, (critical * 0.4 + warning * 0.2))
    return score


def _format_output(scored_actions, anomaly_results):
    """格式化为标准输出"""
    if not scored_actions:
        return []

    recommendations = []
    for i, (action, score) in enumerate(scored_actions):
        priority = 'P0' if score >= 0.7 else ('P1' if score >= 0.45 else 'P2')
        recommendations.append({
            'priority': priority,
            'rank': i + 1,
            'action_id': action['action_id'],
            'action': action['name'],
            'detail': action['action_detail'],
            'steps': action.get('执行步骤', []),
            'expected_impact': action.get('预期收益', ''),
            'estimated_basis': action.get('预估依据', ''),
            'cost': action.get('实施成本', '中'),
            'timeline': action.get('生效时效', ''),
            'priority_score': score,
            'success_metric': action.get('验收标准', ''),
            'fallback': action.get('备选方案', ''),
        })

    return recommendations


def _generate_general_recommendations(anomaly_results):
    """无匹配动作时生成通用的建议"""
    recommendations = []
    for i, result in enumerate(anomaly_results[:5]):
        metric = result.get('metric', '指标')
        severity = result.get('severity', 'normal')
        direction = result.get('fluctuation', {}).get('direction', '')

        if severity == 'critical':
            action_name = f'紧急排查{metric}异常'
            priority = 'P0'
        elif severity == 'warning':
            action_name = f'关注{metric}变化趋势'
            priority = 'P1'
        else:
            action_name = f'持续监控{metric}表现'
            priority = 'P2'

        recommendations.append({
            'priority': priority,
            'rank': i + 1,
            'action_id': f'auto_gen_{i}',
            'action': action_name,
            'detail': f'基于异常检测结果：{metric} {direction}',
            'steps': ['Step1: 查看详细数据和趋势图表', 'Step2: 结合业务判断根本原因', 'Step3: 制定针对性改善计划'],
            'expected_impact': '待评估',
            'estimated_basis': '基于实时数据检测',
            'cost': '待定',
            'timeline': '待定',
            'priority_score': max(0.9 - i * 0.15, 0.1),
            'success_metric': f'{metric}恢复正常波动范围',
            'fallback': '持续监控',
        })

    return recommendations
