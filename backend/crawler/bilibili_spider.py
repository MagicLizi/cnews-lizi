"""
B站爬虫
实现 Bilibili 平台的内容爬取功能
"""
import io
import base64
from typing import List, Dict, Any, Optional
from datetime import datetime
from loguru import logger
import qrcode

from .base_spider import BaseSpider, CrawledContent, LoginQrcode
from .spider_manager import SpiderManager


class BilibiliSpider(BaseSpider):
    """B站爬虫"""

    platform = "bilibili"
    platform_name = "B站"

    # API 接口
    SEARCH_API = "https://api.bilibili.com/x/web-interface/search/type"
    DETAIL_API = "https://api.bilibili.com/x/web-interface/view"
    QRCODE_API = "https://passport.bilibili.com/x/passport-login/web/qrcode/generate"
    QRCODE_POLL_API = "https://passport.bilibili.com/x/passport-login/web/qrcode/poll"

    def __init__(self):
        super().__init__()
        self.headers.update({
            "Referer": "https://www.bilibili.com/"
        })

    async def search_by_keyword(
        self,
        keyword: str,
        max_count: int = 100
    ) -> List[CrawledContent]:
        """
        搜索B站视频

        Args:
            keyword: 搜索关键词
            max_count: 最大爬取数量

        Returns:
            爬取的内容列表
        """
        results: List[CrawledContent] = []
        page = 1
        page_size = 20

        while len(results) < max_count and self.is_running:
            try:
                params = {
                    "search_type": "video",
                    "keyword": keyword,
                    "page": page,
                    "page_size": page_size,
                    "order": "totalrank"  # 综合排序
                }

                response = await self.request("GET", self.SEARCH_API, params=params)

                if response.status_code != 200:
                    logger.warning(f"[B站] 搜索请求失败: {response.status_code}")
                    break

                data = response.json()

                if data.get("code") != 0:
                    logger.warning(f"[B站] 搜索响应异常: {data.get('message')}")
                    break

                videos = data.get("data", {}).get("result", [])

                if not videos:
                    logger.info(f"[B站] 关键词「{keyword}」第 {page} 页无更多数据")
                    break

                for video in videos:
                    content = self._parse_video(video)
                    if content:
                        results.append(content)

                        if len(results) >= max_count:
                            break

                logger.info(f"[B站] 关键词「{keyword}」第 {page} 页获取 {len(videos)} 条")
                page += 1
                await self.sleep()

            except Exception as e:
                logger.error(f"[B站] 搜索异常: {e}")
                break

        return results

    def _parse_video(self, video: Dict[str, Any]) -> Optional[CrawledContent]:
        """
        解析视频数据

        Args:
            video: 视频原始数据

        Returns:
            解析后的内容
        """
        try:
            # 解析发布时间
            pubdate = video.get("pubdate", 0)
            publish_time = datetime.fromtimestamp(pubdate) if pubdate else None

            # 清理标题中的高亮标签
            title = video.get("title", "")
            title = title.replace("<em class=\"keyword\">", "").replace("</em>", "")

            return CrawledContent(
                platform=self.platform,
                content_id=video.get("bvid", ""),
                title=title,
                content=video.get("description", ""),
                url=f"https://www.bilibili.com/video/{video.get('bvid')}",
                author_id=str(video.get("mid", "")),
                author_name=video.get("author", ""),
                cover_image=video.get("pic", ""),
                publish_time=publish_time,
                like_count=self.parse_count(video.get("like", 0)),
                comment_count=self.parse_count(video.get("review", 0)),
                share_count=0,
                view_count=self.parse_count(video.get("play", 0)),
                extra_data={
                    "duration": video.get("duration", ""),
                    "tag": video.get("tag", ""),
                    "danmaku": video.get("video_review", 0)
                }
            )

        except Exception as e:
            logger.error(f"[B站] 解析视频数据失败: {e}")
            return None

    async def get_content_detail(
        self,
        content_id: str
    ) -> Optional[CrawledContent]:
        """
        获取视频详情

        Args:
            content_id: 视频 BV 号

        Returns:
            视频详情
        """
        try:
            params = {"bvid": content_id}
            response = await self.request("GET", self.DETAIL_API, params=params)

            if response.status_code != 200:
                return None

            data = response.json()
            if data.get("code") != 0:
                return None

            video = data.get("data", {})

            # 解析发布时间
            pubdate = video.get("pubdate", 0)
            publish_time = datetime.fromtimestamp(pubdate) if pubdate else None

            stat = video.get("stat", {})

            return CrawledContent(
                platform=self.platform,
                content_id=video.get("bvid", ""),
                title=video.get("title", ""),
                content=video.get("desc", ""),
                url=f"https://www.bilibili.com/video/{video.get('bvid')}",
                author_id=str(video.get("owner", {}).get("mid", "")),
                author_name=video.get("owner", {}).get("name", ""),
                cover_image=video.get("pic", ""),
                publish_time=publish_time,
                like_count=stat.get("like", 0),
                comment_count=stat.get("reply", 0),
                share_count=stat.get("share", 0),
                view_count=stat.get("view", 0),
                extra_data={
                    "duration": video.get("duration", 0),
                    "coin": stat.get("coin", 0),
                    "favorite": stat.get("favorite", 0),
                    "danmaku": stat.get("danmaku", 0)
                }
            )

        except Exception as e:
            logger.error(f"[B站] 获取详情失败: {e}")
            return None

    def _generate_qrcode_base64(self, url: str) -> str:
        """
        将 URL 转换为 base64 格式的二维码图片

        Args:
            url: 需要编码的 URL

        Returns:
            base64 格式的二维码图片 (data:image/png;base64,...)
        """
        # 创建二维码
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=2,
        )
        qr.add_data(url)
        qr.make(fit=True)

        # 生成图片
        img = qr.make_image(fill_color="black", back_color="white")

        # 转换为 base64
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")

        return f"data:image/png;base64,{img_base64}"

    async def login_with_qrcode(self) -> LoginQrcode:
        """
        获取B站登录二维码

        Returns:
            登录二维码信息
        """
        logger.info(f"[B站] 开始获取登录二维码, API: {self.QRCODE_API}")
        try:
            logger.debug(f"[B站] 发送请求到: {self.QRCODE_API}")
            response = await self.request("GET", self.QRCODE_API)
            logger.debug(f"[B站] 响应状态码: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                logger.debug(f"[B站] API 响应: code={data.get('code')}, message={data.get('message', 'N/A')}")

                if data.get("code") == 0:
                    qr_data = data.get("data", {})
                    login_url = qr_data.get("url", "")
                    qrcode_key = qr_data.get("qrcode_key", "")

                    logger.debug(f"[B站] 获取到 login_url 长度: {len(login_url)}")
                    logger.debug(f"[B站] login_url: {login_url[:100] if login_url else 'EMPTY'}...")

                    # 将登录 URL 转换为二维码图片 base64
                    logger.debug(f"[B站] 开始生成二维码图片...")
                    qrcode_base64 = self._generate_qrcode_base64(login_url)
                    logger.debug(f"[B站] 二维码图片生成完成, 长度: {len(qrcode_base64)}")

                    logger.info(f"[B站] 获取二维码成功: qrcode_key={qrcode_key}")
                    return LoginQrcode(
                        qrcode_url=qrcode_base64,
                        qrcode_key=qrcode_key,
                        expire_in=180
                    )
                else:
                    logger.error(f"[B站] API 返回错误: code={data.get('code')}, message={data.get('message')}")
            else:
                logger.error(f"[B站] HTTP 请求失败: status={response.status_code}, body={response.text[:200]}")

        except Exception as e:
            import traceback
            logger.error(f"[B站] 获取二维码异常: {e}")
            logger.error(f"[B站] 异常堆栈:\n{traceback.format_exc()}")

        # 返回占位数据
        logger.warning(f"[B站] 返回占位二维码数据")
        import uuid
        return LoginQrcode(
            qrcode_url="https://via.placeholder.com/200?text=Bilibili",
            qrcode_key=str(uuid.uuid4()),
            expire_in=180
        )

    async def check_login_status(
        self,
        qrcode_key: str
    ) -> Dict[str, Any]:
        """
        检查B站登录状态

        Args:
            qrcode_key: 二维码标识

        Returns:
            登录状态信息
        """
        try:
            params = {"qrcode_key": qrcode_key}
            response = await self.request("GET", self.QRCODE_POLL_API, params=params)

            if response.status_code == 200:
                data = response.json()
                if data.get("code") == 0:
                    poll_data = data.get("data", {})
                    code = poll_data.get("code", 0)

                    status_map = {
                        0: "confirmed",   # 登录成功
                        86038: "expired", # 二维码过期
                        86090: "scanned", # 已扫码待确认
                        86101: "waiting"  # 等待扫码
                    }

                    return {
                        "status": status_map.get(code, "waiting"),
                        "username": None,
                        "cookies": None
                    }

        except Exception as e:
            logger.error(f"[B站] 检查登录状态失败: {e}")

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
            response = await self.request(
                "GET",
                "https://api.bilibili.com/x/web-interface/nav"
            )

            if response.status_code == 200:
                data = response.json()
                return data.get("data", {}).get("isLogin", False)

        except Exception:
            pass

        return False


# 注册爬虫
SpiderManager.register("bilibili", BilibiliSpider)
