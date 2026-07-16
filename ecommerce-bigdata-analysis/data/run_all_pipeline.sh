#!/bin/bash
# =============================================
# 电商大数据分析 - 一键运行Pipeline
# 功能：依次执行所有PySpark任务
# 流程：数据生成 -> HDFS上传 -> 数据清洗 -> 用户分析 -> 画像 -> 热度 -> 漏斗
# 使用：./run_all_pipeline.sh [--skip-generate] [--skip-upload]
# =============================================

set -e  # 任何命令失败时退出

# ==================== 配置参数 ====================
# 项目根目录（脚本所在目录的上级目录）
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DATA_DIR="${PROJECT_DIR}/data"
PYSPARK_DIR="${PROJECT_DIR}/pyspark-jobs"
HADOOP_SCRIPT_DIR="${PROJECT_DIR}/hadoop-scripts/hdfs-ops"

# Spark提交配置
SPARK_MASTER="yarn"
SPARK_DEPLOY_MODE="cluster"
SPARK_DRIVER_MEMORY="2g"
SPARK_EXECUTOR_MEMORY="4g"
SPARK_EXECUTOR_CORES="2"
SPARK_NUM_EXECUTORS="4"

# 日志颜色
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# 任务计时
TOTAL_START_TIME=$(date +%s)


# ==================== 辅助函数 ====================

log_info() {
    echo -e "${GREEN}[INFO]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log_warn() {
    echo -e "${YELLOW}[WARN]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $(date '+%Y-%m-%d %H:%M:%S') - $1"
}

log_step() {
    echo ""
    echo -e "${CYAN}==============================================${NC}"
    echo -e "${CYAN}  步骤 $1: $2${NC}"
    echo -e "${CYAN}==============================================${NC}"
    echo ""
}


run_pyspark_job() {
    """
    运行PySpark任务
    参数：
      $1: 任务显示名称
      $2: Python脚本文件名
      $3: 额外Spark配置（可选）
    """
    local job_name="$1"
    local script_name="$2"
    local extra_config="${3:-}"
    local script_path="${PYSPARK_DIR}/${script_name}"

    log_step "$CURRENT_STEP" "$job_name"

    # 检查脚本是否存在
    if [ ! -f "$script_path" ]; then
        log_error "脚本文件不存在: $script_path"
        exit 1
    fi

    log_info "开始运行: $job_name"
    log_info "脚本路径: $script_path"

    # 构建spark-submit命令
    SPARK_CMD="spark-submit \
        --master ${SPARK_MASTER} \
        --deploy-mode ${SPARK_DEPLOY_MODE} \
        --driver-memory ${SPARK_DRIVER_MEMORY} \
        --executor-memory ${SPARK_EXECUTOR_MEMORY} \
        --executor-cores ${SPARK_EXECUTOR_CORES} \
        --num-executors ${SPARK_NUM_EXECUTORS} \
        --conf spark.sql.adaptive.enabled=true \
        --conf spark.dynamicAllocation.enabled=true \
        --conf spark.sql.parquet.compression.codec=snappy \
        ${extra_config} \
        ${script_path}"

    log_info "执行命令: $SPARK_CMD"

    # 记录开始时间
    local job_start=$(date +%s)

    # 执行任务
    if eval "$SPARK_CMD"; then
        local job_end=$(date +%s)
        local job_duration=$((job_end - job_start))
        log_info "${job_name} 完成！耗时: ${job_duration}s"
    else
        local job_end=$(date +%s)
        local job_duration=$((job_end - job_start))
        log_error "${job_name} 失败！耗时: ${job_duration}s"
        log_error "请检查日志，修复问题后重新运行"
        exit 1
    fi

    CURRENT_STEP=$((CURRENT_STEP + 1))
}


# ==================== 步骤函数 ====================

step_generate_data() {
    """步骤1: 生成模拟数据"""
    log_step "$CURRENT_STEP" "生成模拟数据"

    local gen_script="${DATA_DIR}/generate_data.py"
    if [ ! -f "$gen_script" ]; then
        log_error "生成脚本不存在: $gen_script"
        exit 1
    fi

    log_info "开始生成100万条电商用户行为模拟数据..."

    local job_start=$(date +%s)
    cd "$DATA_DIR"
    python generate_data.py

    if [ $? -eq 0 ]; then
        local job_end=$(date +%s)
        local job_duration=$((job_end - job_start))
        log_info "数据生成完成！耗时: ${job_duration}s"
    else
        log_error "数据生成失败"
        exit 1
    fi

    cd "$PROJECT_DIR"
    CURRENT_STEP=$((CURRENT_STEP + 1))
}


step_upload_to_hdfs() {
    """步骤2: 上传数据到HDFS"""
    log_step "$CURRENT_STEP" "上传数据到HDFS"

    local upload_script="${HADOOP_SCRIPT_DIR}/upload_to_hdfs.sh"
    if [ ! -f "$upload_script" ]; then
        log_error "上传脚本不存在: $upload_script"
        exit 1
    fi

    log_info "开始上传数据到HDFS..."

    local job_start=$(date +%s)
    bash "$upload_script"
    local job_end=$(date +%s)
    local job_duration=$((job_end - job_start))

    log_info "数据上传完成！耗时: ${job_duration}s"
    CURRENT_STEP=$((CURRENT_STEP + 1))
}


