# 使用真实数据集（双十一销售数据）

> 已成功导入！当前系统后端直接使用这些数据进行测试和展示。

## 数据位置

```
c:\Users\33753\Desktop\毕设\淘宝双十一数据\双十一销售数据\双十一销售数据.csv
```

## 导入方式

已通过 Django 管理命令导入 MySQL：
```powershell
cd c:\Users\33753\Desktop\毕设\ecommerce-bigdata-analysis\backend
python manage.py load_test_data
```

该命令自动完成：
1. 从 CSV 读取 27,598 条商品销售记录
2. 创建测试用户（含不同密码用于登录测试）
3. 生成 50 个热门商品（`ProductHotness`）
4. 生成 35 条日行为统计（`DailyBehaviorStats`）
5. 生成 4 级漏斗数据（`FunnelAnalysis`）
6. 生成 187 条用户画像（`UserPortrait`）
7. 生成 25 条留存数据（`UserRetention`）
8. 生成 19 条大屏聚合缓存（`DashboardAggregation`）

> **注意**：导入后使用系统前，需通过前端登录页注册账号或使用测试账号。

## 如果需要导入到 Hive（虚拟机大数据处理）

### 1. 上传 CSV 到虚拟机
```bash
scp "c:\Users\33753\Desktop\毕设\淘宝双十一数据\双十一销售数据\双十一销售数据.csv" root@192.168.67.128:/tmp/
```

### 2. 导入 HDFS
```bash
hdfs dfs -mkdir -p /ecommerce/raw_data
hdfs dfs -put -f /tmp/双十一销售数据.csv /ecommerce/raw_data/
```

### 3. 执行 PySpark 流水线
```bash
cd /root/ecommerce-bigdata-analysis
bash hadoop-scripts/deploy_vm.sh
```

## 数据格式要求

| 字段 | 类型 | 说明 |
|------|------|------|
| `user_id` | BIGINT | 用户 ID |
| `item_id` | BIGINT | 商品 ID |
| `category_id` | BIGINT | 品类 ID |
| `behavior_type` | STRING | 行为类型(pv/click/cart/buy) |
| `timestamp` | BIGINT | 时间戳（秒级） |
| `province` | STRING | 省份 |
| `city` | STRING | 城市 |

CSV 编码必须为 UTF-8。
