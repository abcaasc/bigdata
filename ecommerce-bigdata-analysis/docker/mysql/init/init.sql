-- 电商大数据分析系统 - MySQL 初始化脚本
-- Docker 首次启动时自动执行

CREATE DATABASE IF NOT EXISTS hive_metastore CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

-- 给 hive 用户授权
CREATE USER IF NOT EXISTS 'hive'@'%' IDENTIFIED BY 'bigdata@2024';
GRANT ALL PRIVILEGES ON hive_metastore.* TO 'hive'@'%';
FLUSH PRIVILEGES;
