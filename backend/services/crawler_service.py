"""
爬虫服务
处理爬虫执行相关的业务逻辑
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger

from models import Task, Content
from crawler import SpiderManager
from crawler.base_spider import CrawledContent
from config import settings


class CrawlerService:
    """爬虫服务"""

    # 运行中的任务
    _running_tasks: Dict[int, Dict[str, Any]] = {}

    @classmethod
    async def execute_task(
        cls,
        db: AsyncSession,
        task: Task,
        platforms: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        执行爬虫任务

        Args:
            db: 数据库会话
            task: 任务对象
            platforms: 指定平台列表，不传使用任务配置

        Returns:
            执行结果
        """
        task_id = task.id
        keywords = task.keywords
        target_platforms = platforms or task.platforms

        logger.info(f"开始执行任务 {task_id}: 关键词={keywords}, 平台={target_platforms}")

        # 记录运行状态
        cls._running_tasks[task_id] = {
            "task_id": task_id,
            "platforms": target_platforms,
            "progress": 0,
            "content_count": 0,
            "status": "running",
            "started_at": datetime.now().isoformat()
        }

        total_count = 0
        results_by_platform: Dict[str, List[CrawledContent]] = {}

        try:
            # 导入各平台爬虫（确保注册）
            from crawler import weibo_spider, bilibili_spider
            from crawler import xiaohongshu_spider, douyin_spider, kuaishou_spider

            total_steps = len(keywords) * len(target_platforms)
            current_step = 0

            for keyword in keywords:
                for platform in target_platforms:
                    if cls._running_tasks.get(task_id, {}).get("status") != "running":
                        logger.info(f"任务 {task_id} 已被停止")
                        break

                    try:
                        # 更新进度
                        current_step += 1
                        progress = int(current_step / total_steps * 100)
                        cls._running_tasks[task_id]["progress"] = progress

                        # 执行搜索
                        logger.info(f"[{platform}] 搜索关键词: {keyword}")
                        contents = await SpiderManager.search(
                            platform,
                            keyword,
                            max_count=settings.CRAWLER_MAX_CONTENT
                        )

                        # 保存结果
                        if platform not in results_by_platform:
                            results_by_platform[platform] = []
                        results_by_platform[platform].extend(contents)

                        # 保存到数据库
                        saved_count = await cls._save_contents(db, task_id, contents)
                        total_count += saved_count

                        cls._running_tasks[task_id]["content_count"] = total_count

                        logger.info(f"[{platform}] 关键词「{keyword}」获取 {len(contents)} 条，保存 {saved_count} 条")

                    except Exception as e:
                        logger.error(f"[{platform}] 关键词「{keyword}」爬取失败: {e}")

                    # 请求间隔
                    await asyncio.sleep(settings.CRAWLER_INTERVAL)

            # 更新任务状态
            cls._running_tasks[task_id]["status"] = "completed"
            cls._running_tasks[task_id]["progress"] = 100

            logger.info(f"任务 {task_id} 执行完成，共获取 {total_count} 条内容")

            return {
                "task_id": task_id,
                "total_count": total_count,
                "platform_counts": {
                    p: len(contents) for p, contents in results_by_platform.items()
                },
                "status": "completed"
            }

        except Exception as e:
            logger.error(f"任务 {task_id} 执行异常: {e}")
            cls._running_tasks[task_id]["status"] = "failed"
            cls._running_tasks[task_id]["error"] = str(e)
            raise

    @classmethod
    async def _save_contents(
        cls,
        db: AsyncSession,
        task_id: int,
        contents: List[CrawledContent]
    ) -> int:
        """
        保存爬取的内容到数据库

        Args:
            db: 数据库会话
            task_id: 任务 ID
            contents: 内容列表

        Returns:
            成功保存的数量
        """
        saved_count = 0

        for crawled in contents:
            try:
                # 检查是否已存在
                existing = await db.execute(
                    select(Content).where(
                        Content.platform == crawled.platform,
                        Content.content_id == crawled.content_id
                    )
                )
                if existing.scalar_one_or_none():
                    continue  # 跳过已存在的内容

                # 创建新记录
                content = Content(
                    task_id=task_id,
                    platform=crawled.platform,
                    content_id=crawled.content_id,
                    author_id=crawled.author_id,
                    author_name=crawled.author_name,
                    title=crawled.title,
                    content=crawled.content,
                    url=crawled.url,
                    cover_image=crawled.cover_image,
                    publish_time=crawled.publish_time,
                    like_count=crawled.like_count,
                    comment_count=crawled.comment_count,
                    share_count=crawled.share_count,
                    view_count=crawled.view_count
                )

                db.add(content)
                saved_count += 1

            except Exception as e:
                logger.error(f"保存内容失败: {e}")

        await db.commit()
        return saved_count

    @classmethod
    def get_running_tasks(cls) -> List[Dict[str, Any]]:
        """
        获取运行中的任务列表

        Returns:
            运行中的任务信息列表
        """
        return [
            info for info in cls._running_tasks.values()
            if info.get("status") == "running"
        ]

    @classmethod
    def get_task_status(cls, task_id: int) -> Optional[Dict[str, Any]]:
        """
        获取任务状态

        Args:
            task_id: 任务 ID

        Returns:
            任务状态信息
        """
        return cls._running_tasks.get(task_id)

    @classmethod
    def stop_task(cls, task_id: int) -> bool:
        """
        停止任务

        Args:
            task_id: 任务 ID

        Returns:
            是否成功停止
        """
        if task_id in cls._running_tasks:
            cls._running_tasks[task_id]["status"] = "stopped"
            logger.info(f"任务 {task_id} 已停止")
            return True
        return False

    @classmethod
    def clear_task_status(cls, task_id: int) -> None:
        """
        清除任务状态记录

        Args:
            task_id: 任务 ID
        """
        if task_id in cls._running_tasks:
            del cls._running_tasks[task_id]
