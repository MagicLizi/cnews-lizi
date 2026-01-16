"""
任务相关 Pydantic 模式
"""
from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel, Field


class TaskBase(BaseModel):
    """任务基础模式"""
    name: str = Field(..., min_length=1, max_length=255, description="任务名称")
    keywords: List[str] = Field(..., min_length=1, description="关键词列表")
    platforms: List[str] = Field(..., min_length=1, description="监控平台列表")


class TaskCreate(TaskBase):
    """创建任务请求"""
    pass


class TaskUpdate(BaseModel):
    """更新任务请求"""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    keywords: Optional[List[str]] = Field(None, min_length=1)
    platforms: Optional[List[str]] = Field(None, min_length=1)


class TaskResponse(BaseModel):
    """任务响应"""
    id: int
    name: str
    keywords: List[str]
    platforms: List[str]
    status: str
    createdAt: Optional[str] = None
    updatedAt: Optional[str] = None
    lastRunAt: Optional[str] = None

    class Config:
        from_attributes = True
