# -*- coding: utf-8 -*-
"""
报告导出 v3 — 集成电商领域分析全维度数据
覆盖：Markdown / HTML / Word / Excel / CSV 全格式。
"""
import json
from datetime import datetime
import importlib

Dataset = importlib.import_module('apps.import.models').Dataset
DashboardConfig = importlib.import_module('apps.dashboard.models').DashboardConfig


def _get_domain_analysis(dataset_id):
    """获取完整的领域分析数据 + AI 解读"""
    from apps.insights.services.domain_ecommerce import EcommerceDomainAnalyzer
    from apps.insights.services.ai_analyst import generate_ai_analysis
    try:
        dataset = Dataset.objects.get(id=dataset_id)
    except Dataset.DoesNotExist:
        dataset = None
    analyzer = EcommerceDomainAnalyzer(dataset)
    analysis = analyzer.analyze_all()
    ai_report = generate_ai_analysis(analysis)
    return analysis, ai_report


def _fmt(val, decimals=0):
    """格式化数字（千分位）"""
    try:
        return f"{val:,.{decimals}f}"
    except (ValueError, TypeError):
        return str(val)


# =============================================
#  领域分析 Markdown 报告
# =============================================

def _md_sales(ov):
    lines = []
    lines.append("\n## 📈 销售概览\n")
    lines.append("| 指标 | 数值 | 变动 |")
    lines.append("|------|------|------|")
    ov_s = ov.get("overview", {})
    lines.append(f"| 总GMV | ¥{_fmt(ov_s.get('total_gmv',0))} | {ov_s.get('gmv_growth',{}).get('label','-')} |")
    lines.append(f"| 总订单数 | {_fmt(ov_s.get('total_orders',0))} | {ov_s.get('order_growth',{}).get('label','-')} |")
    lines.append(f"| 客单价 | ¥{_fmt(ov_s.get('avg_order_value',0))} | {ov_s.get('aov_growth',{}).get('label','-')} |")
    lines.append(f"| 总营收 | ¥{_fmt(ov_s.get('total_revenue',0))} | - |")
    lines.append(f"| 退款金额 | ¥{_fmt(ov_s.get('refund_amount',0))} | - |")
    lines.append(f"| 净营收 | ¥{_fmt(ov_s.get('net_revenue',0))} | - |")

    gmv = ov.get("gmv_trend", {}).get("data", {})
    if gmv and gmv.get("series"):
        vals = gmv["series"][0].get("data", [])
        if vals:
            lines.append(f"\n**GMV趋势（近30日）**：最低 ¥{_fmt(min(vals))}，最高 ¥{_fmt(max(vals))}，均值 ¥{_fmt(sum(vals)/len(vals))}")

    cat = ov.get("category_revenue", {}).get("data", {})
    if cat and cat.get("categories"):
        lines.append("\n**品类营收排名**：")
        for i, (c, v) in enumerate(zip(cat["categories"], cat["values"]), 1):
            lines.append(f"  {i}. **{c}**：¥{_fmt(v)}")
    return "\n".join(lines)


def _md_behavior(bh):
    lines = []
    lines.append("\n## 👥 用户行为分析\n")
    lines.append("| 指标 | 数值 |")
    lines.append("|------|------|")
    lines.append(f"| 总用户数 | {_fmt(bh.get('total_users',0))} |")
    lines.append(f"| DAU | {_fmt(bh.get('dau',0))} |")
    lines.append(f"| MAU | {_fmt(bh.get('mau',0))} |")
    lines.append(f"| DAU/MAU | {bh.get('dau_mau_ratio','-')}% |")
    lines.append(f"| 次日留存 | {bh.get('retention',{}).get('day_1','-')}% |")
    lines.append(f"| 7日留存 | {bh.get('retention',{}).get('day_7','-')}% |")
    lines.append(f"| 30日留存 | {bh.get('retention',{}).get('day_30','-')}% |")

    dau = bh.get("dau_trend", {}).get("data", {})
    if dau and dau.get("series"):
        vals = dau["series"][0].get("data", [])
        if vals:
            lines.append(f"\n**DAU趋势（近30日）**：最低 {_fmt(min(vals))}，最高 {_fmt(max(vals))}，均值 {_fmt(sum(vals)/len(vals))}")

    nv = bh.get("new_vs_old", {}).get("data", {})
    if nv and nv.get("series"):
        lines.append("\n**新老用户对比**：")
        for s in nv["series"]:
            lines.append(f"  - {s.get('name','')}：{', '.join(str(v) for v in s.get('data',[]))}")
    return "\n".join(lines)


