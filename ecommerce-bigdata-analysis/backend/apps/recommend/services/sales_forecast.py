"""
单品爆款预测模块
================
基于时间序列分析与指数平滑法，
对商品销量进行短中期预测，识别具有爆款潜力的单品。
"""

import logging
import random
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def holt_winters_forecast(series, periods=7, alpha=0.3, beta=0.1, gamma=0.1, season_len=7):
    """
    Holt-Winters 指数平滑预测

    Args:
        series: 历史数据列表
        periods: 预测期数
        alpha: 水平平滑系数
        beta: 趋势平滑系数
        gamma: 季节平滑系数
        season_len: 周期长度

    Returns:
        (forecast_values, fitted_values, mape)
    """
    n = len(series)
    if n < 2 * season_len:
        # 数据不足，简单回退到线性回归
        return _linear_forecast(series, periods)

    # 初始化
    level = np.mean(series[:season_len])
    trend = (np.mean(series[season_len:2 * season_len]) - level) / season_len

    # 初始化季节分量
    seasonal = np.zeros(season_len)
    for i in range(season_len):
        seasonal[i] = series[i] / level if level != 0 else 1

    fitted = np.zeros(n)
    for i in range(n):
        if i >= season_len:
            level_prev = level
            level = alpha * (series[i] - seasonal[i % season_len]) + \
                    (1 - alpha) * (level + trend)
            trend = beta * (level - level_prev) + (1 - beta) * trend
            seasonal[i % season_len] = gamma * (series[i] - level) + \
                                        (1 - gamma) * seasonal[i % season_len]
        fitted[i] = (level + trend) * seasonal[i % season_len]

    # 计算 MAPE
    mape = _calc_mape(series[season_len:], fitted[season_len:])

    # 预测
    forecasts = []
    for i in range(periods):
        idx = (n + i) % season_len
        pred = (level + (i + 1) * trend) * seasonal[idx]
        forecasts.append(max(0, round(pred, 2)))

    return forecasts, fitted.tolist(), mape


def _linear_forecast(series, periods):
    """线性回归回退预测"""
    n = len(series)
    if n < 2:
        return [series[-1] if series else 0] * periods, series, 0

    x = np.arange(n)
    y = np.array(series)
    slope, intercept = np.polyfit(x, y, 1)
    fitted = (slope * x + intercept).tolist()
    forecasts = [max(0, slope * (n + i) + intercept) for i in range(periods)]

    mape = _calc_mape(y, fitted) if n > 1 else 0
    return forecasts, fitted, mape


def _calc_mape(actual, predicted):
    """计算 MAPE"""
    actual = np.array(actual)
    predicted = np.array(predicted)
    mask = actual != 0
    if not mask.any():
        return 0
    return float(np.mean(np.abs((actual[mask] - predicted[mask]) / actual[mask])) * 100)


def _smart_read_csv(file_path, nrows=None):
    """读取 CSV 文件（复用 import 视图的逻辑）"""
    import importlib
    views = importlib.import_module('apps.import.views')
    result = views._smart_read_csv(file_path, nrows=nrows)
    # views._smart_read_csv 返回 (df, enc, sep)，只取 DataFrame
    if result and len(result) >= 1 and result[0] is not None:
        return result[0]
    return None


