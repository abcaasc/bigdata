"""
HDFS 操作服务
=============
提供文件上传到 HDFS 和触发 PySpark 分析流水线的功能。
使用 WebHDFS REST API 上传文件，通过 docker exec 触发 Hadoop 容器中的分析流水线。
"""

import os
import io
import json
import time
import subprocess
import logging
import requests
from datetime import datetime

logger = logging.getLogger(__name__)

# ==================== 配置 ====================
HADOOP_CONTAINER = 'ecommerce-hadoop'      # Hadoop 容器名（供 docker exec 使用）

WEBHDFS_PORT = 9870                        # NameNode Web UI 端口
WEBHDFS_BASE = f'http://hadoop:{WEBHDFS_PORT}/webhdfs/v1'

HDFS_RAW_DATA_DIR = '/ecommerce/raw_data'  # HDFS 原始数据目录

SHARED_VOLUME_DIR = '/app/hdfs_upload'     # 后端容器内的共享卷挂载点
HADOOD_SHARED_DIR = '/data/upload'         # Hadoop 容器内的共享卷挂载点

MYSQL_HOST = 'mysql'
MYSQL_PORT = 3306
MYSQL_USER = 'root'
MYSQL_PASSWORD = 'bigdata@2024'
MYSQL_DATABASE = 'ecommerce'


def _run_hadoop_cmd(command, timeout=600):
    """通过 Docker socket 在 Hadoop 容器上执行命令"""
    try:
        result = subprocess.run(
            ['docker', 'exec', HADOOP_CONTAINER, 'bash', '-c', command],
            capture_output=True, text=True, timeout=timeout
        )
        exit_code = result.returncode
        output = result.stdout
        error = result.stderr
        if exit_code != 0:
            logger.warning(f'Hadoop命令失败 (exit={exit_code}): {error[:300]}')
        return exit_code == 0, output, error
    except subprocess.TimeoutExpired:
        logger.error(f'Hadoop 命令超时 ({timeout}s): {command[:100]}')
        return False, '', f'执行超时 ({timeout}s)'
    except Exception as e:
        logger.error(f'Hadoop 命令执行异常: {e}')
        return False, '', str(e)


