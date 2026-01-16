"""
抖音爬虫
实现抖音平台的内容爬取功能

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


class DouyinSpider(BaseSpider):
    """抖音爬虫"""

    platform = "douyin"
    platform_name = "抖音"

    # 页面地址
    BASE_URL = "https://www.douyin.com"
    SEARCH_URL = "https://www.douyin.com/search"

    def __init__(self):
        super().__init__()
        self.headers.update({
            "Referer": "https://www.douyin.com/"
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
                logger.info("[抖音] 浏览器启动成功")
            except Exception as e:
                logger.error(f"[抖音] 启动浏览器失败: {e}")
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
                        "domain": ".douyin.com",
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
            logger.error(f"[抖音] 关闭浏览器失败: {e}")

        await super().close()

    async def search_by_keyword(
        self,
        keyword: str,
        max_count: int = 100
    ) -> List[CrawledContent]:
        """
        搜索抖音视频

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
            search_url = f"{self.SEARCH_URL}/{keyword}?type=video"
            logger.info(f"[抖音] 访问搜索页面: {search_url}")

            await page.goto(search_url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(3)  # 等待页面加载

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

                logger.info(f"[抖音] 关键词「{keyword}」已获取 {len(results)} 条")

                # 滚动加载更多
                await page.evaluate("window.scrollBy(0, window.innerHeight)")
                await asyncio.sleep(2)
                scroll_count += 1

        except Exception as e:
            logger.error(f"[抖音] 搜索异常: {e}")
            await self.on_error(e)

        return results

    async def _extract_videos(self, page) -> List[Dict[str, Any]]:
        """从页面提取视频数据"""
        videos = []

        try:
            # 等待视频卡片加载
            await page.wait_for_selector(
                "[data-e2e='scroll-list'] > div, .search-result-card",
                timeout=10000
            )

            # 提取视频卡片
            video_elements = await page.query_selector_all(
                "[data-e2e='scroll-list'] > div, .search-result-card"
            )

            for element in video_elements:
                try:
                    # 提取视频链接和 ID
                    link = await element.query_selector("a")
                    href = await link.get_attribute("href") if link else ""
                    video_id = ""
                    if href:
                        # 链接格式: /video/xxx
                        match = re.search(r"/video/(\d+)", href)
                        if match:
                            video_id = match.group(1)

                    if not video_id:
                        continue

                    # 提取标题
                    title_el = await element.query_selector(
                        "[data-e2e='video-title'], .title, .video-title"
                    )
                    title = await title_el.inner_text() if title_el else ""

                    # 提取作者
                    author_el = await element.query_selector(
                        "[data-e2e='video-author'], .author-name"
                    )
                    author = await author_el.inner_text() if author_el else ""

                    # 提取点赞数
                    like_el = await element.query_selector(
                        "[data-e2e='video-like-count'], .like-count"
                    )
                    like_text = await like_el.inner_text() if like_el else "0"

                    # 提取封面图
                    img_el = await element.query_selector("img")
                    cover = await img_el.get_attribute("src") if img_el else ""

                    videos.append({
                        "content_id": video_id,
                        "title": title.strip(),
                        "author_name": author.strip(),
                        "like_count": like_text.strip(),
                        "cover_image": cover,
                        "url": f"https://www.douyin.com/video/{video_id}"
                    })

                except Exception as e:
                    logger.debug(f"[抖音] 解析单个视频失败: {e}")
                    continue

        except Exception as e:
            logger.warning(f"[抖音] 提取视频数据失败: {e}")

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
                like_count=self.parse_count(video.get("like_count", 0)),
                comment_count=0,
                share_count=0,
                view_count=0,
                extra_data={}
            )
        except Exception as e:
            logger.error(f"[抖音] 解析视频数据失败: {e}")
            return None

    async def get_content_detail(
        self,
        content_id: str
    ) -> Optional[CrawledContent]:
        """获取视频详情"""
        try:
            page = await self._get_page()

            detail_url = f"https://www.douyin.com/video/{content_id}"
            await page.goto(detail_url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)

            # 提取视频详情
            title_el = await page.query_selector("[data-e2e='video-title']")
            title = await title_el.inner_text() if title_el else ""

            desc_el = await page.query_selector("[data-e2e='video-desc']")
            desc = await desc_el.inner_text() if desc_el else ""

            author_el = await page.query_selector("[data-e2e='video-author']")
            author = await author_el.inner_text() if author_el else ""

            # 互动数据
            like_el = await page.query_selector("[data-e2e='video-like-count']")
            like_text = await like_el.inner_text() if like_el else "0"

            comment_el = await page.query_selector("[data-e2e='video-comment-count']")
            comment_text = await comment_el.inner_text() if comment_el else "0"

            share_el = await page.query_selector("[data-e2e='video-share-count']")
            share_text = await share_el.inner_text() if share_el else "0"

            return CrawledContent(
                platform=self.platform,
                content_id=content_id,
                title=title.strip(),
                content=desc.strip(),
                url=detail_url,
                author_id=None,
                author_name=author.strip(),
                cover_image=None,
                publish_time=None,
                like_count=self.parse_count(like_text),
                comment_count=self.parse_count(comment_text),
                share_count=self.parse_count(share_text),
                view_count=0,
                extra_data={}
            )

        except Exception as e:
            logger.error(f"[抖音] 获取详情失败: {e}")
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
        获取抖音登录二维码

        抖音使用 SSO API 方式获取二维码

        Returns:
            登录二维码信息
        """
        logger.info(f"[抖音] 开始获取登录二维码")
        try:
            # 抖音二维码登录 API
            qrcode_api = "https://sso.douyin.com/get_qrcode/"
            params = {
                "service": "https://www.douyin.com",
                "need_logo": "false",
                "need_short_url": "false",
                "device_platform": "web",
                "aid": "6383",
                "account_sdk_source": "sso",
                "sdk_version": "2.2.5",
                "language": "zh"
            }

            logger.debug(f"[抖音] 发送请求到: {qrcode_api}")
            response = await self.request("GET", qrcode_api, params=params)
            logger.debug(f"[抖音] 响应状态码: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                logger.debug(f"[抖音] API 响应: error_code={data.get('error_code')}, description={data.get('description', 'N/A')}")

                if data.get("error_code") == 0:
                    qr_data = data.get("data", {})
                    token = qr_data.get("token", "")
                    qrcode_url = qr_data.get("qrcode", "")  # 抖音直接返回二维码内容

                    logger.debug(f"[抖音] token={token[:16] if token else 'EMPTY'}..., qrcode长度={len(qrcode_url) if qrcode_url else 0}")

                    if qrcode_url:
                        # 生成二维码图片
                        qrcode_base64 = self._generate_qrcode_base64(qrcode_url)
                        logger.debug(f"[抖音] 二维码图片生成完成, 长度: {len(qrcode_base64)}")

                        # 保存 token 用于后续状态检查
                        self._qr_token = token

                        logger.info(f"[抖音] 获取二维码成功: token={token[:16]}...")
                        return LoginQrcode(
                            qrcode_url=qrcode_base64,
                            qrcode_key=token,
                            expire_in=300
                        )
                    else:
                        logger.error(f"[抖音] qrcode 为空")
                else:
                    logger.warning(f"[抖音] API 返回错误: error_code={data.get('error_code')}, description={data.get('description', 'N/A')}")
            else:
                logger.error(f"[抖音] HTTP 请求失败: status={response.status_code}, body={response.text[:200]}")

        except Exception as e:
            import traceback
            logger.error(f"[抖音] 获取登录二维码失败: {e}")
            logger.error(f"[抖音] 异常堆栈:\n{traceback.format_exc()}")

        logger.warning(f"[抖音] 返回占位二维码数据")
        return LoginQrcode(
            qrcode_url="https://via.placeholder.com/200?text=DouYin",
            qrcode_key=str(uuid.uuid4()),
            expire_in=300
        )

    async def check_login_status(self, qrcode_key: str) -> Dict[str, Any]:
        """
        检查抖音登录状态

        Args:
            qrcode_key: 二维码标识 (token)

        Returns:
            登录状态信息
        """
        try:
            # 检查是否有保存的 token
            if not hasattr(self, "_qr_token"):
                return {"status": "expired", "username": None, "cookies": None}

            # 抖音二维码状态检查 API
            check_api = "https://sso.douyin.com/check_qrconnect/"
            params = {
                "token": self._qr_token,
                "service": "https://www.douyin.com",
                "need_logo": "false",
                "device_platform": "web",
                "aid": "6383",
                "account_sdk_source": "sso",
                "sdk_version": "2.2.5"
            }

            response = await self.request("GET", check_api, params=params)

            if response.status_code == 200:
                data = response.json()
                error_code = data.get("error_code", -1)

                # 状态码映射
                # 1: 等待扫码
                # 2: 已扫码待确认
                # 0: 登录成功
                # 其他: 过期或错误
                if error_code == 1:
                    return {"status": "waiting", "username": None, "cookies": None}
                elif error_code == 2:
                    return {"status": "scanned", "username": None, "cookies": None}
                elif error_code == 0:
                    # 登录成功
                    qr_data = data.get("data", {})
                    redirect_url = qr_data.get("redirect_url", "")

                    # 从响应获取 cookies
                    cookies_dict = {}
                    for cookie in response.cookies.jar:
                        cookies_dict[cookie.name] = cookie.value

                    # 更新 cookies
                    self.cookies = cookies_dict

                    username = qr_data.get("name", "抖音用户")

                    logger.info(f"[抖音] 登录成功: {username}")
                    return {
                        "status": "confirmed",
                        "username": username,
                        "cookies": cookies_dict
                    }
                else:
                    # 二维码过期或其他错误
                    if error_code == 3:
                        return {"status": "expired", "username": None, "cookies": None}

        except Exception as e:
            logger.error(f"[抖音] 检查登录状态失败: {e}")

        return {"status": "waiting", "username": None, "cookies": None}

    async def check_cookies_valid(self) -> bool:
        """检查 Cookie 是否有效"""
        if not self.cookies:
            return False

        try:
            page = await self._get_page()
            await page.goto(self.BASE_URL, wait_until="networkidle", timeout=30000)

            user_el = await page.query_selector(
                "[data-e2e='user-info'], .user-avatar"
            )
            return user_el is not None

        except Exception as e:
            logger.error(f"[抖音] 检查 Cookie 有效性失败: {e}")

        return False


# 注册爬虫
SpiderManager.register("douyin", DouyinSpider)
