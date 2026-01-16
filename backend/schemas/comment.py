"""
评论相关 Pydantic 模式
"""
from typing import Optional, List
from pydantic import BaseModel, Field


class CommentResponse(BaseModel):
    """评论响应"""
    id: int
    contentId: int
    platform: str
    commentId: str
    parentCommentId: Optional[str] = None
    userId: Optional[str] = None
    nickname: Optional[str] = None
    avatar: Optional[str] = None
    commentText: Optional[str] = None
    pictures: List[str] = []
    createTime: Optional[str] = None
    likeCount: int = 0
    subCommentCount: int = 0
    ipLocation: Optional[str] = None
    crawledAt: Optional[str] = None

    class Config:
        from_attributes = True
