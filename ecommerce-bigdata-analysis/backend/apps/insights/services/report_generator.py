"""
分析报告生成器 v3 — 结构化输出 + 证据链
输出：JSON Schema + Markdown 模板
"""
import json
from datetime import datetime


class ReportGenerator:
    """生成结构化分析报告，含证据链、根因推理、可执行建议"""

    def generate_full_report(self, dataset, anomaly_results, recommendations, drill_results=None):
        """
        生成完整报告：JSON 结构 + Markdown
        返回 { json, markdown, html }
        """
        now = datetime.now().strftime('%Y-%m-%d %H:%M')

        # === 1. 构建核心结论 ===
        summary = self._build_summary(anomaly_results, dataset)
        key_findings = self._build_findings(anomaly_results)
        root_causes = self._build_root_causes(anomaly_results, drill_results)
        recs = self._format_recommendations(recommendations)

        # === 2. JSON 结构化输出 ===
        json_report = {
            "report_id": dataset.id if hasattr(dataset, 'id') else 0,
            "dataset_name": dataset.name if hasattr(dataset, 'name') else '未知',
            "generated_at": now,
            "data_summary": {
                "rows": dataset.row_count or 0,
                "columns": dataset.column_count or 0,
                "domain": dict(dataset.DOMAIN_CHOICES).get(dataset.domain, dataset.domain) if hasattr(dataset, 'DOMAIN_CHOICES') else dataset.domain or '通用',
                "quality_score": round(dataset.quality_score or 0, 1),
            },
            "summary": summary,
            "key_findings": key_findings,
            "root_causes": root_causes,
            "recommendations": recs,
            "review_plan": f"建议执行后7天复盘，重点关注的指标：{', '.join([r.get('metric', '') for r in anomaly_results[:3]])}",
        }

        # === 3. Markdown 报告 ===
        md = self._generate_markdown(dataset, json_report, now)

        # === 4. HTML 报告 ===
        html = self._generate_html(dataset, json_report, now)

        return {'json': json_report, 'markdown': md, 'html': html}

    def _build_summary(self, anomaly_results, dataset):
        """生成一句话核心结论（不超过50字）"""
        critical_count = sum(1 for r in anomaly_results if r.get('severity') == 'critical')
        warning_count = sum(1 for r in anomaly_results if r.get('severity') == 'warning')
        if critical_count:
            return f"发现{critical_count}个严重异常，{warning_count}个预警，需立即处理"
        if warning_count:
            return f"发现{warning_count}个预警项，建议本周内跟进处理"
        return f"数据整体表现平稳，{dataset.row_count or 0}行数据无显著异常"

    def _build_findings(self, anomaly_results):
        """构建核心发现列表"""
        findings = []
        for r in anomaly_results:
            metric = r.get('metric', '未知指标')
            severity = r.get('severity', 'normal')
            fluct = r.get('fluctuation', {}) or {}
            anomaly = r.get('anomaly', {}) or {}

            severity_map = {'critical': '高', 'warning': '中', 'normal': '低'}
            evidence = []

            if fluct.get('change_label'):
                evidence.append(f"波动幅度：{fluct['change_label']}")
            if anomaly.get('total_anomalies', 0) > 0:
                evidence.append(f"异常数据点：{anomaly['total_anomalies']}个")
            if r.get('trend'):
                evidence.append(f"趋势：{r['trend'].get('direction_label', '')}")

            findings.append({
                "finding": f"{metric}出现{severity_map.get(severity, '')}级异常",
                "evidence": "；".join(evidence) if evidence else "数据正常",
                "severity": severity_map.get(severity, '低'),
                "metric": metric,
                "change": fluct.get('change_label', ''),
                "current_value": r.get('current_value'),
            })
        return findings

    def _build_root_causes(self, anomaly_results, drill_results=None):
        """构建根因分析列表"""
        causes = []
        for r in anomaly_results:
            if r.get('severity') in ('critical', 'warning'):
                metric = r.get('metric', '')
                fluct = r.get('fluctuation', {}) or {}
                direction = fluct.get('direction', '')
                change_label = fluct.get('change_label', '')

                evidence_chain = [f"{metric} {direction} {change_label}"]
                if r.get('trend') and r['trend'].get('is_significant'):
                    evidence_chain.append(f"趋势变化显著(p={r['trend'].get('p_value', 'N/A')})")
                if drill_results:
                    for dr in drill_results:
                        if dr.get('contribution', 0) > 30:
                            evidence_chain.append(f"主要原因：{dr['dimension']}中的{dr.get('top_segment', '')}，贡献度{dr['contribution']}%")

                causes.append({
                    "cause": f"{metric}异常分析",
                    "confidence": min(95, 60 + len(evidence_chain) * 10),
                    "evidence_chain": evidence_chain,
                    "category": "内部" if direction in ('up',) else "外部" if 'GMV' in metric else "综合",
                    "metric": metric,
                })
        return causes

    def _format_recommendations(self, recommendations):
        """格式化建议输出"""
        formatted = []
        for rec in recommendations[:5]:
            formatted.append({
                "priority": rec.get('priority', 'P2'),
                "rank": rec.get('rank', 1),
                "action": rec.get('action', ''),
                "detail": rec.get('detail', ''),
                "steps": rec.get('steps', []),
                "expected_impact": rec.get('expected_impact', ''),
                "estimated_basis": rec.get('estimated_basis', ''),
                "cost": rec.get('cost', '中'),
                "timeline": rec.get('timeline', ''),
                "success_metric": rec.get('success_metric', ''),
                "fallback": rec.get('fallback', ''),
            })
        return formatted

    def _generate_markdown(self, dataset, json_report, now):
        """生成 Markdown 报告"""
        jr = json_report
        domain_display = jr['data_summary']['domain']

        # 图标辅助
        icons = {'高': '🔴', '中': '🟡', '低': '🟢'}

        md = f"""# {dataset.name} 智能分析报告
> 生成时间：{now} | 数据量：{jr['data_summary']['rows']}行 × {jr['data_summary']['columns']}列
> 数据领域：{domain_display} | 数据质量：{jr['data_summary']['quality_score']}/100

## 核心结论
> {jr['summary']}

## 📊 数据概览
| 指标 | 值 |
|------|-----|
| 数据行数 | {jr['data_summary']['rows']:,} |
| 字段数量 | {jr['data_summary']['columns']} |
| 数据领域 | {domain_display} |
| 质量评分 | {jr['data_summary']['quality_score']}/100 |

## 🔍 核心发现
"""
        for f in jr['key_findings']:
            icon = icons.get(f['severity'], 'ℹ️')
            md += f"""
### {icon} {f['finding']}
| 属性 | 内容 |
|------|------|
| 指标 | {f.get('metric', '')} |
| 变动 | {f.get('change', '')} |
| 证据 | {f.get('evidence', '')} |
| 严重程度 | {f['severity']} |
"""

        md += "\n## 🧩 根因分析\n"
        if jr['root_causes']:
            for rc in jr['root_causes']:
                md += f"""
### {rc['cause']}（置信度：{rc['confidence']}%）
**证据链：**
"""
                for ev in rc['evidence_chain']:
                    md += f"- {ev}\n"
                md += f"**类别：** {rc['category']}\n"
        else:
            md += "本次分析未发现需要深入追溯的异常根因。\n"

        md += "\n## 💡 执行建议\n"
        if jr['recommendations']:
            md += "| 优先级 | 行动项 | 预期收益 | 成本 | 时间线 | 验收标准 |\n|--------|--------|----------|------|--------|----------|\n"
            for rec in jr['recommendations']:
                md += f"| **{rec['priority']}** | {rec['action']} | {rec.get('expected_impact', '')} | {rec.get('cost', '')} | {rec.get('timeline', '')} | {rec.get('success_metric', '')} |\n"

            # 详细步骤
            md += "\n### 执行步骤\n"
            for rec in jr['recommendations']:
                md += f"\n**{rec['priority']}. {rec['action']}**\n"
                for step in rec.get('steps', []):
                    md += f"- {step}\n"
                if rec.get('fallback'):
                    md += f"  ⚠️ 备选方案：{rec['fallback']}\n"
        else:
            md += "当前无待处理的建议项。\n"

        md += f"""
## 📅 复盘建议
{jr['review_plan']}

---
*报告由智能分析引擎自动生成 · 支持 Markdown / HTML / 多格式导出*
"""
        return md

    def _generate_html(self, dataset, json_report, now):
        """生成 HTML 报告"""
        md = self._generate_markdown(dataset, json_report, now)
        html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>{dataset.name} 分析报告</title>
<style>
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; max-width: 900px; margin: auto; padding: 40px 20px; line-height: 1.8; color: #1f2937; background: #f9fafb; }}
h1 {{ color: #06b6d4; border-bottom: 2px solid #06b6d4; padding-bottom: 12px; }}
h2 {{ color: #0891b2; margin-top: 32px; border-bottom: 1px solid #e5e7eb; padding-bottom: 8px; }}
h3 {{ color: #374151; margin-top: 20px; }}
table {{ border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 14px; }}
th, td {{ border: 1px solid #d1d5db; padding: 8px 12px; text-align: left; }}
th {{ background: #f3f4f6; font-weight: 600; }}
blockquote {{ border-left: 4px solid #06b6d4; margin: 16px 0; padding: 8px 16px; background: #f0fdfe; color: #374151; }}
.report-footer {{ margin-top: 48px; padding-top: 16px; border-top: 1px solid #e5e7eb; color: #9ca3af; font-size: 12px; text-align: center; }}
</style></head><body>
<pre style="white-space:pre-wrap;font-family:inherit;line-height:1.8">{md}</pre>
<div class="report-footer">报告由智能分析引擎自动生成 · {now}</div>
</body></html>"""
        return html
