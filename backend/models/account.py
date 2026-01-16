"""
账号模型
定义平台账号的数据结构
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class Account(Base):
    """平台账号表"""

    __tablename__ = "accounts"

    # 主键
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # 平台 (唯一)
    platform: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        unique=True,
        comment="平台名称"
    )

    # 用户信息
    username: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="用户名"
    )

    user_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="用户ID"
    )

    # Cookie (加密存储)
    cookies: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Cookie数据(加密)"
    )

    # 登录状态: logout, login, expired
    login_status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="logout",
        comment="登录状态"
    )

    # 登录时间
    login_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        comment="登录时间"
    )

    # 过期时间
    expire_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        comment="过期时间"
    )

    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.now,
        comment="创建时间"
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.now,
        onupdate=datetime.now,
        comment="更新时间"
    )

    def to_dict(self) -> dict:
        """转换为字典 (不包含敏感信息)"""
        return {
            "platform": self.platform,
            "username": self.username,
            "loginStatus": self.login_status,
            "loginTime": self.login_time.isoformat() if self.login_time else None,
            "expireTime": self.expire_time.isoformat() if self.expire_time else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }
