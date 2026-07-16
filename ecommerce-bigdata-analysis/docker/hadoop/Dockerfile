# ===== Hadoop 单节点集群 Dockerfile =====
# 使用 Ubuntu + 清华源
FROM ubuntu:22.04

LABEL description="Hadoop 单节点集群 (伪分布式) + PySpark"

# 使用清华源 + 安装 OpenJDK + Python3 + SSH
RUN sed -i 's/archive.ubuntu.com/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list \
    && sed -i 's/security.ubuntu.com/mirrors.tuna.tsinghua.edu.cn/g' /etc/apt/sources.list \
    && apt-get update && apt-get install -y --no-install-recommends \
       openjdk-8-jdk curl ssh python3 python3-pip python3-dev \
    && rm -rf /var/lib/apt/lists/*

# 设置 JAVA_HOME
ENV JAVA_HOME=/usr/lib/jvm/java-8-openjdk-amd64
ENV PATH=$PATH:$JAVA_HOME/bin:/usr/local/bin

# 从清华镜像源下载 Hadoop 3.3.6
ENV HADOOP_VERSION=3.3.6
ENV HADOOP_HOME=/opt/hadoop
ENV HADOOP_CONF_DIR=$HADOOP_HOME/etc/hadoop
ENV PATH=$PATH:$HADOOP_HOME/bin:$HADOOP_HOME/sbin

RUN curl -fsSL \
    "https://mirrors.tuna.tsinghua.edu.cn/apache/hadoop/common/hadoop-${HADOOP_VERSION}/hadoop-${HADOOP_VERSION}.tar.gz" \
    -o /tmp/hadoop.tar.gz \
    && tar -xzf /tmp/hadoop.tar.gz -C /opt/ \
    && mv /opt/hadoop-${HADOOP_VERSION} $HADOOP_HOME \
    && rm /tmp/hadoop.tar.gz

# 安装 PySpark 和 MySQL 驱动（pip 清华源）
RUN pip3 install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple \
    pyspark pandas pymysql requests && \
    ln -s /usr/local/bin/spark-submit /usr/local/bin/spark-submit 2>/dev/null || true

# 下载 MySQL JDBC 驱动
RUN curl -fsSL "https://repo1.maven.org/maven2/mysql/mysql-connector-java/8.0.33/mysql-connector-java-8.0.33.jar" \
    -o /opt/hadoop/share/hadoop/common/mysql-connector-java-8.0.33.jar 2>/dev/null || \
    echo "MySQL JDBC 驱动下载失败（非必需）"

# SSH 免密配置 + 密码认证
RUN ssh-keygen -t rsa -P '' -f ~/.ssh/id_rsa \
    && cat ~/.ssh/id_rsa.pub >> ~/.ssh/authorized_keys \
    && chmod 600 ~/.ssh/authorized_keys \
    && mkdir -p /var/run/sshd \
    && echo "StrictHostKeyChecking no" >> /etc/ssh/ssh_config \
    && echo "root:hadoop" | chpasswd \
    && sed -i 's/#PermitEmptyPasswords no/PermitEmptyPasswords yes/' /etc/ssh/sshd_config \
    && sed -i 's/#PasswordAuthentication yes/PasswordAuthentication yes/' /etc/ssh/sshd_config \
    && sed -i 's/PasswordAuthentication no/PasswordAuthentication yes/' /etc/ssh/sshd_config \
    && echo "PermitRootLogin yes" >> /etc/ssh/sshd_config

# 将 JAVA_HOME 写入 hadoop-env.sh
RUN echo "export JAVA_HOME=$JAVA_HOME" >> $HADOOP_CONF_DIR/hadoop-env.sh \
    && echo "export HDFS_NAMENODE_USER=root" >> $HADOOP_CONF_DIR/hadoop-env.sh \
    && echo "export HDFS_DATANODE_USER=root" >> $HADOOP_CONF_DIR/hadoop-env.sh \
    && echo "export HDFS_SECONDARYNAMENODE_USER=root" >> $HADOOP_CONF_DIR/hadoop-env.sh \
    && echo "export YARN_RESOURCEMANAGER_USER=root" >> $HADOOP_CONF_DIR/yarn-env.sh \
    && echo "export YARN_NODEMANAGER_USER=root" >> $HADOOP_CONF_DIR/yarn-env.sh

# Hadoop 配置：伪分布式
COPY docker/hadoop/core-site.xml $HADOOP_CONF_DIR/
COPY docker/hadoop/hdfs-site.xml $HADOOP_CONF_DIR/
COPY docker/hadoop/mapred-site.xml $HADOOP_CONF_DIR/
COPY docker/hadoop/yarn-site.xml $HADOOP_CONF_DIR/

# 格式化 NameNode
RUN $HADOOP_HOME/bin/hdfs namenode -format -force || echo "Namenode 已格式化"

# 启动脚本 + 流水线脚本
COPY docker/hadoop/start-hadoop.sh /start-hadoop.sh
COPY docker/hadoop/run_pipeline.sh /run_pipeline.sh
RUN chmod +x /start-hadoop.sh /run_pipeline.sh

EXPOSE 9870 8088 9000 9864 19888 22

CMD ["/start-hadoop.sh"]