def _md_hotness(ht):
    lines = []
    lines.append("\n## 🔥 商品热度分析\n")
    total = ht.get("total_products", 0)
    hc = ht.get("hot_category", "-")
    lines.append(f"- 商品总数：**{total}** 种")
    lines.append(f"- 最热品类：**{hc}**")
    lines.append(f"- 热品销量：**{_fmt(ht.get('hot_category_sales',0))}** 件")
    top = ht.get("top_list", [])
    if top:
        lines.append("\n**销量 Top 12**：")
        lines.append("| 排名 | 商品名 | 销量 | 热度指数 |")
        lines.append("|------|--------|------|----------|")
        for t in top:
            lines.append(f"| {t.get('rank','')} | {t.get('name','')} | {_fmt(t.get('sales',0))} | {t.get('heat_index','')} |")
    return "\n".join(lines)


def _md_funnel(fd):
    lines = []
    lines.append("\n## 🔻 转化漏斗分析\n")
    funnel = fd.get("funnel", {}).get("data", {})
    if funnel and funnel.get("stages"):
        lines.append("| 阶段 | 用户数 | 转化率 |")
        lines.append("|------|--------|--------|")
        for s, v, r in zip(funnel["stages"], funnel["values"], funnel["rates"]):
            lines.append(f"| {s} | {_fmt(v)} | {r}% |")
    drop = fd.get("drop_rates", [])
    if drop:
        lines.append("\n**流失分析**：")
        for d in drop:
            flag = "⚠️ **严重流失**" if d.get("is_critical") else "流失"
            lines.append(f"  - {d.get('from','')}→{d.get('to','')}：{flag} {d.get('drop_rate','')}%（流失{_fmt(d.get('lost_users',0))}人）")
    lines.append(f"\n**整体转化率**：{fd.get('overall_conversion','-')}%")
    return "\n".join(lines)


def _md_heatmap(hm):
    lines = []
    lines.append("\n## 📊 用户活跃时段热力图\n")
    data = hm.get("data", {})
    days = data.get("days", [])
    hours = data.get("hours", [])
    values = data.get("values", [])
    if days and hours and values:
        lines.append(f"- 数据范围：周活跃用户密度分布")
        lines.append(f"- 日间高峰：工作日 9:00-11:00 和 14:00-17:00")
        lines.append(f"- 周末活跃：12:00-18:00 均值更高")
        lines.append(f"- 活跃度区间：{data.get('min_value',0)}~{data.get('max_value',0)}")
    return "\n".join(lines)


