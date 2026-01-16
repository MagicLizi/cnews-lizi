"""
内容模型
定义爬取内容的数据结构
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class Content(Base):
    """爬取内容表"""

    __tablename__ = "contents"

    # 主键
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # 关联任务
    task_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("tasks.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联任务ID"
    )

    # 平台信息
    platform: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="平台: weibo/xiaohongshu/douyin/kuaishou/bilibili"
    )

    # 内容ID (平台内唯一标识)
    content_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="平台内容ID"
    )

    # 作者信息
    author_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="作者ID"
    )

    author_name: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="作者名称"
    )

    # 内容信息
    title: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="标题"
    )

    content: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="正文内容"
    )

    url: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="内容链接"
    )

    cover_image: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="封面图URL"
    )

    # 时间
    publish_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        comment="发布时间"
    )

    # 互动数据
    like_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="点赞数"
    )

    collect_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="收藏数"
    )

    comment_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="评论数"
    )

    share_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="分享数"
    )

    view_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="观看数"
    )

    # 爬取时间
    crawled_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.now,
        comment="爬取时间"
    )

    # 创建唯一索引和普通索引
    __table_args__ = (
        Index("idx_contents_unique", "platform", "content_id", unique=True),
        Index("idx_contents_task", "task_id"),
        Index("idx_contents_platform", "platform"),
        Index("idx_contents_publish_time", "publish_time"),
        Index("idx_contents_crawled_at", "crawled_at"),
    )

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "taskId": self.task_id,
            "platform": self.platform,
            "contentId": self.content_id,
            "authorId": self.author_id,
            "authorName": self.author_name,
            "title": self.title,
            "content": self.content,
            "url": self.url,
            "coverImage": self.cover_image,
            "publishTime": self.publish_time.isoformat() if self.publish_time else None,
            "likeCount": self.like_count,
            "collectCount": self.collect_count,
            "commentCount": self.comment_count,
            "shareCount": self.share_count,
            "viewCount": self.view_count,
            "crawledAt": self.crawled_at.isoformat() if self.crawled_at else None
        }
