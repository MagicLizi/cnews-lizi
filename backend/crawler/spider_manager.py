"""
爬虫管理器
负责管理和调度各平台爬虫
"""
from typing import Dict, List, Optional, Type
from datetime import datetime
import asyncio
from loguru import logger

from .base_spider import BaseSpider, CrawledContent
from config import settings


class SpiderManager:
    """
    爬虫管理器
    统一管理所有平台爬虫的生命周期和任务调度
    """

    # 注册的爬虫类
    _spider_classes: Dict[str, Type[BaseSpider]] = {}

    # 运行中的爬虫实例
    _spider_instances: Dict[str, BaseSpider] = {}

    # 运行中的任务
    _running_tasks: Dict[str, asyncio.Task] = {}

    @classmethod
    def register(cls, platform: str, spider_class: Type[BaseSpider]):
        """
        注册爬虫类

        Args:
            platform: 平台标识
            spider_class: 爬虫类
        """
        cls._spider_classes[platform] = spider_class
        logger.info(f"注册爬虫: {platform} -> {spider_class.__name__}")

    @classmethod
    def get_spider(cls, platform: str) -> Optional[BaseSpider]:
        """
        获取爬虫实例

        Args:
            platform: 平台标识

        Returns:
            爬虫实例，不存在则返回 None
        """
        # 检查是否有现有实例
        if platform in cls._spider_instances:
            return cls._spider_instances[platform]

        # 创建新实例
        spider_class = cls._spider_classes.get(platform)
        if spider_class:
            spider = spider_class()
            cls._spider_instances[platform] = spider
            return spider

        logger.warning(f"未找到平台爬虫: {platform}")
        return None

    @classmethod
    def get_supported_platforms(cls) -> List[str]:
        """获取支持的平台列表"""
        return list(cls._spider_classes.keys())

    @classmethod
    async def search(
        cls,
        platform: str,
        keyword: str,
        max_count: int = 100
    ) -> List[CrawledContent]:
        """
        在指定平台搜索内容

        Args:
            platform: 平台标识
            keyword: 搜索关键词
            max_count: 最大爬取数量

        Returns:
            爬取的内容列表
        """
        spider = cls.get_spider(platform)
        if not spider:
            raise ValueError(f"不支持的平台: {platform}")

        try:
            await spider.before_search(keyword)
            results = await spider.search_by_keyword(keyword, max_count)
            await spider.after_search(keyword, results)
            return results
        except Exception as e:
            await spider.on_error(e)
            raise

    @classmethod
    async def search_all_platforms(
        cls,
        platforms: List[str],
        keyword: str,
        max_count_per_platform: int = 100,
        callback=None
    ) -> Dict[str, List[CrawledContent]]:
        """
        在多个平台搜索内容

        Args:
            platforms: 平台列表
            keyword: 搜索关键词
            max_count_per_platform: 每个平台最大爬取数量
            callback: 结果回调函数 (platform, results) -> None

        Returns:
            各平台的爬取结果
        """
        results: Dict[str, List[CrawledContent]] = {}

        for platform in platforms:
            try:
                platform_results = await cls.search(platform, keyword, max_count_per_platform)
                results[platform] = platform_results

                if callback:
                    await callback(platform, platform_results)

            except Exception as e:
                logger.error(f"平台 {platform} 搜索失败: {e}")
                results[platform] = []

            # 平台间间隔
            await asyncio.sleep(1)

        return results

    @classmethod
    async def execute_task(
        cls,
        task_id: int,
        keywords: List[str],
        platforms: List[str],
        max_count: int = 100,
        progress_callback=None,
        result_callback=None
    ) -> Dict[str, List[CrawledContent]]:
        """
        执行爬虫任务

        Args:
            task_id: 任务ID
            keywords: 关键词列表
            platforms: 平台列表
            max_count: 每个关键词每个平台最大爬取数量
            progress_callback: 进度回调 (task_id, progress, message) -> None
            result_callback: 结果回调 (task_id, platform, keyword, results) -> None

        Returns:
            所有爬取结果
        """
        all_results: Dict[str, List[CrawledContent]] = {p: [] for p in platforms}
        total_steps = len(keywords) * len(platforms)
        current_step = 0

        logger.info(f"开始执行任务 {task_id}: {len(keywords)} 个关键词, {len(platforms)} 个平台")

        for keyword in keywords:
            for platform in platforms:
                try:
                    # 更新进度
                    current_step += 1
                    progress = int(current_step / total_steps * 100)

                    if progress_callback:
                        await progress_callback(
                            task_id,
                            progress,
                            f"正在爬取 {platform}: {keyword}"
                        )

                    # 执行搜索
                    results = await cls.search(platform, keyword, max_count)
                    all_results[platform].extend(results)

                    # 结果回调
                    if result_callback:
                        await result_callback(task_id, platform, keyword, results)

                except Exception as e:
                    logger.error(f"任务 {task_id} 爬取失败 [{platform}:{keyword}]: {e}")

                # 请求间隔
                await asyncio.sleep(settings.CRAWLER_INTERVAL)

        logger.info(f"任务 {task_id} 执行完成")
        return all_results

    @classmethod
    async def start_task_async(
        cls,
        task_id: int,
        keywords: List[str],
        platforms: List[str],
        max_count: int = 100,
        progress_callback=None,
        result_callback=None,
        complete_callback=None
    ):
        """
        异步启动爬虫任务（后台执行）

        Args:
            task_id: 任务ID
            keywords: 关键词列表
            platforms: 平台列表
            max_count: 每个关键词每个平台最大爬取数量
            progress_callback: 进度回调
            result_callback: 结果回调
            complete_callback: 完成回调 (task_id, results) -> None
        """
        async def task_wrapper():
            try:
                results = await cls.execute_task(
                    task_id,
                    keywords,
                    platforms,
                    max_count,
                    progress_callback,
                    result_callback
                )

                if complete_callback:
                    await complete_callback(task_id, results)

            except Exception as e:
                logger.error(f"任务 {task_id} 执行异常: {e}")
            finally:
                # 清理任务记录
                if task_id in cls._running_tasks:
                    del cls._running_tasks[task_id]

        # 创建后台任务
        task = asyncio.create_task(task_wrapper())
        cls._running_tasks[task_id] = task
        logger.info(f"任务 {task_id} 已添加到后台执行队列")

    @classmethod
    def stop_task(cls, task_id: int) -> bool:
        """
        停止指定任务

        Args:
            task_id: 任务ID

        Returns:
            是否成功停止
        """
        if task_id in cls._running_tasks:
            cls._running_tasks[task_id].cancel()
            del cls._running_tasks[task_id]
            logger.info(f"任务 {task_id} 已停止")
            return True
        return False

    @classmethod
    def stop_all_tasks(cls):
        """停止所有任务"""
        for task_id, task in list(cls._running_tasks.items()):
            task.cancel()
        cls._running_tasks.clear()
        logger.info("所有任务已停止")

    @classmethod
    async def close_all_spiders(cls):
        """关闭所有爬虫实例"""
        for spider in cls._spider_instances.values():
            await spider.close()
        cls._spider_instances.clear()
        logger.info("所有爬虫已关闭")
