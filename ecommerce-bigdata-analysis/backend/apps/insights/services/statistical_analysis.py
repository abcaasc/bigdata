"""
异常检测引擎 v2 — 专业级指标诊断
支持：波动检测(YoY/MoM/WoW)、阈值判定、置信区间、3σ/IQR/Z-score
"""
import numpy as np
import statistics
from datetime import datetime, timedelta
from scipy import stats as scipy_stats
from collections import defaultdict


def descriptive_stats(series):
    """描述性统计（兼容旧版接口）"""
    s = series.dropna()
    if len(s) == 0:
        return {}
    return {
        'count': int(len(s)),
        'mean': round(float(s.mean()), 2),
        'std': round(float(s.std()), 2),
        'min': round(float(s.min()), 2),
        'q25': round(float(s.quantile(0.25)), 2),
        'median': round(float(s.median()), 2),
        'q75': round(float(s.quantile(0.75)), 2),
        'max': round(float(s.max()), 2),
        'skew': round(float(s.skew()), 4),
        'kurtosis': round(float(s.kurtosis()), 4),
    }


def correlation_matrix(df, method='pearson'):
    """相关性矩阵（兼容旧版接口）"""
    numeric_df = df.select_dtypes(include=[np.number])
    if numeric_df.shape[1] < 2:
        return {'error': '需要至少2个数值列'}
    corr = numeric_df.corr(method=method)
    return {
        'columns': list(corr.columns),
        'matrix': corr.round(4).values.tolist(),
        'method': method,
    }


def detect_fluctuation(current_value, previous_value, method='mom'):
    """
    波动检测：同比(YoY)、环比(MoM)、周环比(WoW)
    返回波动率、方向、是否异常
    """
    if previous_value is None or previous_value == 0:
        return {'rate': None, 'direction': 'unknown', 'is_abnormal': False}

    rate = (current_value - previous_value) / abs(previous_value) * 100
    thresholds = {'mom': 15, 'wow': 20, 'yoy': 30}  # 不同方法的阈值
    threshold = thresholds.get(method, 15)

    return {
        'rate': round(float(rate), 2),
        'direction': 'up' if rate > 0 else 'down',
        'change_label': f"{'+' if rate > 0 else ''}{rate:.1f}%",
        'is_abnormal': abs(rate) > threshold,
        'severity': 'critical' if abs(rate) > threshold * 2 else ('warning' if abs(rate) > threshold else 'normal'),
        'method': method,
    }


def detect_anomaly_3sigma(values):
    """3σ 原则异常检测，返回异常点和正常区间"""
    if len(values) < 3:
        return {'anomalies': [], 'mean': None, 'std': None}

    mean = statistics.mean(values)
    std = statistics.stdev(values) if len(values) > 1 else 0
    anomalies = []

    for i, v in enumerate(values):
        z = abs(v - mean) / std if std > 0 else 0
        if z > 2:  # 2σ 预警，3σ 异常
            anomalies.append({
                'index': i, 'value': round(float(v), 2),
                'z_score': round(float(z), 2),
                'severity': 'critical' if z > 3 else 'warning',
                'deviation': round(float(v - mean), 2),
            })

    return {
        'anomalies': anomalies,
        'mean': round(float(mean), 2),
        'std': round(float(std), 2),
        'range_normal': (
            round(float(mean - 2 * std), 2),
            round(float(mean + 2 * std), 2),
        ),
        'range_warning': (
            round(float(mean - 3 * std), 2),
            round(float(mean + 3 * std), 2),
        ),
        'method': '3sigma',
    }


