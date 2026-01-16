#!/bin/bash
# CNews 舆情监控系统 macOS/Linux 打包脚本
# 使用方法: ./build.sh [dev|prod]

set -e

echo "========================================"
echo "CNews 舆情监控系统 - 打包脚本"
echo "========================================"
echo ""

# 获取项目根目录
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

# 获取构建模式
BUILD_MODE="${1:-prod}"

echo "[1/5] 清理旧的构建文件..."
rm -rf dist dist-electron release backend/dist backend/build

echo "[2/5] 安装前端依赖..."
npm install

echo "[3/5] 构建前端..."
npm run build

echo "[4/5] 打包 Python 后端..."
cd backend

# 检查是否有虚拟环境
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
else
    echo "警告: 未找到虚拟环境，使用系统 Python"
fi

# 安装 PyInstaller
pip install pyinstaller -q

# 打包
pyinstaller build.spec --clean --noconfirm

cd ..

echo "[5/5] 打包 Electron 应用..."
if [ "$BUILD_MODE" = "dev" ]; then
    echo "开发模式: 跳过 Electron 打包"
else
    if [ "$(uname)" = "Darwin" ]; then
        npx electron-builder --mac
    else
        npx electron-builder --linux
    fi
fi

echo ""
echo "========================================"
echo "打包完成!"
echo "----------------------------------------"
if [ "$BUILD_MODE" = "prod" ]; then
    echo "安装包位置: release/"
else
    echo "开发构建完成"
fi
echo "========================================"
