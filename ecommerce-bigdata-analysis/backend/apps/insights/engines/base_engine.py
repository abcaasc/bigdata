"""分析引擎基类"""
from abc import ABC, abstractmethod


class BaseAnalysisEngine(ABC):
    """所有领域分析引擎的基类"""

    @abstractmethod
    def analyze(self, dataset, data_summary):
        """执行分析，返回 findings 和 recommendations"""
        pass

    def generate_report(self, dataset, findings, recommendations):
        """生成报告"""
        return {
            'dataset': dataset.name,
            'domain': dataset.domain,
            'findings': findings,
            'recommendations': recommendations,
        }
