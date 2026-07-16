# 电商大数据分析系统

## 项目概述

一套完整的电商大数据分析平台，覆盖 **数据采集 → 上传导入 → 智能分析 → AI深度解读 → 多格式报告导出** 全链路。支持 **普通模式**（<1GB 后端本地处理）和 **大数据模式**（≥1GB HDFS + PySpark 分布式分析），并内建 **ML 数据分析引擎**。

---

## 系统架构

```
┌─────────────────────────────────────────────────────────────┐
│         前端 (Vue 3 + Element Plus + ECharts 5)              │
│    驾驶舱 / 领域分析 / 数据上传 / 数据集管理 / ML分析报告     │
│                      端口 80                                 │
└──────────────────────┬──────────────────────────────────────┘
                       │ Nginx 反向代理 /api → backend:8000
┌──────────────────────▼──────────────────────────────────────┐
│     后端 (Django REST Framework + DRF)                       │
│   8 apps: users/api/dashboard/analysis/insights/import/export│
│   ML引擎 / HDFS服务 / 异常检测 / 统计分析                      │
│                      端口 8000                                │
└──────┬───────────────────────────────┬───────────────────────┘
       │                               │
┌──────▼──────┐              ┌─────────▼──────────────────────┐
│  MySQL 8.0  │              │  Hadoop 3.3.6 + PySpark 4.x    │
│ (Docker)    │              │  (Docker单节点伪分布式)          │
│ 端口 3307   │              │  HDFS:9870 / YARN:8088 / RPC:9000│
└─────────────┘              └────────────────────────────────┘
```

## 部署方式（Docker Compose — 推荐）

一键启动全部服务：

```powershell
cd ecommerce-bigdata-analysis
docker compose up -d
```

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端页面 | http://localhost | Vue 3 + Nginx |
| 后端 API | http://localhost:8000/api/ | Django REST API |
| HDFS 管理 | http://localhost:9870 | NameNode Web UI |
| YARN 监控 | http://localhost:8088 | ResourceManager UI |

## 技术栈

| 层级 | 技术选型 | 版本 |
|------|---------|------|
| 容器编排 | Docker Compose | 最新 |
| 分布式存储 | Hadoop HDFS + YARN | 3.3.6 |
| 分布式计算 | PySpark | 4.1.2 |
| 后端框架 | Django REST Framework | 4.2+ |
| 前端框架 | Vue 3 + Vite | 5.x |
| UI 组件 | Element Plus + ECharts 5 | 最新 |
| 业务数据库 | MySQL | 8.0 |
| 机器学习 | 纯 NumPy/Pandas 实现 | — |
| 单元测试 | Django TestCase / unittest | — |

## 项目目录结构

```
ecommerce-bigdata-analysis/
│
├── docker-compose.yml              # Docker 编排文件
├── README.md                       # 项目文档（本文件）
├── QUICK_START.md                  # 快速启动指南
├── PROGRESS.md                     # 项目进度记录
│
├── pyspark-jobs/                   # PySpark 分析作业
│   ├── data_cleaning.py            # 数据清洗 (ODS→DWD)
│   ├── user_behavior_analysis.py   # 用户行为分析(DAU/WAU/MAU/留存)
│   ├── funnel_analysis.py          # 转化漏斗分析
│   ├── product_hotness.py          # 商品热度评分
│   ├── user_portrait.py            # 用户画像(RFM)
│   ├── bigdata_analysis.py         # ★ 综合分析流水线(HDFS→清洗→分析→MySQL)
│   └── trend_analyzer.py           # 趋势分析工具
│
├── docker/                         # Docker 构建文件
│   ├── backend/                    # 后端 Dockerfile + entrypoint.sh
│   ├── frontend/                   # 前端 Dockerfile + nginx.conf
│   ├── hadoop/                     # Hadoop 集群 Dockerfile
│   │   ├── Dockerfile              # Ubuntu 22.04 + Hadoop + PySpark
│   │   ├── start-hadoop.sh         # 集群启动脚本
│   │   └── run_pipeline.sh         # ★ 大数据流水线脚本
│   └── mysql/init/                 # MySQL 初始化脚本
│
├── backend/                        # Django 后端
│   ├── apps/
│   │   ├── import/                 # 数据导入 + ★ 大数据上传
│   │   │   ├── services/
│   │   │   │   ├── hdfs_service.py   # ★ HDFS操作服务(WebHDFS+docker exec)
│   │   │   │   ├── ml_engine.py      # ★ ML数据分析引擎
│   │   │   │   └── cross_analysis.py # ★ 多数据集交叉关联分析
│   │   │   └── tests/                # ★ 核心服务单元测试
│   │   │       └── test_services.py
│   │   ├── insights/               # 智能分析
│   │   │   └── services/
│   │   │       ├── domain_ecommerce.py  # 电商领域分析
│   │   │       ├── statistical_analysis.py # 统计异常检测
│   │   │       ├── ai_analyst.py   # AI深度解读
│   │   │       └── report_generator.py   # 报告生成
│   │   └── ...
│   └── config/                     # 核心配置
│
└── frontend/                       # Vue 3 前端
    └── src/
        ├── api/                    # API 封装
        │   ├── index.js            # Axios 实例 + JWT + 错误拦截
        │   ├── import.js           # 导入/大数据/ML API
        │   └── insights.js         # 分析 API
        └── views/
            ├── dynamic/
            │   ├── UploadDataset.vue # ★ 上传页(大数据模式开关)
            │   ├── DatasetList.vue   # ★ 数据集列表(含ML分析按钮)
            │   └── DynamicDashboard.vue # 数据驾驶舱
            └── DomainAnalysis.vue    # 领域智能分析
```

