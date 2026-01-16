@echo off
chcp 65001 >nul
echo ========================================
echo   CNews 后端服务启动脚本
echo ========================================
echo.

:: 检查端口 8000 是否被占用
echo [1] 检查端口 8000...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000.*LISTENING"') do (
    echo     发现进程占用端口: PID=%%a
    echo     正在终止进程...
    taskkill /F /PID %%a >nul 2>&1
    timeout /t 1 >nul
)
echo     端口 8000 已就绪

:: 清理 Python 缓存
echo.
echo [2] 清理 Python 缓存...
if exist "__pycache__" rd /s /q "__pycache__" 2>nul
if exist "services\__pycache__" rd /s /q "services\__pycache__" 2>nul
if exist "routers\__pycache__" rd /s /q "routers\__pycache__" 2>nul
if exist "models\__pycache__" rd /s /q "models\__pycache__" 2>nul
if exist "utils\__pycache__" rd /s /q "utils\__pycache__" 2>nul
if exist "crawler\__pycache__" rd /s /q "crawler\__pycache__" 2>nul
echo     缓存已清理

:: 启动服务
echo.
echo [3] 启动后端服务...
echo ========================================
echo.
python main.py
