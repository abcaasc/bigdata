#!/bin/bash
# Hadoop 单节点集群启动脚本
set -e

export JAVA_HOME=/usr/lib/jvm/java-8-openjdk-amd64
export HDFS_NAMENODE_USER=root
export HDFS_DATANODE_USER=root
export HDFS_SECONDARYNAMENODE_USER=root
export YARN_RESOURCEMANAGER_USER=root
export YARN_NODEMANAGER_USER=root

echo "✅ JAVA_HOME=$JAVA_HOME"

# 启动 SSH 服务（供后端远程调用）
echo "🚀 启动 SSH 服务..."
mkdir -p /var/run/sshd
/usr/sbin/sshd -D &
echo "✅ SSH 服务已启动 (端口 22)"

echo "🚀 启动 NameNode..."
$HADOOP_HOME/bin/hdfs --daemon start namenode
sleep 2

echo "🚀 启动 DataNode..."
$HADOOP_HOME/bin/hdfs --daemon start datanode
sleep 2

echo "🚀 启动 SecondaryNameNode..."
$HADOOP_HOME/bin/hdfs --daemon start secondarynamenode
sleep 2

echo "🚀 启动 ResourceManager..."
$HADOOP_HOME/bin/yarn --daemon start resourcemanager
sleep 2

echo "🚀 启动 NodeManager..."
$HADOOP_HOME/bin/yarn --daemon start nodemanager
sleep 2

echo "✅ Hadoop 集群已启动"
echo "   NameNode: http://localhost:9870"
echo "   YARN:     http://localhost:8088"
echo "   HDFS:     hdfs://localhost:9000"

# 创建 HDFS 目录
$HADOOP_HOME/bin/hdfs dfs -mkdir -p /user/root /data /ecommerce/raw_data 2>/dev/null || true
echo "📂 HDFS 目录已创建"

# 持续运行
tail -f /dev/null
