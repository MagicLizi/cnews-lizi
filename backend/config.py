"""
应用配置管理
统一管理所有配置项
"""
import os
from pathlib import Path
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """应用配置"""

    # 应用信息
    APP_NAME: str = "CNews 舆情监控系统"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # 服务器配置
    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # 数据库配置
    DATABASE_URL: str = ""

    # 路径配置
    BASE_DIR: Path = Path(__file__).parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    COOKIES_DIR: Path = DATA_DIR / "cookies"
    LOGS_DIR: Path = DATA_DIR / "logs"

    # 爬虫配置
    CRAWLER_MAX_CONTENT: int = 100  # 每次爬取最大内容数
    CRAWLER_INTERVAL: float = 2.0  # 请求间隔(秒)
    CRAWLER_TIMEOUT: int = 30  # 请求超时(秒)
    CRAWLER_MAX_RETRIES: int = 3  # 最大重试次数

    # Playwright 配置
    HEADLESS: bool = True  # 是否无头模式
    BROWSER_TIMEOUT: int = 30000  # 浏览器超时(毫秒)

    # Cookie 加密密钥
    COOKIE_SECRET_KEY: str = "cnews-secret-key-change-in-production"

    # OpenRouter 配置
    OPENROUTER_BASE_URL: str = "https://openrouter.ai/api/v1"
    OPENROUTER_API_KEY: Optional[str] = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # 确保目录存在
        self.DATA_DIR.mkdir(parents=True, exist_ok=True)
        self.COOKIES_DIR.mkdir(parents=True, exist_ok=True)
        self.LOGS_DIR.mkdir(parents=True, exist_ok=True)

        # 设置数据库 URL
        if not self.DATABASE_URL:
            db_path = self.DATA_DIR / "cnews.db"
            self.DATABASE_URL = f"sqlite+aiosqlite:///{db_path}"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# 全局配置实例
settings = Settings()


# ==================== MindSpider 配置 ====================
# 这些配置供 media_crawler 模块使用

# 是否启用子评论爬取
ENABLE_GET_SUB_COMMENTS = True

# 最大爬取笔记数量
CRAWLER_MAX_NOTES_COUNT = 100

# 单个笔记最大评论数
CRAWLER_MAX_COMMENTS_COUNT_SINGLENOTES = 100

# 爬取间隔（秒）
CRAWL_INTERVAL = 1.5

# 最大等待时间（秒）
CRAWLER_MAX_SLEEP_SEC = 2

# 请求超时时间（秒）
REQUEST_TIMEOUT = 60

# 是否启用代理
ENABLE_IP_PROXY = False

# 代理配置（当 ENABLE_IP_PROXY 为 True 时使用）
IP_PROXY_PROVIDER = None

# 是否保存媒体文件
SAVE_MEDIA = False

# 数据保存选项: csv, db, json, sqlite
SAVE_DATA_OPTION = "sqlite"

# 是否启用词云生成
ENABLE_GET_WORDCLOUD = False

# 平台配置
PLATFORM = "xhs"

# 浏览器相关配置
HEADLESS = True  # 是否无头模式
USER_DATA_DIR = None  # 用户数据目录