def _webhdfs_mkdir(path):
    """通过 WebHDFS API 创建 HDFS 目录"""
    url = f'{WEBHDFS_BASE}{path}?op=MKDIRS'
    try:
        resp = requests.put(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            return data.get('boolean', False)
        return False
    except Exception as e:
        logger.error(f'WebHDFS 创建目录失败 {path}: {e}')
        return False


def _webhdfs_upload(hdfs_path, local_content, overwrite=True):
    """通过 WebHDFS API 上传文件到 HDFS

    流程：
    1. PUT 请求获取 DataNode 重定向地址
    2. 将文件内容 PUT 到重定向地址
    """
    # 确保目录存在
    dir_path = os.path.dirname(hdfs_path)
    _webhdfs_mkdir(dir_path)

    # Step 1: 获取 DataNode 写入地址
    create_url = f'{WEBHDFS_BASE}{hdfs_path}?op=CREATE&overwrite={str(overwrite).lower()}&noredirect=false'
    try:
        resp = requests.put(create_url, timeout=10, allow_redirects=False)
        if resp.status_code in (307, 308):
            redirect_url = resp.headers.get('Location', '')
            if redirect_url:
                # 兼容 Docker 内部网络：将 hostname 替换为 container name
                from urllib.parse import urlparse
                parsed = urlparse(redirect_url)
                datanode_host = parsed.hostname
                # 尝试直接上传到重定向地址
                try:
                    content_data = local_content if isinstance(local_content, bytes) else local_content.encode('utf-8')
                    upload_resp = requests.put(
                        redirect_url,
                        data=content_data,
                        timeout=60,
                        headers={'Content-Type': 'application/octet-stream'}
                    )
                    if upload_resp.status_code in (200, 201):
                        logger.info(f'WebHDFS 上传成功: {hdfs_path} (通过重定向)')
                        return True
                except Exception:
                    pass

        # 如果重定向方式失败，回退到完整 URL
        content_data = local_content if isinstance(local_content, bytes) else local_content.encode('utf-8')
        resp = requests.put(
            create_url,
            data=content_data,
            timeout=120,
            headers={'Content-Type': 'application/octet-stream'}
        )
        success = resp.status_code in (200, 201, 307)
        if success:
            logger.info(f'WebHDFS 上传成功: {hdfs_path}')
        else:
            logger.error(f'WebHDFS 上传失败: {resp.status_code} {resp.text[:200]}')
        return success
    except Exception as e:
        logger.error(f'WebHDFS 上传异常: {e}')
        return False


def upload_file_to_hdfs(task_id, file_path, original_filename):
    """将文件上传到 HDFS

    策略：
    1. 先尝试 WebHDFS REST API（纯 HTTP，最简洁）
    2. 如果 WebHDFS 失败，回退到共享卷 + SSH hdfs dfs -put

    返回: (success: bool, hdfs_path: str, message: str)
    """
    hdfs_filename = f'{task_id}_{original_filename}'
    hdfs_path = f'{HDFS_RAW_DATA_DIR}/{hdfs_filename}'

    # 策略 1: WebHDFS API 上传
    try:
        with open(file_path, 'rb') as f:
            content = f.read()
        logger.info(f'尝试 WebHDFS 上传: {hdfs_path} ({len(content)} bytes)')
        if _webhdfs_upload(hdfs_path, content):
            return True, hdfs_path, 'WebHDFS 上传成功'
    except Exception as e:
        logger.warning(f'WebHDFS 上传失败，回退到 SSH 方式: {e}')

    # 策略 2: 共享卷 + SSH hdfs dfs -put
    try:
        shared_filename = f'{task_id}_{original_filename}'
        shared_path = os.path.join(SHARED_VOLUME_DIR, shared_filename)
        os.makedirs(SHARED_VOLUME_DIR, exist_ok=True)

        # 复制文件到共享卷
        import shutil
        shutil.copy2(file_path, shared_path)
        logger.info(f'文件已复制到共享卷: {shared_path}')

        # 确保 HDFS 目录存在
        success, out, err = _run_hadoop_cmd(f'hdfs dfs -mkdir -p {HDFS_RAW_DATA_DIR}')
        if not success:
            logger.warning(f'创建 HDFS 目录失败: {err}')

        # 执行 hdfs dfs -put
        hdfs_cmd = f'hdfs dfs -put -f {HADOOD_SHARED_DIR}/{shared_filename} {hdfs_path}'
        success, out, err = _run_hadoop_cmd(hdfs_cmd, timeout=120)
        if not success:
            logger.error(f'HDFS put 失败: {err}')
            return False, hdfs_path, f'HDFS put 失败: {err[:200]}'

        logger.info(f'HDFS put 成功: {hdfs_path}')
        return True, hdfs_path, 'HDFS put 成功'
    except Exception as e:
        logger.error(f'共享卷上传失败: {e}')
        return False, hdfs_path, str(e)


def run_pyspark_pipeline(task_id, hdfs_path, original_filename):
    """触发 Hadoop 容器中的 PySpark 分析流水线

    流水线步骤：
    1. 运行 bigdata_analysis.py 完成清洗、分析和导出到 MySQL
    """
    pipeline_cmd = f'bash /run_pipeline.sh {task_id} {hdfs_path} {original_filename} {MYSQL_HOST} {MYSQL_PORT} {MYSQL_USER} {MYSQL_PASSWORD} {MYSQL_DATABASE}'

    success, out, err = _run_hadoop_cmd(pipeline_cmd, timeout=1800)  # 30分钟超时
    logger.info(f'PySpark 流水线完成, success={success}')
    if out:
        logger.info(f'流水线输出:\n{out[-2000:]}')  # 只保留最后部分
    if err:
        logger.warning(f'流水线错误:\n{err[-2000:]}')

    return success, out, err


def check_mysql_has_results():
    """检查 MySQL 中是否有分析结果"""
    import pymysql
    try:
        conn = pymysql.connect(
            host=MYSQL_HOST, port=MYSQL_PORT,
            user=MYSQL_USER, password=MYSQL_PASSWORD,
            database=MYSQL_DATABASE, charset='utf8mb4',
            connect_timeout=5
        )
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM daily_behavior_stats")
        count = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return count > 0
    except Exception as e:
        logger.warning(f'检查 MySQL 结果失败: {e}')
        return False


def wait_for_mysql_results(task_id, timeout=600, interval=5):
    """等待 PySpark 分析结果写入 MySQL"""
    start = time.time()
    while time.time() - start < timeout:
        try:
            import pymysql
            conn = pymysql.connect(
                host=MYSQL_HOST, port=MYSQL_PORT,
                user=MYSQL_USER, password=MYSQL_PASSWORD,
                database=MYSQL_DATABASE, charset='utf8mb4',
                connect_timeout=5
            )
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM daily_behavior_stats")
            count = cursor.fetchone()[0]
            cursor.execute("SELECT COUNT(*) FROM product_hotness")
            p_count = cursor.fetchone()[0]
            cursor.close()
            conn.close()

            if count > 0 and p_count > 0:
                return True, f'分析完成: behavior_stats={count}条, product_hotness={p_count}条'
            elapsed = int(time.time() - start)
            logger.info(f'等待分析结果... ({elapsed}s) behavior_stats={count}, product_hotness={p_count}')
        except Exception as e:
            elapsed = int(time.time() - start)
            logger.info(f'等待 MySQL 连接... ({elapsed}s) {e}')
        time.sleep(interval)

    return False, '等待超时'