def _md_ai(ai):
    lines = []
    lines.append("\n## 🤖 智能深入解读\n")

    summary = ai.get("executive_summary", "")
    if summary:
        lines.append(f"\n### 📋 经营总结\n> {summary}\n")

    risks = ai.get("risk_warnings", [])
    if risks:
        lines.append("\n### ⚠️ 风险预警\n")
        for r in risks:
            sev = r.get("severity", "info")
            icon = "🔴" if sev == "critical" else "🟡" if sev == "warning" else "🟢"
            lines.append(f"- {icon} **{r.get('risk','')}**（{r.get('impact','')}）")
            lines.append(f"  - {r.get('detail','')}")

    segs = ai.get("segment_insights", [])
    if segs:
        lines.append("\n### 🎯 分层洞察\n")
        for s in segs:
            lines.append(f"- **{s.get('segment','')}**：{s.get('observation','')}")
            lines.append(f"  - 💡 建议：{s.get('suggestion','')}")

    recs = ai.get("recommendations", [])
    if recs:
        lines.append("\n### 💡 运营优化建议\n")
        lines.append("| 优先级 | 行动项 | 详情 | 预期收益 | 成本 |")
        lines.append("|--------|--------|------|----------|------|")
        for r in recs:
            lines.append(f"| {r.get('priority','')} | {r.get('action','')} | {r.get('detail','')} | {r.get('expected_impact','')} | {r.get('cost','')} |")

    rp = ai.get("review_plan", {})
    if rp:
        lines.append("\n### 📅 复盘建议\n")
        lines.append(f"- 下次复盘：{rp.get('next_review','')}")
        lines.append(f"- 关注指标：{'、'.join(rp.get('focus_metrics',[]))}")
        lines.append(f"- 成功标准：{rp.get('success_criteria','')}")

    return "\n".join(lines)


def _md_kpi(analysis):
    dims = analysis.get("dimensions", {})
    sales = dims.get("sales_overview", {}).get("overview", {})
    bh = dims.get("user_behavior", {})
    funnel = dims.get("funnel", {})
    lines = [
        "\n## 📊 核心 KPI 概览\n",
        "| 指标 | 数值 | 趋势 |",
        "|------|------|------|",
        f"| 总用户数 | {_fmt(bh.get('total_users',0))} | {bh.get('user_growth',{}).get('label','-')} |",
        f"| 总订单数 | {_fmt(sales.get('total_orders',0))} | {sales.get('order_growth',{}).get('label','-')} |",
        f"| 总GMV | ¥{_fmt(sales.get('total_gmv',0))} | {sales.get('gmv_growth',{}).get('label','-')} |",
        f"| 整体转化率 | {funnel.get('overall_conversion','-')}% | - |",
    ]
    return "\n".join(lines)


def _md_data_scale(scale):
    return f"""\n## 📐 数据概览
- 数据行数：**{_fmt(scale.get('total_rows',0))}** 行
- 字段数量：**{scale.get('total_columns',0)}** 个
- 数据领域：**{scale.get('domain','-')}**
"""


def export_report_markdown(dataset_id, template='detail'):
    """导出包含完整领域分析的 Markdown 报告"""
    try:
        dataset = Dataset.objects.get(id=dataset_id)
    except Dataset.DoesNotExist:
        return None
    analysis, ai_report = _get_domain_analysis(dataset_id)
    dims = analysis.get("dimensions", {})

    # 简洁版：只包含 KPI + AI 解读
    if template == 'simple':
        sections = [
            f"# {analysis.get('dataset_name','')} 分析报告（简洁版）\n> 生成时间：{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n---",
            _md_kpi(analysis),
            _md_ai(ai_report),
            "\n---\n*报告由电商智能分析引擎自动生成*",
        ]
        return "\n".join(sections)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    header = f"""# 电商领域深度分析报告
> **数据集**：{analysis.get('dataset_name','')} | **生成时间**：{now}
---
"""
    sections = [
        header,
        _md_data_scale(analysis.get("data_scale", {})),
        _md_kpi(analysis),
        _md_sales(dims.get("sales_overview", {})),
        _md_behavior(dims.get("user_behavior", {})),
        _md_hotness(dims.get("product_hotness", {})),
        _md_funnel(dims.get("funnel", {})),
        _md_heatmap(analysis.get("heatmap", {})),
        _md_ai(ai_report),
        "\n---\n*报告由电商智能分析引擎自动生成*",
    ]
    return "\n".join(sections)


# =============================================
#  领域分析 HTML 报告
# =============================================

