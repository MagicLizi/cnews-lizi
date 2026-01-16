@echo off
REM CNews 舆情监控系统 Windows 打包脚本
REM 使用方法: build.bat [dev|prod]

chcp 65001 >nul
setlocal enabledelayedexpansion

echo ========================================
echo CNews 舆情监控系统 - 打包脚本
echo ========================================
echo.

REM 获取项目根目录
set "ROOT_DIR=%~dp0.."
cd /d "%ROOT_DIR%"

REM 检查参数
set "BUILD_MODE=%~1"
if "%BUILD_MODE%"=="" set "BUILD_MODE=prod"

echo [1/5] 清理旧的构建文件...
if exist "dist" rmdir /s /q dist
if exist "dist-electron" rmdir /s /q dist-electron
if exist "release" rmdir /s /q release
if exist "backend\dist" rmdir /s /q backend\dist
if exist "backend\build" rmdir /s /q backend\build

echo [2/5] 安装前端依赖...
call npm install
if errorlevel 1 (
    echo 错误: npm install 失败
    exit /b 1
)

echo [3/5] 构建前端...
call npm run build
if errorlevel 1 (
    echo 错误: 前端构建失败
    exit /b 1
)

echo [4/5] 打包 Python 后端...
cd backend

REM 检查是否有虚拟环境
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
) else (
    echo 警告: 未找到虚拟环境，使用系统 Python
)

REM 安装 PyInstaller
pip install pyinstaller -q

REM 打包
pyinstaller build.spec --clean --noconfirm
if errorlevel 1 (
    echo 错误: PyInstaller 打包失败
    cd ..
    exit /b 1
)

cd ..

echo [5/5] 打包 Electron 应用...
if "%BUILD_MODE%"=="dev" (
    echo 开发模式: 跳过 Electron 打包
) else (
    call npx electron-builder --win
    if errorlevel 1 (
        echo 错误: Electron 打包失败
        exit /b 1
    )
)

echo.
echo ========================================
echo 打包完成!
echo ----------------------------------------
if "%BUILD_MODE%"=="prod" (
    echo 安装包位置: release\
) else (
    echo 开发构建完成
)
echo ========================================

endlocal
