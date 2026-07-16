@echo off
chcp 65001 >nul
cd /d "c:\Users\33753\Desktop\毕设\ecommerce-bigdata-analysis"

echo ========== 转换销售数据 ==========
echo 输入: C:\Users\33753\Desktop\毕设\淘宝双十一数据\双十一销售数据
echo 输出: data\generated\user_behavior.csv

REM 尝试UTF-8编码
python data\convert_sales_to_behavior.py --input "c:\Users\33753\Desktop\毕设\淘宝双十一数据\双十一销售数据\*.csv" --output "data\generated\user_behavior.csv" --records 200000

echo.
echo 转换完成！
pause