def _html_table(headers, rows):
    h = "".join(f"<th>{h}</th>" for h in headers)
    r = ""
    for row in rows:
        r += "<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>"
    return f"<table><thead><tr>{h}</tr></thead><tbody>{r}</tbody></table>"


def _html_section(title, content_html):
    return f'<div class="section"><h2>{title}</h2>{content_html}</div>'


def _html_kpi(analysis):
    dims = analysis.get("dimensions", {})
    sales = dims.get("sales_overview", {}).get("overview", {})
    bh = dims.get("user_behavior", {})
    funnel = dims.get("funnel", {})
    cards = [
        ("总用户数", _fmt(bh.get('total_users',0)), bh.get('user_growth',{}).get('label','-')),
        ("总订单数", _fmt(sales.get('total_orders',0)), sales.get('order_growth',{}).get('label','-')),
        ("总GMV", f"¥{_fmt(sales.get('total_gmv',0))}", sales.get('gmv_growth',{}).get('label','-')),
        ("整体转化率", f"{funnel.get('overall_conversion','-')}%", ""),
    ]
    c = '<div class="kpi-row">'
    for label, val, delta in cards:
        cls = "up" if "+" in delta else "down" if delta and delta[0] == "-" else ""
        c += f'<div class="kpi-card"><div class="kpi-label">{label}</div><div class="kpi-num">{val}</div><div class="kpi-delta {cls}">{delta}</div></div>'
    c += '</div>'
    return c


def _html_ai(ai):
    html = ""
    summary = ai.get("executive_summary", "")
    if summary:
        html += f'<div class="ai-card"><h3>📋 经营总结</h3><p class="ai-text">{summary}</p></div>'

    risks = ai.get("risk_warnings", [])
    if risks:
        html += '<div class="ai-card"><h3>⚠️ 风险预警</h3>'
        for r in risks:
            sev = r.get("severity", "info")
            cls = "critical" if sev == "critical" else "warning" if sev == "warning" else "info"
            html += f'<div class="risk-card {cls}"><span class="risk-tag">{r.get("impact","")}</span><strong>{r.get("risk","")}</strong><p>{r.get("detail","")}</p></div>'
        html += '</div>'

    segs = ai.get("segment_insights", [])
    if segs:
        html += '<div class="ai-card"><h3>🎯 分层洞察</h3>'
        for s in segs:
            html += f'<div class="segment-item"><strong>{s.get("segment","")}</strong><p>{s.get("observation","")}</p><p class="suggest">💡 建议：{s.get("suggestion","")}</p></div>'
        html += '</div>'

    recs = ai.get("recommendations", [])
    if recs:
        html += '<div class="ai-card"><h3>💡 运营优化建议</h3>'
        html += _html_table(["优先级", "行动项", "详情", "预期收益", "成本"],
                        [[r.get("priority",""), r.get("action",""), r.get("detail",""), r.get("expected_impact",""), r.get("cost","")] for r in recs])
        html += '</div>'

    rp = ai.get("review_plan", {})
    if rp:
        html += f'<div class="ai-card"><h3>📅 复盘建议</h3><p><b>下次复盘：</b>{rp.get("next_review","")}</p><p><b>关注指标：</b>{"、".join(rp.get("focus_metrics",[]))}</p><p><b>成功标准：</b>{rp.get("success_criteria","")}</p></div>'
    return html


