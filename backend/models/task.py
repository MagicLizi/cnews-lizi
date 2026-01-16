"""
任务模型
定义监控任务的数据结构
"""
from datetime import datetime
from typing import List, Optional
from sqlalchemy import String, Text, DateTime, JSON
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class Task(Base):
    """监控任务表"""

    __tablename__ = "tasks"

    # 主键
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # 任务名称
    name: Mapped[str] = mapped_column(String(255), nullable=False, comment="任务名称")

    # 关键词列表 (JSON 数组)
    keywords: Mapped[List[str]] = mapped_column(JSON, nullable=False, comment="关键词列表")

    # 监控平台列表 (JSON 数组)
    platforms: Mapped[List[str]] = mapped_column(JSON, nullable=False, comment="监控平台")

    # 任务状态: stopped, running, paused
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="stopped",
        comment="任务状态"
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

    last_run_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        comment="最后运行时间"
    )

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "name": self.name,
            "keywords": self.keywords,
            "platforms": self.platforms,
            "status": self.status,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None,
            "lastRunAt": self.last_run_at.isoformat() if self.last_run_at else None
        }
