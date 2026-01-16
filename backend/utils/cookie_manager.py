"""
Cookie 管理工具
提供 Cookie 的加密、解密和解析功能
"""
import base64
import json
from typing import Dict, Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from loguru import logger

from config import settings


class CookieManager:
    """Cookie 管理器"""

    _fernet: Optional[Fernet] = None

    @classmethod
    def _get_fernet(cls) -> Fernet:
        """
        获取 Fernet 加密器实例

        Returns:
            Fernet 实例
        """
        if cls._fernet is None:
            # 使用密钥派生函数生成加密密钥
            kdf = PBKDF2HMAC(
                algorithm=hashes.SHA256(),
                length=32,
                salt=b"cnews-salt-2024",  # 固定盐值
                iterations=100000
            )
            key = base64.urlsafe_b64encode(
                kdf.derive(settings.COOKIE_SECRET_KEY.encode())
            )
            cls._fernet = Fernet(key)

        return cls._fernet

    @classmethod
    def encrypt(cls, data: str) -> str:
        """
        加密数据

        Args:
            data: 原始数据

        Returns:
            加密后的字符串
        """
        try:
            fernet = cls._get_fernet()
            encrypted = fernet.encrypt(data.encode())
            return base64.urlsafe_b64encode(encrypted).decode()
        except Exception as e:
            logger.error(f"加密失败: {e}")
            raise

    @classmethod
    def decrypt(cls, encrypted_data: str) -> str:
        """
        解密数据

        Args:
            encrypted_data: 加密后的字符串

        Returns:
            原始数据
        """
        try:
            fernet = cls._get_fernet()
            encrypted = base64.urlsafe_b64decode(encrypted_data.encode())
            decrypted = fernet.decrypt(encrypted)
            return decrypted.decode()
        except Exception as e:
            logger.error(f"解密失败: {e}")
            raise

    @staticmethod
    def parse_cookie_string(cookie_string: str) -> Dict[str, str]:
        """
        解析 Cookie 字符串为字典

        Args:
            cookie_string: Cookie 字符串 (格式: "name1=value1; name2=value2")

        Returns:
            Cookie 字典
        """
        cookies = {}

        if not cookie_string:
            return cookies

        try:
            for item in cookie_string.split(";"):
                item = item.strip()
                if "=" in item:
                    name, value = item.split("=", 1)
                    cookies[name.strip()] = value.strip()
        except Exception as e:
            logger.error(f"解析 Cookie 失败: {e}")

        return cookies

    @staticmethod
    def dict_to_cookie_string(cookies: Dict[str, str]) -> str:
        """
        将 Cookie 字典转换为字符串

        Args:
            cookies: Cookie 字典

        Returns:
            Cookie 字符串
        """
        return "; ".join(f"{k}={v}" for k, v in cookies.items())

    @staticmethod
    def parse_browser_cookies(browser_cookies: list) -> Dict[str, str]:
        """
        解析浏览器 Cookie 列表

        Args:
            browser_cookies: Playwright 返回的 Cookie 列表

        Returns:
            Cookie 字典
        """
        cookies = {}

        for cookie in browser_cookies:
            name = cookie.get("name", "")
            value = cookie.get("value", "")
            if name:
                cookies[name] = value

        return cookies

    @classmethod
    def save_to_file(cls, platform: str, cookies: Dict[str, str]) -> None:
        """
        保存 Cookie 到文件

        Args:
            platform: 平台标识
            cookies: Cookie 字典
        """
        try:
            file_path = settings.COOKIES_DIR / f"{platform}.json"

            # 加密存储
            encrypted = cls.encrypt(json.dumps(cookies))

            with open(file_path, "w", encoding="utf-8") as f:
                json.dump({"data": encrypted}, f)

            logger.info(f"Cookie 已保存: {file_path}")

        except Exception as e:
            logger.error(f"保存 Cookie 失败: {e}")

    @classmethod
    def load_from_file(cls, platform: str) -> Optional[Dict[str, str]]:
        """
        从文件加载 Cookie

        Args:
            platform: 平台标识

        Returns:
            Cookie 字典，不存在则返回 None
        """
        try:
            file_path = settings.COOKIES_DIR / f"{platform}.json"

            if not file_path.exists():
                return None

            with open(file_path, "r", encoding="utf-8") as f:
                data = json.load(f)

            # 解密
            decrypted = cls.decrypt(data.get("data", ""))
            return json.loads(decrypted)

        except Exception as e:
            logger.error(f"加载 Cookie 失败: {e}")
            return None

    @classmethod
    def delete_file(cls, platform: str) -> None:
        """
        删除 Cookie 文件

        Args:
            platform: 平台标识
        """
        try:
            file_path = settings.COOKIES_DIR / f"{platform}.json"

            if file_path.exists():
                file_path.unlink()
                logger.info(f"Cookie 文件已删除: {file_path}")

        except Exception as e:
            logger.error(f"删除 Cookie 文件失败: {e}")
