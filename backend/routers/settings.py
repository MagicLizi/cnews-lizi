"""
系统设置 API 路由
"""
import os
import sys
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
import httpx
from loguru import logger

from database import get_db
from models import Setting, Task, Content
from schemas.common import ApiResponse
from schemas.setting import SettingsUpdate, SettingsResponse, OpenRouterModel, SystemInfo
from config import settings as app_settings

router = APIRouter(prefix="/api", tags=["系统设置"])


# 默认设置
DEFAULT_SETTINGS = {
    "openrouter_api_key": "",
    "default_model": "",
    "max_content_per_task": "100",
    "crawler_interval": "2"
}


async def get_or_create_setting(db: AsyncSession, key: str, default: str = "") -> Setting:
    """获取或创建设置项"""
    result = await db.execute(select(Setting).where(Setting.key == key))
    setting = result.scalar_one_or_none()

    if not setting:
        setting = Setting(key=key, value=default)
        db.add(setting)
        await db.commit()
        await db.refresh(setting)

    return setting


@router.get("/settings", response_model=ApiResponse[SettingsResponse])
async def get_settings(db: AsyncSession = Depends(get_db)):
    """获取所有设置"""
    logger.debug("获取系统设置")
    settings_dict = {}

    for key, default in DEFAULT_SETTINGS.items():
        setting = await get_or_create_setting(db, key, default)
        settings_dict[key] = setting.value or default

    logger.debug(f"当前设置: openrouter_api_key={'***' if settings_dict.get('openrouter_api_key') else '(空)'}, default_model={settings_dict.get('default_model')}")
    return ApiResponse(data=SettingsResponse(
        openrouter_api_key=settings_dict.get("openrouter_api_key", ""),
        default_model=settings_dict.get("default_model", ""),
        max_content_per_task=int(settings_dict.get("max_content_per_task", "100")),
        crawler_interval=int(settings_dict.get("crawler_interval", "2"))
    ))


@router.put("/settings", response_model=ApiResponse)
async def update_settings(
    data: SettingsUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新设置"""
    updates = data.model_dump(exclude_none=True)
    logger.debug(f"更新设置: {list(updates.keys())}")

    for key, value in updates.items():
        setting = await get_or_create_setting(db, key)
        setting.value = str(value)
        logger.debug(f"设置项 {key} 已更新")

    await db.commit()
    logger.info(f"设置已保存: {list(updates.keys())}")
    return ApiResponse(message="设置已更新")


@router.get("/openrouter/models", response_model=ApiResponse)
async def get_openrouter_models(
    x_openrouter_key: str = Header(None, alias="X-OpenRouter-Key"),
    db: AsyncSession = Depends(get_db)
):
    """获取 OpenRouter 模型列表"""
    api_key = x_openrouter_key

    if not api_key:
        # 尝试从数据库获取
        setting = await get_or_create_setting(db, "openrouter_api_key")
        api_key = setting.value

    if not api_key:
        raise HTTPException(status_code=400, detail="请先配置 OpenRouter API Key")

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{app_settings.OPENROUTER_BASE_URL}/models",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                timeout=30.0
            )

            if response.status_code != 200:
                raise HTTPException(status_code=response.status_code, detail="获取模型列表失败")

            data = response.json()
            models = []

            for model in data.get("data", []):
                models.append(OpenRouterModel(
                    id=model.get("id", ""),
                    name=model.get("name", model.get("id", "")),
                    description=model.get("description", ""),
                    pricing={
                        "prompt": float(model.get("pricing", {}).get("prompt", 0)),
                        "completion": float(model.get("pricing", {}).get("completion", 0))
                    },
                    context_length=model.get("context_length", 0)
                ).model_dump())

            return ApiResponse(data={"models": models})

    except httpx.RequestError as e:
        raise HTTPException(status_code=500, detail=f"网络请求失败: {str(e)}")


@router.post("/openrouter/test", response_model=ApiResponse)
async def test_openrouter_key(data: dict):
    """测试 OpenRouter API Key"""
    api_key = data.get("api_key")

    if not api_key:
        return ApiResponse(data={"valid": False, "error": "API Key 不能为空"})

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{app_settings.OPENROUTER_BASE_URL}/models",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json"
                },
                timeout=10.0
            )

            if response.status_code == 200:
                return ApiResponse(data={"valid": True})
            elif response.status_code == 401:
                return ApiResponse(data={"valid": False, "error": "API Key 无效"})
            else:
                return ApiResponse(data={"valid": False, "error": f"请求失败: {response.status_code}"})

    except httpx.RequestError as e:
        return ApiResponse(data={"valid": False, "error": f"网络错误: {str(e)}"})


@router.get("/system/info", response_model=ApiResponse[SystemInfo])
async def get_system_info(db: AsyncSession = Depends(get_db)):
    """获取系统信息"""
    # 获取统计数据
    task_count_result = await db.execute(select(func.count(Task.id)))
    task_count = task_count_result.scalar() or 0

    content_count_result = await db.execute(select(func.count(Content.id)))
    content_count = content_count_result.scalar() or 0

    # 获取数据库文件大小
    db_path = app_settings.DATA_DIR / "cnews.db"
    db_size = db_path.stat().st_size if db_path.exists() else 0

    return ApiResponse(data=SystemInfo(
        version=app_settings.APP_VERSION,
        pythonVersion=f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        databaseSize=db_size,
        contentCount=content_count,
        taskCount=task_count
    ))


@router.get("/stats", response_model=ApiResponse)
async def get_stats(db: AsyncSession = Depends(get_db)):
    """获取统计数据 (仪表盘用)"""
    from datetime import datetime, timedelta
    from models import Account

    # 任务数
    task_count_result = await db.execute(select(func.count(Task.id)))
    task_count = task_count_result.scalar() or 0

    # 内容数
    content_count_result = await db.execute(select(func.count(Content.id)))
    content_count = content_count_result.scalar() or 0

    # 已登录账号数
    account_count_result = await db.execute(
        select(func.count(Account.id)).where(Account.login_status == "login")
    )
    account_count = account_count_result.scalar() or 0

    # 今日新增
    today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    today_count_result = await db.execute(
        select(func.count(Content.id)).where(Content.crawled_at >= today_start)
    )
    today_count = today_count_result.scalar() or 0

    return ApiResponse(data={
        "taskCount": task_count,
        "contentCount": content_count,
        "accountCount": account_count,
        "todayCount": today_count
    })


@router.delete("/system/data", response_model=ApiResponse)
async def clear_all_data(db: AsyncSession = Depends(get_db)):
    """清空所有内容数据"""
    # 只删除内容，保留任务和账号
    await db.execute(Content.__table__.delete())
    await db.commit()

    return ApiResponse(message="数据已清空")
