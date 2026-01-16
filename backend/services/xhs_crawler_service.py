"""
小红书爬虫服务
基于 MindSpider (BettaFish) 实现小红书内容和评论的爬取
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


class SearchSortType(Enum):
    """搜索排序类型"""
    GENERAL = "general"
    MOST_POPULAR = "popularity_descending"
    LATEST = "time_descending"


class SearchNoteType(Enum):
    """搜索笔记类型"""
    ALL = 0
    VIDEO = 1
    IMAGE = 2


@dataclass
class CrawlOptions:
    """爬取选项"""
    keyword: str
    max_count: int = 20
    sort_type: SearchSortType = SearchSortType.GENERAL
    note_type: SearchNoteType = SearchNoteType.ALL
    crawl_comments: bool = True
    max_comments_per_note: int = 50
    crawl_sub_comments: bool = True
    crawl_interval: float = 1.5


@dataclass
class CrawlProgress:
    """爬取进度"""
    status: str = "pending"
    total_notes: int = 0
    crawled_notes: int = 0
    total_comments: int = 0
    current_note: str = ""
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class XhsCrawlerService:
    """
    小红书爬虫服务 - 使用 MindSpider
    """

    _tasks: Dict[str, CrawlProgress] = {}

    @classmethod
    async def start_crawl(
        cls,
        db: AsyncSession,
        task_id: str,
        options: CrawlOptions
    ) -> CrawlProgress:
        """启动爬取任务"""
        print(f"[XhsCrawlerService] 启动爬取任务: {task_id}", file=sys.stderr, flush=True)

        progress = CrawlProgress(
            status="running",
            started_at=datetime.now()
        )
        cls._tasks[task_id] = progress

        try:
            # 获取账号 cookies
            cookies_str = await AccountService.get_cookies(db, "xiaohongshu")
            if not cookies_str:
                raise ValueError("小红书账号未登录，请先登录")

            # 检查 cookies 中是否包含必需的 a1
            from tools.crawler_util import convert_str_cookie_to_dict
            cookie_dict = convert_str_cookie_to_dict(cookies_str)
            if not cookie_dict.get("a1"):
                print(f"[XhsCrawlerService] 警告: cookies 中缺少 'a1'，API 签名可能失败", file=sys.stderr, flush=True)
                print(f"[XhsCrawlerService] 当前 cookies: {list(cookie_dict.keys())}", file=sys.stderr, flush=True)
                raise ValueError("Cookie 缺少 'a1' 字段，请重新登录小红书")

            # 获取客户端管理器
            manager = await get_client_manager()

            # 使用 MindSpider 客户端
            async with manager.get_xhs_client(cookies_str) as client:
                # 导入字段枚举
                from media_platform.xhs.field import SearchSortType as XhsSearchSortType, SearchNoteType as XhsSearchNoteType

                # 映射排序类型
                sort_type_map = {
                    SearchSortType.GENERAL: XhsSearchSortType.GENERAL,
                    SearchSortType.MOST_POPULAR: XhsSearchSortType.MOST_POPULAR,
                    SearchSortType.LATEST: XhsSearchSortType.LATEST,
                }
                note_type_map = {
                    SearchNoteType.ALL: XhsSearchNoteType.ALL,
                    SearchNoteType.VIDEO: XhsSearchNoteType.VIDEO,
                    SearchNoteType.IMAGE: XhsSearchNoteType.IMAGE,
                }

                xhs_sort = sort_type_map.get(options.sort_type, XhsSearchSortType.GENERAL)
                xhs_note_type = note_type_map.get(options.note_type, XhsSearchNoteType.ALL)

                # 搜索笔记
                print(f"[XhsCrawlerService] 搜索关键词: {options.keyword}", file=sys.stderr, flush=True)
                notes = await cls._search_notes(client, options.keyword, options.max_count, xhs_sort, xhs_note_type, options.crawl_interval)
                progress.total_notes = len(notes)

                print(f"[XhsCrawlerService] 搜索到 {len(notes)} 篇笔记", file=sys.stderr, flush=True)

                # 保存笔记并采集评论
                for i, note in enumerate(notes):
                    if progress.status != "running":
                        break

                    progress.crawled_notes = i
                    progress.current_note = note.get("note_id", "")

                    # 保存笔记
                    content_db_id = await cls._save_note(db, task_id, note)

                    # 采集评论
                    if options.crawl_comments and content_db_id:
                        xsec_token = note.get("xsec_token", "")
                        note_id = note.get("note_id", "")

                        comments = await client.get_note_all_comments(
                            note_id=note_id,
                            xsec_token=xsec_token,
                            crawl_interval=options.crawl_interval,
                            max_count=options.max_comments_per_note,
                        )

                        # 保存评论
                        for comment in comments:
                            await cls._save_comment(db, content_db_id, comment)
                            progress.total_comments += 1

                        print(f"[XhsCrawlerService] 笔记 {note_id} 采集到 {len(comments)} 条评论", file=sys.stderr, flush=True)

                    await asyncio.sleep(options.crawl_interval)

                progress.status = "completed"
                progress.crawled_notes = len(notes)
                progress.finished_at = datetime.now()

                print(f"[XhsCrawlerService] 爬取完成: {progress.crawled_notes} 篇笔记, {progress.total_comments} 条评论", file=sys.stderr, flush=True)

        except Exception as e:
            import traceback
            print(f"[XhsCrawlerService] 爬取失败: {traceback.format_exc()}", file=sys.stderr, flush=True)
            progress.status = "failed"
            progress.error = str(e)
            progress.finished_at = datetime.now()

        return progress

    @classmethod
    async def _search_notes(
        cls,
        client,
        keyword: str,
        max_count: int,
        sort_type,
        note_type,
        crawl_interval: float
    ) -> List[Dict[str, Any]]:
        """搜索笔记"""
        from media_platform.xhs.help import get_search_id

        all_notes = []
        page = 1
        page_size = 20
        search_id = get_search_id()

        while len(all_notes) < max_count:
            try:
                result = await client.get_note_by_keyword(
                    keyword=keyword,
                    search_id=search_id,
                    page=page,
                    page_size=page_size,
                    sort=sort_type,
                    note_type=note_type
                )

                items = result.get("items", [])
                if not items:
                    break

                for item in items:
                    if len(all_notes) >= max_count:
                        break

                    note_card = item.get("note_card", {})
                    note_id = item.get("id", "")
                    xsec_token = item.get("xsec_token", "")

                    interact_info = note_card.get("interact_info", {})

                    all_notes.append({
                        "note_id": note_id,
                        "xsec_token": xsec_token,
                        "xsec_source": "pc_search",
                        "title": note_card.get("display_title", ""),
                        "desc": note_card.get("desc", ""),
                        "type": note_card.get("type", ""),
                        "user": note_card.get("user", {}),
                        "liked_count": interact_info.get("liked_count", "0"),
                        "comment_count": interact_info.get("comment_count", "0"),
                        "share_count": interact_info.get("share_count", "0"),
                        "collected_count": interact_info.get("collected_count", "0"),
                        "cover": note_card.get("cover", {}).get("url_default", ""),
                        "time": note_card.get("time", 0),
                    })

                page += 1
                await asyncio.sleep(crawl_interval)

                if not result.get("has_more", False):
                    break

            except Exception as e:
                print(f"[XhsCrawlerService] 搜索第 {page} 页失败: {e}", file=sys.stderr, flush=True)
                break

        return all_notes

    @classmethod
    async def _save_note(
        cls,
        db: AsyncSession,
        task_id: str,
        note: Dict[str, Any]
    ) -> Optional[int]:
        """保存笔记"""
        try:
            note_id = note.get("note_id", "")

            existing = await db.execute(
                select(Content).where(
                    Content.platform == "xiaohongshu",
                    Content.content_id == note_id
                )
            )
            existing_record = existing.scalar_one_or_none()
            if existing_record:
                return existing_record.id

            def parse_count(value):
                if isinstance(value, int):
                    return value
                if isinstance(value, str):
                    if "万" in value:
                        return int(float(value.replace("万", "")) * 10000)
                    elif value.isdigit():
                        return int(value)
                return 0

            liked_count = parse_count(note.get("liked_count", "0"))
            collected_count = parse_count(note.get("collected_count", "0"))
            comment_count = parse_count(note.get("comment_count", "0"))
            share_count = parse_count(note.get("share_count", "0"))

            note_time = note.get("time", 0)
            if note_time:
                if note_time > 1e12:
                    note_time = note_time / 1000
                publish_time = datetime.fromtimestamp(note_time)
            else:
                publish_time = None

            user_info = note.get("user", {})
            content = Content(
                task_id=int(task_id) if task_id.isdigit() else 0,
                platform="xiaohongshu",
                content_id=note_id,
                author_id=user_info.get("user_id", ""),
                author_name=user_info.get("nickname", ""),
                title=note.get("title", ""),
                content=note.get("desc", ""),
                url=f"https://www.xiaohongshu.com/discovery/item/{note_id}",
                cover_image=note.get("cover", ""),
                publish_time=publish_time,
                like_count=liked_count,
                collect_count=collected_count,
                comment_count=comment_count,
                share_count=share_count,
                crawled_at=datetime.now()
            )

            db.add(content)
            await db.commit()
            await db.refresh(content)

            return content.id

        except Exception as e:
            print(f"[XhsCrawlerService] 保存笔记失败: {e}", file=sys.stderr, flush=True)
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
            comment_id = comment.get("id", "")

            existing = await db.execute(
                select(Comment).where(
                    Comment.platform == "xiaohongshu",
                    Comment.comment_id == comment_id
                )
            )
            if existing.scalar_one_or_none():
                return None

            create_time = comment.get("create_time", 0)
            if isinstance(create_time, int) and create_time > 0:
                if create_time > 1e12:
                    create_time = create_time / 1000
                create_datetime = datetime.fromtimestamp(create_time)
            else:
                create_datetime = None

            pictures = comment.get("pictures", [])
            pictures_str = ",".join([p.get("url", "") if isinstance(p, dict) else str(p) for p in pictures])

            user_info = comment.get("user_info", {})
            comment_record = Comment(
                content_id=content_db_id,
                platform="xiaohongshu",
                comment_id=comment_id,
                parent_comment_id=comment.get("target_comment", {}).get("id") if comment.get("target_comment") else None,
                user_id=user_info.get("user_id", ""),
                nickname=user_info.get("nickname", ""),
                avatar=user_info.get("image", ""),
                comment_text=comment.get("content", ""),
                pictures=pictures_str if pictures_str else None,
                create_time=create_datetime,
                like_count=int(comment.get("like_count", "0") or "0"),
                sub_comment_count=comment.get("sub_comment_count", 0),
                ip_location=comment.get("ip_location", ""),
                crawled_at=datetime.now()
            )

            db.add(comment_record)
            await db.commit()
            await db.refresh(comment_record)

            return comment_record.id

        except Exception as e:
            print(f"[XhsCrawlerService] 保存评论失败: {e}", file=sys.stderr, flush=True)
            await db.rollback()
            return None

    @classmethod
    def get_task_progress(cls, task_id: str) -> Optional[CrawlProgress]:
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
