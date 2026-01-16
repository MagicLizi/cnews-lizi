"""
评论模型
定义采集评论的数据结构
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, Integer, DateTime, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class Comment(Base):
    """评论表"""

    __tablename__ = "comments"

    # 主键
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # 关联内容
    content_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("contents.id", ondelete="CASCADE"),
        nullable=False,
        comment="关联内容ID"
    )

    # 平台信息
    platform: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="平台: weibo/xiaohongshu/douyin/kuaishou/bilibili"
    )

    # 评论ID (平台内唯一标识)
    comment_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="平台评论ID"
    )

    # 父评论ID (如果是二级评论)
    parent_comment_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="父评论ID (二级评论时使用)"
    )

    # 作者信息
    user_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="评论者ID"
    )

    nickname: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,
        comment="评论者昵称"
    )

    avatar: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="评论者头像URL"
    )

    # 评论内容
    comment_text: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="评论内容"
    )

    # 评论图片 (部分平台支持)
    pictures: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="评论图片URL，多个用逗号分隔"
    )

    # 时间
    create_time: Mapped[Optional[datetime]] = mapped_column(
        DateTime,
        nullable=True,
        comment="评论时间"
    )

    # 互动数据
    like_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="点赞数"
    )

    sub_comment_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="子评论数"
    )

    # IP 地址 (部分平台返回)
    ip_location: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="IP属地"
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
        Index("idx_comments_unique", "platform", "comment_id", unique=True),
        Index("idx_comments_content", "content_id"),
        Index("idx_comments_platform", "platform"),
        Index("idx_comments_parent", "parent_comment_id"),
        Index("idx_comments_create_time", "create_time"),
    )

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "id": self.id,
            "contentId": self.content_id,
            "platform": self.platform,
            "commentId": self.comment_id,
            "parentCommentId": self.parent_comment_id,
            "userId": self.user_id,
            "nickname": self.nickname,
            "avatar": self.avatar,
            "commentText": self.comment_text,
            "pictures": self.pictures.split(",") if self.pictures else [],
            "createTime": self.create_time.isoformat() if self.create_time else None,
            "likeCount": self.like_count,
            "subCommentCount": self.sub_comment_count,
            "ipLocation": self.ip_location,
            "crawledAt": self.crawled_at.isoformat() if self.crawled_at else None
        }