def detect_anomaly_iqr(values, multiplier=1.5):
    """IQR 四分位距异常检测"""
    if len(values) < 4:
        return {'anomalies': [], 'q1': None, 'q3': None}

    sorted_v = sorted(values)
    n = len(sorted_v)
    q1 = sorted_v[n // 4]
    q3 = sorted_v[3 * n // 4]
    iqr = q3 - q1
    lower = q1 - multiplier * iqr
    upper = q3 + multiplier * iqr
    anomalies = []

    for i, v in enumerate(values):
        if v < lower or v > upper:
            anomalies.append({
                'index': i, 'value': round(float(v), 2),
                'severity': 'critical' if (v < lower - iqr or v > upper + iqr) else 'warning',
                'bounds': {'lower': round(float(lower), 2), 'upper': round(float(upper), 2)},
            })

    return {
        'anomalies': anomalies,
        'q1': round(float(q1), 2),
        'q3': round(float(q3), 2),
        'iqr': round(float(iqr), 2),
        'range_normal': (round(float(lower), 2), round(float(upper), 2)),
        'method': 'iqr',
    }


def detect_anomaly_moving_average(values, window=7, sigma=2):
    """移动平均异常检测 — 适用于时间序列数据"""
    if len(values) < window * 2:
        return {'anomalies': [], 'method': 'moving_average'}

    anomalies = []
    for i in range(window, len(values)):
        window_values = values[i - window:i]
        mean = statistics.mean(window_values)
        std = statistics.stdev(window_values) if len(window_values) > 1 else 0
        v = values[i]
        if std > 0 and abs(v - mean) / std > sigma:
            anomalies.append({
                'index': i, 'value': round(float(v), 2),
                'expected': round(float(mean), 2),
                'z_score': round(float(abs(v - mean) / std), 2),
                'severity': 'critical' if abs(v - mean) / std > 3 else 'warning',
            })

    return {'anomalies': anomalies, 'window': window, 'method': 'moving_average'}


def auto_detect_method(metric_type, values):
    """
    根据指标类型自动选择检测方法
    - 绝对值（GMV/DAU/订单量）: 移动平均 + 3σ
    - 比率（转化率/留存率）: IQR
    - 百分比（增长率/占比）: Z-score
    """
    if not values or len(values) < 3:
        return {'method': 'insufficient_data', 'result': {}}

    if metric_type == 'ratio':
        result = detect_anomaly_iqr(values)
    elif metric_type == 'percentage':
        result = detect_anomaly_3sigma(values)
    else:  # absolute
        if len(values) >= 14:
            result = detect_anomaly_moving_average(values, window=7)
        else:
            result = detect_anomaly_3sigma(values)

    result['metric_type'] = metric_type
    result['total_anomalies'] = len(result.get('anomalies', []))
    return result


def batch_anomaly_detection(metrics):
    """
    批量异常检测：对多个指标同时检测
    metrics: [{name, values, type, previous_value, method}, ...]
    """
    results = []
    for m in metrics:
        name = m.get('name', 'unknown')
        values = m.get('values', [])
        metric_type = m.get('type', 'absolute')

        # 波动检测
        fluctuation = None
        if m.get('current_value') is not None and m.get('previous_value') is not None:
            fluctuation = detect_fluctuation(
                m['current_value'], m['previous_value'], m.get('method', 'mom')
            )

        # 分布异常检测
        anomaly = auto_detect_method(metric_type, values) if len(values) >= 3 else None

        result = {
            'metric': name,
            'current_value': m.get('current_value'),
            'fluctuation': fluctuation,
            'anomaly': anomaly,
            'trend': analyze_trend(values) if len(values) >= 5 else None,
        }

        # 综合判断
        severity_score = 0
        if fluctuation and fluctuation.get('is_abnormal'):
            severity_score += 2 if fluctuation['severity'] == 'critical' else 1
        if anomaly and anomaly.get('total_anomalies', 0) > 0:
            severity_score += min(anomaly['total_anomalies'], 3)

        result['severity'] = 'critical' if severity_score >= 3 else ('warning' if severity_score >= 1 else 'normal')
        result['severity_score'] = severity_score
        results.append(result)

    return results


def analyze_trend(values):
    """趋势分析：线性回归判断趋势方向"""
    if len(values) < 5:
        return {'trend': 'insufficient_data'}

    n = len(values)
    x = list(range(n))
    slope, intercept, r_value, p_value, std_err = scipy_stats.linregress(x, values)

    change_pct = (slope * n / abs(statistics.mean(values))) * 100 if statistics.mean(values) != 0 else 0

    if abs(change_pct) < 3:
        trend = 'stable'
    elif change_pct > 0:
        trend = 'up'
    else:
        trend = 'down'

    return {
        'trend': trend,
        'slope': round(float(slope), 4),
        'change_pct': round(float(change_pct), 2),
        'r_squared': round(float(r_value ** 2), 4),
        'p_value': round(float(p_value), 4),
        'is_significant': p_value < 0.05,
        'direction_label': {'up': '↑ 上升', 'down': '↓ 下降', 'stable': '→ 平稳'}.get(trend, trend),
    }
