# PowerShell 脚本：上传数据到虚拟机并导入 HDFS

Write-Host "========== 1. 上传到虚拟机 =========="
$localFile = "c:\Users\33753\Desktop\毕设\ecommerce-bigdata-analysis\data\generated\user_behavior.csv"
scp $localFile root@192.168.67.128:/tmp/

Write-Host ""
Write-Host "========== 2. 在虚拟机中执行以下命令 =========="
Write-Host ""
Write-Host "ssh root@192.168.67.128"
Write-Host "su - hadoop"
Write-Host "source ~/.bashrc"
Write-Host "hdfs dfs -mkdir -p /ecommerce/raw_data"
Write-Host "hdfs dfs -put -f /tmp/user_behavior.csv /ecommerce/raw_data/"
Write-Host "hdfs dfs -ls /ecommerce/raw_data/"
Write-Host ""
Write-Host "========== 3. 然后执行 PySpark 任务 =========="
