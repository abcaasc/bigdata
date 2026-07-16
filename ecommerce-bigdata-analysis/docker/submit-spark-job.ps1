# ===== 提交 PySpark 作业到 Docker Spark 集群 =====
# 用法: .\docker\submit-spark-job.ps1 pyspark-jobs\data_cleaning.py
param(
    [Parameter(Mandatory=$true)]
    [string]$JobFile
)

$jobName = Split-Path $JobFile -Leaf
Write-Host "🚀 提交 Spark 作业: $jobName" -ForegroundColor Cyan

docker exec ecommerce-spark-master spark-submit `
    --master spark://spark-master:7077 `
    --deploy-mode client `
    --name "$jobName" `
    /opt/bitnami/spark/jobs/$jobName

Write-Host "✅ 作业完成" -ForegroundColor Green