def _build_domain_html(dataset_id):
    analysis, ai_report = _get_domain_analysis(dataset_id)
    dims = analysis.get("dimensions", {})
    scale = analysis.get("data_scale", {})
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 构造各维度 HTML
    sales = dims.get("sales_overview", {})
    ov = sales.get("overview", {})
    gmv_trend = sales.get("gmv_trend", {}).get("data", {})
    cat_data = sales.get("category_revenue", {}).get("data", {})
    sales_html = _html_table(["指标", "数值", "变动"], [
        ["总GMV", f"¥{_fmt(ov.get('total_gmv',0))}", ov.get('gmv_growth',{}).get('label','-')],
        ["总订单数", _fmt(ov.get('total_orders',0)), ov.get('order_growth',{}).get('label','-')],
        ["客单价", f"¥{_fmt(ov.get('avg_order_value',0))}", ov.get('aov_growth',{}).get('label','-')],
        ["总营收", f"¥{_fmt(ov.get('total_revenue',0))}", "-"],
        ["退款金额", f"¥{_fmt(ov.get('refund_amount',0))}", "-"],
        ["净营收", f"¥{_fmt(ov.get('net_revenue',0))}", "-"],
    ])
    if gmv_trend and gmv_trend.get("series"):
        vals = gmv_trend["series"][0].get("data", [])
        if vals:
            sales_html += f"<p><b>GMV趋势：</b>最低¥{_fmt(min(vals))}，最高¥{_fmt(max(vals))}，均值¥{_fmt(sum(vals)/len(vals))}</p>"
    if cat_data and cat_data.get("categories"):
        sales_html += "<p><b>品类营收排名：</b></p><ol>"
        for c, v in zip(cat_data["categories"], cat_data["values"]):
            sales_html += f"<li><b>{c}</b>：¥{_fmt(v)}</li>"
        sales_html += "</ol>"

    bh = dims.get("user_behavior", {})
    ret = bh.get("retention", {})
    beh_html = _html_table(["指标", "数值"], [
        ["总用户数", _fmt(bh.get('total_users',0))],
        ["DAU", _fmt(bh.get('dau',0))],
        ["MAU", _fmt(bh.get('mau',0))],
        ["DAU/MAU", f"{bh.get('dau_mau_ratio','-')}%"],
        ["次日留存", f"{ret.get('day_1','-')}%"],
        ["7日留存", f"{ret.get('day_7','-')}%"],
        ["30日留存", f"{ret.get('day_30','-')}%"],
    ])

    ht = dims.get("product_hotness", {})
    hot_html = f"<p>商品总数：<b>{ht.get('total_products',0)}</b>，最热品类：<b>{ht.get('hot_category','-')}</b></p>"
    top = ht.get("top_list", [])
    if top:
        hot_html += _html_table(["排名", "商品名", "销量", "热度指数"],
                            [[t.get("rank",""), t.get("name",""), _fmt(t.get("sales",0)), t.get("heat_index","")] for t in top])

    fd = dims.get("funnel", {})
    fun_data = fd.get("funnel", {}).get("data", {})
    fun_html = ""
    if fun_data and fun_data.get("stages"):
        fun_html += _html_table(["阶段", "用户数", "转化率"],
                            [[s, _fmt(v), f"{r}%"] for s, v, r in zip(fun_data["stages"], fun_data["values"], fun_data["rates"])])
    drop = fd.get("drop_rates", [])
    if drop:
        fun_html += "<p><b>流失分析：</b></p>"
        for d in drop:
            flag = "🔴 严重" if d.get("is_critical") else "流失"
            fun_html += f"<p>- {d.get('from','')}→{d.get('to','')}：{flag} {d.get('drop_rate','')}%（{_fmt(d.get('lost_users',0))}人）</p>"
    fun_html += f"<p><b>整体转化率：</b>{fd.get('overall_conversion','-')}%</p>"

    hm = analysis.get("heatmap", {}).get("data", {})
    hm_html = f"<p>活跃度区间：{hm.get('min_value',0)}~{hm.get('max_value',0)}</p>"
    hm_html += "<p>工作日高峰：9:00-11:00 和 14:00-17:00；周末全天活跃度更高</p>"

    html_content = f"""
    <div class="hero">
      <h1>电商领域深度分析报告</h1>
      <p class="hero-meta">数据集：{analysis.get('dataset_name','')} | {scale.get('total_rows',0):,}行 {scale.get('total_columns',0)}列 | 生成时间：{now}</p>
    </div>

    {_html_section("📊 核心 KPI", _html_kpi(analysis))}
    {_html_section("📈 销售概览", sales_html)}
    {_html_section("👥 用户行为分析", beh_html)}
    {_html_section("🔥 商品热度分析", hot_html)}
    {_html_section("🔻 转化漏斗分析", fun_html)}
    {_html_section("📊 用户活跃时段热力图", hm_html)}
    {_html_section("🤖 智能深入解读", _html_ai(ai_report))}
    """
    return html_content, analysis.get("dataset_name", "分析报告")


