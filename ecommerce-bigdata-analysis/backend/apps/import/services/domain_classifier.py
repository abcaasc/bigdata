"""数据领域自动识别引擎"""

import re
import logging

logger = logging.getLogger(__name__)


class DomainClassifier:
    """
    基于多维度加权评分自动识别数据领域

    策略：
    1. 列名关键词匹配（权重 40%）
    2. 数据值特征分析（权重 30%）
    3. 文件名/元信息（权重 10%）
    4. 数据分布模式（权重 20%）
    """

    DOMAIN_RULES = {
        'ecommerce': {
            'keywords': [
                '商品', '订单', '价格', '购买', '用户', '浏览', '点击',
                '加购', '收藏', 'category', 'product', 'price', 'order',
                'gmv', 'sku', '销量', '评价', '店铺', 'spu',
                'behavior', 'pv', 'cart', 'buy', 'fav',
            ],
            'value_patterns': ['behavior_type', 'price', 'user_id', 'item_id'],
            'visualization': 'funnel, sankey, heatmap, treemap',
        },
        'weather': {
            'keywords': [
                '温度', '湿度', '降水', '风速', '气压', '空气质量',
                'aqi', 'pm2.5', '天气', 'temperature', 'humidity',
                'rainfall', 'wind', '紫外线', '能见度', '气温',
            ],
            'value_patterns': ['temp', 'humidity', 'aqi', 'pm'],
            'visualization': 'line, heatmap, gauge, radar, scatter',
        },
        'finance': {
            'keywords': [
                '股票', '基金', '收益率', '涨跌幅', '成交量', '市值',
                'k线', '均线', 'macd', 'rsi', 'stock', 'bond',
                '利率', '汇率', '通胀', 'gdp', 'open', 'close',
                'high', 'low', 'volume', '涨跌',
            ],
            'value_patterns': ['open', 'high', 'low', 'close', 'volume'],
            'visualization': 'candlestick, area, boxplot, correlation_matrix',
        },
        'education': {
            'keywords': [
                '成绩', '分数', '课程', '学生', '班级', '及格率',
                '出勤', '考试', '学分', 'gpa', 'score', 'grade',
                '教师', '排名', '学科', '知识点',
            ],
            'value_patterns': ['score', 'grade', 'gpa'],
            'visualization': 'bar, radar, boxplot, heatmap, parallel',
        },
        'medical': {
            'keywords': [
                '血压', '心率', '体温', '血糖', '病历', '诊断',
                '药品', '处方', '检查', 'bmi', '白细胞', '红细胞',
                '血红蛋白', '血脂', '心电图',
            ],
            'value_patterns': ['blood', 'heart', 'bmi', 'pressure'],
            'visualization': 'line, scatter, heatmap, survival_curve',
        },
    }

    def classify(self, df, filename=''):
        """
        对数据框进行领域分类

        Args:
            df: pandas DataFrame
            filename: 原始文件名

        Returns:
            dict: 分类结果
        """
        scores = {}
        columns = [c.lower() for c in df.columns]
        col_str = ' '.join(columns)
        col_set = set(columns)

        # 权重1: 列名关键词匹配 (40%)
        for domain, rules in self.DOMAIN_RULES.items():
            keyword_score = 0
            for kw in rules['keywords']:
                kw_lower = kw.lower()
                if kw_lower in col_str:
                    keyword_score += 1
            # 归一化
            scores[domain] = keyword_score / max(len(rules['keywords']), 1) * 40

        # 权重2: 数据值特征 (30%)
        sample_values = {}
        for col in df.columns[:10]:
            try:
                sample_values[col.lower()] = str(df[col].dropna().head(5).tolist()).lower()
            except Exception:
                pass

        sv_str = ' '.join(sample_values.values())
        for domain, rules in self.DOMAIN_RULES.items():
            pattern_score = 0
            for pat in rules['value_patterns']:
                if pat.lower() in sv_str or pat.lower() in col_str:
                    pattern_score += 1
            scores[domain] += pattern_score / max(len(rules['value_patterns']), 1) * 30

        # 权重3: 文件名元信息 (10%)
        fn_lower = filename.lower()
        for domain, rules in self.DOMAIN_RULES.items():
            fn_score = 0
            for kw in rules['keywords'][:5]:
                if kw.lower() in fn_lower:
                    fn_score += 1
            scores[domain] += fn_score / 5 * 10

        # 权重4: 数据分布模式 (20%) - 简化版
        numeric_cols = df.select_dtypes(include=['int64', 'float64']).columns
        if len(numeric_cols) > 2:
            for domain in scores:
                scores[domain] += 20 / len(self.DOMAIN_RULES)

        # 排序
        ranked = sorted(scores.items(), key=lambda x: x[1], reverse=True)

        detected = ranked[0][0] if ranked else 'general'
        confidence = round(ranked[0][1] / 100, 2) if ranked else 0

        alternatives = []
        for domain, score in ranked[1:3]:
            alt_conf = round(score / 100, 2)
            if alt_conf > 0.1:
                alternatives.append({'domain': domain, 'confidence': alt_conf})

        matched_signals = {
            'column_keywords': [c for c in columns if any(
                kw in c for kw in self.DOMAIN_RULES.get(detected, {}).get('keywords', [])
            )][:10],
            'filename_hints': filename,
        }

        return {
            'detected_domain': detected,
            'confidence': confidence,
            'alternative_domains': alternatives,
            'matched_signals': matched_signals,
            'recommended_visualizations': self.DOMAIN_RULES.get(detected, {}).get(
                'visualization', 'bar, line, pie'
            ),
        }
