"""
爬虫基类
定义所有平台爬虫的通用接口和基础功能
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
import asyncio
import httpx
from loguru import logger

from config import settings


@dataclass
class CrawledContent:
    """爬取的内容数据结构"""
    platform: str                    # 平台标识
    content_id: str                  # 内容ID
    title: Optional[str] = None      # 标题
    content: Optional[str] = None    # 正文
    url: Optional[str] = None        # 链接
    author_id: Optional[str] = None  # 作者ID
    author_name: Optional[str] = None  # 作者名称
    cover_image: Optional[str] = None  # 封面图
    publish_time: Optional[datetime] = None  # 发布时间
    like_count: int = 0              # 点赞数
    comment_count: int = 0           # 评论数
    share_count: int = 0             # 分享数
    view_count: int = 0              # 播放/观看数
    extra_data: Dict[str, Any] = field(default_factory=dict)  # 额外数据


@dataclass
class LoginQrcode:
    """登录二维码数据结构"""
    qrcode_url: str                  # 二维码图片URL
    qrcode_key: str                  # 二维码标识
    expire_in: int = 300             # 过期时间(秒)


class BaseSpider(ABC):
    """
    爬虫基类
    所有平台爬虫都需要继承此类并实现抽象方法
    """

    # 平台标识
    platform: str = ""

    # 平台名称
    platform_name: str = ""

    def __init__(self):
        """初始化爬虫"""
        self.is_running = False
        self.cookies: Dict[str, str] = {}
        self.headers: Dict[str, str] = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        self._http_client: Optional[httpx.AsyncClient] = None
        logger.debug(f"[{self.platform}] 爬虫实例初始化")

    async def get_http_client(self) -> httpx.AsyncClient:
        """获取 HTTP 客户端"""
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(
                timeout=settings.CRAWLER_TIMEOUT,
                follow_redirects=True
            )
        return self._http_client

    async def close(self):
        """关闭爬虫，释放资源"""
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()
        self.is_running = False
        logger.info(f"[{self.platform}] 爬虫已关闭")

    def set_cookies(self, cookies: Dict[str, str]):
        """设置 Cookie"""
        self.cookies = cookies
        logger.info(f"[{self.platform}] Cookie 已更新")

    def stop(self):
        """停止爬虫"""
        self.is_running = False
        logger.info(f"[{self.platform}] 爬虫已停止")

    async def sleep(self, seconds: float = None):
        """
        请求间隔休眠
        防止请求过于频繁被平台限制
        """
        if seconds is None:
            seconds = settings.CRAWLER_INTERVAL
        await asyncio.sleep(seconds)

    # ==================== 抽象方法 ====================

    @abstractmethod
    async def search_by_keyword(
        self,
        keyword: str,
        max_count: int = 100
    ) -> List[CrawledContent]:
        """
        根据关键词搜索内容

        Args:
            keyword: 搜索关键词
            max_count: 最大爬取数量

        Returns:
            爬取的内容列表
        """
        pass

    @abstractmethod
    async def get_content_detail(
        self,
        content_id: str
    ) -> Optional[CrawledContent]:
        """
        获取内容详情

        Args:
            content_id: 内容ID

        Returns:
            内容详情，不存在则返回 None
        """
        pass

    @abstractmethod
    async def login_with_qrcode(self) -> LoginQrcode:
        """
        获取登录二维码

        Returns:
            登录二维码信息
        """
        pass

    @abstractmethod
    async def check_login_status(
        self,
        qrcode_key: str
    ) -> Dict[str, Any]:
        """
        检查登录状态

        Args:
            qrcode_key: 二维码标识

        Returns:
            登录状态信息，包含:
            - status: waiting/scanned/confirmed/expired
            - username: 用户名（登录成功时）
            - cookies: Cookie 字符串（登录成功时）
        """
        pass

    @abstractmethod
    async def check_cookies_valid(self) -> bool:
        """
        检查 Cookie 是否有效

        Returns:
            Cookie 是否有效
        """
        pass

    # ==================== 可选重写方法 ====================

    async def before_search(self, keyword: str):
        """搜索前的钩子方法"""
        logger.info(f"[{self.platform}] 开始搜索: {keyword}")
        self.is_running = True

    async def after_search(self, keyword: str, results: List[CrawledContent]):
        """搜索后的钩子方法"""
        logger.info(f"[{self.platform}] 搜索完成: {keyword}, 获取 {len(results)} 条内容")

    async def on_error(self, error: Exception):
        """错误处理钩子"""
        logger.error(f"[{self.platform}] 爬虫错误: {error}")

    # ==================== 工具方法 ====================

    async def request(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> httpx.Response:
        """
        发送 HTTP 请求

        Args:
            method: 请求方法 (GET/POST/...)
            url: 请求 URL
            **kwargs: 其他请求参数

        Returns:
            HTTP 响应
        """
        client = await self.get_http_client()

        # 合并 headers
        headers = {**self.headers}
        if "headers" in kwargs:
            headers.update(kwargs.pop("headers"))

        # 合并 cookies
        cookies = {**self.cookies}
        if "cookies" in kwargs:
            cookies.update(kwargs.pop("cookies"))

        logger.debug(f"[{self.platform}] HTTP {method} {url}")
        response = await client.request(
            method,
            url,
            headers=headers,
            cookies=cookies,
            **kwargs
        )
        logger.debug(f"[{self.platform}] Response: {response.status_code}")

        return response

    def parse_count(self, value: Any) -> int:
        """
        解析数量字段
        处理 "1.2万" "10w" 等格式

        Args:
            value: 原始值

        Returns:
            解析后的整数
        """
        if isinstance(value, int):
            return value

        if not value:
            return 0

        value = str(value).strip()

        try:
            # 处理中文单位
            if "万" in value or "w" in value.lower():
                value = value.replace("万", "").replace("w", "").replace("W", "")
                return int(float(value) * 10000)
            elif "亿" in value:
                value = value.replace("亿", "")
                return int(float(value) * 100000000)
            else:
                return int(float(value))
        except (ValueError, TypeError):
            return 0