step_data_cleaning() {
    """步骤3: 数据清洗（ODS -> DWD）"""
    run_pyspark_job "数据清洗（ODS -> DWD）" "data_cleaning.py"
}


step_behavior_analysis() {
    """步骤4: 用户行为分析"""
    run_pyspark_job "用户行为分析（DAU/WAU/MAU/留存率）" "user_behavior_analysis.py"
}


step_user_portrait() {
    """步骤5: 用户画像构建"""
    run_pyspark_job "用户画像构建（RFM模型）" "user_portrait.py" \
        "--conf spark.sql.adaptive.coalescePartitions.enabled=true"
}


step_product_hotness() {
    """步骤6: 商品热度分析"""
    run_pyspark_job "商品热度分析" "product_hotness.py"
}


step_funnel_analysis() {
    """步骤7: 转化漏斗分析"""
    run_pyspark_job "转化漏斗分析" "funnel_analysis.py"
}


show_pipeline_summary() {
    """显示流水线执行摘要"""
    local total_end=$(date +%s)
    local total_duration=$((total_end - TOTAL_START_TIME))

    echo ""
    echo -e "${GREEN}==============================================${NC}"
    echo -e "${GREEN}  流水线执行完成！${NC}"
    echo -e "${GREEN}==============================================${NC}"
    echo ""
    echo "总耗时: ${total_duration}s"
    echo ""
    echo "执行的任务列表:"
    echo "  1. 生成模拟数据"
    echo "  2. 上传数据到HDFS"
    echo "  3. 数据清洗（ODS -> DWD）"
    echo "  4. 用户行为分析（DAU/WAU/MAU/留存率）"
    echo "  5. 用户画像构建（RFM模型）"
    echo "  6. 商品热度分析"
    echo "  7. 转化漏斗分析"
    echo ""
    echo "输出位置:"
    echo "  - Hive ODS层: ecommerce_ods.ods_user_behavior"
    echo "  - Hive DWD层: ecommerce_dwd.dwd_user_behavior_detail"
    echo "  - Hive DWS层: ecommerce_dws.*"
    echo "  - Hive ADS层: ecommerce_ads.*"
    echo ""
    echo "数据量统计:"
    echo "  - 模拟数据: 1,000,000 条用户行为记录"
    echo "  - 用户数: 10,000"
    echo "  - 商品数: 5,000"
    echo "  - 品类数: 100"
    echo ""
    echo "注意: 如果配置了MySQL连接，ADS层数据会自动同步到MySQL"
}


# ==================== 参数解析 ====================

SKIP_GENERATE=false
SKIP_UPLOAD=false

for arg in "$@"; do
    case $arg in
        --skip-generate)
            SKIP_GENERATE=true
            shift
            ;;
        --skip-upload)
            SKIP_UPLOAD=true
            shift
            ;;
        --help)
            echo "使用方法: ./run_all_pipeline.sh [选项]"
            echo ""
            echo "选项:"
            echo "  --skip-generate    跳过数据生成步骤（使用已有数据）"
            echo "  --skip-upload      跳过HDFS上传步骤（使用HDFS已有数据）"
            echo "  --help             显示此帮助信息"
            exit 0
            ;;
        *)
            log_warn "未知参数: $arg"
            ;;
    esac
done


# ==================== 主执行流程 ====================

main() {
    CURRENT_STEP=1

    echo ""
    echo -e "${CYAN}==============================================${NC}"
    echo -e "${CYAN}  电商大数据分析系统 - 一键运行Pipeline${NC}"
    echo -e "${CYAN}==============================================${NC}"
    echo ""
    echo "项目目录: $PROJECT_DIR"
    echo "Spark Master: $SPARK_MASTER"
    echo "部署模式: $SPARK_DEPLOY_MODE"
    echo "执行器配置: $SPARK_NUM_EXECUTORS executors x ${SPARK_EXECUTOR_CORES} cores, ${SPARK_EXECUTOR_MEMORY} each"
    echo ""
    echo "跳过数据生成: $SKIP_GENERATE"
    echo "跳过HDFS上传: $SKIP_UPLOAD"
    echo ""

    # 步骤1: 生成模拟数据（可跳过）
    if [ "$SKIP_GENERATE" = false ]; then
        step_generate_data
    else
        log_info "跳过数据生成步骤"
    fi

    # 步骤2: 上传到HDFS（可跳过）
    if [ "$SKIP_UPLOAD" = false ]; then
        step_upload_to_hdfs
    else
        log_info "跳过HDFS上传步骤"
    fi

    # 步骤3: 数据清洗
    step_data_cleaning

    # 步骤4: 用户行为分析
    step_behavior_analysis

    # 步骤5: 用户画像构建
    step_user_portrait

    # 步骤6: 商品热度分析
    step_product_hotness

    # 步骤7: 转化漏斗分析
    step_funnel_analysis

    # 显示摘要
    show_pipeline_summary
}


# 执行主函数
main "$@"
