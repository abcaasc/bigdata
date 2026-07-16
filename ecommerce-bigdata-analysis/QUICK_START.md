# 快速启动指南

## Docker 部署（推荐）

```powershell
cd C:\Users\33753\Desktop\毕设\ecommerce-bigdata-analysis
docker compose up -d
```

首次启动会自动构建镜像，等待约 3-5 分钟。

## 访问地址

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端页面 | http://localhost | Vue 3 + Nginx |
| 后端 API | http://localhost:8000/api/ | Django REST Framework |
| HDFS 管理 | http://localhost:9870 | Hadoop NameNode UI |
| YARN 监控 | http://localhost:8088 | YARN ResourceManager UI |

## 登录说明

1. 访问 http://localhost → 自动跳转登录页
2. **注册新账号**（密码需 8 位以上，含大小写字母+数字）
3. 注册成功自动登录，进入数据驾驶舱

## 导航说明

| 菜单 | 页面 | 功能 |
|------|------|------|
| 🏠 数据驾驶舱 | `/` | 系统总览 + 对比分析 |
| 📁 数据上传 | `/upload` | ★ 上传文件（含大数据模式） |
| 📋 数据集列表 | `/datasets` | ★ 查看/删除/ML分析/交叉分析 |
| 🔬 领域分析 | `/analysis/<id>` | 智能分析大屏 |

## 核心功能

### 数据上传
- **普通模式**（< 1GB）：上传 → 预览 → 字段识别 → 确认导入
- **大数据模式**（≥ 1GB）：自动切换，走 HDFS + PySpark 分析

### ML 深度分析
进入 **数据集列表** → 点击 **"ML分析"** 按钮 → 查看完整报告
（异常检测、相关性矩阵、数值分布、特征建议、K-Means 聚类、KNN 分类、Ridge 回归）

### 数据集交叉分析
进入 **数据集列表** → 点击 **"交叉分析"** 按钮 → 选择至少两个数据集 → 查看关联键、共同列、Join 建议

### 领域分析
进入 **数据集列表** → 点击 **"分析"** → 或者从驾驶舱卡片进入

## 常见命令

```powershell
# 查看服务状态
docker compose ps

# 查看日志
docker logs ecommerce-backend --tail 50
docker logs ecommerce-hadoop --tail 50

# 重启服务
docker compose restart backend frontend

# 停止所有
docker compose down

# 重新构建
docker compose build

# 运行单元测试（在 backend 容器内）
docker exec ecommerce-backend python manage.py test apps.import
```
