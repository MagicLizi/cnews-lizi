#!/bin/bash
# CNews 舆情监控系统 - 开发环境启动脚本
# 启动前端开发服务器和后端 API 服务

set -e

echo "========================================"
echo "CNews 舆情监控系统 - 开发环境"
echo "========================================"
echo ""

# 获取项目根目录
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT_DIR"

echo "[1/3] 检查环境..."

# 检查 Node.js
if ! command -v node &> /dev/null; then
    echo "错误: 未找到 Node.js，请先安装 Node.js"
    exit 1
fi

# 检查 Python
if ! command -v python3 &> /dev/null && ! command -v python &> /dev/null; then
    echo "错误: 未找到 Python，请先安装 Python"
    exit 1
fi

PYTHON_CMD="python3"
if ! command -v python3 &> /dev/null; then
    PYTHON_CMD="python"
fi

echo "Node.js: 已安装"
echo "Python: 已安装"
echo ""

echo "[2/3] 启动后端服务..."
cd backend

# 检查虚拟环境
if [ -f "venv/bin/activate" ]; then
    source venv/bin/activate
    echo "已激活虚拟环境"
else
    echo "警告: 未找到虚拟环境，尝试创建..."
    $PYTHON_CMD -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
fi

# 后台启动后端
$PYTHON_CMD main.py &
BACKEND_PID=$!
cd ..

# 等待后端启动
echo "等待后端服务启动..."
sleep 3

# 捕获退出信号，关闭后端
cleanup() {
    echo ""
    echo "正在关闭服务..."
    kill $BACKEND_PID 2>/dev/null || true
    exit 0
}
trap cleanup SIGINT SIGTERM

echo "[3/3] 启动前端开发服务器..."
echo ""
echo "========================================"
echo "前端地址: http://localhost:5173"
echo "后端地址: http://localhost:8000"
echo "API 文档: http://localhost:8000/docs"
echo "========================================"
echo ""
echo "按 Ctrl+C 停止所有服务"
echo ""

npm run dev

# 脚本结束时清理
cleanup
