"""
设置相关 Pydantic 模式
"""
from typing import Optional
from pydantic import BaseModel


class SettingsUpdate(BaseModel):
    """更新设置请求"""
    openrouter_api_key: Optional[str] = None
    default_model: Optional[str] = None
    max_content_per_task: Optional[int] = None
    crawler_interval: Optional[int] = None


class SettingsResponse(BaseModel):
    """设置响应"""
    openrouter_api_key: str = ""
    default_model: str = ""
    max_content_per_task: int = 100
    crawler_interval: int = 2


class OpenRouterModel(BaseModel):
    """OpenRouter 模型"""
    id: str
    name: str
    description: str = ""
    pricing: dict = {"prompt": 0, "completion": 0}
    context_length: int = 0


class SystemInfo(BaseModel):
    """系统信息"""
    version: str
    pythonVersion: str
    databaseSize: int
    contentCount: int
    taskCount: int
