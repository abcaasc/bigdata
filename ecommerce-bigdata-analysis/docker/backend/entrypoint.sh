#!/bin/bash
# ===== Django 后端启动脚本 =====
set -e

echo "⏳ 等待 MySQL 就绪..."
# 使用 Python 检测 MySQL（无需 netcat）
until python -c "import pymysql; pymysql.connect(host='$DB_HOST', port=int('$DB_PORT'), user='$DB_USER', password='$DB_PASSWORD', database='$DB_NAME')" 2>/dev/null; do
  sleep 2
done
echo "✅ MySQL 就绪"

echo "⏳ 执行数据库迁移..."
python manage.py migrate --noinput

echo "⏳ 加载测试数据..."
python manage.py load_test_data --force 2>/dev/null || echo "  测试数据已存在或无需加载"

echo "⏳ 收集静态文件..."
python manage.py collectstatic --noinput 2>/dev/null || true

echo "🚀 启动 Django 服务 (端口 8000)"
exec python manage.py runserver 0.0.0.0:8000
