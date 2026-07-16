"""
import 应用单元测试
================
覆盖核心服务：ML引擎、数据质量、领域分类、交叉分析
运行方式：docker exec ecommerce-backend python manage.py test apps.import
"""

import os
import unittest
import tempfile
import numpy as np
import pandas as pd

from ..services.ml_engine import MLEngine
from ..services.data_quality import DataQualityReporter
from ..services.domain_classifier import DomainClassifier
from ..services.cross_analysis import CrossAnalyzer


class TestMLEngine(unittest.TestCase):
    """ML 引擎测试"""

    def setUp(self):
        self.engine = MLEngine()
        np.random.seed(42)
        self.df = pd.DataFrame({
            'user_id': range(100),
            'age': np.random.randint(18, 60, 100),
            'income': np.random.normal(5000, 1200, 100),
            'score': np.random.normal(80, 10, 100),
            'category': np.random.choice(['A', 'B', 'C'], 100),
        })
        # 注入少量缺失值和异常值
        self.df.loc[0, 'age'] = np.nan
        self.df.loc[1, 'income'] = 50000

    def test_full_analysis_shape(self):
        result = self.engine.full_analysis(self.df)
        self.assertEqual(result['status'], 'success')
        self.assertEqual(result['shape']['rows'], 100)
        self.assertEqual(result['shape']['cols'], 5)

    def test_descriptive_stats(self):
        stats = self.engine.descriptive_stats(self.df)
        self.assertEqual(stats['total_rows'], 100)
        self.assertEqual(stats['total_columns'], 5)
        self.assertGreaterEqual(stats['null_cells'], 1)
        self.assertIn('memory_mb', stats)

    def test_numeric_profile(self):
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        profile = self.engine.numeric_profile(self.df, numeric_cols)
        self.assertIn('age', profile)
        self.assertIn('income', profile)
        self.assertTrue(profile['income']['has_outliers'])

    def test_detect_anomalies(self):
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        anomalies = self.engine.detect_anomalies(self.df, numeric_cols)
        self.assertIn('summary', anomalies)
        self.assertGreaterEqual(anomalies['summary']['total_anomalies'], 1)

    def test_correlation_matrix(self):
        numeric_cols = self.df.select_dtypes(include=[np.number]).columns.tolist()
        corr = self.engine.correlation_matrix(self.df, numeric_cols)
        self.assertIn('matrix', corr)
        self.assertEqual(len(corr['matrix']), len(numeric_cols))

    def test_missing_value_analysis(self):
        missing = self.engine.missing_value_analysis(self.df)
        self.assertIn('total_missing', missing)
        self.assertGreaterEqual(missing['total_missing'], 1)

    def test_quality_score(self):
        score = self.engine.data_quality_score(self.df)
        self.assertGreaterEqual(score, 0)
        self.assertLessEqual(score, 100)

    def test_full_advanced_analysis(self):
        result = self.engine.full_advanced_analysis(self.df)
        self.assertEqual(result['status'], 'success')
        # 高级算法结果在 ml_algorithms 下
        self.assertIn('ml_algorithms', result)
        self.assertIn('clustering', result['ml_algorithms'])
        self.assertIn('classification', result['ml_algorithms'])
        self.assertIn('regression', result['ml_algorithms'])


class TestDataQualityReporter(unittest.TestCase):
    """数据质量评估测试"""

    def test_quick_assess_clean_data(self):
        df = pd.DataFrame({'a': [1, 2, 3, 4, 5], 'b': ['x', 'y', 'z', 'x', 'y']})
        reporter = DataQualityReporter()
        result = reporter.quick_assess(df)
        self.assertGreaterEqual(result['score'], 90)
        self.assertEqual(result['null_ratio'], 0)

    def test_quick_assess_with_issues(self):
        df = pd.DataFrame({
            'a': [1, 2, np.nan, np.nan, 5, 1, 1],
            'b': ['x', 'y', 'z', 'x', 'y', 'z', 'x'],
        })
        reporter = DataQualityReporter()
        result = reporter.quick_assess(df)
        self.assertGreater(result['null_ratio'], 0)
        self.assertTrue(len(result['issues']) > 0)

    def test_full_report(self):
        df = pd.DataFrame({'a': [1, 2, 3], 'b': ['x', 'y', 'z']})
        reporter = DataQualityReporter()
        report = reporter.full_report(df, 'test')
        self.assertEqual(report['dataset'], 'test')
        self.assertIn('column_statistics', report)


