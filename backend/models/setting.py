"""
设置模型
定义系统配置的数据结构
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class Setting(Base):
    """系统配置表"""

    __tablename__ = "settings"

    # 主键
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # 配置键 (唯一)
    key: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        comment="配置键"
    )

    # 配置值
    value: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="配置值"
    )

    # 描述
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="配置描述"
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
        """转换为字典"""
        return {
            "key": self.key,
            "value": self.value,
            "description": self.description
        }
