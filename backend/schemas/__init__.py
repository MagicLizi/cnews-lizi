"""
Pydantic 模式模块
定义 API 请求和响应的数据结构
"""
from .common import ApiResponse, PaginatedResponse
from .task import TaskCreate, TaskUpdate, TaskResponse
from .content import ContentFilter, ContentResponse
from .account import AccountResponse, LoginQrcodeResponse, LoginStatusResponse
from .setting import SettingsUpdate, SettingsResponse

__all__ = [
    "ApiResponse",
    "PaginatedResponse",
    "TaskCreate",
    "TaskUpdate",
    "TaskResponse",
    "ContentFilter",
    "ContentResponse",
    "AccountResponse",
    "LoginQrcodeResponse",
    "LoginStatusResponse",
    "SettingsUpdate",
    "SettingsResponse",
]
