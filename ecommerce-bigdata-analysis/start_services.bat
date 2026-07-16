@echo off
chcp 65001 >nul
echo ========== 启动项目服务 ==========

:: 清理残留进程
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000 "') do (
  taskkill /f /pid %%a 2>nul
)
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":3000 "') do (
  taskkill /f /pid %%a 2>nul
)
timeout /t 2 /nobreak >nul

echo [1/2] 启动Django后端...
start "Django后端" cmd /c "cd /d c:\Users\33753\Desktop\毕设\ecommerce-bigdata-analysis\backend && python manage.py runserver 0.0.0.0:8000"

:: 等待后端就绪
echo 等待后端启动...
:wait_backend
timeout /t 2 /nobreak >nul
netstat -ano | findstr ":8000 " >nul
if errorlevel 1 goto wait_backend
echo [OK] Django后端已启动 (端口8000)

echo [2/2] 启动Vue前端...
start "Vue前端" cmd /c "cd /d c:\Users\33753\Desktop\毕设\ecommerce-bigdata-analysis\frontend && npx vite --port 3000 --host 0.0.0.0"

:: 等待前端就绪
:wait_frontend
timeout /t 2 /nobreak >nul
netstat -ano | findstr ":3000 " >nul
if errorlevel 1 goto wait_frontend
echo [OK] Vue前端已启动 (端口3000)

echo.
echo ========================================
echo  后端: http://localhost:8000
echo  前端: http://localhost:3000
echo  浏览器打开 http://localhost:3000
echo ========================================
echo.
echo 提示: 关闭此窗口不会影响已启动的服务。
echo 如需停止服务，请在任务管理器中结束对应进程。
echo.
echo 按任意键查看服务状态...
pause >nul

:: 显示进程
tasklist /fi "PID eq 0" 2>nul
echo.
echo 后端进程: 
for /f "tokens=2" %%a in ('netstat -ano ^| findstr ":8000 "') do (
  for /f "tokens=2" %%b in ('tasklist /fi "PID eq %%a" /nh') do echo   %%b
)
echo 前端进程:
for /f "tokens=2" %%a in ('netstat -ano ^| findstr ":3000 "') do (
  for /f "tokens=2" %%b in ('tasklist /fi "PID eq %%a" /nh') do echo   %%b
)
pause
