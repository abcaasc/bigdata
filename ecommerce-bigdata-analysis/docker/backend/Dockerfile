# ===== 电商大数据分析系统 — Django 后端 Dockerfile =====
FROM continuumio/miniconda3:latest

WORKDIR /app

# 安装系统依赖（Docker CLI 二进制 + SSH客户端）
RUN set -e \
    && apt-get update \
    && apt-get install -y --no-install-recommends openssh-client openssh-server curl ca-certificates \
    && ( \
        curl -fsSL --retry 3 --retry-delay 2 \
            https://download.docker.com/linux/static/stable/x86_64/docker-26.0.0.tgz \
            -o /tmp/docker.tgz \
        || curl -fsSL --retry 3 --retry-delay 2 \
            https://download.docker.com/linux/static/stable/x86_64/docker-25.0.0.tgz \
            -o /tmp/docker.tgz \
        || curl -fsSL --retry 3 --retry-delay 2 \
            https://download.docker.com/linux/static/stable/x86_64/docker-24.0.7.tgz \
            -o /tmp/docker.tgz \
        || curl -fsSL --retry 3 --retry-delay 2 \
            https://mirrors.aliyun.com/docker-ce/linux/static/stable/x86_64/docker-26.0.0.tgz \
            -o /tmp/docker.tgz \
    ) \
    && tar -xzf /tmp/docker.tgz -C /usr/local/bin/ --strip-components=1 docker/docker \
    && rm /tmp/docker.tgz \
    && docker --version \
    && rm -rf /var/lib/apt/lists/*

# conda 安装 mysqlclient 的二进制依赖（避免编译）
RUN conda install -y -c conda-forge mysqlclient numpy pandas scipy pyarrow \
    && conda clean -afy

# pip 安装其他 Python 包
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -i https://pypi.tuna.tsinghua.edu.cn/simple -r requirements.txt

# 复制后端代码
COPY backend/ .

# 复制启动脚本
COPY docker/backend/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/entrypoint.sh"]
