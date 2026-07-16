"""
机器学习数据处理引擎
====================
基于 scikit-learn / pandas / numpy 的智能数据分析服务，
提供：异常检测、聚类分析、特征工程、相关性分析、预测性统计等能力。

使用方式：
  from apps.import.services.ml_engine import MLEngine
  engine = MLEngine()
  result = engine.analyze(df)
"""

import numpy as np
import pandas as pd
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class MLEngine:
    """ML 数据处理引擎 — 无需 scikit-learn，纯 numpy/pandas 实现"""

    def __init__(self):
        pass

    def full_analysis(self, df: pd.DataFrame) -> dict:
        """完整数据分析流水线"""
        if df is None or len(df) == 0:
            return {'error': '数据为空', 'status': 'failed'}

        results = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'shape': {'rows': int(len(df)), 'cols': int(len(df.columns))},
            'status': 'success',
        }

        # 1. 描述性统计
        results['descriptive'] = self.descriptive_stats(df)

        # 2. 数值列分布特征
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        results['numeric_summary'] = self.numeric_profile(df, numeric_cols) if numeric_cols else {}

        # 3. 异常检测（IQR + Z-Score 双重方法）
        results['anomalies'] = self.detect_anomalies(df, numeric_cols)

        # 4. 相关性矩阵
        results['correlation'] = self.correlation_matrix(df, numeric_cols)

        # 5. 分类列分布
        categorical_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()
        results['categorical_summary'] = self.categorical_profile(df, categorical_cols) if categorical_cols else {}

        # 6. 缺失值分析
        results['missing_analysis'] = self.missing_value_analysis(df)

        # 7. 数据质量评分
        results['quality_score'] = self.data_quality_score(df)

        # 8. 特征建议（基于数据特征的 ML 建议）
        results['ml_suggestions'] = self.generate_ml_suggestions(df, numeric_cols, categorical_cols)

        logger.info(f'[MLEngine] 分析完成: {results["shape"]["rows"]}行 x {results["shape"]["cols"]}列')
        return results

    # ==================== 1. 描述性统计 ====================

    def descriptive_stats(self, df: pd.DataFrame) -> dict:
        """全局描述性统计"""
        total_rows = len(df)
        total_cells = total_rows * len(df.columns)
        null_cells = int(df.isna().sum().sum())
        duplicate_rows = int(df.duplicated().sum())

        memory_mb = round(df.memory_usage(deep=True).sum() / (1024 * 1024), 2)

        return {
            'total_rows': total_rows,
            'total_columns': len(df.columns),
            'numeric_columns': int(len(df.select_dtypes(include=[np.number]).columns)),
            'categorical_columns': int(len(df.select_dtypes(exclude=[np.number]).columns)),
            'null_cells': null_cells,
            'null_ratio': round(null_cells / max(total_cells, 1), 4),
            'duplicate_rows': duplicate_rows,
            'duplicate_ratio': round(duplicate_rows / max(total_rows, 1), 4),
            'memory_mb': memory_mb,
            'density': round(1 - null_cells / max(total_cells, 1), 4),
        }

    # ==================== 2. 数值列深度分析 ====================

    def numeric_profile(self, df: pd.DataFrame, columns: list) -> dict:
        """数值列详细统计分析"""
        profile = {}
        for col in columns:
            series = df[col].dropna()
            if len(series) == 0:
                continue

            vals = series.values
            n = len(vals)
            mean_val = np.mean(vals)
            std_val = np.std(vals)
            min_val = np.min(vals)
            max_val = np.max(vals)
            median_val = np.median(vals)
            q1 = np.percentile(vals, 25)
            q3 = np.percentile(vals, 75)

            # 偏度和峰度（纯 numpy 实现）
            skewness = self._calc_skewness(vals, mean_val, std_val)
            kurtosis = self._calc_kurtosis(vals, mean_val, std_val)

            # 变异系数
            cv = abs(std_val / mean_val * 100) if mean_val != 0 else 0

            profile[col] = {
                'count': int(n),
                'mean': float(round(mean_val, 4)),
                'std': float(round(std_val, 4)),
                'min': float(round(min_val, 4)),
                'max': float(round(max_val, 4)),
                'median': float(round(median_val, 4)),
                'q1': float(round(q1, 4)),
                'q3': float(round(q3, 4)),
                'iqr': float(round(q3 - q1, 4)),
                'range': float(round(max_val - min_val, 4)),
                'skewness': float(round(skewness, 4)),       # 偏度
                'kurtosis': float(round(kurtosis, 4)),         # 峰度
                'cv': float(round(cv, 2)),                     # 变异系数
                'distribution_type': self._classify_distribution(skewness, kurtosis),
                'has_outliers': bool(self._detect_iqr_outliers_count(vals, q1, q3) > 0),
            }

        return profile

    def _calc_skewness(self, vals, mean_val, std_val):
        """计算偏度（三阶标准矩）"""
        if std_val == 0 or len(vals) < 3:
            return 0.0
        n = len(vals)
        m3 = np.mean((vals - mean_val) ** 3)
        return m3 / (std_val ** 3) if std_val != 0 else 0

    def _calc_kurtosis(self, vals, mean_val, std_val):
        """计算峰度（四阶标准矩）- 超额峰度"""
        if std_val == 0 or len(vals) < 4:
            return -3.0  # 正态分布超额峰度为0
        n = len(vals)
        m4 = np.mean((vals - mean_val) ** 4)
        excess = m4 / (std_val ** 4) - 3 if std_val != 0 else -3
        return excess

    def _classify_distribution(self, skewness, kurtosis):
        """根据偏度和峰度分类分布类型"""
        if abs(skewness) <= 0.5 and abs(kurtosis) <= 1.0:
            return '正态分布'
        elif skewness > 1.0:
            return '右偏分布'
        elif skewness < -1.0:
            return '左偏分布'
        elif kurtosis > 3.0:
            return '尖峰分布'
        elif kurtosis < -1.0:
            return '平峰分布'
        else:
            return '近似正态'

    # ==================== 3. 异常检测 ====================

    def detect_anomalies(self, df: pd.DataFrame, numeric_cols: list) -> dict:
        """双重异常检测：IQR + Z-Score"""
        anomaly_records = []
        anomaly_summary = {'total_anomalies': 0, 'anomalous_columns': [], 'by_method': {'iqr': 0, 'zscore': 0}}

        for col in numeric_cols:
            series = df[col].dropna()
            if len(series) < 10:
                continue

            vals = series.values
            q1 = np.percentile(vals, 25)
            q3 = np.percentile(vals, 75)
            iqr = q3 - q1
            mean_val = np.mean(vals)
            std_val = np.std(vals)

            # IQR 方法
            iqr_lower = q1 - 1.5 * iqr
            iqr_upper = q3 + 1.5 * iqr
            iqr_mask = (vals < iqr_lower) | (vals > iqr_upper)
            iqr_count = int(np.sum(iqr_mask))

            # Z-Score 方法 (|z| > 3)
            z_scores = np.abs((vals - mean_val) / std_val) if std_val > 0 else np.zeros_like(vals)
            z_mask = z_scores > 3
            z_count = int(np.sum(z_mask))

            # 合并两种方法的异常索引
            all_anomaly_idx = np.where(iqr_mask | z_mask)[0]

            if iqr_count > 0 or z_count > 0:
                anomaly_records.append({
                    'column': col,
                    'iqr_anomalies': iqr_count,
                    'zscore_anomalies': z_count,
                    'union_anomalies': len(all_anomaly_idx),
                    'iqr_range': [float(round(iqr_lower, 4)), float(round(iqr_upper, 4))],
                    'anomaly_ratio': round(len(all_anomaly_idx) / len(vals), 4),
                    'extreme_values': [
                        float(v) for v in vals[np.argsort(np.abs(z_scores))[-min(5, z_count):]]
                    ] if z_count > 0 else [],
                })
                anomaly_summary['total_anomalies'] += len(all_anomaly_idx)
                anomaly_summary['anomalous_columns'].append(col)
                anomaly_summary['by_method']['iqr'] += iqr_count
                anomaly_summary['by_method']['zscore'] += z_count

        anomaly_summary['affected_columns'] = len(anomaly_summary['anomalous_columns'])
        return {
            'records': anomaly_records[:20],  # 最多返回20个字段的详情
            'summary': anomaly_summary,
        }

    def _detect_iqr_outliers_count(self, vals, q1, q3):
        """快速计算 IQR 异常值数量"""
        iqr = q3 - q1
        lower = q1 - 1.5 * iqr
        upper = q3 + 1.5 * iqr
        return int(np.sum((vals < lower) | (vals > upper)))

    # ==================== 4. 相关性分析 ====================

    def correlation_matrix(self, df: pd.DataFrame, numeric_cols: list) -> dict:
        """Pearson 相关性矩阵 + 高相关对"""
        if len(numeric_cols) < 2:
            return {'matrix': [], 'high_correlations': []}

        corr_df = df[numeric_cols].corr(method='pearson')

        # 序列化为列表格式（供前端渲染）
        matrix_data = []
        for i, row_name in enumerate(corr_df.index):
            row = {}
            for j, col_name in enumerate(corr_df.columns):
                val = corr_df.iloc[i, j]
                row[col_name] = None if pd.isna(val) else round(float(val), 4)
            matrix_data.append({'field': row_name, 'values': row})

        # 高相关对 (|r| > 0.7)
        high_corr_pairs = []
        for i in range(len(corr_df.columns)):
            for j in range(i + 1, len(corr_df.columns)):
                c1, c2 = corr_df.columns[i], corr_df.columns[j]
                r = corr_df.iloc[i, j]
                if not pd.isna(r) and abs(r) > 0.7:
                    high_corr_pairs.append({
                        'var1': c1, 'var2': c2,
                        'correlation': round(float(r), 4),
                        'strength': '强正相关' if r > 0.7 else ('强负相关' if r < -0.7 else ''),
                        'interpretation': self._interpret_correlation(r, c1, c2),
                    })

        high_corr_pairs.sort(key=lambda x: abs(x['correlation']), reverse=True)
        return {
            'matrix': matrix_data,
            'fields': list(corr_df.columns),
            'high_correlations': high_corr_pairs[:15],
        }

    def _interpret_correlation(self, r, var1, var2):
        """解释相关性含义"""
        abs_r = abs(r)
        if abs_r > 0.9:
            return f'{var1} 与 {var2} 存在极强{"正向" if r > 0 else "负向"}关联'
        elif abs_r > 0.7:
            return f'{var1} 对 {var2} 有显著影响'
        elif abs_r > 0.4:
            return f'{var1} 与 {var2} 有中等程度关联'
        return ''

    # ==================== 5. 分类列分析 ====================

    def categorical_profile(self, df: pd.DataFrame, categorical_cols: list) -> dict:
        """分类列频率分析和基数统计"""
        profile = {}
        for col in categorical_cols:
            series = df[col]
            value_counts = series.value_counts(dropna=False)
            unique_count = len(value_counts)

                # Top N 频率值（保持为 Series，不要转 dict）
            top_series = value_counts.head(10)
            top_values_dict = {str(k): int(v) for k, v in top_series.items()}

            # 基数分类
            cardinality_ratio = unique_count / max(len(df), 1)
            if cardinality_ratio > 0.95:
                cardinality_type = '高基近似唯一标识符'
            elif cardinality_ratio > 0.1:
                cardinality_type = '中基数'
            else:
                cardinality_type = '低基数'

            # 熵（离散程度）
            probs = value_counts.values / len(df)
            entropy = -np.sum(probs * np.log2(probs + 1e-10))

            profile[col] = {
                'unique_count': unique_count,
                'cardinality_type': cardinality_type,
                'top_10_values': top_values_dict,
                'entropy': round(float(entropy), 4),
                'most_common': str(top_series.index[0]) if len(top_series) > 0 else '',
                'missing_count': int(series.isna().sum()),
                'fill_rate': round((len(df) - series.isna().sum()) / max(len(df), 1), 4),
            }
        return profile

    # ==================== 6. 缺失值分析 ====================

    def missing_value_analysis(self, df: pd.DataFrame) -> dict:
        """缺失值模式分析"""
        missing_info = []
        total_missing = 0
        for col in df.columns:
            miss_count = int(df[col].isna().sum())
            if miss_count > 0:
                total_missing += miss_count
                miss_ratio = miss_count / len(df)
                
                # 缺失模式判断
                consecutive_max = self._max_consecutive_missing(df[col].isna())
                missing_info.append({
                    'column': col,
                    'missing_count': miss_count,
                    'missing_ratio': round(miss_ratio, 4),
                    'consecutive_max': consecutive_max,
                    'pattern': self._classify_missing_pattern(miss_ratio, consecutive_max),
                    'suggestion': self._suggest_imputation(miss_ratio, df[col].dtype),
                })

        missing_info.sort(key=lambda x: x['missing_count'], reverse=True)
        return {
            'total_missing': total_missing,
            'missing_ratio': round(total_missing / max(len(df) * len(df.columns), 1), 4),
            'affected_columns': len(missing_info),
            'details': missing_info[:20],
        }

    def _max_consecutive_missing(self, is_na_series):
        """最大连续缺失长度"""
        max_len = 0
        current = 0
        for v in is_na_series:
            if v or pd.isna(v):
                current += 1
                max_len = max(max_len, current)
            else:
                current = 0
        return max_len

    def _classify_missing_pattern(self, ratio, consecutive_max):
        """分类缺失模式"""
        if ratio > 0.5:
            return '严重缺失'
        if consecutive_max > 100:
            return '连续块状缺失'
        if ratio > 0.1:
            return '随机散点缺失'
        return '少量缺失'

    def _suggest_imputation(self, ratio, dtype):
        """建议的填充策略"""
        if ratio > 0.5:
            return '建议删除此列或单独建模'
        if ratio > 0.2:
            return '建议用中位数/众数填充并标记为缺失'
        if dtype in (np.dtype('int64'), np.dtype('int32'), np.dtype('float64'), np.dtype('float32')):
            return '可用均值或中位数填充'
        return '可用前向填充或常量填充'

    # ==================== 7. 数据质量评分 ====================

    def data_quality_score(self, df: pd.DataFrame) -> float:
        """综合数据质量评分 (0-100)"""
        score = 100.0
        n_rows = max(len(df), 1)
        n_cols = max(len(df.columns), 1)
        total_cells = n_rows * n_cols

        # 完整性扣分 (每1%缺失扣2分)
        null_ratio = int(df.isna().sum().sum()) / total_cells
        score -= null_ratio * 200

        # 唯一性扣分 (重复行过多)
        dup_ratio = df.duplicated().sum() / n_rows
        score -= dup_ratio * 50

        # 一致性扣分 (数值列异常比例)
        num_cols = df.select_dtypes(include=[np.number])
        if len(num_cols.columns) > 0:
            for col in num_cols.columns:
                s = num_cols[col].dropna()
                if len(s) >= 10:
                    q1, q3 = np.percentile(s, [25, 75])
                    iqr = q3 - q1
                    outliers = ((s < q1 - 3 * iqr) | (s > q3 + 3 * iqr)).sum()
                    outlier_ratio = outliers / len(s)
                    score -= outlier_ratio * 30

        return round(max(0, min(100, score)), 1)

    # ==================== 8. ML 建议生成 ====================

    def generate_ml_suggestions(self, df, numeric_cols, categorical_cols) -> list:
        """根据数据特征给出机器学习建议"""
        suggestions = []

        # 数据规模建议
        n_rows = len(df)
        if n_rows < 500:
            suggestions.append({
                'type': 'warning',
                'title': '样本量不足',
                'detail': f'当前仅{n_rows}条记录，机器学习模型可能欠拟合。建议收集更多数据或使用简单规则模型。',
                'action': '增加数据量',
            })
        elif n_rows > 100000:
            suggestions.append({
                'type': 'info',
                'title': '适合大数据算法',
                'detail': f'数据量{n_rows:,}条，可考虑 PySpark 分布式处理或采样训练。',
                'action': '大数据模式',
            })

        # 特征工程建议
        if len(categorical_cols) > 0 and len(numeric_cols) > 0:
            suggestions.append({
                'type': 'info',
                'title': '混合类型特征',
                'detail': f'包含{len(numeric_cols)}数值列和{len(categorical_cols)}分类列，建议对分类列进行独热编码或标签编码。',
                'action': '特征编码',
            })

        # 目标变量建议
        for col in numeric_cols:
            s = df[col].dropna()
            unique_ratio = s.nunique() / len(s)
            if 0.01 < unique_ratio < 0.1 and s.nunique() <= 50:
                suggestions.append({
                    'type': 'info',
                    'title': f'潜在目标变量: {col}',
                    'detail': f'{col} 有{s.nunique()}个不同值且分布较均匀，可作为回归或分类目标。',
                    'action': '设为目标变量',
                })

        # 降维建议
        if len(numeric_cols) > 20:
            suggestions.append({
                'type': 'info',
                'title': '建议降维',
                'detail': f'有{len(numeric_cols)}个数值列，建议先进行 PCA 或相关性过滤以降低维度。',
                'action': 'PCA降维',
            })

        # 不平衡数据警告
        if len(categorical_cols) > 0:
            for col in categorical_cols[:3]:
                vc = df[col].value_counts(normalize=True)
                if len(vc) > 1 and vc.iloc[0] > 0.9:
                    suggestions.append({
                        'type': 'warning',
                        'title': f'类别不平衡: {col}',
                        'detail': f'{col} 中最大类别占比{vc.iloc[0]:.1%}，可能导致分类偏差。建议过采样或SMOTE处理。',
                        'action': '平衡采样',
                    })
                    break

        return suggestions

    # ==================== 9. 聚类分析（K-Means） ====================

    def kmeans_clustering(self, df: pd.DataFrame, n_clusters: int = 3, max_iter: int = 100):
        """K-Means 聚类分析（纯 NumPy 实现）"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        if len(numeric_cols) < 2:
            return {'error': '需要至少2个数值列进行聚类', 'status': 'skipped'}

        # 提取并标准化数据
        data = df[numeric_cols].dropna().values
        if len(data) < 50:
            return {'error': f'数据量不足 ({len(data)}行)，无法聚类', 'status': 'skipped'}

        # Z-Score 标准化
        means = np.mean(data, axis=0)
        stds = np.std(data, axis=0)
        stds[stds == 0] = 1
        data_norm = (data - means) / stds

        # 采样（ > 10000 行时采样）
        if len(data_norm) > 10000:
            idx = np.random.RandomState(42).choice(len(data_norm), 10000, replace=False)
            data_sample = data_norm[idx]
        else:
            data_sample = data_norm
            idx = np.arange(len(data_norm))

        # K-Means++
        n = len(data_sample)
        k = min(n_clusters, max(2, n // 10))
        k = max(2, k)

        rng = np.random.RandomState(42)
        centroids = [data_sample[rng.randint(n)]]
        for _ in range(k - 1):
            dists = np.min([np.sum((data_sample - c) ** 2, axis=1) for c in centroids], axis=0)
            probs = dists / dists.sum()
            centroids.append(data_sample[rng.choice(n, p=probs)])
        centroids = np.array(centroids)

        # 迭代
        for _ in range(max_iter):
            dists = np.array([np.sum((data_sample - c) ** 2, axis=1) for c in centroids])
            labels = np.argmin(dists, axis=0)
            new_centroids = np.array([data_sample[labels == i].mean(axis=0) if np.sum(labels == i) > 0
                                      else centroids[i] for i in range(k)])
            if np.allclose(centroids, new_centroids, atol=1e-4):
                break
            centroids = new_centroids

        # 统计各簇
        cluster_sizes = [int(np.sum(labels == i)) for i in range(k)]
        cluster_centers = [
            {numeric_cols[j]: float(round(centroids[i][j] * stds[j] + means[j], 4))
             for j in range(min(len(numeric_cols), 5))}
            for i in range(k)
        ]
        silhouette = self._silhouette_score(data_sample, labels)

        # 对原始数据预测标签
        dists_full = np.array([np.sum((data_norm - c) ** 2, axis=1) for c in centroids])
        full_labels = np.argmin(dists_full, axis=0)

        within_ss = sum(np.sum((data_sample[labels == i] - centroids[i]) ** 2)
                        for i in range(k))
        between_ss = sum(np.sum((centroids[i] - data_sample.mean(axis=0)) ** 2) * cluster_sizes[i]
                         for i in range(k))
        total_ss = within_ss + between_ss

        # 按簇大小排序
        ranked = sorted(zip(cluster_sizes, cluster_centers, range(k)), key=lambda x: -x[0])

        return {
            'status': 'success',
            'algorithm': 'K-Means (Elkan style)',
            'n_clusters': k,
            'n_samples': len(data_sample),
            'n_features': len(numeric_cols),
            'cluster_sizes': [int(s) for s, _, _ in ranked],
            'cluster_centers': [c for _, c, _ in ranked],
            'silhouette_score': round(float(silhouette), 4),
            'variance_ratio': round(float(between_ss / total_ss), 4),
            'within_ss': round(float(within_ss), 2),
            'between_ss': round(float(between_ss), 2),
            'features': numeric_cols[:10],
            'interpretation': self._interpret_clusters(ranked, cluster_sizes),
        }

    def _silhouette_score(self, data, labels):
        """轮廓系数（纯 NumPy）"""
        n = len(data)
        k = len(np.unique(labels))
        if k < 2 or n < k + 1:
            return 0.0
        scores = []
        for i in range(min(n, 1000)):
            same_cluster = np.where(labels == labels[i])[0]
            other_clusters = [np.where(labels == j)[0] for j in range(k) if j != labels[i]]

            a = np.mean([np.sqrt(np.sum((data[i] - data[j]) ** 2))
                         for j in same_cluster if j != i]) if len(same_cluster) > 1 else 0

            b_vals = []
            for oc in other_clusters:
                if len(oc) > 0:
                    b_vals.append(np.mean([np.sqrt(np.sum((data[i] - data[j]) ** 2))
                                           for j in oc]))
            b = min(b_vals) if b_vals else 0

            if max(a, b) > 0:
                scores.append((b - a) / max(a, b))
        return np.mean(scores) if scores else 0.0

    def _interpret_clusters(self, ranked, cluster_sizes):
        """解释聚类结果"""
        total = max(sum(cluster_sizes), 1)
        parts = []
        for i, (size, center, _) in enumerate(ranked[:3]):
            ratio = size / total * 100
            parts.append(f'簇{i + 1}: {ratio:.0f}% ({size}条)')
        return f'数据分为{len(ranked)}个簇。{", ".join(parts)}'

    # ==================== 10. 分类分析（KNN） ====================

    def knn_classification(self, df: pd.DataFrame, target_col: str = None, n_neighbors: int = 5):
        """KNN 分类分析（纯 NumPy 实现）"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        categorical_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()

        # 自动选择目标列
        if target_col is None:
            for col in categorical_cols:
                unique_vals = df[col].nunique()
                if 2 <= unique_vals <= 10:
                    target_col = col
                    break
        if target_col is None:
            for col in numeric_cols:
                unique_vals = df[col].nunique()
                if 2 <= unique_vals <= 10:
                    target_col = col
                    break
        if target_col is None:
            return {'error': '未找到适合分类的目标列', 'status': 'skipped'}

        # 准备特征和目标
        remaining_cols = [c for c in numeric_cols if c != target_col]
        if len(remaining_cols) < 2:
            return {'error': '需要至少2个特征列', 'status': 'skipped'}

        data = df[[target_col] + remaining_cols].dropna()
        if len(data) < 50:
            return {'error': f'数据量不足 ({len(data)}行)', 'status': 'skipped'}

        # 对目标列进行标签编码（支持字符串分类）
        y_raw = data[target_col].values
        try:
            y = y_raw.astype(int)
            label_map = None
        except (ValueError, TypeError):
            unique_labels = sorted(np.unique(y_raw))
            label_map = {label: idx for idx, label in enumerate(unique_labels)}
            y = np.array([label_map[v] for v in y_raw], dtype=int)

        X = data[remaining_cols].values.astype(float)

        # 标准化
        X_mean = np.mean(X, axis=0)
        X_std = np.std(X, axis=0)
        X_std[X_std == 0] = 1
        X_norm = (X - X_mean) / X_std

        # 训练/测试分割
        rng = np.random.RandomState(42)
        n = len(X_norm)
        indices = rng.permutation(n)
        split = int(n * 0.8)
        train_idx, test_idx = indices[:split], indices[split:]
        X_train, X_test = X_norm[train_idx], X_norm[test_idx]
        y_train, y_test = y[train_idx], y[test_idx]

        # KNN 预测（采样，避免太大）
        max_test = min(500, len(X_test))
        max_train = min(2000, len(X_train))
        test_idx_small = rng.choice(len(X_test), max_test, replace=False)
        train_idx_small = rng.choice(len(X_train), max_train, replace=False)
        X_test_small = X_test[test_idx_small]
        X_train_small = X_train[train_idx_small]
        y_train_small = y_train[train_idx_small]
        y_test_small = y_test[test_idx_small]

        k = min(n_neighbors, max(1, max_train // 10))
        predictions = []
        for x in X_test_small:
            dists = np.sqrt(np.sum((X_train_small - x) ** 2, axis=1))
            nearest = np.argsort(dists)[:k]
            nearest_labels = y_train_small[nearest]
            votes = np.bincount(nearest_labels)
            predictions.append(np.argmax(votes))

        predictions = np.array(predictions)
        accuracy = float(np.mean(predictions == y_test_small))

        # 混淆矩阵
        classes = sorted(np.unique(y))
        cm = np.zeros((len(classes), len(classes)), dtype=int)
        for true, pred in zip(y_test_small, predictions):
            if true in classes and pred in classes:
                cm[int(np.where(classes == true)[0][0]), int(np.where(classes == pred)[0][0])] += 1

        # 若做过标签编码，返回原始标签名
        if label_map:
            inv_map = {v: k for k, v in label_map.items()}
            class_labels = [str(inv_map.get(c, c)) for c in classes]
        else:
            class_labels = [str(c) for c in classes]

        return {
            'status': 'success',
            'algorithm': f'KNN (k={k})',
            'target_column': target_col,
            'n_classes': int(len(classes)),
            'classes': class_labels,
            'n_features': len(remaining_cols),
            'train_size': int(len(y_train)),
            'test_size': int(len(y_test)),
            'accuracy': round(accuracy, 4),
            'accuracy_label': f'{accuracy * 100:.1f}%',
            'confusion_matrix': cm.tolist(),
            'confusion_labels': class_labels,
            'recommended_uses': '用于预测 ' if accuracy > 0.6 else '低于预期',
        }

    # ==================== 11. 回归分析（线性回归） ====================

    def linear_regression(self, df: pd.DataFrame, target_col: str = None):
        """线性回归分析（纯 NumPy 实现，Normal Equation）"""
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()

        # 自动选择目标（找非二值、连续值较多的列）
        if target_col is None:
            candidates = []
            for col in numeric_cols:
                s = df[col].dropna()
                if s.nunique() > 20:
                    candidates.append((s.nunique(), col))
            if not candidates:
                for col in numeric_cols:
                    s = df[col].dropna()
                    if s.nunique() > 5:
                        candidates.append((s.nunique(), col))
            if candidates:
                candidates.sort(key=lambda x: -x[0])
                target_col = candidates[0][1]

        if target_col is None:
            return {'error': '未找到适合回归的目标列', 'status': 'skipped'}

        remaining_cols = [c for c in numeric_cols if c != target_col]
        if len(remaining_cols) < 2:
            return {'error': '需要至少2个特征列', 'status': 'skipped'}

        data = df[[target_col] + remaining_cols].dropna()
        if len(data) < 30:
            return {'error': f'数据量不足 ({len(data)}行)', 'status': 'skipped'}

        y = data[target_col].values.astype(float)
        X = data[remaining_cols].values.astype(float)

        # 添加偏置项 + 标准化
        X_mean = np.mean(X, axis=0)
        X_std = np.std(X, axis=0)
        X_std[X_std == 0] = 1
        X_norm = (X - X_mean) / X_std
        X_norm = np.c_[np.ones(len(X_norm)), X_norm]  # 添加偏置

        y_mean = np.mean(y)
        y_std = np.std(y)
        y_norm = (y - y_mean) / y_std if y_std > 0 else y

        # Normal Equation: theta = (X^T X)^{-1} X^T y
        n = min(len(X_norm), 5000)
        rng = np.random.RandomState(42)
        idx = rng.choice(len(X_norm), n, replace=False) if len(X_norm) > n else np.arange(len(X_norm))
        X_sample, y_sample = X_norm[idx], y_norm[idx]

        XtX = X_sample.T @ X_sample
        ridge = np.eye(XtX.shape[0]) * 0.1  # Ridge 正则化
        theta = np.linalg.solve(XtX + ridge, X_sample.T @ y_sample)

        # 预测
        y_pred = X_norm @ theta
        residuals = y_norm - y_pred

        # 评估指标
        ss_res = np.sum(residuals ** 2)
        ss_tot = np.sum((y_norm - np.mean(y_norm)) ** 2)
        r2 = 1 - ss_res / max(ss_tot, 1e-10)
        rmse = float(np.sqrt(np.mean(residuals ** 2)))
        mae = float(np.mean(np.abs(residuals)))
        n_obs = len(y_norm)

        # 调整 R²
        p = len(theta) - 1
        adj_r2 = 1 - (1 - r2) * (n_obs - 1) / max(n_obs - p - 1, 1)

        # 特征重要性
        feature_importance = []
        for i, col in enumerate(remaining_cols):
            importance = abs(theta[i + 1])
            feature_importance.append({
                'feature': col,
                'coefficient': round(float(theta[i + 1]), 4),
                'importance': round(float(importance / max(np.max(np.abs(theta[1:])), 1e-10)), 4),
            })
        feature_importance.sort(key=lambda x: -x['importance'])

        return {
            'status': 'success',
            'algorithm': '线性回归 (Ridge, Normal Equation)',
            'target_column': target_col,
            'n_features': len(remaining_cols),
            'n_samples': int(len(y_norm)),
            'r2_score': round(float(max(0, r2)), 4),
            'adj_r2_score': round(float(max(0, adj_r2)), 4),
            'rmse': rmse,
            'mae': mae,
            'bias': round(float(theta[0]), 4),
            'feature_importance': feature_importance[:15],
            'interpretation': f'R²={max(0, r2):.3f}，模型{(r2 > 0.6 and "较好解释了目标变量") or (r2 > 0.3 and "部分解释了目标变量") or "对目标变量的解释力较弱"}',
        }

    # ==================== 集成分析 ====================

    def full_advanced_analysis(self, df: pd.DataFrame) -> dict:
        """高级 ML 分析：包含基础分析 + 聚类 + 分类 + 回归"""
        base = self.full_analysis(df)

        results = {
            'clustering': self.kmeans_clustering(df),
            'classification': self.knn_classification(df),
            'regression': self.linear_regression(df),
        }

        base['ml_algorithms'] = results
        base['ml_ready'] = any(r.get('status') == 'success' for r in results.values())
        return base
