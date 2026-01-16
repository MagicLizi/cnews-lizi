"""
任务管理 API 路由
"""
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from loguru import logger

from database import get_db
from models import Task
from schemas.common import ApiResponse, PaginatedResponse
from schemas.task import TaskCreate, TaskUpdate, TaskResponse

router = APIRouter(prefix="/api/tasks", tags=["任务管理"])


@router.get("", response_model=ApiResponse[PaginatedResponse[TaskResponse]])
async def get_tasks(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """获取任务列表"""
    logger.debug(f"获取任务列表: page={page}, page_size={page_size}, status={status}")
    # 构建查询
    query = select(Task)
    count_query = select(func.count(Task.id))

    if status:
        query = query.where(Task.status == status)
        count_query = count_query.where(Task.status == status)

    # 获取总数
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # 分页查询
    query = query.order_by(Task.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    tasks = result.scalars().all()

    return ApiResponse(data=PaginatedResponse(
        items=[task.to_dict() for task in tasks],
        total=total,
        page=page,
        page_size=page_size
    ))


@router.get("/recent", response_model=ApiResponse)
async def get_recent_tasks(
    limit: int = Query(5, ge=1, le=20),
    db: AsyncSession = Depends(get_db)
):
    """获取最近任务"""
    query = select(Task).order_by(Task.updated_at.desc()).limit(limit)
    result = await db.execute(query)
    tasks = result.scalars().all()

    return ApiResponse(data=[task.to_dict() for task in tasks])


@router.get("/{task_id}", response_model=ApiResponse[TaskResponse])
async def get_task(
    task_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取任务详情"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    return ApiResponse(data=task.to_dict())


@router.post("", response_model=ApiResponse[TaskResponse])
async def create_task(
    data: TaskCreate,
    db: AsyncSession = Depends(get_db)
):
    """创建任务"""
    logger.debug(f"创建任务: name={data.name}, keywords={data.keywords}, platforms={data.platforms}")
    # 验证平台
    valid_platforms = {"weibo", "xiaohongshu", "douyin", "kuaishou", "bilibili"}
    invalid = set(data.platforms) - valid_platforms
    if invalid:
        raise HTTPException(status_code=400, detail=f"无效的平台: {invalid}")

    task = Task(
        name=data.name,
        keywords=data.keywords,
        platforms=data.platforms
    )

    db.add(task)
    await db.commit()
    await db.refresh(task)

    logger.info(f"任务创建成功: id={task.id}, name={task.name}")
    return ApiResponse(data=task.to_dict(), message="创建成功")


@router.put("/{task_id}", response_model=ApiResponse[TaskResponse])
async def update_task(
    task_id: int,
    data: TaskUpdate,
    db: AsyncSession = Depends(get_db)
):
    """更新任务"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 更新字段
    if data.name is not None:
        task.name = data.name
    if data.keywords is not None:
        task.keywords = data.keywords
    if data.platforms is not None:
        valid_platforms = {"weibo", "xiaohongshu", "douyin", "kuaishou", "bilibili"}
        invalid = set(data.platforms) - valid_platforms
        if invalid:
            raise HTTPException(status_code=400, detail=f"无效的平台: {invalid}")
        task.platforms = data.platforms

    await db.commit()
    await db.refresh(task)

    return ApiResponse(data=task.to_dict(), message="更新成功")


@router.delete("/{task_id}", response_model=ApiResponse)
async def delete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db)
):
    """删除任务"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    await db.delete(task)
    await db.commit()

    return ApiResponse(message="删除成功")


@router.post("/{task_id}/run", response_model=ApiResponse)
async def run_task(
    task_id: int,
    db: AsyncSession = Depends(get_db)
):
    """执行任务"""
    logger.debug(f"执行任务: task_id={task_id}")
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()

    if not task:
        logger.warning(f"任务不存在: task_id={task_id}")
        raise HTTPException(status_code=404, detail="任务不存在")

    # 更新状态
    task.status = "running"
    task.last_run_at = datetime.now()
    await db.commit()

    logger.info(f"任务开始执行: id={task.id}, name={task.name}, keywords={task.keywords}, platforms={task.platforms}")

    # TODO: 触发爬虫执行
    # 这里应该调用爬虫服务开始爬取

    return ApiResponse(message="任务已开始执行")


@router.post("/{task_id}/stop", response_model=ApiResponse)
async def stop_task(
    task_id: int,
    db: AsyncSession = Depends(get_db)
):
    """停止任务"""
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 更新状态
    task.status = "stopped"
    await db.commit()

    # TODO: 停止爬虫执行

    return ApiResponse(message="任务已停止")
