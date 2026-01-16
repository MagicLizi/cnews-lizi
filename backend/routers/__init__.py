"""
API 路由模块
"""
from .task import router as task_router
from .content import router as content_router
from .comment import router as comment_router
from .account import router as account_router
from .settings import router as settings_router
from .crawler import router as crawler_router

__all__ = [
    "task_router",
    "content_router",
    "comment_router",
    "account_router",
    "settings_router",
    "crawler_router",
]
