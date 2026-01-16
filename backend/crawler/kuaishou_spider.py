"""
快手爬虫
实现快手平台的内容爬取功能

使用 Playwright 浏览器方式绕过签名机制
"""
import io
import base64
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime
import re
import asyncio
from loguru import logger
import qrcode

from .base_spider import BaseSpider, CrawledContent, LoginQrcode
from .spider_manager import SpiderManager
from config import settings


class KuaishouSpider(BaseSpider):
    """快手爬虫"""

    platform = "kuaishou"
    platform_name = "快手"

    # 页面地址
    BASE_URL = "https://www.kuaishou.com"
    SEARCH_URL = "https://www.kuaishou.com/search/video"

    def __init__(self):
        super().__init__()
        self.headers.update({
            "Referer": "https://www.kuaishou.com/"
        })
        self._browser = None
        self._context = None
        self._page = None

    async def _get_browser(self):
        """获取或创建 Playwright 浏览器实例"""
        if self._browser is None:
            try:
                from playwright.async_api import async_playwright
                self._playwright = await async_playwright().start()
                self._browser = await self._playwright.chromium.launch(
                    headless=settings.HEADLESS,
                    args=[
                        "--disable-blink-features=AutomationControlled",
                        "--no-sandbox"
                    ]
                )
                logger.info("[快手] 浏览器启动成功")
            except Exception as e:
                logger.error(f"[快手] 启动浏览器失败: {e}")
                raise

        return self._browser

    async def _get_context(self):
        """获取浏览器上下文"""
        if self._context is None:
            browser = await self._get_browser()
            self._context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent=self.headers.get("User-Agent")
            )

            if self.cookies:
                cookies_list = [
                    {
                        "name": name,
                        "value": value,
                        "domain": ".kuaishou.com",
                        "path": "/"
                    }
                    for name, value in self.cookies.items()
                ]
                await self._context.add_cookies(cookies_list)

        return self._context

    async def _get_page(self):
        """获取页面实例"""
        if self._page is None or self._page.is_closed():
            context = await self._get_context()
            self._page = await context.new_page()

            await self._page.add_init_script("""
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """)

        return self._page

    async def close(self):
        """关闭爬虫，释放浏览器资源"""
        try:
            if self._page and not self._page.is_closed():
                await self._page.close()
            if self._context:
                await self._context.close()
            if self._browser:
                await self._browser.close()
            if hasattr(self, "_playwright"):
                await self._playwright.stop()

            self._page = None
            self._context = None
            self._browser = None
        except Exception as e:
            logger.error(f"[快手] 关闭浏览器失败: {e}")

        await super().close()

    async def search_by_keyword(
        self,
        keyword: str,
        max_count: int = 100
    ) -> List[CrawledContent]:
        """
        搜索快手视频

        Args:
            keyword: 搜索关键词
            max_count: 最大爬取数量

        Returns:
            爬取的内容列表
        """
        results: List[CrawledContent] = []

        try:
            page = await self._get_page()

            # 访问搜索页面
            search_url = f"{self.SEARCH_URL}?searchKey={keyword}"
            logger.info(f"[快手] 访问搜索页面: {search_url}")

            await page.goto(search_url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)

            # 滚动加载更多内容
            scroll_count = 0
            max_scroll = max_count // 12 + 1

            while len(results) < max_count and self.is_running and scroll_count < max_scroll:
                # 提取视频列表
                videos = await self._extract_videos(page)

                for video in videos:
                    if video["content_id"] not in [r.content_id for r in results]:
                        content = self._parse_video(video)
                        if content:
                            results.append(content)
                            if len(results) >= max_count:
                                break

                logger.info(f"[快手] 关键词「{keyword}」已获取 {len(results)} 条")

                # 滚动加载更多
                await page.evaluate("window.scrollBy(0, window.innerHeight)")
                await asyncio.sleep(2)
                scroll_count += 1

        except Exception as e:
            logger.error(f"[快手] 搜索异常: {e}")
            await self.on_error(e)

        return results

    async def _extract_videos(self, page) -> List[Dict[str, Any]]:
        """从页面提取视频数据"""
        videos = []

        try:
            # 等待视频卡片加载
            await page.wait_for_selector(
                ".video-card, .search-video-card, [class*='VideoCard']",
                timeout=10000
            )

            # 提取视频卡片
            video_elements = await page.query_selector_all(
                ".video-card, .search-video-card, [class*='VideoCard']"
            )

            for element in video_elements:
                try:
                    # 提取视频链接和 ID
                    link = await element.query_selector("a")
                    href = await link.get_attribute("href") if link else ""
                    video_id = ""
                    if href:
                        # 链接格式: /short-video/xxx
                        match = re.search(r"/short-video/([a-zA-Z0-9]+)", href)
                        if match:
                            video_id = match.group(1)

                    if not video_id:
                        continue

                    # 提取标题
                    title_el = await element.query_selector(
                        ".video-info-title, .title, [class*='title']"
                    )
                    title = await title_el.inner_text() if title_el else ""

                    # 提取作者
                    author_el = await element.query_selector(
                        ".video-info-author, .author-name, [class*='userName']"
                    )
                    author = await author_el.inner_text() if author_el else ""

                    # 提取播放量
                    view_el = await element.query_selector(
                        ".video-info-view, .play-count, [class*='viewCount']"
                    )
                    view_text = await view_el.inner_text() if view_el else "0"

                    # 提取封面图
                    img_el = await element.query_selector("img")
                    cover = await img_el.get_attribute("src") if img_el else ""

                    videos.append({
                        "content_id": video_id,
                        "title": title.strip(),
                        "author_name": author.strip(),
                        "view_count": view_text.strip(),
                        "cover_image": cover,
                        "url": f"https://www.kuaishou.com/short-video/{video_id}"
                    })

                except Exception as e:
                    logger.debug(f"[快手] 解析单个视频失败: {e}")
                    continue

        except Exception as e:
            logger.warning(f"[快手] 提取视频数据失败: {e}")

        return videos

    def _parse_video(self, video: Dict[str, Any]) -> Optional[CrawledContent]:
        """解析视频数据"""
        try:
            return CrawledContent(
                platform=self.platform,
                content_id=video.get("content_id", ""),
                title=video.get("title", ""),
                content=None,
                url=video.get("url", ""),
                author_id=None,
                author_name=video.get("author_name", ""),
                cover_image=video.get("cover_image", ""),
                publish_time=None,
                like_count=0,
                comment_count=0,
                share_count=0,
                view_count=self.parse_count(video.get("view_count", 0)),
                extra_data={}
            )
        except Exception as e:
            logger.error(f"[快手] 解析视频数据失败: {e}")
            return None

    async def get_content_detail(
        self,
        content_id: str
    ) -> Optional[CrawledContent]:
        """获取视频详情"""
        try:
            page = await self._get_page()

            detail_url = f"https://www.kuaishou.com/short-video/{content_id}"
            await page.goto(detail_url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)

            # 提取视频详情
            title_el = await page.query_selector(
                ".video-info-title, [class*='caption']"
            )
            title = await title_el.inner_text() if title_el else ""

            author_el = await page.query_selector(
                ".video-info-author, [class*='userName']"
            )
            author = await author_el.inner_text() if author_el else ""

            # 互动数据
            like_el = await page.query_selector(
                ".like-count, [class*='likeCount']"
            )
            like_text = await like_el.inner_text() if like_el else "0"

            comment_el = await page.query_selector(
                ".comment-count, [class*='commentCount']"
            )
            comment_text = await comment_el.inner_text() if comment_el else "0"

            view_el = await page.query_selector(
                ".view-count, [class*='viewCount']"
            )
            view_text = await view_el.inner_text() if view_el else "0"

            return CrawledContent(
                platform=self.platform,
                content_id=content_id,
                title=title.strip(),
                content=None,
                url=detail_url,
                author_id=None,
                author_name=author.strip(),
                cover_image=None,
                publish_time=None,
                like_count=self.parse_count(like_text),
                comment_count=self.parse_count(comment_text),
                share_count=0,
                view_count=self.parse_count(view_text),
                extra_data={}
            )

        except Exception as e:
            logger.error(f"[快手] 获取详情失败: {e}")
            return None

    def _generate_qrcode_base64(self, url: str) -> str:
        """
        将 URL 转换为 base64 格式的二维码图片

        Args:
            url: 需要编码的 URL

        Returns:
            base64 格式的二维码图片 (data:image/png;base64,...)
        """
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=2,
        )
        qr.add_data(url)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")

        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")

        return f"data:image/png;base64,{img_base64}"

    async def login_with_qrcode(self) -> LoginQrcode:
        """
        获取快手登录二维码

        快手使用 passport API 方式获取二维码

        Returns:
            登录二维码信息
        """
        logger.info(f"[快手] 开始获取登录二维码")
        try:
            # 快手二维码登录 API
            qrcode_api = "https://id.kuaishou.com/pass/kuaishou/login/qr/start"
            params = {
                "sid": "kuaishou.web.cp.api"
            }

            logger.debug(f"[快手] 发送请求到: {qrcode_api}")
            response = await self.request("GET", qrcode_api, params=params)
            logger.debug(f"[快手] 响应状态码: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                logger.debug(f"[快手] API 响应: result={data.get('result')}")

                if data.get("result") == 1:
                    qr_data = data.get("qrcode", "")
                    qr_token = data.get("sid", "") or data.get("qrToken", "")

                    logger.debug(f"[快手] qr_token={qr_token[:16] if qr_token else 'EMPTY'}..., qrcode长度={len(qr_data) if qr_data else 0}")

                    if qr_data:
                        # 生成二维码图片
                        qrcode_base64 = self._generate_qrcode_base64(qr_data)
                        logger.debug(f"[快手] 二维码图片生成完成, 长度: {len(qrcode_base64)}")

                        # 保存 token 用于后续状态检查
                        self._qr_token = qr_token
                        self._qr_data = qr_data

                        logger.info(f"[快手] 获取二维码成功: token={qr_token[:16] if qr_token else 'N/A'}...")
                        return LoginQrcode(
                            qrcode_url=qrcode_base64,
                            qrcode_key=qr_token,
                            expire_in=300
                        )
                    else:
                        logger.error(f"[快手] qrcode 为空")
                else:
                    logger.warning(f"[快手] API 返回错误: result={data.get('result')}, error={data.get('error', 'N/A')}")
            else:
                logger.error(f"[快手] HTTP 请求失败: status={response.status_code}, body={response.text[:200]}")

        except Exception as e:
            import traceback
            logger.error(f"[快手] 获取登录二维码失败: {e}")
            logger.error(f"[快手] 异常堆栈:\n{traceback.format_exc()}")

        logger.warning(f"[快手] 返回占位二维码数据")
        return LoginQrcode(
            qrcode_url="https://via.placeholder.com/200?text=KuaiShou",
            qrcode_key=str(uuid.uuid4()),
            expire_in=300
        )

    async def check_login_status(self, qrcode_key: str) -> Dict[str, Any]:
        """
        检查快手登录状态

        Args:
            qrcode_key: 二维码标识 (token)

        Returns:
            登录状态信息
        """
        try:
            # 检查是否有保存的 token
            if not hasattr(self, "_qr_token"):
                return {"status": "expired", "username": None, "cookies": None}

            # 快手二维码状态检查 API
            check_api = "https://id.kuaishou.com/pass/kuaishou/login/qr/scan/result"
            params = {
                "sid": "kuaishou.web.cp.api",
                "qrToken": self._qr_token
            }

            response = await self.request("GET", check_api, params=params)

            if response.status_code == 200:
                data = response.json()
                result = data.get("result", -1)

                # 状态码映射
                # 1: 成功
                # 其他: 等待中或过期
                if result == 1:
                    # 检查具体状态
                    status = data.get("status", "")

                    if status == "NEW":
                        return {"status": "waiting", "username": None, "cookies": None}
                    elif status == "SCANNED":
                        return {"status": "scanned", "username": None, "cookies": None}
                    elif status == "CONFIRMED" or status == "SUCCESS":
                        # 登录成功
                        cookies_dict = {}
                        for cookie in response.cookies.jar:
                            cookies_dict[cookie.name] = cookie.value

                        # 更新 cookies
                        self.cookies = cookies_dict

                        username = data.get("userName", "快手用户")

                        logger.info(f"[快手] 登录成功: {username}")
                        return {
                            "status": "confirmed",
                            "username": username,
                            "cookies": cookies_dict
                        }
                    elif status == "EXPIRED":
                        return {"status": "expired", "username": None, "cookies": None}

        except Exception as e:
            logger.error(f"[快手] 检查登录状态失败: {e}")

        return {"status": "waiting", "username": None, "cookies": None}

    async def check_cookies_valid(self) -> bool:
        """检查 Cookie 是否有效"""
        if not self.cookies:
            return False

        try:
            page = await self._get_page()
            await page.goto(self.BASE_URL, wait_until="networkidle", timeout=30000)

            user_el = await page.query_selector(
                ".user-info, .user-avatar, [class*='userInfo']"
            )
            return user_el is not None

        except Exception as e:
            logger.error(f"[快手] 检查 Cookie 有效性失败: {e}")

        return False


# 注册爬虫
SpiderManager.register("kuaishou", KuaishouSpider)
