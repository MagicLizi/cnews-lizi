"""
任务管理服务
处理任务相关的业务逻辑
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from loguru import logger

from models import Task, Content
from schemas.task import TaskCreate, TaskUpdate


class TaskService:
    """任务管理服务"""

    @staticmethod
    async def get_task_by_id(db: AsyncSession, task_id: int) -> Optional[Task]:
        """
        根据 ID 获取任务

        Args:
            db: 数据库会话
            task_id: 任务 ID

        Returns:
            任务对象，不存在则返回 None
        """
        result = await db.execute(select(Task).where(Task.id == task_id))
        return result.scalar_one_or_none()

    @staticmethod
    async def get_tasks(
        db: AsyncSession,
        page: int = 1,
        page_size: int = 10,
        status: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        获取任务列表

        Args:
            db: 数据库会话
            page: 页码
            page_size: 每页数量
            status: 状态筛选

        Returns:
            分页结果
        """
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

        return {
            "items": [task.to_dict() for task in tasks],
            "total": total,
            "page": page,
            "page_size": page_size
        }

    @staticmethod
    async def create_task(db: AsyncSession, data: TaskCreate) -> Task:
        """
        创建任务

        Args:
            db: 数据库会话
            data: 任务数据

        Returns:
            创建的任务
        """
        task = Task(
            name=data.name,
            keywords=data.keywords,
            platforms=data.platforms
        )

        db.add(task)
        await db.commit()
        await db.refresh(task)

        logger.info(f"创建任务: {task.id} - {task.name}")
        return task

    @staticmethod
    async def update_task(
        db: AsyncSession,
        task: Task,
        data: TaskUpdate
    ) -> Task:
        """
        更新任务

        Args:
            db: 数据库会话
            task: 任务对象
            data: 更新数据

        Returns:
            更新后的任务
        """
        if data.name is not None:
            task.name = data.name
        if data.keywords is not None:
            task.keywords = data.keywords
        if data.platforms is not None:
            task.platforms = data.platforms

        await db.commit()
        await db.refresh(task)

        logger.info(f"更新任务: {task.id} - {task.name}")
        return task

    @staticmethod
    async def delete_task(db: AsyncSession, task: Task) -> None:
        """
        删除任务

        Args:
            db: 数据库会话
            task: 任务对象
        """
        task_id = task.id
        task_name = task.name

        await db.delete(task)
        await db.commit()

        logger.info(f"删除任务: {task_id} - {task_name}")

    @staticmethod
    async def update_task_status(
        db: AsyncSession,
        task: Task,
        status: str
    ) -> Task:
        """
        更新任务状态

        Args:
            db: 数据库会话
            task: 任务对象
            status: 新状态

        Returns:
            更新后的任务
        """
        task.status = status
        if status == "running":
            task.last_run_at = datetime.now()

        await db.commit()
        await db.refresh(task)

        logger.info(f"任务 {task.id} 状态更新为: {status}")
        return task

    @staticmethod
    async def get_task_statistics(db: AsyncSession, task_id: int) -> Dict[str, Any]:
        """
        获取任务统计信息

        Args:
            db: 数据库会话
            task_id: 任务 ID

        Returns:
            统计信息
        """
        # 内容总数
        total_result = await db.execute(
            select(func.count(Content.id)).where(Content.task_id == task_id)
        )
        total_count = total_result.scalar() or 0

        # 各平台数量
        platform_result = await db.execute(
            select(Content.platform, func.count(Content.id))
            .where(Content.task_id == task_id)
            .group_by(Content.platform)
        )
        platform_counts = dict(platform_result.all())

        return {
            "total_count": total_count,
            "platform_counts": platform_counts
        }
