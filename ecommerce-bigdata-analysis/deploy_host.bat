@echo off
chcp 65001 >nul
title 电商大数据分析系统 — 宿主机一键部署
color 0A

echo ╔═══════════════════════════════════════════════════════════╗
echo ║       电商大数据分析系统 — 宿主机一键部署                  ║
echo ║       支持参数: full ^| web ^| data ^| help               ║
echo ╚═══════════════════════════════════════════════════════════╝
echo.

set "PROJECT_DIR=%~dp0"
set "BACKEND_DIR=%PROJECT_DIR%backend"
set "FRONTEND_DIR=%PROJECT_DIR%frontend"

if "%1"=="help" goto :help
if "%1"=="" set "MODE=full"
if "%1"=="full" set "MODE=full"
if "%1"=="web" set "MODE=web"
if "%1"=="data" set "MODE=data"

:: ==================== 0. 检查依赖 ====================
:check_deps
echo [0/5] 检查环境依赖...

where python >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] 未找到 Python，请先安装 Python 3.10+
    pause
    exit /b 1
)

where node >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] 未找到 Node.js，请先安装 Node.js 18+
    pause
    exit /b 1
)

python -c "import django; print('Django', django.VERSION)" >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [INFO] 安装 Python 依赖...
    cd /d "%BACKEND_DIR%"
    pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
)

:: 检查 .env 配置文件
if not exist "%PROJECT_DIR%.env" (
    echo [INFO] 未找到 .env 文件，从模板创建...
    copy "%PROJECT_DIR%.env.example" "%PROJECT_DIR%.env" >nul
    echo [INFO] 请编辑 .env 文件填写实际数据库密码等配置
)
echo [OK] 环境检查通过
echo.

:: ==================== 1. 数据库迁移 ====================
if "%MODE%"=="web" goto :start_web
if "%MODE%"=="full" goto :migrate_db
if "%MODE%"=="data" goto :load_data
goto :start_web

:migrate_db
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  [1/5] 数据库迁移
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
cd /d "%BACKEND_DIR%"

python manage.py makemigrations --noinput
python manage.py migrate

echo [OK] 数据库迁移完成
echo.

:: ==================== 2. 导入测试数据 ====================
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  [2/5] 导入测试数据（从双十一销售数据CSV）
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

python manage.py load_test_data

echo [OK] 测试数据导入完成
echo.
goto :start_web

:: ==================== 仅导入数据 ====================
:load_data
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  仅导入测试数据
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
cd /d "%BACKEND_DIR%"
python manage.py migrate
python manage.py load_test_data
echo [OK] 数据导入完成
echo.
echo 请手动启动服务:
echo   后端: cd backend ^&^& python manage.py runserver 0.0.0.0:8000
echo   前端: cd frontend ^&^& npm run dev
pause
exit /b 0

:: ==================== 3. 启动后端 ====================
:start_web
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  [3/5] 启动 Django 后端 (端口 8000)
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

:: 检查旧进程并关闭
for /f "tokens=2 delims=," %%a in ('tasklist /fi "imagename eq python.exe" /nh /fo csv 2^>nul') do (
    taskkill /f /pid %%a >nul 2>&1
)

cd /d "%BACKEND_DIR%"
start "Django-Server" cmd /c "python manage.py runserver 0.0.0.0:8000"
timeout /t 3 /nobreak >nul

:: 验证启动
curl.exe -s http://127.0.0.1:8000/api/dashboard/overview/ >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo [OK] Django 后端启动成功 ^(http://127.0.0.1:8000^)
) else (
    echo [WARN] 后端正在启动中，请稍后检查...
)
echo.

:: ==================== 4. 安装前端依赖 ====================
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  [4/5] 安装前端依赖
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
cd /d "%FRONTEND_DIR%"

if not exist "node_modules" (
    npm install --registry=https://registry.npmmirror.com
) else (
    echo [OK] 前端依赖已安装，跳过
)
echo.

:: ==================== 5. 启动前端 ====================
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  [5/5] 启动 Vue 前端 (端口 3000)
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
start "Vue-DevServer" cmd /c "npm run dev"
timeout /t 3 /nobreak >nul

echo.
echo ╔═══════════════════════════════════════════════════════════╗
echo ║  ✅ 宿主机部署完成！                                      ║
echo ║                                                          ║
echo ║  前端地址: http://localhost:3000                          ║
echo ║  后端地址: http://127.0.0.1:8000                         ║
echo ║  API接口:  http://127.0.0.1:8000/api/                    ║
echo ║                                                          ║
echo ║  首次使用: 访问 http://localhost:3000 → 注册账号          ║
echo ║  或执行 .\deploy_host.bat data 导入测试数据               ║
echo ║                                                          ║
echo ║  按任意键查看启动状态...                                  ║
echo ╚═══════════════════════════════════════════════════════════╝
echo.
pause

:: 验证所有服务
echo.
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
echo  服务状态检查
echo ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

curl.exe -s http://127.0.0.1:8000/api/dashboard/overview/ >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo [OK]  后端服务   运行中 ^(http://127.0.0.1:8000^)
) else (
    echo [ERR] 后端服务   未响应
)

curl.exe -s http://127.0.0.1:3000 >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo [OK]  前端服务   运行中 ^(http://localhost:3000^)
) else (
    echo [ERR] 前端服务   未响应
)

echo.
echo 提示: 关闭窗口即可停止所有服务
echo.
goto :eof

:: ==================== 帮助 ====================
:help
echo 用法: deploy_host.bat [参数]
echo.
echo 参数说明:
echo   full      完整部署（默认）：迁移 → 导入数据 → 启动前后端
echo   web       仅启动前后端服务（已有数据时）
echo   data      仅导入测试数据
echo   help      显示此帮助
echo.
echo 完整流程:
echo   1. 虚拟机执行 bash hadoop-scripts/deploy_vm.sh
echo   2. 宿主机执行 deploy_host.bat
echo.
echo 快速启动（无需虚拟机，直接用测试数据）:
echo   deploy_host.bat full
echo.
pause
