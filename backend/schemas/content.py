"""
内容相关 Pydantic 模式
"""
from typing import Optional
from pydantic import BaseModel, Field


class ContentFilter(BaseModel):
    """内容筛选参数"""
    page: int = Field(1, ge=1)
    page_size: int = Field(20, ge=1, le=100)
    task_id: Optional[int] = None
    platform: Optional[str] = None
    keyword: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class ContentResponse(BaseModel):
    """内容响应"""
    id: int
    taskId: int
    platform: str
    contentId: str
    authorId: Optional[str] = None
    authorName: Optional[str] = None
    title: Optional[str] = None
    content: Optional[str] = None
    url: Optional[str] = None
    coverImage: Optional[str] = None
    publishTime: Optional[str] = None
    likeCount: int = 0
    collectCount: int = 0
    commentCount: int = 0
    shareCount: int = 0
    viewCount: int = 0
    crawledAt: Optional[str] = None

    class Config:
        from_attributes = True
