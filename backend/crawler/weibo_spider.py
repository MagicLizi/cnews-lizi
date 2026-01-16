"""
微博爬虫
实现微博平台的内容爬取功能
"""
import io
import base64
import uuid
import time
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
import re
from urllib.parse import quote
from loguru import logger
import qrcode

from .base_spider import BaseSpider, CrawledContent, LoginQrcode
from .spider_manager import SpiderManager


class WeiboSpider(BaseSpider):
    """微博爬虫"""

    platform = "weibo"
    platform_name = "微博"

    # API 接口
    SEARCH_API = "https://m.weibo.cn/api/container/getIndex"
    DETAIL_API = "https://m.weibo.cn/statuses/extend"
    QRCODE_API = "https://login.sina.com.cn/sso/qrcode/image"
    QRCODE_CHECK_API = "https://login.sina.com.cn/sso/qrcode/check"

    def __init__(self):
        super().__init__()
        self.headers.update({
            "Referer": "https://m.weibo.cn/",
            "X-Requested-With": "XMLHttpRequest"
        })

    async def search_by_keyword(
        self,
        keyword: str,
        max_count: int = 100
    ) -> List[CrawledContent]:
        """
        搜索微博内容

        Args:
            keyword: 搜索关键词
            max_count: 最大爬取数量

        Returns:
            爬取的内容列表
        """
        results: List[CrawledContent] = []
        page = 1
        container_id = f"100103type=1&q={quote(keyword)}"

        while len(results) < max_count and self.is_running:
            try:
                params = {
                    "containerid": container_id,
                    "page_type": "searchall",
                    "page": page
                }

                response = await self.request("GET", self.SEARCH_API, params=params)

                if response.status_code != 200:
                    logger.warning(f"[微博] 搜索请求失败: {response.status_code}")
                    break

                data = response.json()

                if data.get("ok") != 1:
                    logger.warning(f"[微博] 搜索响应异常: {data.get('msg')}")
                    break

                cards = data.get("data", {}).get("cards", [])

                if not cards:
                    logger.info(f"[微博] 关键词「{keyword}」第 {page} 页无更多数据")
                    break

                for card in cards:
                    if card.get("card_type") != 9:
                        continue

                    mblog = card.get("mblog", {})
                    if not mblog:
                        continue

                    content = self._parse_mblog(mblog)
                    if content:
                        results.append(content)

                        if len(results) >= max_count:
                            break

                logger.info(f"[微博] 关键词「{keyword}」第 {page} 页获取 {len(cards)} 条")
                page += 1
                await self.sleep()

            except Exception as e:
                logger.error(f"[微博] 搜索异常: {e}")
                break

        return results

    def _parse_mblog(self, mblog: Dict[str, Any]) -> Optional[CrawledContent]:
        """
        解析微博数据

        Args:
            mblog: 微博原始数据

        Returns:
            解析后的内容
        """
        try:
            # 提取文本内容
            text = mblog.get("text", "")
            # 移除 HTML 标签
            text = re.sub(r"<[^>]+>", "", text)

            # 提取用户信息
            user = mblog.get("user", {})

            # 解析发布时间
            created_at = mblog.get("created_at", "")
            publish_time = self._parse_weibo_time(created_at)

            return CrawledContent(
                platform=self.platform,
                content_id=str(mblog.get("id", "")),
                title=None,  # 微博没有标题
                content=text,
                url=f"https://m.weibo.cn/detail/{mblog.get('id')}",
                author_id=str(user.get("id", "")),
                author_name=user.get("screen_name", ""),
                cover_image=user.get("profile_image_url"),
                publish_time=publish_time,
                like_count=self.parse_count(mblog.get("attitudes_count", 0)),
                comment_count=self.parse_count(mblog.get("comments_count", 0)),
                share_count=self.parse_count(mblog.get("reposts_count", 0)),
                view_count=0,
                extra_data={
                    "source": mblog.get("source", ""),
                    "pics": mblog.get("pics", [])
                }
            )

        except Exception as e:
            logger.error(f"[微博] 解析微博数据失败: {e}")
            return None

    def _parse_weibo_time(self, time_str: str) -> Optional[datetime]:
        """
        解析微博时间格式

        Args:
            time_str: 原始时间字符串

        Returns:
            datetime 对象
        """
        if not time_str:
            return None

        try:
            # 处理 "刚刚" "x分钟前" "x小时前" "昨天" 等格式
            now = datetime.now()

            if "刚刚" in time_str:
                return now
            elif "分钟前" in time_str:
                minutes = int(re.search(r"\d+", time_str).group())
                return now.replace(minute=now.minute - minutes)
            elif "小时前" in time_str:
                hours = int(re.search(r"\d+", time_str).group())
                return now.replace(hour=now.hour - hours)
            elif "昨天" in time_str:
                time_part = time_str.replace("昨天", "").strip()
                if time_part:
                    hour, minute = map(int, time_part.split(":"))
                    return now.replace(day=now.day - 1, hour=hour, minute=minute)
                return now.replace(day=now.day - 1)
            else:
                # 尝试标准格式解析
                for fmt in ["%a %b %d %H:%M:%S %z %Y", "%Y-%m-%d %H:%M:%S", "%m-%d"]:
                    try:
                        return datetime.strptime(time_str, fmt)
                    except ValueError:
                        continue

        except Exception:
            pass

        return None

    async def get_content_detail(
        self,
        content_id: str
    ) -> Optional[CrawledContent]:
        """
        获取微博详情

        Args:
            content_id: 微博ID

        Returns:
            微博详情
        """
        try:
            params = {"id": content_id}
            response = await self.request("GET", self.DETAIL_API, params=params)

            if response.status_code != 200:
                return None

            data = response.json()
            if data.get("ok") != 1:
                return None

            mblog = data.get("data", {})
            return self._parse_mblog(mblog)

        except Exception as e:
            logger.error(f"[微博] 获取详情失败: {e}")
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
        获取微博登录二维码

        微博使用 SSO 接口获取二维码

        Returns:
            登录二维码信息
        """
        logger.info(f"[微博] 开始获取登录二维码")
        try:
            # 微博二维码登录 API
            qrcode_api = "https://login.sina.com.cn/sso/qrcode/image"
            params = {
                "entry": "weibo",
                "size": "180",
                "callback": f"STK_{int(time.time() * 1000)}"
            }

            logger.debug(f"[微博] 发送请求到: {qrcode_api}")
            response = await self.request("GET", qrcode_api, params=params)
            logger.debug(f"[微博] 响应状态码: {response.status_code}")

            if response.status_code == 200:
                # 微博返回的是 JSONP 格式，需要解析
                text = response.text
                logger.debug(f"[微博] 响应内容前200字符: {text[:200]}")

                # 提取 JSON 数据
                json_str = re.search(r'\((.*)\)', text)
                if json_str:
                    data = json.loads(json_str.group(1))
                    logger.debug(f"[微博] 解析后 retcode: {data.get('retcode')}")

                    if data.get("retcode") == 20000000:
                        qr_data = data.get("data", {})
                        qrid = qr_data.get("qrid", "")
                        image_url = qr_data.get("image", "")

                        logger.debug(f"[微博] qrid: {qrid}, image长度: {len(image_url) if image_url else 0}")

                        if image_url:
                            # 微博返回的 image 是 base64 编码的图片
                            # 确保格式正确
                            if not image_url.startswith("data:"):
                                image_url = f"data:image/png;base64,{image_url}"

                            # 保存 qrid 用于后续状态检查
                            self._qr_id = qrid

                            logger.info(f"[微博] 获取二维码成功: qrid={qrid}, image长度={len(image_url)}")
                            return LoginQrcode(
                                qrcode_url=image_url,
                                qrcode_key=qrid,
                                expire_in=300
                            )
                        else:
                            logger.error(f"[微博] image 为空")
                    else:
                        logger.warning(f"[微博] API 返回错误: retcode={data.get('retcode')}, msg={data.get('msg', 'N/A')}")
                else:
                    logger.error(f"[微博] 无法解析 JSONP 响应")
            else:
                logger.error(f"[微博] HTTP 请求失败: status={response.status_code}")

        except Exception as e:
            import traceback
            logger.error(f"[微博] 获取登录二维码失败: {e}")
            logger.error(f"[微博] 异常堆栈:\n{traceback.format_exc()}")

        logger.warning(f"[微博] 返回占位二维码数据")
        return LoginQrcode(
            qrcode_url="https://via.placeholder.com/200?text=WeiBo",
            qrcode_key=str(uuid.uuid4()),
            expire_in=300
        )

    async def check_login_status(
        self,
        qrcode_key: str
    ) -> Dict[str, Any]:
        """
        检查微博登录状态

        Args:
            qrcode_key: 二维码标识 (qrid)

        Returns:
            登录状态信息
        """
        try:
            # 检查是否有保存的 qrid
            if not hasattr(self, "_qr_id"):
                return {"status": "expired", "username": None, "cookies": None}

            # 微博二维码状态检查 API
            check_api = "https://login.sina.com.cn/sso/qrcode/check"
            params = {
                "entry": "weibo",
                "qrid": self._qr_id,
                "callback": f"STK_{int(time.time() * 1000)}"
            }

            response = await self.request("GET", check_api, params=params)

            if response.status_code == 200:
                # 解析 JSONP 响应
                text = response.text
                json_str = re.search(r'\((.*)\)', text)
                if json_str:
                    data = json.loads(json_str.group(1))
                    retcode = data.get("retcode", -1)

                    # 状态码映射
                    # 20000000: 等待扫码
                    # 20000001: 已扫码待确认
                    # 20000002: 登录成功
                    # 50114001: 二维码过期
                    if retcode == 20000000:
                        return {"status": "waiting", "username": None, "cookies": None}
                    elif retcode == 20000001:
                        return {"status": "scanned", "username": None, "cookies": None}
                    elif retcode == 20000002:
                        # 登录成功
                        login_data = data.get("data", {})
                        alt = login_data.get("alt", "")

                        # 获取 cookies
                        cookies_dict = {}
                        for cookie in response.cookies.jar:
                            cookies_dict[cookie.name] = cookie.value

                        # 更新 cookies
                        self.cookies = cookies_dict

                        # 尝试获取用户名
                        username = login_data.get("nick", "微博用户")

                        logger.info(f"[微博] 登录成功: {username}")
                        return {
                            "status": "confirmed",
                            "username": username,
                            "cookies": cookies_dict
                        }
                    elif retcode == 50114001 or retcode == 50114002:
                        return {"status": "expired", "username": None, "cookies": None}

        except Exception as e:
            logger.error(f"[微博] 检查登录状态失败: {e}")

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
            # 尝试访问用户信息接口验证
            response = await self.request(
                "GET",
                "https://m.weibo.cn/api/config"
            )

            if response.status_code == 200:
                data = response.json()
                return data.get("data", {}).get("login", False)

        except Exception:
            pass

        return False


# 注册爬虫
SpiderManager.register("weibo", WeiboSpider)
