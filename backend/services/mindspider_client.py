"""
MindSpider 客户端包装器
为 CNews 项目提供统一的 MindSpider 客户端接口
"""
import sys
import os
import asyncio
from typing import Dict, Any, Optional, Tuple
from contextlib import asynccontextmanager

from playwright.async_api import async_playwright, Page, BrowserContext

# 添加 media_crawler 到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'media_crawler'))

from tools.crawler_util import get_user_agent, convert_str_cookie_to_dict


class MindSpiderClientManager:
    """
    MindSpider 客户端管理器
    管理 Playwright 浏览器上下文和 MindSpider 客户端
    """

    def __init__(self):
        self._playwright = None
        self._browser = None

    async def _ensure_browser(self):
        """确保浏览器已启动"""
        if self._playwright is None:
            self._playwright = await async_playwright().start()
            self._browser = await self._playwright.chromium.launch(headless=True)

    async def close(self):
        """关闭浏览器"""
        if self._browser:
            await self._browser.close()
            self._browser = None
        if self._playwright:
            await self._playwright.stop()
            self._playwright = None

    @asynccontextmanager
    async def get_xhs_client(self, cookie_str: str):
        """
        获取小红书客户端

        Args:
            cookie_str: cookie 字符串

        Yields:
            XiaoHongShuClient 实例
        """
        await self._ensure_browser()
        cookie_dict = convert_str_cookie_to_dict(cookie_str)

        # 创建浏览器上下文
        context = await self._browser.new_context(
            user_agent=get_user_agent(),
        )

        # 设置 cookies
        cookies = []
        for name, value in cookie_dict.items():
            cookies.append({
                "name": name,
                "value": value,
                "domain": ".xiaohongshu.com",
                "path": "/"
            })
        await context.add_cookies(cookies)

        # 创建页面
        page = await context.new_page()
        await page.goto("https://www.xiaohongshu.com", wait_until="domcontentloaded")

        try:
            # 导入并创建客户端
            from media_platform.xhs.client import XiaoHongShuClient

            headers = {
                "User-Agent": get_user_agent(),
                "Cookie": cookie_str,
                "Origin": "https://www.xiaohongshu.com",
                "Referer": "https://www.xiaohongshu.com/",
                "Content-Type": "application/json;charset=UTF-8",
            }

            client = XiaoHongShuClient(
                timeout=60,
                headers=headers,
                playwright_page=page,
                cookie_dict=cookie_dict,
            )
            yield client
        finally:
            await page.close()
            await context.close()

    @asynccontextmanager
    async def get_douyin_client(self, cookie_str: str):
        """
        获取抖音客户端

        Args:
            cookie_str: cookie 字符串

        Yields:
            DouYinClient 实例
        """
        await self._ensure_browser()
        cookie_dict = convert_str_cookie_to_dict(cookie_str)

        # 创建浏览器上下文
        context = await self._browser.new_context(
            user_agent=get_user_agent(),
        )

        # 设置 cookies
        cookies = []
        for name, value in cookie_dict.items():
            cookies.append({
                "name": name,
                "value": value,
                "domain": ".douyin.com",
                "path": "/"
            })
        await context.add_cookies(cookies)

        # 创建页面并访问抖音
        page = await context.new_page()
        await page.goto("https://www.douyin.com", wait_until="domcontentloaded")

        # 等待页面加载完成
        await asyncio.sleep(2)

        try:
            # 导入并创建客户端
            from media_platform.douyin.client import DouYinClient

            headers = {
                "User-Agent": get_user_agent(),
                "Cookie": cookie_str,
                "Origin": "https://www.douyin.com",
                "Referer": "https://www.douyin.com/",
                "Content-Type": "application/json;charset=UTF-8",
            }

            client = DouYinClient(
                timeout=60,
                headers=headers,
                playwright_page=page,
                cookie_dict=cookie_dict,
            )
            yield client
        finally:
            await page.close()
            await context.close()

    @asynccontextmanager
    async def get_kuaishou_client(self, cookie_str: str):
        """
        获取快手客户端

        Args:
            cookie_str: cookie 字符串

        Yields:
            KuaiShouClient 实例
        """
        await self._ensure_browser()
        cookie_dict = convert_str_cookie_to_dict(cookie_str)

        # 创建浏览器上下文
        context = await self._browser.new_context(
            user_agent=get_user_agent(),
        )

        # 设置 cookies
        cookies = []
        for name, value in cookie_dict.items():
            cookies.append({
                "name": name,
                "value": value,
                "domain": ".kuaishou.com",
                "path": "/"
            })
        await context.add_cookies(cookies)

        # 创建页面
        page = await context.new_page()
        await page.goto("https://www.kuaishou.com", wait_until="domcontentloaded")

        try:
            # 导入并创建客户端
            from media_platform.kuaishou.client import KuaiShouClient

            headers = {
                "User-Agent": get_user_agent(),
                "Cookie": cookie_str,
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Origin": "https://www.kuaishou.com",
                "Referer": "https://www.kuaishou.com/search/video",
            }

            client = KuaiShouClient(
                timeout=30,
                headers=headers,
                playwright_page=page,
                cookie_dict=cookie_dict,
            )
            yield client
        finally:
            await page.close()
            await context.close()


# 全局客户端管理器实例
_client_manager: Optional[MindSpiderClientManager] = None


async def get_client_manager() -> MindSpiderClientManager:
    """获取全局客户端管理器"""
    global _client_manager
    if _client_manager is None:
        _client_manager = MindSpiderClientManager()
    return _client_manager


async def close_client_manager():
    """关闭全局客户端管理器"""
    global _client_manager
    if _client_manager:
        await _client_manager.close()
        _client_manager = None
