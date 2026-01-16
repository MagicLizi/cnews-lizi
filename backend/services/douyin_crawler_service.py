"""
抖音爬虫服务
基于 MindSpider (BettaFish) 实现抖音内容和评论的爬取
"""
import asyncio
import sys
import os
from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models import Content, Comment
from services.account_service import AccountService
from services.mindspider_client import get_client_manager

# 添加 media_crawler 到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'media_crawler'))

# 设置关键词变量
from var import request_keyword_var


class DouyinSearchSortType(Enum):
    """搜索排序类型"""
    GENERAL = 0
    MOST_LIKE = 1
    LATEST = 2


class DouyinPublishTimeType(Enum):
    """发布时间筛选"""
    UNLIMITED = 0
    ONE_DAY = 1
    ONE_WEEK = 7
    SIX_MONTH = 180


@dataclass
class DouyinCrawlOptions:
    """爬取选项"""
    keyword: str
    max_count: int = 20
    sort_type: DouyinSearchSortType = DouyinSearchSortType.GENERAL
    publish_time: DouyinPublishTimeType = DouyinPublishTimeType.UNLIMITED
    crawl_comments: bool = True
    max_comments_per_video: int = 50
    crawl_interval: float = 1.5


@dataclass
class DouyinCrawlProgress:
    """爬取进度"""
    status: str = "pending"
    total_videos: int = 0
    crawled_videos: int = 0
    total_comments: int = 0
    current_video: str = ""
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class DouyinCrawlerService:
    """
    抖音爬虫服务 - 使用 MindSpider
    """

    _tasks: Dict[str, DouyinCrawlProgress] = {}

    @classmethod
    async def start_crawl(
        cls,
        db: AsyncSession,
        task_id: str,
        options: DouyinCrawlOptions
    ) -> DouyinCrawlProgress:
        """启动爬取任务"""
        print(f"[DouyinCrawlerService] 启动任务: {task_id}", file=sys.stderr, flush=True)

        progress = DouyinCrawlProgress(status="running", started_at=datetime.now())
        cls._tasks[task_id] = progress

        try:
            # 获取 cookies
            cookies_str = await AccountService.get_cookies(db, "douyin")
            if not cookies_str:
                raise ValueError("抖音账号未登录，请先登录")

            # 设置关键词上下文变量（用于评论接口的 Referer）
            request_keyword_var.set(options.keyword)

            # 获取客户端管理器
            manager = await get_client_manager()

            # 使用 MindSpider 客户端
            async with manager.get_douyin_client(cookies_str) as client:
                # 导入字段枚举
                from media_platform.douyin.field import SearchSortType as DySearchSortType, PublishTimeType

                # 映射排序类型
                sort_type_map = {
                    DouyinSearchSortType.GENERAL: DySearchSortType.GENERAL,
                    DouyinSearchSortType.MOST_LIKE: DySearchSortType.MOST_LIKE,
                    DouyinSearchSortType.LATEST: DySearchSortType.LATEST,
                }
                publish_time_map = {
                    DouyinPublishTimeType.UNLIMITED: PublishTimeType.UNLIMITED,
                    DouyinPublishTimeType.ONE_DAY: PublishTimeType.ONE_DAY,
                    DouyinPublishTimeType.ONE_WEEK: PublishTimeType.ONE_WEEK,
                    DouyinPublishTimeType.SIX_MONTH: PublishTimeType.SIX_MONTH,
                }

                dy_sort = sort_type_map.get(options.sort_type, DySearchSortType.GENERAL)
                dy_publish_time = publish_time_map.get(options.publish_time, PublishTimeType.UNLIMITED)

                # 搜索视频
                print(f"[DouyinCrawlerService] 搜索关键词: {options.keyword}", file=sys.stderr, flush=True)
                videos = await cls._search_videos(client, options.keyword, options.max_count, dy_sort, dy_publish_time, options.crawl_interval)
                progress.total_videos = len(videos)

                print(f"[DouyinCrawlerService] 搜索到 {len(videos)} 个视频", file=sys.stderr, flush=True)

                # 保存视频并采集评论
                for i, video in enumerate(videos):
                    if progress.status != "running":
                        break

                    progress.crawled_videos = i
                    aweme_id = video.get("aweme_id", "")
                    progress.current_video = aweme_id

                    # 保存视频
                    content_db_id = await cls._save_video(db, task_id, video)

                    # 采集评论
                    if options.crawl_comments and content_db_id:
                        comments = await client.get_aweme_all_comments(
                            aweme_id=aweme_id,
                            crawl_interval=options.crawl_interval,
                            is_fetch_sub_comments=True,
                            max_count=options.max_comments_per_video,
                        )

                        for comment in comments:
                            await cls._save_comment(db, content_db_id, comment)
                            progress.total_comments += 1

                        print(f"[DouyinCrawlerService] 视频 {aweme_id} 采集到 {len(comments)} 条评论", file=sys.stderr, flush=True)

                    await asyncio.sleep(options.crawl_interval)

                progress.status = "completed"
                progress.crawled_videos = len(videos)
                progress.finished_at = datetime.now()

                print(f"[DouyinCrawlerService] 完成: {progress.crawled_videos} 个视频, {progress.total_comments} 条评论", file=sys.stderr, flush=True)

        except Exception as e:
            import traceback
            print(f"[DouyinCrawlerService] 失败: {traceback.format_exc()}", file=sys.stderr, flush=True)
            progress.status = "failed"
            progress.error = str(e)
            progress.finished_at = datetime.now()

        return progress

    @classmethod
    async def _search_videos(
        cls,
        client,
        keyword: str,
        max_count: int,
        sort_type,
        publish_time,
        crawl_interval: float
    ) -> List[Dict[str, Any]]:
        """搜索视频"""
        all_videos = []
        offset = 0
        search_id = ""

        while len(all_videos) < max_count:
            try:
                result = await client.search_info_by_keyword(
                    keyword=keyword,
                    offset=offset,
                    sort_type=sort_type,
                    publish_time=publish_time,
                    search_id=search_id,
                )

                if result.get("status_code") != 0:
                    print(f"[DouyinCrawlerService] API错误: {result.get('status_msg')}", file=sys.stderr, flush=True)
                    break

                # 获取 search_id 用于后续分页
                search_id = result.get("log_pb", {}).get("impr_id", "")

                # 处理数据结构
                data_list = result.get("data", [])
                if "aweme_list" in result and not data_list:
                    data_list = [{"aweme_info": item} for item in result["aweme_list"]]

                if not data_list:
                    break

                for item in data_list:
                    if len(all_videos) >= max_count:
                        break

                    aweme_info = item.get("aweme_info") or item.get("aweme_mix_info", {}).get("mix_items", [{}])[0]
                    if aweme_info and aweme_info.get("aweme_id"):
                        all_videos.append(aweme_info)

                offset += 10
                if not result.get("has_more", 1):
                    break

                await asyncio.sleep(crawl_interval)

            except Exception as e:
                print(f"[DouyinCrawlerService] 搜索失败: {e}", file=sys.stderr, flush=True)
                break

        return all_videos

    @classmethod
    async def _save_video(
        cls,
        db: AsyncSession,
        task_id: str,
        video: Dict[str, Any]
    ) -> Optional[int]:
        """保存视频"""
        try:
            aweme_id = video.get("aweme_id", "")

            existing = await db.execute(
                select(Content).where(
                    Content.platform == "douyin",
                    Content.content_id == aweme_id
                )
            )
            existing_record = existing.scalar_one_or_none()
            if existing_record:
                return existing_record.id

            stats = video.get("statistics", {})
            author = video.get("author", {})
            cover = (video.get("video", {}).get("cover", {}).get("url_list") or [""])[0]
            create_time = video.get("create_time", 0)

            content = Content(
                task_id=int(task_id) if task_id.isdigit() else 0,
                platform="douyin",
                content_id=aweme_id,
                author_id=author.get("uid", ""),
                author_name=author.get("nickname", ""),
                title=video.get("desc", ""),
                content=video.get("desc", ""),
                url=f"https://www.douyin.com/video/{aweme_id}",
                cover_image=cover,
                publish_time=datetime.fromtimestamp(create_time) if create_time else None,
                like_count=stats.get("digg_count", 0),
                comment_count=stats.get("comment_count", 0),
                share_count=stats.get("share_count", 0),
                view_count=stats.get("play_count", 0),
                crawled_at=datetime.now()
            )

            db.add(content)
            await db.commit()
            await db.refresh(content)
            return content.id

        except Exception as e:
            print(f"[DouyinCrawlerService] 保存视频失败: {e}", file=sys.stderr, flush=True)
            await db.rollback()
            return None

    @classmethod
    async def _save_comment(
        cls,
        db: AsyncSession,
        content_db_id: int,
        comment: Dict[str, Any]
    ) -> Optional[int]:
        """保存评论"""
        try:
            comment_id = comment.get("cid", "")

            existing = await db.execute(
                select(Comment).where(
                    Comment.platform == "douyin",
                    Comment.comment_id == comment_id
                )
            )
            if existing.scalar_one_or_none():
                return None

            create_time = comment.get("create_time", 0)

            user_info = comment.get("user", {})
            avatar = (user_info.get("avatar_thumb", {}).get("url_list") or [""])[0]

            record = Comment(
                content_id=content_db_id,
                platform="douyin",
                comment_id=comment_id,
                parent_comment_id=comment.get("reply_id") if comment.get("reply_id") != "0" else None,
                user_id=user_info.get("uid", ""),
                nickname=user_info.get("nickname", ""),
                avatar=avatar,
                comment_text=comment.get("text", ""),
                create_time=datetime.fromtimestamp(create_time) if create_time else None,
                like_count=comment.get("digg_count", 0),
                sub_comment_count=comment.get("reply_comment_total", 0),
                ip_location=comment.get("ip_label", ""),
                crawled_at=datetime.now()
            )

            db.add(record)
            await db.commit()
            await db.refresh(record)
            return record.id

        except Exception as e:
            print(f"[DouyinCrawlerService] 保存评论失败: {e}", file=sys.stderr, flush=True)
            await db.rollback()
            return None

    @classmethod
    def get_task_progress(cls, task_id: str) -> Optional[DouyinCrawlProgress]:
        return cls._tasks.get(task_id)

    @classmethod
    def stop_task(cls, task_id: str) -> bool:
        progress = cls._tasks.get(task_id)
        if progress and progress.status == "running":
            progress.status = "stopped"
            progress.finished_at = datetime.now()
            return True
        return False
