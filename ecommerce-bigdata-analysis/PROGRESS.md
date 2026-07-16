# 项目进度记录

> 最后更新：2026年6月30日 (Docker API 修复+单元测试+交叉关联分析)

## 已完成

### 项目搭建
- [x] Django 后端（7 个 apps：users/api/dashboard/analysis/insights/import/export）
- [x] Vue3+ECharts 前端（11 种图表组件，Element Plus 组件库）
- [x] PySpark 6 个分布式计算作业
- [x] Docker Compose 部署（MySQL + Hadoop + Backend + Frontend）

### Docker 容器化部署 (2026-06-30)
- [x] `docker-compose.yml`：4 个服务编排
- [x] `docker/hadoop/Dockerfile`：Ubuntu 22.04 + Hadoop 3.3.6 + PySpark 4.x
- [x] `docker/backend/Dockerfile`：Miniconda + Django + paramiko
- [x] `docker/frontend/Dockerfile`：Node 构建 + Nginx 运行
- [x] 共享卷 `hdfs-upload-data`：backend↔hadoop 文件交换
- [x] WebHDFS REST API 上传 + `docker exec` 触发流水线

### 大数据模式上传 (2026-06-30)
- [x] 前端大数据模式开关（自动检测 ≥1GB 切换）
- [x] 后端 `bigdata_upload()`：接收文件 → WebHDFS → PySpark
- [x] 后端 `bigdata_task_status()`：进度轮询
- [x] `docker/hadoop/run_pipeline.sh`：HDFS put + spark-submit + MySQL 写入
- [x] `pyspark-jobs/bigdata_analysis.py`：综合分析流水线（清洗+分析+导出）
- [x] 前端管道式进度展示（上传HDFS→分析中→写入数据库→完成）

### ML 深度数据分析引擎 (2026-06-30)
- [x] `backend/apps/import/services/ml_engine.py`：纯 Numpy/Pandas
- [x] 描述性统计（行列数/内存/密度/缺失/重复）
- [x] 数值深度分析（均值/中位数/IQR/偏度/峰度/分布分类）
- [x] 双重异常检测（IQR + Z-Score 联合）
- [x] Pearson 相关性矩阵 + 强相关对识别
- [x] 分类列分析（频率/熵/基数）
- [x] 缺失值模式分析（连续缺失判断 + 填充建议）
- [x] ML 特征建议（降维/编码/平衡采样等）
- [x] API 端点 `GET /api/ml/analyze/`
- [x] 前端 ML分析按钮 + 完整报告弹窗

### 前端审计与修复 (2026-06-30)
- [x] Token 刷新路径修复（缺少 `/api` 前缀）
- [x] DomainAnalysis 原生 fetch 替换为 Axios（带 JWT Token）
- [x] 硬编码默认 dataset_id=7 移除
- [x] 上传/删除后列表不刷新修复
- [x] `Math.round(undefined)` NaN 兜底
- [x] 大数据轮询添加重试上限（15分钟超时）
- [x] 动态 import 改为静态 import
- [x] Dashboard 上传弹窗合并到统一上传页

### HDFS 操作服务 (2026-06-30)
- [x] `hdfs_service.py`：WebHDFS API 上传
- [x] 共享卷 + `hdfs dfs -put` 回退策略
- [x] `docker exec` 触发 Hadoop 容器流水线
- [x] MySQL 等待 + 结果验证

### Bug 修复（之前）
- [x] Pinia 未注册导致白屏（P0 问题）
- [x] usePageData 初始值为 null 导致 v-for 崩溃
- [x] Django 后端意外停止修复
- [x] KPI 数据重复/错位修复
- [x] 热力图数据格式不匹配修复
- [x] 导出 API 路径错误修复
- [x] ReportGenerator 旧方法调用导致 500 错误修复
- [x] PySpark 全局变量清理问题
- [x] export_to_mysql.py 字段映射对齐
- [x] 修复 18+ 个完整问题
- [x] CSV 智能读取（自动编码+分隔符检测）
- [x] 上传文件 null 字节校验放宽

### 核心功能（之前）

#### 数据驾驶舱
- [x] 系统统计卡片（数据集总数/总行数）
- [x] 数据集概览网格（行数/列数/状态/领域标签）
- [x] 对比分析抽屉（多数据集 KPI 对比）
- [x] 30秒自动刷新 + 手动刷新
- [x] 空状态引导

#### 领域智能分析
- [x] 全局 KPI + 4 大维度折叠面板
- [x] 销售概览（GMV 趋势折线图 + 品类营收玫瑰图）
- [x] 用户行为（DAU 趋势折线图 + 新老用户对比柱状图）
- [x] 商品热度（TOP12 柱状图 + 排行榜表格）
- [x] 转化漏斗（全链路漏斗图 + 流失分析表）
- [x] 7×24 活跃时段热力图
- [x] AI 深度解读（经营总结/风险预警/分层洞察/运营建议/复盘建议）
- [x] 多格式报告导出（Markdown/HTML/Word/PDF）
- [x] 异常检测（移动平均 + 3σ）

#### 用户认证
- [x] JWT 双 Token 认证（access 30min + refresh 7天）
- [x] 登录/注册双模式
- [x] 密码强度实时检测
- [x] 登录限流（IP 级，5次失败锁定30分钟）
- [x] 登录日志（UA/设备类型）

#### 安全加固
- [x] 敏感信息脱敏（`.env` + `.gitignore`）
- [x] 文件上传安全（扩展名白名单 / Magic Number / 空文件检测）
- [x] 统一错误码体系（40001~50102）
- [x] Trace ID 全链路追踪
- [x] JSON 日志轮转

## 待办（可选）
- [x] 单元测试覆盖
- [x] PySpark 流水线全自动执行（无需手动触发）
- [x] 大数据模式文件上传后的自动预览
- [x] 更多 ML 算法（聚类/分类/回归）
- [x] 数据集之间的自动关联分析

## 最新变更（2026-06-30）
- 修复后端容器 Docker CLI 版本（24.0.7 → 26.1.0），解决 `client version 1.43 is too old` 错误
- 新增 `backend/apps/import/services/cross_analysis.py`：多数据集关联键发现、列相似度、跨数据集数值相关性、Join 建议
- 新增 `POST /api/datasets/cross-analyze/` 后端接口与前端数据集列表「交叉分析」弹窗
- 新增 `backend/apps/import/tests.py` 单元测试，覆盖 ML 引擎、数据质量、领域分类、交叉分析服务