---

## 核心功能

### 🚀 双模式上传
| 模式 | 条件 | 处理引擎 | 流程 |
|------|------|---------|------|
| **本地模式** | 文件 < 1GB | Django + Pandas | 上传→预览→字段识别→确认导入 |
| **大数据模式** | 文件 ≥ 1GB | HDFS + PySpark | 上传→WebHDFS→PySpark分析→MySQL |

自动检测文件大小，≥1GB 自动切换为大数据模式。

### 🧠 ML 深度数据分析引擎
无需 scikit-learn，纯 NumPy/Pandas 实现，提供：

| 分析维度 | 说明 |
|---------|------|
| 📊 描述性统计 | 行列数、内存、密度、重复率、缺失率 |
| 📉 数值分布 | 均值/中位数/IQR/偏度/峰度/变异系数/分布类型分类 |
| 🔍 双重异常检测 | IQR + Z-Score 联合检测 |
| 📈 相关性矩阵 | Pearson 相关系数 + 强相关对自动识别 |
| 🏷️ 分类列分析 | 频率分布、熵、基数分类 |
| ❌ 缺失值分析 | 连续缺失判断 + 智能填充建议 |
| 💡 ML 特征建议 | 基于数据特征自动推荐算法和处理策略 |
| 🤖 聚类分析 | K-Means 纯 NumPy 实现 |
| 🎯 分类分析 | KNN 纯 NumPy 实现 |
| 📈 回归分析 | Ridge 线性回归纯 NumPy 实现 |

### 🏠 数据驾驶舱
- 系统统计卡片（数据集总数 / 总行数）
- 数据集概览网格（行数/列数/状态/领域标签）
- 对比分析抽屉（多数据集 KPI 对比）
- 30秒自动刷新 + 手动刷新

### 🔗 数据集交叉关联分析
- 自动发现多数据集共同列与候选关联键
- 列集合 Jaccard 相似度与跨数据集数值相关性
- 行级样本重叠率估算
- 智能 Join 类型与关联键推荐
- 前端弹窗一键选择数据集并展示关联报告

### 🔬 领域智能分析
- 全局 KPI（总用户数 / 订单数 / GMV / 转化率）
- 4 大维度：销售概览 / 用户行为 / 商品热度 / 转化漏斗
- 7×24 活跃时段热力图
- 异常检测（移动平均 + 3σ）
- AI 深度解读（经营总结 / 风险预警 / 分层洞察 / 运营建议）
- 多格式报告导出（Markdown / HTML / Word / PDF）

### 🔐 用户认证
- JWT 双 Token（access 30min + refresh 7天）
- 登录/注册双模式
- 密码强度实时检测

---

## 后端 API 端点

| 端点 | 功能 |
|------|------|
| `/api/import/upload/` | 普通模式文件上传 |
| `/api/import/preview/` | 数据预览（前100行） |
| `/api/import/confirm/` | 确认导入 |
| `/api/import/bigdata/upload/` | ★ 大数据模式上传（≥1GB → HDFS） |
| `/api/import/bigdata/task/<id>/status/` | ★ 大数据任务状态轮询 |
| `/api/ml/analyze/?dataset_id=<id>` | ★ ML深度数据分析 |
| `/api/datasets/cross-analyze/` | ★ 多数据集交叉关联分析 |
| `/api/datasets/` | 数据集列表CRUD |
| `/api/domain/analyze/<id>/` | 领域智能分析 |
| `/api/insights/generate/` | 触发智能分析报告 |
| `/api/insights/<id>/result/` | 分析结果 |
| `/api/insights/<id>/report/` | 完整报告 |
| `/api/export/report/<id>/` | 导出报告 |
| `/auth/login/` → `/auth/refresh/` | JWT 认证 |

---

## MySQL 核心表

| 表 | 说明 |
|----|------|
| `import_dataset` | 数据集管理 |
| `insights_report` | 智能分析报告 |
| `dashboard_dashboardconfig` | 动态大屏配置 |
| `analysis_dailybehaviorstats` | 行为统计 |
| `analysis_producthotness` | 商品热度 |
| `analysis_userportrait` | 用户画像 |
| `analysis_funnelanalysis` | 转化漏斗 |

---

## License

MIT