class TestDomainClassifier(unittest.TestCase):
    """领域分类器测试"""

    def test_ecommerce_classification(self):
        df = pd.DataFrame({
            'user_id': [1, 2],
            'item_id': [101, 102],
            'price': [99.0, 199.0],
            'behavior_type': ['buy', 'cart'],
        })
        classifier = DomainClassifier()
        result = classifier.classify(df, 'orders.csv')
        self.assertEqual(result['detected_domain'], 'ecommerce')

    def test_weather_classification(self):
        df = pd.DataFrame({
            'temperature': [20, 25],
            'humidity': [60, 70],
            'aqi': [50, 80],
        })
        classifier = DomainClassifier()
        result = classifier.classify(df, 'weather.csv')
        self.assertEqual(result['detected_domain'], 'weather')

    def test_finance_classification(self):
        df = pd.DataFrame({
            'open': [100, 101],
            'close': [101, 102],
            'high': [102, 103],
            'low': [99, 100],
            'volume': [1000, 2000],
        })
        classifier = DomainClassifier()
        result = classifier.classify(df, 'stock.csv')
        self.assertEqual(result['detected_domain'], 'finance')


class TestCrossAnalyzer(unittest.TestCase):
    """交叉分析器测试"""

    def setUp(self):
        self.analyzer = CrossAnalyzer()
        self.orders = pd.DataFrame({
            'order_id': range(1, 11),
            'user_id': range(101, 111),
            'amount': np.random.normal(200, 50, 10).round(2),
        })
        self.users = pd.DataFrame({
            'user_id': range(105, 115),
            'age': np.random.randint(18, 60, 10),
            'city': np.random.choice(['bj', 'sh', 'gz'], 10),
        })

    def test_insufficient_datasets(self):
        result = self.analyzer.analyze({'a': self.orders})
        self.assertEqual(result['status'], 'failed')

    def test_common_columns(self):
        result = self.analyzer.analyze({
            'orders': self.orders,
            'users': self.users,
        })
        self.assertEqual(result['status'], 'success')
        self.assertIn('user_id', result['common_columns'])
        self.assertIn('user_id', result['candidate_keys'])

    def test_join_suggestion(self):
        result = self.analyzer.analyze({
            'orders': self.orders,
            'users': self.users,
        })
        self.assertTrue(len(result['join_suggestions']) > 0)
        suggestion = result['join_suggestions'][0]
        self.assertEqual(suggestion['recommended_key'], 'user_id')

    def test_row_overlap(self):
        result = self.analyzer.analyze({
            'orders': self.orders,
            'users': self.users,
        })
        overlap = result['row_overlap_estimate'][0]
        self.assertIn('estimated_overlap_ratio', overlap)
        # user_id 105-110 重叠
        self.assertGreater(overlap['estimated_overlap_ratio'], 0)


class TestCrossAnalyzerFromPaths(unittest.TestCase):
    """基于文件路径的交叉分析测试"""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.path_a = os.path.join(self.tmpdir, 'a.csv')
        self.path_b = os.path.join(self.tmpdir, 'b.csv')
        pd.DataFrame({'id': [1, 2, 3], 'v': [10, 20, 30]}).to_csv(self.path_a, index=False)
        pd.DataFrame({'id': [2, 3, 4], 'v': [200, 300, 400]}).to_csv(self.path_b, index=False)

    def tearDown(self):
        for p in [self.path_a, self.path_b]:
            if os.path.exists(p):
                os.remove(p)
        os.rmdir(self.tmpdir)

    def test_analyze_from_paths(self):
        from ..services.cross_analysis import analyze_datasets_from_paths
        result = analyze_datasets_from_paths({'a': self.path_a, 'b': self.path_b})
        self.assertEqual(result['status'], 'success')
        self.assertIn('id', result['common_columns'])


if __name__ == '__main__':
    unittest.main()
