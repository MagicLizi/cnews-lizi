"""
快手爬虫服务
基于 MindSpider (BettaFish) 实现快手内容和评论的爬取
"""
import asyncio
import sys
import os
from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models import Content, Comment
from services.account_service import AccountService
from services.mindspider_client import get_client_manager

# 添加 media_crawler 到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'media_crawler'))


@dataclass
class KuaishouCrawlOptions:
    """爬取选项"""
    keyword: str
    max_count: int = 20
    crawl_comments: bool = True
    max_comments_per_video: int = 50
    crawl_sub_comments: bool = True
    crawl_interval: float = 1.5


@dataclass
class KuaishouCrawlProgress:
    """爬取进度"""
    status: str = "pending"
    total_videos: int = 0
    crawled_videos: int = 0
    total_comments: int = 0
    current_video: str = ""
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class KuaishouCrawlerService:
    """
    快手爬虫服务 - 使用 MindSpider
    """

    _tasks: Dict[str, KuaishouCrawlProgress] = {}

    @classmethod
    async def start_crawl(
        cls,
        db: AsyncSession,
        task_id: str,
        options: KuaishouCrawlOptions
    ) -> KuaishouCrawlProgress:
        """启动爬取任务"""
        print(f"[KuaishouCrawlerService] 启动爬取任务: {task_id}", file=sys.stderr, flush=True)

        progress = KuaishouCrawlProgress(
            status="running",
            started_at=datetime.now()
        )
        cls._tasks[task_id] = progress

        try:
            # 获取账号 cookies
            cookies_str = await AccountService.get_cookies(db, "kuaishou")
            if not cookies_str:
                raise ValueError("快手账号未登录，请先登录")

            # 获取客户端管理器
            manager = await get_client_manager()

            # 使用 MindSpider 客户端
            async with manager.get_kuaishou_client(cookies_str) as client:
                # 搜索视频
                print(f"[KuaishouCrawlerService] 搜索关键词: {options.keyword}", file=sys.stderr, flush=True)
                videos = await cls._search_videos(client, options.keyword, options.max_count, options.crawl_interval)
                progress.total_videos = len(videos)

                print(f"[KuaishouCrawlerService] 搜索到 {len(videos)} 个视频", file=sys.stderr, flush=True)

                # 保存视频并采集评论
                for i, video in enumerate(videos):
                    if progress.status != "running":
                        break

                    photo = video.get("photo", {})
                    photo_id = photo.get("id", "")
                    progress.crawled_videos = i
                    progress.current_video = photo_id

                    # 保存视频
                    content_db_id = await cls._save_video(db, task_id, video)

                    # 采集评论
                    if options.crawl_comments and content_db_id:
                        comments = await client.get_video_all_comments(
                            photo_id=photo_id,
                            crawl_interval=options.crawl_interval,
                            max_count=options.max_comments_per_video,
                        )

                        # 保存评论
                        for comment in comments:
                            await cls._save_comment(db, content_db_id, comment)
                            progress.total_comments += 1

                        print(f"[KuaishouCrawlerService] 视频 {photo_id} 采集到 {len(comments)} 条评论", file=sys.stderr, flush=True)

                    await asyncio.sleep(options.crawl_interval)

                progress.status = "completed"
                progress.crawled_videos = len(videos)
                progress.finished_at = datetime.now()

                print(f"[KuaishouCrawlerService] 爬取完成: {progress.crawled_videos} 个视频, {progress.total_comments} 条评论", file=sys.stderr, flush=True)

        except Exception as e:
            import traceback
            print(f"[KuaishouCrawlerService] 爬取失败: {traceback.format_exc()}", file=sys.stderr, flush=True)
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
        crawl_interval: float
    ) -> List[Dict[str, Any]]:
        """搜索视频"""
        all_videos = []
        pcursor = ""
        search_session_id = ""

        while len(all_videos) < max_count:
            try:
                result = await client.search_info_by_keyword(
                    keyword=keyword,
                    pcursor=pcursor,
                    search_session_id=search_session_id,
                )

                vision_search = result.get("visionSearchPhoto", {})
                feeds = vision_search.get("feeds", [])

                if not feeds:
                    break

                for feed in feeds:
                    if len(all_videos) >= max_count:
                        break
                    all_videos.append(feed)

                pcursor = vision_search.get("pcursor", "")
                search_session_id = vision_search.get("searchSessionId", "")

                if pcursor == "no_more" or not pcursor:
                    break

                await asyncio.sleep(crawl_interval)

            except Exception as e:
                print(f"[KuaishouCrawlerService] 搜索失败: {e}", file=sys.stderr, flush=True)
                break

        return all_videos

    @classmethod
    async def _save_video(
        cls,
        db: AsyncSession,
        task_id: str,
        feed: Dict[str, Any]
    ) -> Optional[int]:
        """保存视频"""
        try:
            photo = feed.get("photo", {})
            author = feed.get("author", {})
            photo_id = photo.get("id", "")

            # 检查是否已存在
            existing = await db.execute(
                select(Content).where(
                    Content.platform == "kuaishou",
                    Content.content_id == photo_id
                )
            )
            existing_record = existing.scalar_one_or_none()
            if existing_record:
                return existing_record.id

            # 获取封面
            cover_urls = photo.get("coverUrls", [])
            cover = cover_urls[0].get("url", "") if cover_urls else photo.get("coverUrl", "")

            # 获取发布时间
            timestamp = photo.get("timestamp", 0)
            publish_time = datetime.fromtimestamp(timestamp / 1000) if timestamp else None

            # 创建新记录
            content = Content(
                task_id=int(task_id) if task_id.isdigit() else 0,
                platform="kuaishou",
                content_id=photo_id,
                author_id=author.get("id", ""),
                author_name=author.get("name", ""),
                title=photo.get("caption", "") or photo.get("originCaption", ""),
                content=photo.get("caption", "") or photo.get("originCaption", ""),
                url=f"https://www.kuaishou.com/short-video/{photo_id}",
                cover_image=cover,
                publish_time=publish_time,
                like_count=photo.get("likeCount", 0) or photo.get("realLikeCount", 0),
                comment_count=photo.get("commentCount", 0),
                view_count=photo.get("viewCount", 0),
                crawled_at=datetime.now()
            )

            db.add(content)
            await db.commit()
            await db.refresh(content)

            return content.id

        except Exception as e:
            print(f"[KuaishouCrawlerService] 保存视频失败: {e}", file=sys.stderr, flush=True)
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
            comment_id = comment.get("commentId", "")

            # 检查是否已存在
            existing = await db.execute(
                select(Comment).where(
                    Comment.platform == "kuaishou",
                    Comment.comment_id == comment_id
                )
            )
            if existing.scalar_one_or_none():
                return None

            # 解析时间戳
            create_time = comment.get("timestamp", 0)
            if create_time:
                if create_time > 1e12:
                    create_time = create_time / 1000
                create_datetime = datetime.fromtimestamp(create_time)
            else:
                create_datetime = None

            # 获取父评论ID（如果是子评论）
            parent_id = comment.get("replyTo")

            # 创建新记录
            comment_record = Comment(
                content_id=content_db_id,
                platform="kuaishou",
                comment_id=comment_id,
                parent_comment_id=parent_id,
                user_id=comment.get("authorId", ""),
                nickname=comment.get("authorName", ""),
                avatar=comment.get("headurl", ""),
                comment_text=comment.get("content", ""),
                create_time=create_datetime,
                like_count=comment.get("likedCount", 0) or comment.get("realLikedCount", 0),
                sub_comment_count=comment.get("subCommentCount", 0),
                crawled_at=datetime.now()
            )

            db.add(comment_record)
            await db.commit()
            await db.refresh(comment_record)

            return comment_record.id

        except Exception as e:
            print(f"[KuaishouCrawlerService] 保存评论失败: {e}", file=sys.stderr, flush=True)
            await db.rollback()
            return None

    @classmethod
    def get_task_progress(cls, task_id: str) -> Optional[KuaishouCrawlProgress]:
        """获取任务进度"""
        return cls._tasks.get(task_id)

    @classmethod
    def stop_task(cls, task_id: str) -> bool:
        """停止任务"""
        progress = cls._tasks.get(task_id)
        if progress and progress.status == "running":
            progress.status = "stopped"
            progress.finished_at = datetime.now()
            return True
        return False
