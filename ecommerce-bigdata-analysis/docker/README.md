# 电商大数据分析系统 — Docker 快速部署

## 前置条件

- [Docker Desktop](https://www.docker.com/products/docker-desktop/)（Windows/Mac）
- 或 Docker Engine + Docker Compose（Linux）
- 至少 8GB 可用内存（推荐 16GB）

## 一键启动

```powershell
# 在项目根目录执行
docker compose up -d
```

等待 2-3 分钟让所有服务就绪，然后访问 **http://localhost** 即可。

## 一键停止

```powershell
docker compose down
```

## 各服务访问地址

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端页面 | http://localhost | 电商分析系统 |
| Django API | http://localhost:8000/api/ | 后端接口 |
| MySQL | localhost:3307 | 数据库（root / bigdata@2024） |
| HDFS NameNode | http://localhost:9870 | HDFS 管理界面 |
| HDFS DataNode | http://localhost:9864 | 数据节点状态 |
| Spark Master | http://localhost:8080 | Spark 集群管理 |
| Hive | localhost:10000 | Hive JDBC 服务 |
| Hive Metastore | localhost:9083 | Hive 元数据服务 |

## 提交 Spark 作业

```powershell
# 提交 PySpark 作业到集群
docker exec ecommerce-spark-master spark-submit \
  --master spark://spark-master:7077 \
  --deploy-mode client \
  /opt/bitnami/spark/jobs/data_cleaning.py
```

或用项目提供的脚本：

```powershell
.\docker\submit-spark-job.ps1 pyspark-jobs\data_cleaning.py
```

## 查看日志

```powershell
# 查看所有服务日志
docker compose logs -f

# 查看单个服务日志
docker compose logs -f backend
docker compose logs -f spark-master
```

## 数据持久化

数据存储在 Docker 卷中，不会随容器删除而丢失：

```powershell
# 查看卷
docker volume ls | findstr ecommerce

# 彻底清除所有数据（危险！）
docker compose down -v
```

## 首次使用

1. 访问 http://localhost → 自动跳转登录页
2. 注册新账号（8位以上，含大小写字母+数字）
3. 登录后进入数据驾驶舱
4. 上传 CSV 数据文件，系统自动分析

## 系统架构

```
┌──────────┐    ┌──────────┐    ┌─────────────────────┐
│ 浏览器   │───→│ Nginx    │───→│ Django 后端          │
│ (用户)   │    │ (端口80) │    │ (端口8000)           │
└──────────┘    └──────────┘    └──┬──────┬──────┬─────┘
                                   │      │      │
                          ┌────────┘      │      └────────┐
                          ▼               ▼               ▼
                   ┌──────────┐    ┌──────────┐    ┌──────────┐
                   │ MySQL    │    │ HDFS     │    │ Spark    │
                   │ (主库)   │    │ (存储)   │    │ (计算)   │
                   └──────────┘    └──────────┘    └──────────┘
                          │
                          ▼
                   ┌──────────┐
                   │ Hive     │
                   │ (数仓)   │
                   └──────────┘
```
