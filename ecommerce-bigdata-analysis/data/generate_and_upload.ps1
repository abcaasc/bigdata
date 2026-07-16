# ========== PowerShell 脚本 ==========
# 在 Windows 宿主机执行
# 功能：生成数据 -> 传到虚拟机 -> 虚拟机上传 HDFS

Write-Host "========== 1. 生成 100 万条数据 =========="
Set-Location "c:\Users\33753\Desktop\毕设\ecommerce-bigdata-analysis"
python data/generate_data.py --output .\data\generated
Write-Host "数据生成完成！"

Write-Host ""
Write-Host "========== 2. 上传到虚拟机 =========="
# 需要先确认生成的CSV文件名
$csvFile = Get-ChildItem .\data\generated\*.csv | Select-Object -First 1
Write-Host "上传文件: $($csvFile.Name)"
scp $csvFile.FullName root@192.168.67.128:/tmp/ecommerce_data.csv
Write-Host "上传完成！"

Write-Host ""
Write-Host "========== 3. 在虚拟机中执行以下命令 =========="
Write-Host "ssh root@192.168.67.128"
Write-Host "su - hadoop"
Write-Host "hdfs dfs -mkdir -p /ecommerce/raw_data"
Write-Host "hdfs dfs -put -f /tmp/ecommerce_data.csv /ecommerce/raw_data/"
Write-Host "hdfs dfs -ls /ecommerce/raw_data/"
