"""
登录服务 - 基于 MindSpider
使用 MindSpider 的方式实现各平台的二维码登录功能
适用于服务器部署场景，返回 base64 二维码图片
"""
import asyncio
import sys
import uuid
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger

from playwright.async_api import async_playwright, BrowserContext, Page, Browser, Playwright

# 添加 media_crawler 到路径
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'media_crawler'))

from tools.crawler_util import (
    find_login_qrcode,
    convert_cookies,
    convert_str_cookie_to_dict,
    get_user_agent
)


@dataclass
class LoginSession:
    """登录会话信息"""
    session_key: str
    expire_in: int = 300
    qrcode_base64: Optional[str] = None  # 二维码 base64 图片


@dataclass
class LoginResult:
    """登录结果"""
    status: str  # waiting/scanned/confirmed/expired/need_refresh
    username: Optional[str] = None
    cookies: Optional[Dict[str, str]] = None
    qrcode_base64: Optional[str] = None  # 刷新后的二维码


@dataclass
class LoginSessionData:
    """登录会话数据"""
    platform: str
    playwright: Playwright
    browser: Browser
    context: BrowserContext
    page: Page
    config: Dict[str, Any]
    initial_cookies: Dict[str, str]
    created_at: datetime
    no_logged_in_session: str = ""  # 未登录时的 session 标识


