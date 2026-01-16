"""
CNews 舆情监控系统 - FastAPI 后端入口
"""
import sys
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path
from loguru import logger

from config import settings
from database import init_db, close_db
from routers import (
    task_router,
    content_router,
    comment_router,
    account_router,
    settings_router,
    crawler_router
)


# Windows 修复
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')
    # Windows 上 Playwright 需要使用 ProactorEventLoop
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())


# 配置日志 - 移除默认处理器，重新配置
logger.remove()
# 控制台输出 - DEV 环境下显示所有日志（包括 DEBUG）
logger.add(
    sys.stdout,
    format="<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | <level>{message}</level>",
    level="DEBUG",  # 始终显示 DEBUG 日志
    colorize=True,
    backtrace=True,  # 显示完整的异常堆栈
    diagnose=True    # 显示变量值（调试用）
)
# 文件输出 - 始终记录 DEBUG 日志
logger.add(
    settings.LOGS_DIR / "app.log",
    rotation="10 MB",
    retention="7 days",
    level="DEBUG",
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
    encoding="utf-8"
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    logger.info("正在启动 CNews 后端服务...")
    await init_db()
    logger.info("数据库初始化完成")
    logger.info(f"服务启动成功: http://{settings.HOST}:{settings.PORT}")

    yield

    # 关闭时
    logger.info("正在关闭服务...")
    await close_db()
    logger.info("服务已关闭")


# 创建 FastAPI 应用
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="舆情监控系统后端 API",
    lifespan=lifespan
)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 开发环境允许所有来源
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# 请求日志中间件 - 追踪所有请求
@app.middleware("http")
async def log_requests(request: Request, call_next):
    import sys
    print(f"\n[MIDDLEWARE] 收到请求: {request.method} {request.url.path}", file=sys.stderr, flush=True)
    response = await call_next(request)
    print(f"[MIDDLEWARE] 响应状态: {response.status_code}", file=sys.stderr, flush=True)
    return response


# 全局异常处理
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理"""
    logger.error(f"未处理的异常: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "code": 500,
            "message": f"服务器内部错误: {str(exc)}",
            "data": None
        }
    )


# 健康检查接口
@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok", "version": settings.APP_VERSION}


# 存活检测接口
@app.get("/alive")
async def alive_check():
    """存活检测 - 用于验证服务是否真的在接收请求"""
    import sys
    print("\n" + "!" * 60, file=sys.stderr, flush=True)
    print("!!! /alive 接口被调用了 !!!", file=sys.stderr, flush=True)
    print("!" * 60 + "\n", file=sys.stderr, flush=True)
    return {"alive": True, "message": "服务正常运行"}


# 注册路由
app.include_router(task_router)
app.include_router(content_router)
app.include_router(comment_router)
app.include_router(account_router)
app.include_router(settings_router)
app.include_router(crawler_router)

# 挂载静态文件目录
static_dir = Path(__file__).parent / "static"
static_dir.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


# API 测试页面
@app.get("/test")
async def test_page():
    """API 测试页面"""
    return FileResponse(static_dir / "test.html")


# 主入口
if __name__ == "__main__":
    import uvicorn

    # Windows 上需要特殊配置以支持 Playwright
    if sys.platform == "win32":
        # 禁用 reload 模式，因为它会创建新的事件循环
        uvicorn.run(
            "main:app",
            host=settings.HOST,
            port=settings.PORT,
            reload=False,  # Windows + Playwright 不能用 reload
            log_level="debug",
            loop="asyncio"
        )
    else:
        uvicorn.run(
            "main:app",
            host=settings.HOST,
            port=settings.PORT,
            reload=settings.DEBUG,
            log_level="debug"
        )
