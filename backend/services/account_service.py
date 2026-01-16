"""
账号管理服务
处理平台账号登录相关的业务逻辑
"""
from typing import Optional, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from models import Account
from utils.cookie_manager import CookieManager
from services.login_service import LoginService, LoginResult


class AccountService:
    """账号管理服务"""

    # 支持的平台
    SUPPORTED_PLATFORMS = {"weibo", "xiaohongshu", "douyin", "kuaishou", "bilibili"}

    # 二维码缓存
    _qrcode_cache: Dict[str, Dict[str, Any]] = {}

    @classmethod
    async def get_account(
        cls,
        db: AsyncSession,
        platform: str
    ) -> Optional[Account]:
        """
        获取平台账号

        Args:
            db: 数据库会话
            platform: 平台标识

        Returns:
            账号对象
        """
        result = await db.execute(
            select(Account).where(Account.platform == platform)
        )
        return result.scalar_one_or_none()

    @classmethod
    async def get_or_create_account(
        cls,
        db: AsyncSession,
        platform: str
    ) -> Account:
        """
        获取或创建平台账号

        Args:
            db: 数据库会话
            platform: 平台标识

        Returns:
            账号对象
        """
        account = await cls.get_account(db, platform)

        if not account:
            account = Account(platform=platform)
            db.add(account)
            await db.commit()
            await db.refresh(account)

        return account

    @classmethod
    async def get_all_accounts(cls, db: AsyncSession) -> Dict[str, Any]:
        """
        获取所有平台账号状态

        Args:
            db: 数据库会话

        Returns:
            账号状态列表
        """
        accounts = []

        for platform in cls.SUPPORTED_PLATFORMS:
            account = await cls.get_account(db, platform)

            if account:
                accounts.append(account.to_dict())
            else:
                accounts.append({
                    "platform": platform,
                    "username": None,
                    "loginStatus": "logout",
                    "loginTime": None,
                    "expireTime": None,
                    "updatedAt": None
                })

        return {"accounts": accounts}

    @classmethod
    async def start_login(
        cls,
        db: AsyncSession,
        platform: str
    ) -> Dict[str, Any]:
        """
        启动登录流程 - 返回二维码图片

        Args:
            db: 数据库会话
            platform: 平台标识

        Returns:
            登录会话信息，包含 session_key, expire_in, qrcode_base64
        """
        import sys
        print(f"[AccountService] 启动 {platform} 登录 (MindSpider 方式)", file=sys.stderr, flush=True)

        if platform not in cls.SUPPORTED_PLATFORMS:
            raise ValueError(f"不支持的平台: {platform}")

        try:
            # 启动登录 - 获取二维码
            session = await LoginService.start_login(platform)

            print(f"[AccountService] 二维码获取成功, key={session.session_key[:8]}...", file=sys.stderr, flush=True)

            return {
                "session_key": session.session_key,
                "expire_in": session.expire_in,
                "qrcode_base64": session.qrcode_base64  # 二维码 base64 图片
            }

        except Exception as e:
            import traceback
            print(f"[AccountService] 启动登录失败: {traceback.format_exc()}", file=sys.stderr, flush=True)
            raise

    @classmethod
    async def check_login_status(
        cls,
        db: AsyncSession,
        platform: str,
        session_key: str
    ) -> Dict[str, Any]:
        """
        检查登录状态

        Args:
            db: 数据库会话
            platform: 平台标识
            session_key: 会话标识

        Returns:
            登录状态信息，包含 status, username, cookies, qrcode_base64
        """
        import sys

        if platform not in cls.SUPPORTED_PLATFORMS:
            raise ValueError(f"不支持的平台: {platform}")

        try:
            # 检查登录状态
            result = await LoginService.check_login_status(session_key)

            print(f"[AccountService] 登录状态: {result.status}", file=sys.stderr, flush=True)

            # 如果登录成功，保存账号信息
            if result.status == "confirmed":
                await cls._save_login_info(
                    db,
                    platform,
                    result.username,
                    result.cookies
                )

            return {
                "status": result.status,
                "username": result.username,
                "cookies": result.cookies,
                "qrcode_base64": result.qrcode_base64  # 刷新后的二维码
            }

        except Exception as e:
            import traceback
            print(f"[AccountService] 检查状态失败: {traceback.format_exc()}", file=sys.stderr, flush=True)
            return {"status": "expired", "username": None, "cookies": None, "qrcode_base64": None}

    @classmethod
    async def _save_login_info(
        cls,
        db: AsyncSession,
        platform: str,
        username: Optional[str],
        cookies: Optional[Dict[str, str]]
    ) -> None:
        """
        保存登录信息

        Args:
            db: 数据库会话
            platform: 平台标识
            username: 用户名
            cookies: Cookie 字典
        """
        account = await cls.get_or_create_account(db, platform)

        account.username = username
        account.login_status = "login"
        account.login_time = datetime.now()

        # 加密存储 Cookie
        if cookies:
            # 将字典转为字符串
            if isinstance(cookies, dict):
                cookie_str = ";".join([f"{k}={v}" for k, v in cookies.items()])
            else:
                cookie_str = str(cookies)
            account.cookies = CookieManager.encrypt(cookie_str)

        await db.commit()
        logger.info(f"[{platform}] 登录成功: {username}")

    @classmethod
    async def logout(
        cls,
        db: AsyncSession,
        platform: str
    ) -> None:
        """
        退出登录

        Args:
            db: 数据库会话
            platform: 平台标识
        """
        account = await cls.get_account(db, platform)

        if account:
            account.cookies = None
            account.login_status = "logout"
            account.username = None
            account.user_id = None
            await db.commit()

            logger.info(f"[{platform}] 已退出登录")

    @classmethod
    async def get_cookies(
        cls,
        db: AsyncSession,
        platform: str
    ) -> Optional[str]:
        """
        获取平台 Cookie

        Args:
            db: 数据库会话
            platform: 平台标识

        Returns:
            解密后的 Cookie 字符串
        """
        account = await cls.get_account(db, platform)

        if account and account.cookies:
            return CookieManager.decrypt(account.cookies)

        return None

    @classmethod
    async def check_cookies_valid(
        cls,
        db: AsyncSession,
        platform: str
    ) -> bool:
        """
        检查 Cookie 是否有效

        Args:
            db: 数据库会话
            platform: 平台标识

        Returns:
            是否有效
        """
        cookies = await cls.get_cookies(db, platform)
        if not cookies:
            return False

        spider = SpiderManager.get_spider(platform)
        if not spider:
            return False

        # 设置 Cookie 并验证
        spider.set_cookies(CookieManager.parse_cookie_string(cookies))
        return await spider.check_cookies_valid()