class LoginService:
    """
    登录服务
    管理各平台的二维码登录流程 (MindSpider 方式)
    """

    # 平台配置
    PLATFORM_CONFIG = {
        "bilibili": {
            "url": "https://www.bilibili.com",
            "login_button": "xpath=//div[@class='right-entry__outside go-login-btn']//div",
            "qrcode_selector": "xpath=//div[@class='qrcode-img']//img",
            "cookie_check_keys": ["SESSDATA", "DedeUserID"],
            "domain": ".bilibili.com",
        },
        "xiaohongshu": {
            "url": "https://www.xiaohongshu.com",
            "login_button": "xpath=//*[@id='app']/div[1]/div[2]/div[1]/ul/div[1]/button",
            "qrcode_selector": "xpath=//img[@class='qrcode-img']",
            "cookie_check_keys": ["web_session"],
            "required_cookies": ["a1", "web_session"],  # a1 是签名必需的
            "domain": ".xiaohongshu.com",
            "session_key": "web_session",  # 用于判断登录状态的 cookie key
        },
        "douyin": {
            "url": "https://www.douyin.com",
            "login_button": "xpath=//p[text() = '登录']",
            "qrcode_selector": "xpath=//div[@id='animate_qrcode_container']//img",
            "cookie_check_keys": ["LOGIN_STATUS"],
            "required_cookies": ["sessionid", "ttwid"],
            "domain": ".douyin.com",
            "check_local_storage": True,  # 抖音需要检查 localStorage
        },
        "kuaishou": {
            "url": "https://www.kuaishou.com",
            "login_button": "xpath=//p[text()='登录']",
            "qrcode_selector": "//div[@class='qrcode-img']//img",
            "cookie_check_keys": ["passToken"],
            "required_cookies": ["passToken", "userId"],
            "domain": ".kuaishou.com",
        },
        "weibo": {
            "url": "https://weibo.com",
            "login_button": None,
            "qrcode_selector": "xpath=//div[@class='qrcode']//img",
            "cookie_check_keys": ["SUB", "SUBP"],
            "domain": ".weibo.com",
        }
    }

    # 活跃的登录会话
    _sessions: Dict[str, LoginSessionData] = {}

    @classmethod
    async def start_login(cls, platform: str) -> LoginSession:
        """
        启动登录流程 - 返回二维码图片

        Args:
            platform: 平台标识

        Returns:
            LoginSession 包含 session_key 和 qrcode_base64
        """
        print(f"[LoginService] 启动 {platform} 登录 (MindSpider 方式)", file=sys.stderr, flush=True)

        config = cls.PLATFORM_CONFIG.get(platform)
        if not config:
            raise ValueError(f"不支持的平台: {platform}")

        try:
            # 启动浏览器 (无头模式，适合服务器部署)
            playwright = await async_playwright().start()
            browser = await playwright.chromium.launch(
                headless=True,  # 服务器部署使用无头模式
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                    "--disable-dev-shm-usage",
                    "--disable-gpu",
                ]
            )

            # 创建上下文和页面
            context = await browser.new_context(
                viewport={"width": 1920, "height": 1080},
                user_agent=get_user_agent(),
            )
            page = await context.new_page()

            # 访问平台
            print(f"[LoginService] 访问 {config['url']}", file=sys.stderr, flush=True)
            try:
                await page.goto(config['url'], wait_until="domcontentloaded", timeout=30000)
            except Exception as e:
                print(f"[LoginService] 页面加载超时，继续: {e}", file=sys.stderr, flush=True)

            await asyncio.sleep(2)

            # 点击登录按钮
            if config.get('login_button'):
                try:
                    btn = page.locator(config['login_button'])
                    await btn.click(timeout=5000)
                    await asyncio.sleep(1)
                except Exception as e:
                    print(f"[LoginService] 点击登录按钮失败: {e}", file=sys.stderr, flush=True)

            # 等待二维码出现并获取
            qrcode_base64 = await find_login_qrcode(page, config['qrcode_selector'])
            if not qrcode_base64:
                print(f"[LoginService] 未找到二维码，尝试再次点击登录按钮", file=sys.stderr, flush=True)
                if config.get('login_button'):
                    try:
                        btn = page.locator(config['login_button'])
                        await btn.click(timeout=5000)
                        await asyncio.sleep(2)
                        qrcode_base64 = await find_login_qrcode(page, config['qrcode_selector'])
                    except Exception as e:
                        print(f"[LoginService] 再次点击失败: {e}", file=sys.stderr, flush=True)

            if not qrcode_base64:
                await browser.close()
                await playwright.stop()
                raise ValueError(f"无法获取 {platform} 二维码，请稍后重试")

            # 获取初始 cookies (用于比较登录状态)
            initial_cookies = await context.cookies()
            _, initial_dict = convert_cookies(initial_cookies)

            # 获取未登录时的 session 标识
            session_key_name = config.get("session_key", config["cookie_check_keys"][0])
            no_logged_in_session = initial_dict.get(session_key_name, "")

            print(f"[LoginService] 初始 cookies: {list(initial_dict.keys())}", file=sys.stderr, flush=True)
            print(f"[LoginService] 二维码获取成功", file=sys.stderr, flush=True)

            # 生成会话
            session_key = str(uuid.uuid4())
            cls._sessions[session_key] = LoginSessionData(
                platform=platform,
                playwright=playwright,
                browser=browser,
                context=context,
                page=page,
                config=config,
                initial_cookies=initial_dict,
                created_at=datetime.now(),
                no_logged_in_session=no_logged_in_session,
            )

            print(f"[LoginService] 会话创建成功: {session_key[:8]}...", file=sys.stderr, flush=True)

            return LoginSession(
                session_key=session_key,
                expire_in=300,
                qrcode_base64=qrcode_base64
            )

        except Exception as e:
            logger.error(f"[LoginService] 启动登录失败: {e}")
            import traceback
            print(f"[LoginService] 错误: {traceback.format_exc()}", file=sys.stderr, flush=True)
            raise

    @classmethod
    async def check_login_status(cls, session_key: str) -> LoginResult:
        """
        检查登录状态

        Args:
            session_key: 会话标识

        Returns:
            LoginResult 对象
        """
        session = cls._sessions.get(session_key)

        # 会话不存在
        if not session:
            print(f"[LoginService] 会话不存在: {session_key[:8]}...", file=sys.stderr, flush=True)
            return LoginResult(status="expired")

        # 检查是否超时 (5分钟)
        elapsed = (datetime.now() - session.created_at).total_seconds()
        if elapsed > 300:
            print(f"[LoginService] 会话超时", file=sys.stderr, flush=True)
            await cls._cleanup_session(session_key)
            return LoginResult(status="expired")

        platform = session.platform
        context = session.context
        page = session.page
        config = session.config

        # 检查浏览器是否被关闭
        try:
            is_closed = page.is_closed()
        except:
            is_closed = True

        if is_closed:
            print(f"[LoginService] 浏览器已关闭", file=sys.stderr, flush=True)
            await cls._cleanup_session(session_key)
            return LoginResult(status="expired")

        # 检查登录状态
        try:
            # 特殊处理：抖音检查 localStorage
            if config.get("check_local_storage"):
                is_logged_in = await cls._check_douyin_login(session)
                if is_logged_in:
                    return await cls._handle_login_success(session_key, session)

            # 通用方式：检查 cookies 变化
            current_cookies = await context.cookies()
            _, current_dict = convert_cookies(current_cookies)

            # 检查关键 cookie 是否变化
            for key in config["cookie_check_keys"]:
                initial_val = session.initial_cookies.get(key, "")
                current_val = current_dict.get(key, "")

                if current_val and current_val != initial_val:
                    print(f"[LoginService] 登录成功! cookie '{key}' 已变化", file=sys.stderr, flush=True)
                    return await cls._handle_login_success(session_key, session)

            # 检查页面状态
            try:
                content = await page.content()
                if "验证码" in content or "请通过验证" in content:
                    print(f"[LoginService] 需要验证码", file=sys.stderr, flush=True)
                    return LoginResult(status="need_verify")
                if "已扫码" in content or "确认登录" in content:
                    return LoginResult(status="scanned")
                if "二维码已过期" in content or "已失效" in content:
                    # 尝试刷新二维码
                    new_qrcode = await cls._try_refresh_qrcode(session)
                    if new_qrcode:
                        return LoginResult(status="need_refresh", qrcode_base64=new_qrcode)
                    return LoginResult(status="expired")
            except:
                pass

            return LoginResult(status="waiting")

        except Exception as e:
            print(f"[LoginService] 检查状态出错: {e}", file=sys.stderr, flush=True)
            await cls._cleanup_session(session_key)
            return LoginResult(status="expired")

    @classmethod
    async def _check_douyin_login(cls, session: LoginSessionData) -> bool:
        """检查抖音登录状态 (通过 localStorage)"""
        try:
            for page in session.context.pages:
                try:
                    local_storage = await page.evaluate("() => window.localStorage")
                    if local_storage.get("HasUserLogin", "") == "1":
                        return True
                except:
                    pass

            # 也检查 cookie
            current_cookies = await session.context.cookies()
            _, cookie_dict = convert_cookies(current_cookies)
            if cookie_dict.get("LOGIN_STATUS") == "1":
                return True

            return False
        except Exception as e:
            print(f"[LoginService] 检查抖音登录状态失败: {e}", file=sys.stderr, flush=True)
            return False

    @classmethod
    async def _handle_login_success(cls, session_key: str, session: LoginSessionData) -> LoginResult:
        """处理登录成功"""
        context = session.context
        config = session.config
        platform = session.platform

        # 获取所有 cookies
        current_cookies = await context.cookies()
        cookies_str, current_dict = convert_cookies(current_cookies)

        # 检查必需的 cookie 是否都存在
        required_cookies = config.get("required_cookies", [])
        missing_cookies = [c for c in required_cookies if not current_dict.get(c)]
        if missing_cookies:
            print(f"[LoginService] 警告: 缺少必需 cookies: {missing_cookies}", file=sys.stderr, flush=True)
            print(f"[LoginService] 当前 cookies: {list(current_dict.keys())}", file=sys.stderr, flush=True)

        # 尝试获取用户名
        username = await cls._try_get_username(session)

        # 等待重定向完成
        await asyncio.sleep(2)

        # 再次获取 cookies (重定向后可能有新的 cookies)
        final_cookies = await context.cookies()
        _, final_dict = convert_cookies(final_cookies)

        # 合并 cookies
        all_cookies = {**current_dict, **final_dict}

        print(f"[LoginService] 最终 cookies: {list(all_cookies.keys())}", file=sys.stderr, flush=True)

        # 清理会话
        await cls._cleanup_session(session_key)

        return LoginResult(
            status="confirmed",
            username=username or "用户",
            cookies=all_cookies
        )

    @classmethod
    async def _try_get_username(cls, session: LoginSessionData) -> Optional[str]:
        """尝试获取用户名"""
        try:
            page = session.page
            platform = session.platform

            if platform == "xiaohongshu":
                # 小红书从页面获取用户名
                ele = await page.query_selector("xpath=//div[@class='user-name']")
                if ele:
                    return await ele.text_content()
            elif platform == "douyin":
                # 抖音从页面获取用户名
                ele = await page.query_selector("xpath=//span[@class='name']")
                if ele:
                    return await ele.text_content()
            elif platform == "kuaishou":
                # 快手从页面获取用户名
                ele = await page.query_selector("xpath=//span[@class='user-name']")
                if ele:
                    return await ele.text_content()

            return None
        except:
            return None

    @classmethod
    async def _try_refresh_qrcode(cls, session: LoginSessionData) -> Optional[str]:
        """尝试刷新二维码"""
        try:
            page = session.page
            config = session.config

            # 尝试点击刷新按钮
            refresh_selectors = [
                "xpath=//div[contains(@class, 'refresh')]",
                "xpath=//span[text()='刷新']",
                "xpath=//a[contains(@class, 'refresh')]",
            ]

            for selector in refresh_selectors:
                try:
                    btn = page.locator(selector)
                    await btn.click(timeout=2000)
                    await asyncio.sleep(1)
                    break
                except:
                    continue

            # 获取新的二维码
            new_qrcode = await find_login_qrcode(page, config['qrcode_selector'])
            return new_qrcode

        except Exception as e:
            print(f"[LoginService] 刷新二维码失败: {e}", file=sys.stderr, flush=True)
            return None

    @classmethod
    async def _cleanup_session(cls, session_key: str):
        """清理会话"""
        session = cls._sessions.pop(session_key, None)
        if session:
            try:
                await session.browser.close()
            except:
                pass
            try:
                await session.playwright.stop()
            except:
                pass
            print(f"[LoginService] 会话已清理: {session_key[:8]}...", file=sys.stderr, flush=True)

    @classmethod
    async def cancel_login(cls, session_key: str):
        """取消登录（关闭浏览器）"""
        await cls._cleanup_session(session_key)

    @classmethod
    async def refresh_qrcode(cls, session_key: str) -> Optional[str]:
        """
        刷新二维码

        Args:
            session_key: 会话标识

        Returns:
            新的二维码 base64，如果失败返回 None
        """
        session = cls._sessions.get(session_key)
        if not session:
            return None

        return await cls._try_refresh_qrcode(session)
