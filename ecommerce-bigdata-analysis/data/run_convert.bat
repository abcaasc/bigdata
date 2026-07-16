@echo off
cd /d "c:\Users\33753\Desktop\毕设\ecommerce-bigdata-analysis"

REM 找到CSV文件
for %%f in ("data\real_data\*.csv") do (
    echo 找到文件: %%f
    python data\convert_sales_to_behavior.py --input "%%f" --output "data\generated\user_behavior.csv" --records 200000
    goto :done
)

:done
echo.
echo 转换完成！
pause
