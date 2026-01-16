"""
日志配置工具
"""
import sys
from loguru import logger

from config import settings


def setup_logger():
    """
    配置日志系统

    设置日志格式、输出位置等
    """
    # 移除默认处理器
    logger.remove()

    # 日志格式
    log_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> | "
        "<level>{message}</level>"
    )

    # 控制台输出
    logger.add(
        sys.stdout,
        format=log_format,
        level="DEBUG" if settings.DEBUG else "INFO",
        colorize=True
    )

    # 文件输出 - 应用日志
    logger.add(
        settings.LOGS_DIR / "app.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
        rotation="10 MB",
        retention="7 days",
        level="INFO",
        encoding="utf-8"
    )

    # 文件输出 - 爬虫日志
    logger.add(
        settings.LOGS_DIR / "crawler.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {message}",
        rotation="10 MB",
        retention="7 days",
        level="DEBUG",
        filter=lambda record: "crawler" in record["name"].lower(),
        encoding="utf-8"
    )

    # 文件输出 - 错误日志
    logger.add(
        settings.LOGS_DIR / "error.log",
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} | {message}",
        rotation="10 MB",
        retention="30 days",
        level="ERROR",
        encoding="utf-8"
    )

    logger.info("日志系统初始化完成")
