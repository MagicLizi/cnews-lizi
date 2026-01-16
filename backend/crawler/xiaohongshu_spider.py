"""
小红书爬虫
实现小红书平台的内容爬取功能

使用 Playwright 浏览器方式绕过签名机制
"""
import io
import base64
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import re
import asyncio
from loguru import logger
import qrcode

from .base_spider import BaseSpider, CrawledContent, LoginQrcode
from .spider_manager import SpiderManager
from config import settings


class XiaohongshuSpider(BaseSpider):
    """小红书爬虫"""

    platform = "xiaohongshu"
    platform_name = "小红书"

    # 页面地址
    BASE_URL = "https://www.xiaohongshu.com"
    SEARCH_URL = "https://www.xiaohongshu.com/search_result"
    LOGIN_URL = "https://www.xiaohongshu.com"

    def __init__(self):
        super().__init__()
        self.headers.update({
            "Origin": "https://www.xiaohongshu.com",
            "Referer": "https://www.xiaohongshu.com/"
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
                logger.info("[小红书] 浏览器启动成功")
            except Exception as e:
                logger.error(f"[小红书] 启动浏览器失败: {e}")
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

            # 如果有 cookies，设置到上下文
            if self.cookies:
                cookies_list = [
                    {
                        "name": name,
                        "value": value,
                        "domain": ".xiaohongshu.com",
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

            # 注入脚本隐藏 webdriver 特征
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
            logger.error(f"[小红书] 关闭浏览器失败: {e}")

        await super().close()

    async def search_by_keyword(
        self,
        keyword: str,
        max_count: int = 100
    ) -> List[CrawledContent]:
        """
        搜索小红书笔记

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
            search_url = f"{self.SEARCH_URL}?keyword={keyword}&source=web_search_result_notes"
            logger.info(f"[小红书] 访问搜索页面: {search_url}")

            await page.goto(search_url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)  # 等待页面加载

            # 滚动加载更多内容
            scroll_count = 0
            max_scroll = max_count // 20 + 1  # 每次滚动大约加载 20 条

            while len(results) < max_count and self.is_running and scroll_count < max_scroll:
                # 获取当前页面上的笔记
                notes = await self._extract_notes(page)

                for note in notes:
                    if note["content_id"] not in [r.content_id for r in results]:
                        content = self._parse_note(note)
                        if content:
                            results.append(content)
                            if len(results) >= max_count:
                                break

                logger.info(f"[小红书] 关键词「{keyword}」已获取 {len(results)} 条")

                # 滚动加载更多
                await page.evaluate("window.scrollBy(0, window.innerHeight)")
                await asyncio.sleep(1.5)
                scroll_count += 1

        except Exception as e:
            logger.error(f"[小红书] 搜索异常: {e}")
            await self.on_error(e)

        return results

    async def _extract_notes(self, page) -> List[Dict[str, Any]]:
        """
        从页面提取笔记数据

        Args:
            page: Playwright 页面对象

        Returns:
            笔记数据列表
        """
        notes = []

        try:
            # 等待笔记卡片加载
            await page.wait_for_selector("section.note-item", timeout=10000)

            # 提取所有笔记卡片
            note_elements = await page.query_selector_all("section.note-item")

            for element in note_elements:
                try:
                    # 提取笔记 ID (从链接中)
                    link = await element.query_selector("a")
                    href = await link.get_attribute("href") if link else ""
                    note_id = ""
                    if href:
                        # 链接格式: /explore/xxx 或 /search_result/xxx
                        match = re.search(r"/(?:explore|search_result)/([a-zA-Z0-9]+)", href)
                        if match:
                            note_id = match.group(1)

                    if not note_id:
                        continue

                    # 提取标题
                    title_el = await element.query_selector(".title span")
                    title = await title_el.inner_text() if title_el else ""

                    # 提取作者
                    author_el = await element.query_selector(".author-wrapper .name")
                    author = await author_el.inner_text() if author_el else ""

                    # 提取点赞数
                    like_el = await element.query_selector(".like-wrapper span.count")
                    like_text = await like_el.inner_text() if like_el else "0"

                    # 提取封面图
                    img_el = await element.query_selector("img")
                    cover = await img_el.get_attribute("src") if img_el else ""

                    notes.append({
                        "content_id": note_id,
                        "title": title.strip(),
                        "author_name": author.strip(),
                        "like_count": like_text.strip(),
                        "cover_image": cover,
                        "url": f"https://www.xiaohongshu.com/explore/{note_id}"
                    })

                except Exception as e:
                    logger.debug(f"[小红书] 解析单个笔记失败: {e}")
                    continue

        except Exception as e:
            logger.warning(f"[小红书] 提取笔记数据失败: {e}")

        return notes

    def _parse_note(self, note: Dict[str, Any]) -> Optional[CrawledContent]:
        """
        解析笔记数据

        Args:
            note: 原始笔记数据

        Returns:
            解析后的内容
        """
        try:
            return CrawledContent(
                platform=self.platform,
                content_id=note.get("content_id", ""),
                title=note.get("title", ""),
                content=None,  # 详情页才有正文
                url=note.get("url", ""),
                author_id=None,
                author_name=note.get("author_name", ""),
                cover_image=note.get("cover_image", ""),
                publish_time=None,
                like_count=self.parse_count(note.get("like_count", 0)),
                comment_count=0,
                share_count=0,
                view_count=0,
                extra_data={}
            )

        except Exception as e:
            logger.error(f"[小红书] 解析笔记数据失败: {e}")
            return None

    async def get_content_detail(
        self,
        content_id: str
    ) -> Optional[CrawledContent]:
        """
        获取笔记详情

        Args:
            content_id: 笔记ID

        Returns:
            笔记详情
        """
        try:
            page = await self._get_page()

            detail_url = f"https://www.xiaohongshu.com/explore/{content_id}"
            await page.goto(detail_url, wait_until="networkidle", timeout=30000)
            await asyncio.sleep(2)

            # 提取笔记详情
            title_el = await page.query_selector("#detail-title")
            title = await title_el.inner_text() if title_el else ""

            content_el = await page.query_selector("#detail-desc")
            content = await content_el.inner_text() if content_el else ""

            author_el = await page.query_selector(".author-wrapper .username")
            author = await author_el.inner_text() if author_el else ""

            # 提取互动数据
            like_el = await page.query_selector(".like-wrapper .count")
            like_text = await like_el.inner_text() if like_el else "0"

            collect_el = await page.query_selector(".collect-wrapper .count")
            collect_text = await collect_el.inner_text() if collect_el else "0"

            comment_el = await page.query_selector(".chat-wrapper .count")
            comment_text = await comment_el.inner_text() if comment_el else "0"

            return CrawledContent(
                platform=self.platform,
                content_id=content_id,
                title=title.strip(),
                content=content.strip(),
                url=detail_url,
                author_id=None,
                author_name=author.strip(),
                cover_image=None,
                publish_time=None,
                like_count=self.parse_count(like_text),
                comment_count=self.parse_count(comment_text),
                share_count=0,
                view_count=0,
                extra_data={
                    "collect_count": self.parse_count(collect_text)
                }
            )

        except Exception as e:
            logger.error(f"[小红书] 获取详情失败: {e}")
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
        获取小红书登录二维码

        小红书使用 API 方式获取二维码

        Returns:
            登录二维码信息
        """
        logger.info(f"[小红书] 开始获取登录二维码")
        try:
            # 小红书二维码登录 API
            qrcode_api = "https://edith.xiaohongshu.com/api/sns/web/v1/login/qrcode/create"

            logger.debug(f"[小红书] 发送请求到: {qrcode_api}")
            response = await self.request("POST", qrcode_api, json={})
            logger.debug(f"[小红书] 响应状态码: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                logger.debug(f"[小红书] API 响应: success={data.get('success')}, code={data.get('code')}")

                if data.get("success"):
                    qr_data = data.get("data", {})
                    qr_id = qr_data.get("qr_id", "")
                    qr_code = qr_data.get("code", "")

                    logger.debug(f"[小红书] qr_id={qr_id}, qr_code={qr_code}")

                    # 构建二维码内容 URL
                    qrcode_content = f"xhsdiscover://qrcode?code={qr_code}&qr_id={qr_id}"
                    logger.debug(f"[小红书] 二维码内容: {qrcode_content}")

                    # 生成二维码图片
                    qrcode_base64 = self._generate_qrcode_base64(qrcode_content)
                    logger.debug(f"[小红书] 二维码图片生成完成, 长度: {len(qrcode_base64)}")

                    # 保存 qr_id 用于后续状态检查
                    self._qr_id = qr_id
                    self._qr_code = qr_code

                    logger.info(f"[小红书] 获取二维码成功: qr_id={qr_id}")
                    return LoginQrcode(
                        qrcode_url=qrcode_base64,
                        qrcode_key=qr_id,
                        expire_in=300
                    )
                else:
                    logger.warning(f"[小红书] API 返回失败: success=False, msg={data.get('msg', 'N/A')}")
            else:
                logger.error(f"[小红书] HTTP 请求失败: status={response.status_code}, body={response.text[:200]}")

        except Exception as e:
            import traceback
            logger.error(f"[小红书] 获取登录二维码失败: {e}")
            logger.error(f"[小红书] 异常堆栈:\n{traceback.format_exc()}")

        # 返回占位数据
        logger.warning(f"[小红书] 返回占位二维码数据")
        return LoginQrcode(
            qrcode_url="https://via.placeholder.com/200?text=XiaoHongShu",
            qrcode_key=str(uuid.uuid4()),
            expire_in=300
        )

    async def check_login_status(
        self,
        qrcode_key: str
    ) -> Dict[str, Any]:
        """
        检查小红书登录状态

        Args:
            qrcode_key: 二维码标识 (qr_id)

        Returns:
            登录状态信息
        """
        try:
            # 检查是否有保存的 qr_id
            if not hasattr(self, "_qr_id") or not hasattr(self, "_qr_code"):
                return {"status": "expired", "username": None, "cookies": None}

            # 小红书二维码状态检查 API
            check_api = "https://edith.xiaohongshu.com/api/sns/web/v1/login/qrcode/status"
            params = {
                "qr_id": self._qr_id,
                "code": self._qr_code
            }

            response = await self.request("GET", check_api, params=params)

            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    status_data = data.get("data", {})
                    code_status = status_data.get("code_status", 0)

                    # 状态码映射
                    # 0: 等待扫码, 1: 已扫码待确认, 2: 已确认登录
                    if code_status == 0:
                        return {"status": "waiting", "username": None, "cookies": None}
                    elif code_status == 1:
                        return {"status": "scanned", "username": None, "cookies": None}
                    elif code_status == 2:
                        # 登录成功，获取 cookies
                        login_info = status_data.get("login_info", {})
                        session = login_info.get("session", "")

                        # 从响应头获取 cookies
                        cookies_dict = {}
                        for cookie in response.cookies.jar:
                            cookies_dict[cookie.name] = cookie.value

                        # 更新 cookies
                        self.cookies = cookies_dict

                        username = login_info.get("nickname", "用户")

                        logger.info(f"[小红书] 登录成功: {username}")
                        return {
                            "status": "confirmed",
                            "username": username,
                            "cookies": cookies_dict
                        }

        except Exception as e:
            logger.error(f"[小红书] 检查登录状态失败: {e}")

        return {"status": "waiting", "username": None, "cookies": None}

    async def check_cookies_valid(self) -> bool:
        """
        检查 Cookie 是否有效

        Returns:
            Cookie 是否有效
        """
        if not self.cookies:
            return False

        try:
            page = await self._get_page()
            await page.goto(self.BASE_URL, wait_until="networkidle", timeout=30000)

            # 检查是否显示用户信息（已登录状态）
            user_el = await page.query_selector(".user-info .user-name, .header-user .name")

            return user_el is not None

        except Exception as e:
            logger.error(f"[小红书] 检查 Cookie 有效性失败: {e}")

        return False


# 注册爬虫
SpiderManager.register("xiaohongshu", XiaohongshuSpider)
