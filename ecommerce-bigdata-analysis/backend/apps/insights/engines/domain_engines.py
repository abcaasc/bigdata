"""电商数据分析引擎"""
from .base_engine import BaseAnalysisEngine


class EcommerceAnalysisEngine(BaseAnalysisEngine):
    """电商数据分析引擎"""

    ANALYSIS_DIMENSIONS = [
        {
            'name': '销售概览分析',
            'metrics': ['总GMV', '订单量', '客单价', '件单价'],
        },
        {
            'name': '用户行为深度分析',
            'metrics': ['DAU/MAU', '留存率', '行为转化率', '活跃时段'],
        },
        {
            'name': '商品热度与库存建议',
            'metrics': ['热度排名', '动销率', '库存周转'],
        },
        {
            'name': '转化漏斗诊断',
            'metrics': ['各阶段转化率', '流失节点'],
        },
    ]

    def analyze(self, dataset, data_summary):
        """执行电商分析"""
        df = data_summary.get('dataframe')
        findings = []
        recommendations = []

        # 检测是否有价格字段
        if df is not None:
            price_cols = [c for c in df.columns if 'price' in c.lower() or '价格' in c]
            if price_cols:
                findings.append({
                    'title': '价格分布分析',
                    'description': f'发现 {len(price_cols)} 个价格相关字段',
                    'severity': 'info',
                })

            # 检测用户行为字段
            behavior_cols = [c for c in df.columns if any(
                kw in c.lower() for kw in ['behavior', 'type', 'action', '行为']
            )]
            if behavior_cols:
                findings.append({
                    'title': '用户行为数据可用',
                    'description': f'检测到 {len(behavior_cols)} 个行为相关字段，可进行用户行为分析',
                    'severity': 'success',
                })
                recommendations.append({
                    'priority': 'high',
                    'action': '建议分析浏览→点击→加购→购买的转化漏斗',
                    'reason': '用户行为路径完整，可识别最大流失环节',
                })
            else:
                recommendations.append({
                    'priority': 'medium',
                    'action': '缺少行为类型字段，建议补充以进行转化漏斗分析',
                    'reason': '转化漏斗是电商核心分析维度',
                })

        # 通用电商建议
        findings.append({
            'title': '数据可用于电商分析',
            'description': f'数据集 "{dataset.name}" 包含 {dataset.row_count} 行数据，可进行多维度的电商分析',
            'severity': 'info',
        })
        recommendations.append({
            'priority': 'high',
            'action': '创建数据大屏，实时监控核心电商指标',
            'reason': '数据大屏可直观展示GMV、订单量、用户数等核心指标变化趋势',
        })
        recommendations.append({
            'priority': 'medium',
            'action': '进行商品热度排行分析，识别畅销品和滞销品',
            'reason': '帮助优化库存管理和营销资源分配',
        })

        return findings, recommendations


class WeatherAnalysisEngine(BaseAnalysisEngine):
    """气候数据分析引擎"""

    def analyze(self, dataset, data_summary):
        findings = []
        recommendations = []

        findings.append({
            'title': '气候数据可分析',
            'description': f'数据集 "{dataset.name}" 可进行气温趋势、降水量、空气质量等多维度气候分析',
            'severity': 'info',
        })
        recommendations.append({
            'priority': 'high',
            'action': '生成气温趋势可视化，展示温度变化规律',
            'reason': '温度趋势是气候分析的核心指标',
        })
        recommendations.append({
            'priority': 'medium',
            'action': '检测极端天气事件并标注',
            'reason': '异常天气识别有助于灾害预警',
        })

        return findings, recommendations


class FinanceAnalysisEngine(BaseAnalysisEngine):
    """金融数据分析引擎"""

    def analyze(self, dataset, data_summary):
        findings = []
        recommendations = []

        findings.append({
            'title': '金融数据可分析',
            'description': f'数据集 "{dataset.name}" 可进行行情分析、风险评估、相关性分析',
            'severity': 'info',
        })
        recommendations.append({
            'priority': 'high',
            'action': '绘制K线图和成交量柱状图展示价格走势',
            'reason': 'K线图是金融分析的标准可视化方式',
        })
        recommendations.append({
            'priority': 'medium',
            'action': '计算收益率分布和风险指标（波动率、最大回撤）',
            'reason': '风险评估是投资决策的重要依据',
        })

        return findings, recommendations


class EducationAnalysisEngine(BaseAnalysisEngine):
    """教育数据分析引擎"""

    def analyze(self, dataset, data_summary):
        findings = []
        recommendations = []

        findings.append({
            'title': '教育数据可分析',
            'description': f'数据集 "{dataset.name}" 可进行成绩分布、学科对比、进退步识别',
            'severity': 'info',
        })
        recommendations.append({
            'priority': 'high',
            'action': '分析成绩分布形态，识别及格率和优秀率',
            'reason': '成绩分布反映整体教学效果',
        })
        recommendations.append({
            'priority': 'medium',
            'action': '识别成绩持续下滑的学生，建议重点辅导',
            'reason': '个别学生帮扶有助于提升整体教学质量',
        })

        return findings, recommendations


class MedicalAnalysisEngine(BaseAnalysisEngine):
    """医疗数据分析引擎"""

    def analyze(self, dataset, data_summary):
        findings = []
        recommendations = []

        findings.append({
            'title': '医疗数据可分析',
            'description': f'数据集 "{dataset.name}" 可进行健康指标趋势、异常检测、就诊分析',
            'severity': 'info',
        })
        recommendations.append({
            'priority': 'high',
            'action': '监测关键生命体征指标趋势，标记异常波动',
            'reason': '及时发现健康指标异常变化',
        })
        recommendations.append({
            'priority': 'medium',
            'action': '分析疾病谱分布，识别高发病种',
            'reason': '有助于医疗资源配置和预防宣教',
        })

        return findings, recommendations


class GeneralAnalysisEngine(BaseAnalysisEngine):
    """通用数据分析引擎"""

    def analyze(self, dataset, data_summary):
        findings = []
        recommendations = []

        df = data_summary.get('dataframe')
        numeric_cols = []
        categorical_cols = []

        if df is not None:
            for col in df.columns:
                if df[col].dtype in ('int64', 'float64'):
                    numeric_cols.append(col)
                else:
                    categorical_cols.append(col)

        findings.append({
            'title': '数据概览',
            'description': f'数据集包含 {dataset.row_count} 行、{dataset.column_count} 列，'
                           f'其中数值列 {len(numeric_cols)} 个，分类列 {len(categorical_cols)} 个',
            'severity': 'info',
        })

        if numeric_cols:
            recommendations.append({
                'priority': 'high',
                'action': f'对数值字段 {", ".join(numeric_cols[:3])} 生成分布直方图和箱线图',
                'reason': '了解数据分布形态有助于发现异常值',
            })

        if categorical_cols:
            recommendations.append({
                'priority': 'medium',
                'action': f'对分类字段 {", ".join(categorical_cols[:3])} 生成占比饼图',
                'reason': '分类占比分析有助于理解数据结构',
            })

        recommendations.append({
            'priority': 'low',
            'action': '生成数据质量报告，检查缺失值和重复值',
            'reason': '数据质量直接影响分析结果的可靠性',
        })

        return findings, recommendations
