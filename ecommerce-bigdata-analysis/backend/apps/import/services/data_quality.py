"""数据质量评估与报告生成"""
import numpy as np


class DataQualityReporter:
    """数据质量评估"""

    def quick_assess(self, df):
        """快速评估数据质量"""
        total = len(df)
        if total == 0:
            return {'score': 0, 'issues': ['空数据集']}

        null_ratio = float(df.isna().sum().sum() / (total * len(df.columns)))
        duplicate_ratio = float(df.duplicated().sum() / total)

        # 数值列异常检测
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        anomaly_count = 0
        for col in numeric_cols:
            q1 = df[col].quantile(0.25)
            q3 = df[col].quantile(0.75)
            iqr = q3 - q1
            if iqr > 0:
                outliers = ((df[col] < q1 - 1.5 * iqr) | (df[col] > q3 + 1.5 * iqr)).sum()
                anomaly_count += int(outliers)

        # 综合评分
        score = 100
        score -= null_ratio * 30
        score -= duplicate_ratio * 20
        score -= min(anomaly_count / max(total, 1) * 10, 10)

        issues = []
        if null_ratio > 0.1:
            issues.append(f'空值率 {null_ratio:.1%}，建议处理缺失值')
        if duplicate_ratio > 0.05:
            issues.append(f'重复行率 {duplicate_ratio:.1%}，建议去重')
        if anomaly_count > 0:
            issues.append(f'检测到 {anomaly_count} 个异常值')

        return {
            'score': round(max(0, score), 1),
            'rows': total,
            'columns': len(df.columns),
            'null_ratio': round(null_ratio, 4),
            'duplicate_ratio': round(duplicate_ratio, 4),
            'anomaly_count': anomaly_count,
            'issues': issues,
        }

    def full_report(self, df, dataset_name=''):
        """完整数据质量报告"""
        basic = self.quick_assess(df)

        # 各列统计
        col_stats = {}
        for col in df.columns:
            stats = {
                'type': str(df[col].dtype),
                'count': int(df[col].count()),
                'nulls': int(df[col].isna().sum()),
                'unique': int(df[col].nunique()),
            }
            if df[col].dtype in ('int64', 'float64'):
                stats.update({
                    'min': float(df[col].min()) if df[col].count() > 0 else None,
                    'max': float(df[col].max()) if df[col].count() > 0 else None,
                    'mean': float(df[col].mean()) if df[col].count() > 0 else None,
                    'std': float(df[col].std()) if df[col].count() > 0 else None,
                })
            col_stats[col] = stats

        return {
            'dataset': dataset_name,
            'overall_score': basic['score'],
            'basic_stats': basic,
            'column_statistics': col_stats,
        }
