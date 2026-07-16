$base = "c:\Users\33753\Desktop\毕设\ecommerce-bigdata-analysis"
$dirs = @(
    "backend\apps\datasets",
    "backend\apps\imports", 
    "backend\apps\domain_classifier",
    "backend\apps\dynamic_dashboard",
    "backend\apps\analysis_engine",
    "backend\apps\exports",
    "frontend\src\views\dynamic",
    "frontend\src\components\charts",
    "frontend\src\components\export",
    "frontend\src\components\report"
)
foreach ($d in $dirs) {
    New-Item -ItemType Directory -Path "$base\$d" -Force | Out-Null
}
Write-Host "目录创建完成"
