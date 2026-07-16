"""
数据集交叉关联分析服务
========================
支持多数据集之间的自动关联发现：
- 同名列 / 潜在关联键识别
- 数值列跨数据集相关性
- 列集合相似度（Jaccard）
- 行级样本重叠率估算
- 智能 join 建议
"""

import logging
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class CrossAnalyzer:
    """多数据集交叉分析器"""

    def __init__(self):
        pass

    def analyze(self, datasets: dict) -> dict:
        """
        对多个数据集进行交叉关联分析

        Args:
            datasets: dict[str, pd.DataFrame]，键为数据集名称/ID

        Returns:
            dict: 关联分析报告
        """
        if not datasets or len(datasets) < 2:
            return {'error': '至少需要两个数据集进行交叉分析', 'status': 'failed'}

        results = {
            'status': 'success',
            'dataset_count': len(datasets),
            'datasets': {},
            'common_columns': [],
            'candidate_keys': [],
            'numeric_correlations': [],
            'column_similarity': [],
            'row_overlap_estimate': [],
            'join_suggestions': [],
        }

        # 1. 基础元信息
        for name, df in datasets.items():
            numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
            text_cols = df.select_dtypes(exclude=[np.number]).columns.tolist()
            results['datasets'][name] = {
                'rows': int(len(df)),
                'columns': int(len(df.columns)),
                'column_names': list(df.columns),
                'numeric_columns': numeric_cols,
                'text_columns': text_cols,
            }

        names = list(datasets.keys())

        # 2. 同名列 / 候选关联键
        column_sets = {n: set(datasets[n].columns) for n in names}
        common_cols = set.intersection(*column_sets.values()) if len(names) > 1 else set()
        results['common_columns'] = sorted(list(common_cols))

        for col in common_cols:
            key_info = {'column': col, 'datasets': names, 'uniqueness': {}}
            is_candidate = True
            for n in names:
                unique_ratio = datasets[n][col].nunique() / max(len(datasets[n]), 1)
                key_info['uniqueness'][n] = round(float(unique_ratio), 4)
                if unique_ratio < 0.5 or datasets[n][col].isna().sum() / max(len(datasets[n]), 1) > 0.1:
                    is_candidate = False
            key_info['is_candidate_key'] = bool(is_candidate)
            if is_candidate:
                results['candidate_keys'].append(col)

        # 3. 两两数据集分析
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                a, b = names[i], names[j]
                pair_result = self._pair_analysis(datasets[a], datasets[b], a, b)
                results['column_similarity'].append(pair_result['column_similarity'])
                results['numeric_correlations'].extend(pair_result['numeric_correlations'])
                results['row_overlap_estimate'].append(pair_result['row_overlap'])
                if pair_result['join_suggestion']:
                    results['join_suggestions'].append(pair_result['join_suggestion'])

        # 4. 综合结论
        results['summary'] = self._generate_summary(results)
        return results

    def _pair_analysis(self, df_a: pd.DataFrame, df_b: pd.DataFrame, name_a: str, name_b: str) -> dict:
        """两个数据集之间的详细分析"""
        cols_a = set(df_a.columns)
        cols_b = set(df_b.columns)

        union = cols_a | cols_b
        intersection = cols_a & cols_b
        jaccard = len(intersection) / max(len(union), 1)

        column_similarity = {
            'pair': [name_a, name_b],
            'common_columns': sorted(list(intersection)),
            'union_columns': sorted(list(union)),
            'jaccard_similarity': round(float(jaccard), 4),
        }

        # 数值列跨数据集相关性（同名列）
        numeric_correlations = []
        numeric_a = df_a.select_dtypes(include=[np.number]).columns
        numeric_b = df_b.select_dtypes(include=[np.number]).columns
        common_numeric = set(numeric_a) & set(numeric_b)

        # 优先使用候选关联键作为 join 键计算相关性
        candidate_join_keys = [
            col for col in intersection
            if df_a[col].nunique() / max(len(df_a), 1) > 0.5
            and df_b[col].nunique() / max(len(df_b), 1) > 0.5
        ]

        join_key = candidate_join_keys[0] if candidate_join_keys else None
        for col in common_numeric:
            # join 键本身不计算相关性
            if col == join_key:
                continue
            if join_key:
                merged = pd.merge(
                    df_a[[join_key, col]].dropna(),
                    df_b[[join_key, col]].dropna(),
                    on=join_key,
                    how='inner',
                    suffixes=('_a', '_b')
                )
            else:
                # 无合适 join 键时回退到索引对齐
                merged = pd.merge(
                    df_a[[col]].dropna(),
                    df_b[[col]].dropna(),
                    left_index=True,
                    right_index=True,
                    how='inner',
                    suffixes=('_a', '_b')
                )
            if len(merged) < 5:
                continue
            corr = merged.iloc[:, -2].corr(merged.iloc[:, -1])
            if pd.isna(corr):
                continue
            numeric_correlations.append({
                'pair': [name_a, name_b],
                'column': col,
                'join_key': join_key,
                'pearson': round(float(corr), 4),
                'sample_size': int(len(merged)),
                'relationship': '强正相关' if corr > 0.7 else ('强负相关' if corr < -0.7 else '弱相关'),
            })

        # 行级重叠估算（基于所有共同列的哈希签名）
        row_overlap = self._estimate_row_overlap(df_a, df_b, name_a, name_b, intersection)

        # join 建议
        join_suggestion = None
        candidate_keys = [col for col in intersection
                          if df_a[col].nunique() / max(len(df_a), 1) > 0.5
                          and df_b[col].nunique() / max(len(df_b), 1) > 0.5]
        if candidate_keys:
            best_key = max(candidate_keys,
                           key=lambda c: min(df_a[c].nunique(), df_b[c].nunique()))
            join_suggestion = {
                'left': name_a,
                'right': name_b,
                'recommended_key': best_key,
                'join_type': 'inner' if row_overlap.get('estimated_overlap_ratio', 0) > 0.3 else 'left',
                'reason': f'"{best_key}" 在两个数据集中均有较高的唯一值比例，适合作为主键关联',
            }

        return {
            'column_similarity': column_similarity,
            'numeric_correlations': numeric_correlations,
            'row_overlap': row_overlap,
            'join_suggestion': join_suggestion,
        }

    def _estimate_row_overlap(self, df_a, df_b, name_a, name_b, common_cols):
        """估算两数据集行级重叠率"""
        if not common_cols:
            return {
                'pair': [name_a, name_b],
                'estimated_overlap_ratio': 0.0,
                'method': 'no_common_columns',
            }

        try:
            # 选取前 5 个共同列生成行签名
            cols = sorted(list(common_cols))[:5]
            sig_a = df_a[cols].dropna().apply(lambda row: hash(tuple(row.astype(str))), axis=1)
            sig_b = df_b[cols].dropna().apply(lambda row: hash(tuple(row.astype(str))), axis=1)
            common = len(set(sig_a) & set(sig_b))
            ratio = common / max(min(len(sig_a), len(sig_b)), 1)
            return {
                'pair': [name_a, name_b],
                'estimated_overlap_count': int(common),
                'estimated_overlap_ratio': round(float(ratio), 4),
                'method': 'row_signature_hash',
                'sample_columns': cols,
            }
        except Exception as e:
            logger.warning(f'行重叠估算失败: {e}')
            return {
                'pair': [name_a, name_b],
                'estimated_overlap_ratio': 0.0,
                'method': 'failed',
            }

    def _generate_summary(self, results: dict) -> dict:
        """生成可读的综合结论"""
        summary_points = []
        pair_count = len(results.get('column_similarity', []))
        summary_points.append(f'分析了 {results["dataset_count"]} 个数据集，生成 {pair_count} 对两两对比')

        if results.get('common_columns'):
            summary_points.append(f'发现 {len(results["common_columns"])} 个全局共同列: {results["common_columns"]}')
        if results.get('candidate_keys'):
            summary_points.append(f'推荐关联键: {results["candidate_keys"]}')
        if results.get('join_suggestions'):
            summary_points.append(f'生成 {len(results["join_suggestions"])} 条 join 建议')
        if results.get('numeric_correlations'):
            strong = [c for c in results['numeric_correlations'] if abs(c['pearson']) > 0.7]
            summary_points.append(f'发现 {len(strong)} 条强跨数据集数值相关性')

        return {
            'points': summary_points,
            'recommendation': '建议优先使用推荐关联键进行数据集合并，并关注强相关性列以发现跨数据集规律',
        }


def analyze_datasets_from_paths(paths: dict) -> dict:
    """
    根据文件路径加载并交叉分析数据集

    Args:
        paths: dict[str, str]，键为数据集名称，值为文件路径

    Returns:
        dict: CrossAnalyzer.analyze 的结果
    """
    datasets = {}
    for name, path in paths.items():
        try:
            if path.endswith('.csv') or path.endswith('.txt') or path.endswith('.tsv'):
                df = pd.read_csv(path)
            elif path.endswith('.xlsx') or path.endswith('.xls'):
                df = pd.read_excel(path)
            elif path.endswith('.json'):
                df = pd.read_json(path, lines=True)
            else:
                df = pd.read_csv(path)
            datasets[name] = df
        except Exception as e:
            logger.error(f'加载数据集失败 {name} ({path}): {e}')
            return {'error': f'加载数据集 {name} 失败: {str(e)}', 'status': 'failed'}

    analyzer = CrossAnalyzer()
    return analyzer.analyze(datasets)
