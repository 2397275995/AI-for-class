@echo off
chcp 65001 >nul
set "PATH=C:\Program Files\nodejs;%PATH%"
echo 启动后端服务...
cd /d "%~dp0backend"
start "Backend" cmd /k "python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000"
timeout /t 3 /nobreak >nul
echo 启动前端服务...
cd /d "%~dp0frontend"
start "Frontend" cmd /k "npm run dev"
echo.
echo 后端: http://localhost:8000/docs
echo 前端: http://localhost:5173
echo 演示账号: teacher/123456 或 student1/123456
pause