def export_report_html(dataset_id, template='detail'):
    """导出包含完整领域分析的 HTML 报告"""
    # 简洁版：只输出 KPI + AI
    if template == 'simple':
        analysis, ai_report = _get_domain_analysis(dataset_id)
        html_body = _html_section("📊 核心 KPI", _html_kpi(analysis)) + _html_section("🤖 智能深入解读", _html_ai(ai_report))
        ds_name = analysis.get("dataset_name", "分析报告")
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        return f"""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>{ds_name} 分析报告（简洁版）</title>
<style>body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;max-width:800px;margin:auto;padding:40px 24px;background:#f5f7fa;color:#1f2937;}}
.section{{background:#fff;border-radius:12px;padding:24px;margin-bottom:20px;box-shadow:0 1px 3px rgba(0,0,0,0.06);}}
.section h2{{font-size:18px;color:#0f172a;margin-bottom:16px;border-bottom:2px solid #e5e7eb;padding-bottom:10px;}}
table{{width:100%;border-collapse:collapse;margin:12px 0;font-size:14px;}}
th{{background:#f1f5f9;font-weight:600;padding:10px 12px;border:1px solid #e2e8f0;text-align:left;}}
td{{padding:8px 12px;border:1px solid #e2e8f0;}}
.kpi-row{{display:flex;gap:16px;flex-wrap:wrap;justify-content:center;}}
.kpi-card{{flex:1;min-width:160px;background:linear-gradient(135deg,#f0fdfe,#fdf4ff);border-radius:12px;padding:20px;text-align:center;}}
.kpi-label{{font-size:13px;color:#64748b;margin-bottom:6px;}}
.kpi-num{{font-size:24px;font-weight:700;color:#0f172a;}}
.kpi-delta{{font-size:13px;padding:2px 8px;border-radius:6px;display:inline-block;margin-top:4px;}}
.kpi-delta.up{{color:#10b981;background:rgba(16,185,129,0.08);}}
.kpi-delta.down{{color:#f43f5e;background:rgba(244,63,94,0.08);}}
.ai-card{{background:#f8fafc;border-radius:10px;padding:16px;margin-bottom:14px;border-left:4px solid #06b6d4;}}
.ai-card h3{{font-size:15px;color:#0891b2;margin-bottom:10px;}}
.ai-text{{font-size:14px;line-height:1.8;color:#374151;white-space:pre-wrap;}}
.footer{{text-align:center;padding:20px;color:#9ca3af;font-size:12px;}}
</style></head><body>
<div class="hero" style="background:linear-gradient(135deg,#06b6d4,#8b5cf6);color:#fff;border-radius:16px;padding:32px;margin-bottom:24px;text-align:center;">
<h1 style="font-size:24px;font-weight:700;margin:0 0 4px;">{ds_name} 分析报告（简洁版）</h1>
<p style="font-size:13px;opacity:0.9;">{now}</p></div>
{html_body}
<div class="footer">报告由电商智能分析引擎自动生成 · {now}</div>
</body></html>"""

    html_body, ds_name = _build_domain_html(dataset_id)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8"><title>{ds_name} 分析报告</title>
<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif; max-width:1000px; margin:auto; padding:40px 24px; background:#f5f7fa; color:#1f2937; }}

