"""
账号相关 Pydantic 模式
"""
from typing import Optional
from pydantic import BaseModel


class AccountResponse(BaseModel):
    """账号响应"""
    platform: str
    username: Optional[str] = None
    loginStatus: str
    loginTime: Optional[str] = None
    expireTime: Optional[str] = None
    updatedAt: Optional[str] = None

    class Config:
        from_attributes = True


class LoginStartResponse(BaseModel):
    """启动登录响应"""
    session_key: str
    expire_in: int = 300
    qrcode_base64: Optional[str] = None  # 二维码 base64 图片


class LoginQrcodeResponse(BaseModel):
    """登录二维码响应 (兼容旧接口)"""
    qrcode_url: str
    qrcode_key: str
    expire_in: int = 300


class LoginStatusResponse(BaseModel):
    """登录状态响应"""
    status: str  # waiting, scanned, confirmed, expired, need_refresh, need_verify
    username: Optional[str] = None
    cookies: Optional[dict] = None
    qrcode_base64: Optional[str] = None  # 刷新后的二维码