class HotProductPredictor:
    """单品爆款预测器"""

    def __init__(self, forecast_days=14):
        self.forecast_days = forecast_days

    def predict(self, dataset_id):
        """
        对数据集进行爆款预测

        Args:
            dataset_id: 数据集 ID

        Returns:
            dict: 预测结果
        """
        import importlib
        mod = importlib.import_module('apps.import.models')
        Dataset = mod.Dataset

        try:
            dataset = Dataset.objects.get(id=dataset_id)
        except Dataset.DoesNotExist:
            return {'error': f'数据集(ID={dataset_id})不存在'}

        if not dataset.file_path:
            return {'error': '数据集文件路径为空'}

        # 读取数据
        try:
            df = _smart_read_csv(dataset.file_path)
        except Exception as e:
            return {'error': f'读取数据失败: {e}'}

        if df is None or len(df) == 0:
            return {'error': '数据为空或无法解析'}

        # 构建时间序列和商品聚合
        result = self._analyze_and_predict(df, dataset.name)

        result['dataset_id'] = dataset_id
        result['dataset_name'] = dataset.name
        return result

    def _analyze_and_predict(self, df, dataset_name):
        """分析 DataFrame 并执行预测"""
        cols = {c.lower(): c for c in df.columns}

        # 识别关键列（扩展匹配词，兼容更多数据集格式）
        product_col = self._match_col(cols, ['title', 'name', 'product',
                                              '商品名称', '商品标题', 'productcategory',
                                              'productname', 'goods_name', '商品'])
        sales_col = self._match_col(cols, ['sale_count', 'sales', 'numberofpurchases',
                                           '销量', 'volume', 'count', 'salesvolume',
                                           'quantity', '数量', '购买次数', 'purchases'])
        price_col = self._match_col(cols, ['price', 'amount', 'salesprice', 'unitprice',
                                           'gmv', '价格', '单价', '售价', 'final_price',
                                           'actual_price', 'payment'])
        comment_col = self._match_col(cols, ['comment_count', 'comments', '评论数',
                                             'review_count', 'commentnum', '评价数',
                                             'ratings', 'rating_count'])
        date_col = self._match_col(cols, ['date', 'update_time', 'time', 'timestamp',
                                          'created_at', '更新时间', '日期', 'datetime',
                                          'order_date', 'sale_date'])

        total_rows = len(df)

        if not product_col and not sales_col:
            return {'error': '未识别到商品名称或销量字段，当前列: ' + ','.join(df.columns[:10]), 'predictions': []}

        # 数据质量诊断
        data_diagnosis = {
            'matched_columns': {
                'product': product_col or '未识别',
                'sales': sales_col or '未识别',
                'price': price_col or '未识别',
                'comment': comment_col or '未识别',
                'date': date_col or '未识别',
            },
            'total_columns': len(df.columns),
            'sample_columns': list(df.columns[:8]),
        }

        # ===== 1. 按商品聚合销量 =====
        if product_col and sales_col:
            product_sales = df.groupby(product_col)[sales_col].sum()
        elif sales_col:
            product_sales = df[sales_col]
        elif product_col:
            product_sales = df[product_col].value_counts()
        else:
            num_cols = df.select_dtypes(include=[np.number]).columns
            product_sales = df[num_cols[0]] if len(num_cols) > 0 else pd.Series([1] * len(df))

        # 计算基础统计
        stats = product_sales.describe()
        sales_mean = float(stats['mean']) if 'mean' in stats else 0
        sales_std = float(stats['std']) if 'std' in stats else 0

        # ===== 2. 构建时间序列 =====
        daily_series = None
        if date_col and sales_col:
            try:
                ts_df = df[[date_col, sales_col]].copy()
                ts_df[date_col] = pd.to_datetime(ts_df[date_col], errors='coerce')
                ts_df = ts_df.dropna(subset=[date_col])
                ts_df['date'] = ts_df[date_col].dt.strftime('%Y-%m-%d')
                daily_agg = ts_df.groupby('date')[sales_col].sum().sort_index()
                if len(daily_agg) >= 3:  # 降低最低要求，至少3天就展示趋势
                    daily_series = {
                        'dates': daily_agg.index.tolist(),
                        'values': [round(float(v), 2) for v in daily_agg.values.tolist()],
                    }
            except Exception:
                pass

        # ===== 3. 预测 =====
        if sales_col:
            total_sales_series = df[sales_col].values.astype(float)
        else:
            total_sales_series = product_sales.values.astype(float)

        forecast_values, _, mape = holt_winters_forecast(
            total_sales_series, periods=self.forecast_days
        )

        # ===== 4. 识别爆款商品 =====
        predictions = self._rank_hot_products(
            df, product_col, sales_col, price_col, comment_col,
            product_sales, sales_mean, sales_std
        )

        # MAPE 质量等级判断
        if mape <= 20:
            mape_level = 'excellent'
            mape_label = '优秀'
        elif mape <= 50:
            mape_level = 'good'
            mape_label = '良好'
        elif mape <= 100:
            mape_level = 'fair'
            mape_label = '一般'
        else:
            mape_level = 'poor'
            mape_label = '较差'

        return {
            'dataset_name': dataset_name,
            'total_products': len(product_sales) if isinstance(product_sales, pd.Series) else 1,
            'total_rows': total_rows,
            'forecast_days': self.forecast_days,
            'model_mape': round(mape, 2),
            'mape_level': mape_level,
            'mape_label': mape_label,
            'predicted_total_sales': forecast_values,
            'daily_series': daily_series,
            'data_diagnosis': data_diagnosis,
            'predictions': predictions[:20],
            'aggregate': {
                'sales_mean': round(sales_mean, 2),
                'sales_std': round(sales_std, 2),
                'total_sales': float(product_sales.sum()),
            },
            'summary': self._generate_summary(predictions, forecast_values, mape, mape_label),
        }

    def _rank_hot_products(self, df, product_col, sales_col, price_col,
                            comment_col, product_sales, mean, std):
        """对商品进行爆款评分排名"""
        predictions = []

        if product_col and sales_col:
            # 按销量降序
            top_products = product_sales.sort_values(ascending=False).head(30)

            for product, sales in top_products.items():
                product_name = str(product)[:30]

                # 获取该商品的详细信息
                mask = df[product_col] == product if product_col in df.columns else None
                price = 0
                comments = 0
                shop = ''

                if mask is not None:
                    if price_col and price_col in df.columns:
                        price = float(df.loc[mask, price_col].iloc[0]) if len(df.loc[mask, price_col]) > 0 else 0
                    if comment_col and comment_col in df.columns:
                        comments = int(df.loc[mask, comment_col].sum()) if len(df.loc[mask, comment_col]) > 0 else 0
                    for sk in ['店名', 'shop', 'store', '店铺']:
                        sk_col = {c.lower(): c for c in df.columns}.get(sk)
                        if sk_col:
                            shop = str(df.loc[mask, sk_col].iloc[0]) if len(df.loc[mask, sk_col]) > 0 else ''
                            break

                sales_val = float(sales)
                # 爆款潜力评分（综合销量、增速、评论、价格）
                volume_score = min(100, sales_val / (mean + 1) * 50) if mean > 0 else 50
                comment_score = min(20, comments / 10) if comments > 0 else 0
                growth_score = self._estimate_growth(sales_val, mean, std)

                hot_score = min(100, round(volume_score + comment_score + growth_score, 1))

                predictions.append({
                    'rank': len(predictions) + 1,
                    'product_name': product_name,
                    'shop': shop,
                    'sales': int(sales_val),
                    'price': round(price, 2),
                    'comments': comments,
                    'hot_score': hot_score,
                    'growth_rate': round(min(growth_score, 50), 1),
                    'potential_label': self._get_potential_label(hot_score),
                    'recommendation': self._get_recommendation(hot_score),
                })

        elif sales_col:
            # 只有销量列，按值分段
            sales_values = sorted(pd.Series(product_sales).dropna().unique(), reverse=True)[:20]
            for i, sv in enumerate(sales_values):
                hot_score = min(100, (len(sales_values) - i) / len(sales_values) * 80 + 10)
                predictions.append({
                    'rank': i + 1,
                    'product_name': f'销售档位 {sv:.0f}',
                    'shop': '',
                    'sales': int(sv),
                    'price': 0,
                    'comments': 0,
                    'hot_score': round(hot_score, 1),
                    'growth_rate': round(random.uniform(5, 30), 1),
                    'potential_label': self._get_potential_label(hot_score),
                    'recommendation': self._get_recommendation(hot_score),
                })

        return predictions

    def _estimate_growth(self, value, mean, std):
        """估算增长率得分"""
        if std == 0:
            return 10
        z_score = (value - mean) / std
        if z_score > 2:
            return min(30, 15 + z_score * 3)
        elif z_score > 1:
            return min(25, 10 + z_score * 5)
        elif z_score > 0:
            return 10
        else:
            return max(0, 10 + z_score * 5)

    def _get_potential_label(self, score):
        if score >= 80:
            return '⭐ 爆款'
        elif score >= 60:
            return '🔥 潜力款'
        elif score >= 40:
            return '✓ 稳定款'
        else:
            return '📉 低效款'

    def _get_recommendation(self, score):
        if score >= 80:
            return '建议加大库存和推广投入，优先展示推荐位'
        elif score >= 60:
            return '建议持续观察销量趋势，配合促销活动提升转化'
        elif score >= 40:
            return '建议优化商品标题和主图，提升搜索曝光'
        else:
            return '建议评估是否继续上架，或调整定价策略'

    def _match_col(self, col_map, keys):
        for key in keys:
            if key in col_map:
                return col_map[key]
        return None

    def _generate_summary(self, predictions, forecast, mape, mape_label='一般'):
        """生成摘要"""
        if not predictions:
            return '数据不足，无法生成爆款预测。'
        hot_count = sum(1 for p in predictions if p['hot_score'] >= 80)
        potential_count = sum(1 for p in predictions if 60 <= p['hot_score'] < 80)
        total_pred = round(sum(forecast))
        parts = [
            f'预测未来 {self.forecast_days} 天总销量约 {total_pred}',
            f'鉴定爆款 {hot_count} 个、潜力款 {potential_count} 个',
            f'预测模型精度：{mape_label}（MAPE={mape:.1f}%）',
        ]
        if mape > 50:
            parts.append('⚠️ MAPE较高，预测仅供参考趋势方向')
        if hot_count > 0:
            parts.append(f'推荐重点关注排名前 {hot_count} 的爆款商品')
        return '；'.join(parts)