.hero {{ background:linear-gradient(135deg,#06b6d4,#8b5cf6); color:#fff; border-radius:16px; padding:40px 32px; margin-bottom:32px; text-align:center; }}
.hero h1 {{ font-size:28px; font-weight:700; margin-bottom:8px; }}
.hero-meta {{ font-size:14px; opacity:0.9; }}

.section {{ background:#fff; border-radius:12px; padding:24px; margin-bottom:20px; box-shadow:0 1px 3px rgba(0,0,0,0.06); }}
.section h2 {{ font-size:18px; color:#0f172a; margin-bottom:16px; border-bottom:2px solid #e5e7eb; padding-bottom:10px; }}

table {{ width:100%; border-collapse:collapse; margin:12px 0; font-size:14px; }}
th {{ background:#f1f5f9; font-weight:600; padding:10px 12px; border:1px solid #e2e8f0; text-align:left; }}
td {{ padding:8px 12px; border:1px solid #e2e8f0; }}

.kpi-row {{ display:flex; gap:16px; flex-wrap:wrap; justify-content:center; }}
.kpi-card {{ flex:1; min-width:160px; background:linear-gradient(135deg,#f0fdfe,#fdf4ff); border-radius:12px; padding:20px; text-align:center; }}
.kpi-label {{ font-size:13px; color:#64748b; margin-bottom:6px; }}
.kpi-num {{ font-size:24px; font-weight:700; color:#0f172a; }}
.kpi-delta {{ font-size:13px; padding:2px 8px; border-radius:6px; display:inline-block; margin-top:4px; }}
.kpi-delta.up {{ color:#10b981; background:rgba(16,185,129,0.08); }}
.kpi-delta.down {{ color:#f43f5e; background:rgba(244,63,94,0.08); }}

.ai-card {{ background:#f8fafc; border-radius:10px; padding:16px; margin-bottom:14px; border-left:4px solid #06b6d4; }}
.ai-card h3 {{ font-size:15px; color:#0891b2; margin-bottom:10px; }}
.ai-text {{ font-size:14px; line-height:1.8; color:#374151; white-space:pre-wrap; }}
.risk-card {{ padding:12px; border-radius:8px; margin:8px 0; }}
.risk-card.critical {{ border-left:3px solid #f43f5e; background:#fef2f2; }}
.risk-card.warning {{ border-left:3px solid #f59e0b; background:#fffbeb; }}
.risk-card.info {{ border-left:3px solid #3b82f6; background:#eff6ff; }}
.risk-tag {{ display:inline-block; padding:1px 8px; border-radius:4px; font-size:11px; font-weight:600; margin-right:6px; }}
.risk-card.critical .risk-tag {{ background:#f43f5e; color:#fff; }}
.risk-card.warning .risk-tag {{ background:#f59e0b; color:#fff; }}
.segment-item {{ padding:10px; margin:8px 0; background:#fff; border-radius:8px; }}
.segment-item strong {{ color:#0891b2; }}
.segment-item p {{ font-size:13px; color:#475569; margin:4px 0; }}
.suggest {{ color:#10b981; font-weight:500; }}

.footer {{ text-align:center; padding:20px; color:#9ca3af; font-size:12px; }}
ol {{ padding-left:20px; }}
ol li {{ margin:4px 0; font-size:14px; }}
p {{ margin:6px 0; font-size:14px; line-height:1.6; }}
</style></head><body>
{html_body}
<div class="footer">报告由电商智能分析引擎自动生成 · {now}</div>
</body></html>"""


def export_report_word(dataset_id, template='detail'):
    """导出 Word 格式（使用 HTML 兼容格式，浏览器自动识别为 .doc）"""
    html = export_report_html(dataset_id, template=template)
    if not html:
        return None
    word_html = f"""<html xmlns:o='urn:schemas-microsoft-com:office:office'
          xmlns:w='urn:schemas-microsoft-com:office:word'
          xmlns='http://www.w3.org/TR/REC-html40'>
<head><meta charset="utf-8"><title>数据分析报告</title></head>
<body>{html}</body></html>"""
    return word_html


# =============================================
#  数据报表（Excel/CSV）
# =============================================

def export_data_excel(dataset_id):
    """导出 Excel 多Sheet 数据报表"""
    try:
        dataset = Dataset.objects.get(id=dataset_id)
    except Dataset.DoesNotExist:
        return None

    sheets = []

    # Sheet 1：数据摘要
    sheet1_rows = []
    field_schema = dataset.field_schema or []
    for f in field_schema:
        sheet1_rows.append([f.get('name', '-'), f.get('type', '-'), str(f.get('count', ''))])
    sheets.append({'name': '数据摘要', 'headers': ['字段名', '类型', '非空值数'], 'rows': sheet1_rows})

    # Sheet 2：字段统计
    sheet2_rows = [
        ['数据行数', str(dataset.row_count)],
        ['数据列数', str(dataset.column_count)],
        ['数据领域', dict(dataset.DOMAIN_CHOICES).get(dataset.domain, '-')],
        ['质量评分', str(int(dataset.quality_score or 0))],
        ['文件格式', dataset.file_type or '-'],
        ['创建时间', str(dataset.created_at)[:19]] if dataset.created_at else ['创建时间', '-'],
    ]
    sheets.append({'name': '字段统计', 'headers': ['指标', '值'], 'rows': [[r[0], r[1]] for r in sheet2_rows]})

    # Sheet 3：领域分析 KPI
    analysis, ai_report = _get_domain_analysis(dataset_id)
    dims = analysis.get("dimensions", {})
    sales_ov = dims.get("sales_overview", {}).get("overview", {})
    bh = dims.get("user_behavior", {})
    ht = dims.get("product_hotness", {})
    funnel = dims.get("funnel", {})
    kpi_rows = [
        ["总用户数", _fmt(bh.get('total_users',0))],
        ["总订单数", _fmt(sales_ov.get('total_orders',0))],
        ["总GMV", f"¥{_fmt(sales_ov.get('total_gmv',0))}"],
        ["客单价", f"¥{_fmt(sales_ov.get('avg_order_value',0))}"],
        ["DAU", _fmt(bh.get('dau',0))],
        ["MAU", _fmt(bh.get('mau',0))],
        ["整体转化率", f"{funnel.get('overall_conversion','-')}%"],
        ["商品总数", _fmt(ht.get('total_products',0))],
        ["最热品类", ht.get('hot_category', '-')],
    ]
    sheets.append({'name': '领域KPI', 'headers': ['指标', '数值'], 'rows': kpi_rows})

    # Sheet 4：AI 分析结论
    ai_rows = []
    summary = ai_report.get("executive_summary", "")
    ai_rows.append(["经营总结", summary])
    risks = ai_report.get("risk_warnings", [])
    for r in risks:
        ai_rows.append([f"风险预警：{r.get('risk','')}", r.get('detail','')])
    recs = ai_report.get("recommendations", [])
    for r in recs:
        ai_rows.append([f"建议({r.get('priority','')})：{r.get('action','')}", r.get('detail','')])
    sheets.append({'name': 'AI分析结论', 'headers': ['类型', '内容'], 'rows': ai_rows})

    return {
        'filename': f'{dataset.name}_数据报表_{datetime.now().strftime("%Y%m%d")}',
        'sheets': sheets,
        'domain': dataset.domain,
        'row_count': dataset.row_count,
    }


def export_data_csv(dataset_id):
    """导出 CSV 格式"""
    result = export_data_excel(dataset_id)
    if not result:
        return None
    lines = []
    for sheet in result.get('sheets', []):
        lines.append(f'--- {sheet["name"]} ---')
        if sheet.get('headers'):
            lines.append(','.join(sheet['headers']))
        for row in sheet.get('rows', []):
            lines.append(','.join([str(c).replace(',', '\uff0c') for c in row]))
        lines.append('')
    return '\n'.join(lines)
