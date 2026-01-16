"""
爬虫控制 API 路由
"""
import uuid
import asyncio
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from loguru import logger

from database import get_db
from models import Task
from schemas.common import ApiResponse
from services.xhs_crawler_service import (
    XhsCrawlerService,
    CrawlOptions,
    SearchSortType,
    SearchNoteType,
    CrawlProgress
)
from services.douyin_crawler_service import (
    DouyinCrawlerService,
    DouyinCrawlOptions,
    DouyinSearchSortType,
    DouyinPublishTimeType,
    DouyinCrawlProgress
)
from services.kuaishou_crawler_service import (
    KuaishouCrawlerService,
    KuaishouCrawlOptions,
    KuaishouCrawlProgress
)

router = APIRouter(prefix="/api/crawler", tags=["爬虫控制"])

# 存储运行中的任务状态
running_tasks: dict = {}


# ==================== 请求模式定义 ====================

class XhsCrawlRequest(BaseModel):
    """小红书爬取请求"""
    keyword: str                           # 搜索关键词
    max_count: int = 20                    # 最大采集数量
    sort_type: str = "general"             # 排序方式: general/popularity_descending/time_descending
    note_type: int = 0                     # 笔记类型: 0=全部 1=视频 2=图文
    crawl_comments: bool = True            # 是否采集评论
    max_comments_per_note: int = 50        # 每个笔记最大评论数
    crawl_sub_comments: bool = True        # 是否采集二级评论
    crawl_interval: float = 1.5            # 爬取间隔（秒）


class CrawlProgressResponse(BaseModel):
    """爬取进度响应"""
    task_id: str
    status: str
    total_notes: int
    crawled_notes: int
    total_comments: int
    current_note: str
    error: Optional[str]
    started_at: Optional[str]
    finished_at: Optional[str]


# ==================== 小红书爬取接口 ====================

@router.post("/xhs/search", response_model=ApiResponse)
async def xhs_search_crawl(
    request: XhsCrawlRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    小红书关键词搜索爬取

    启动一个后台任务进行爬取，立即返回任务ID
    """
    logger.info(f"[XHS爬虫] 收到爬取请求: keyword={request.keyword}, max_count={request.max_count}")

    # 生成任务ID
    task_id = str(uuid.uuid4())[:8]

    # 转换排序类型
    sort_map = {
        "general": SearchSortType.GENERAL,
        "popularity_descending": SearchSortType.MOST_POPULAR,
        "time_descending": SearchSortType.LATEST,
    }
    sort_type = sort_map.get(request.sort_type, SearchSortType.GENERAL)

    # 转换笔记类型
    note_type_map = {
        0: SearchNoteType.ALL,
        1: SearchNoteType.VIDEO,
        2: SearchNoteType.IMAGE,
    }
    note_type = note_type_map.get(request.note_type, SearchNoteType.ALL)

    # 创建爬取选项
    options = CrawlOptions(
        keyword=request.keyword,
        max_count=request.max_count,
        sort_type=sort_type,
        note_type=note_type,
        crawl_comments=request.crawl_comments,
        max_comments_per_note=request.max_comments_per_note,
        crawl_sub_comments=request.crawl_sub_comments,
        crawl_interval=request.crawl_interval
    )

    # 解析多关键词（支持逗号分隔）
    keywords = [k.strip() for k in request.keyword.split(",") if k.strip()]
    if not keywords:
        raise HTTPException(status_code=400, detail="请输入至少一个关键词")

    # 启动后台爬取任务
    async def run_crawl(tid: str, kws: list, base_opts: CrawlOptions):
        # 创建新的数据库会话
        from database import async_session_maker
        async with async_session_maker() as session:
            for kw in kws:
                # 为每个关键词创建新的选项
                opts = CrawlOptions(
                    keyword=kw,
                    max_count=base_opts.max_count,
                    sort_type=base_opts.sort_type,
                    note_type=base_opts.note_type,
                    crawl_comments=base_opts.crawl_comments,
                    max_comments_per_note=base_opts.max_comments_per_note,
                    crawl_sub_comments=base_opts.crawl_sub_comments,
                    crawl_interval=base_opts.crawl_interval
                )
                logger.info(f"[XHS爬虫] 开始采集关键词: {kw}")
                await XhsCrawlerService.start_crawl(session, tid, opts)

    # 添加到后台任务
    background_tasks.add_task(run_crawl, task_id, keywords, options)

    return ApiResponse(
        message="爬取任务已启动",
        data={
            "task_id": task_id,
            "keywords": keywords,
            "max_count": request.max_count
        }
    )


@router.get("/xhs/progress/{task_id}", response_model=ApiResponse[CrawlProgressResponse])
async def xhs_get_progress(task_id: str):
    """
    获取小红书爬取任务进度
    """
    progress = XhsCrawlerService.get_task_progress(task_id)

    if not progress:
        raise HTTPException(status_code=404, detail="任务不存在")

    return ApiResponse(data=CrawlProgressResponse(
        task_id=task_id,
        status=progress.status,
        total_notes=progress.total_notes,
        crawled_notes=progress.crawled_notes,
        total_comments=progress.total_comments,
        current_note=progress.current_note,
        error=progress.error,
        started_at=progress.started_at.isoformat() if progress.started_at else None,
        finished_at=progress.finished_at.isoformat() if progress.finished_at else None
    ))


@router.post("/xhs/stop/{task_id}", response_model=ApiResponse)
async def xhs_stop_task(task_id: str):
    """
    停止小红书爬取任务
    """
    success = XhsCrawlerService.stop_task(task_id)

    if not success:
        raise HTTPException(status_code=404, detail="任务不存在或已停止")

    return ApiResponse(message="任务已停止")


# ==================== 抖音爬取接口 ====================

class DouyinCrawlRequest(BaseModel):
    """抖音爬取请求"""
    keyword: str                           # 搜索关键词
    max_count: int = 20                    # 最大采集数量
    sort_type: int = 0                     # 排序方式: 0=综合 1=最多点赞 2=最新发布
    publish_time: int = 0                  # 发布时间: 0=不限 1=一天内 7=一周内 180=半年内
    crawl_comments: bool = True            # 是否采集评论
    max_comments_per_video: int = 50       # 每个视频最大评论数
    crawl_sub_comments: bool = True        # 是否采集二级评论
    crawl_interval: float = 1.5            # 爬取间隔（秒）


class DouyinProgressResponse(BaseModel):
    """抖音爬取进度响应"""
    task_id: str
    status: str
    total_videos: int
    crawled_videos: int
    total_comments: int
    current_video: str
    error: Optional[str]
    started_at: Optional[str]
    finished_at: Optional[str]


@router.post("/douyin/search", response_model=ApiResponse)
async def douyin_search_crawl(
    request: DouyinCrawlRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    抖音关键词搜索爬取
    """
    logger.info(f"[抖音爬虫] 收到爬取请求: keyword={request.keyword}, max_count={request.max_count}")

    # 生成任务ID
    task_id = str(uuid.uuid4())[:8]

    # 转换排序类型
    sort_map = {
        0: DouyinSearchSortType.GENERAL,
        1: DouyinSearchSortType.MOST_LIKE,
        2: DouyinSearchSortType.LATEST,
    }
    sort_type = sort_map.get(request.sort_type, DouyinSearchSortType.GENERAL)

    # 转换发布时间
    time_map = {
        0: DouyinPublishTimeType.UNLIMITED,
        1: DouyinPublishTimeType.ONE_DAY,
        7: DouyinPublishTimeType.ONE_WEEK,
        180: DouyinPublishTimeType.SIX_MONTH,
    }
    publish_time = time_map.get(request.publish_time, DouyinPublishTimeType.UNLIMITED)

    # 创建爬取选项（用于保存配置）
    options = DouyinCrawlOptions(
        keyword=request.keyword,
        max_count=request.max_count,
        sort_type=sort_type,
        publish_time=publish_time,
        crawl_comments=request.crawl_comments,
        max_comments_per_video=request.max_comments_per_video,
        crawl_sub_comments=request.crawl_sub_comments,
        crawl_interval=request.crawl_interval
    )

    # 解析多关键词（支持逗号分隔）
    keywords = [k.strip() for k in request.keyword.split(",") if k.strip()]
    if not keywords:
        raise HTTPException(status_code=400, detail="请输入至少一个关键词")

    # 启动后台爬取任务
    async def run_crawl(tid: str, kws: list, base_opts: DouyinCrawlOptions):
        from database import async_session_maker
        async with async_session_maker() as session:
            for kw in kws:
                opts = DouyinCrawlOptions(
                    keyword=kw,
                    max_count=base_opts.max_count,
                    sort_type=base_opts.sort_type,
                    publish_time=base_opts.publish_time,
                    crawl_comments=base_opts.crawl_comments,
                    max_comments_per_video=base_opts.max_comments_per_video,
                    crawl_sub_comments=base_opts.crawl_sub_comments,
                    crawl_interval=base_opts.crawl_interval
                )
                logger.info(f"[抖音爬虫] 开始采集关键词: {kw}")
                await DouyinCrawlerService.start_crawl(session, tid, opts)

    background_tasks.add_task(run_crawl, task_id, keywords, options)

    return ApiResponse(
        message="爬取任务已启动",
        data={
            "task_id": task_id,
            "keywords": keywords,
            "max_count": request.max_count
        }
    )


@router.get("/douyin/progress/{task_id}", response_model=ApiResponse[DouyinProgressResponse])
async def douyin_get_progress(task_id: str):
    """
    获取抖音爬取任务进度
    """
    progress = DouyinCrawlerService.get_task_progress(task_id)

    if not progress:
        raise HTTPException(status_code=404, detail="任务不存在")

    return ApiResponse(data=DouyinProgressResponse(
        task_id=task_id,
        status=progress.status,
        total_videos=progress.total_videos,
        crawled_videos=progress.crawled_videos,
        total_comments=progress.total_comments,
        current_video=progress.current_video,
        error=progress.error,
        started_at=progress.started_at.isoformat() if progress.started_at else None,
        finished_at=progress.finished_at.isoformat() if progress.finished_at else None
    ))


@router.post("/douyin/stop/{task_id}", response_model=ApiResponse)
async def douyin_stop_task(task_id: str):
    """
    停止抖音爬取任务
    """
    success = DouyinCrawlerService.stop_task(task_id)

    if not success:
        raise HTTPException(status_code=404, detail="任务不存在或已停止")

    return ApiResponse(message="任务已停止")


# ==================== 快手爬取接口 ====================

class KuaishouCrawlRequest(BaseModel):
    """快手爬取请求"""
    keyword: str                           # 搜索关键词
    max_count: int = 20                    # 最大采集数量
    crawl_comments: bool = True            # 是否采集评论
    max_comments_per_video: int = 50       # 每个视频最大评论数
    crawl_sub_comments: bool = True        # 是否采集二级评论
    crawl_interval: float = 1.5            # 爬取间隔（秒）


class KuaishouProgressResponse(BaseModel):
    """快手爬取进度响应"""
    task_id: str
    status: str
    total_videos: int
    crawled_videos: int
    total_comments: int
    current_video: str
    error: Optional[str]
    started_at: Optional[str]
    finished_at: Optional[str]


@router.post("/kuaishou/search", response_model=ApiResponse)
async def kuaishou_search_crawl(
    request: KuaishouCrawlRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    快手关键词搜索爬取
    """
    logger.info(f"[快手爬虫] 收到爬取请求: keyword={request.keyword}, max_count={request.max_count}")

    # 生成任务ID
    task_id = str(uuid.uuid4())[:8]

    # 创建爬取选项（用于保存配置）
    options = KuaishouCrawlOptions(
        keyword=request.keyword,
        max_count=request.max_count,
        crawl_comments=request.crawl_comments,
        max_comments_per_video=request.max_comments_per_video,
        crawl_sub_comments=request.crawl_sub_comments,
        crawl_interval=request.crawl_interval
    )

    # 解析多关键词（支持逗号分隔）
    keywords = [k.strip() for k in request.keyword.split(",") if k.strip()]
    if not keywords:
        raise HTTPException(status_code=400, detail="请输入至少一个关键词")

    # 启动后台爬取任务
    async def run_crawl(tid: str, kws: list, base_opts: KuaishouCrawlOptions):
        from database import async_session_maker
        async with async_session_maker() as session:
            for kw in kws:
                opts = KuaishouCrawlOptions(
                    keyword=kw,
                    max_count=base_opts.max_count,
                    crawl_comments=base_opts.crawl_comments,
                    max_comments_per_video=base_opts.max_comments_per_video,
                    crawl_sub_comments=base_opts.crawl_sub_comments,
                    crawl_interval=base_opts.crawl_interval
                )
                logger.info(f"[快手爬虫] 开始采集关键词: {kw}")
                await KuaishouCrawlerService.start_crawl(session, tid, opts)

    background_tasks.add_task(run_crawl, task_id, keywords, options)

    return ApiResponse(
        message="爬取任务已启动",
        data={
            "task_id": task_id,
            "keywords": keywords,
            "max_count": request.max_count
        }
    )


@router.get("/kuaishou/progress/{task_id}", response_model=ApiResponse[KuaishouProgressResponse])
async def kuaishou_get_progress(task_id: str):
    """
    获取快手爬取任务进度
    """
    progress = KuaishouCrawlerService.get_task_progress(task_id)

    if not progress:
        raise HTTPException(status_code=404, detail="任务不存在")

    return ApiResponse(data=KuaishouProgressResponse(
        task_id=task_id,
        status=progress.status,
        total_videos=progress.total_videos,
        crawled_videos=progress.crawled_videos,
        total_comments=progress.total_comments,
        current_video=progress.current_video,
        error=progress.error,
        started_at=progress.started_at.isoformat() if progress.started_at else None,
        finished_at=progress.finished_at.isoformat() if progress.finished_at else None
    ))


@router.post("/kuaishou/stop/{task_id}", response_model=ApiResponse)
async def kuaishou_stop_task(task_id: str):
    """
    停止快手爬取任务
    """
    success = KuaishouCrawlerService.stop_task(task_id)

    if not success:
        raise HTTPException(status_code=404, detail="任务不存在或已停止")

    return ApiResponse(message="任务已停止")


# ==================== 通用爬虫接口 ====================

@router.post("/execute", response_model=ApiResponse)
async def execute_crawler(
    data: dict,
    db: AsyncSession = Depends(get_db)
):
    """执行爬虫任务"""
    task_id = data.get("task_id")
    platforms = data.get("platforms")

    if not task_id:
        raise HTTPException(status_code=400, detail="task_id 不能为空")

    # 查询任务
    result = await db.execute(select(Task).where(Task.id == task_id))
    task = result.scalar_one_or_none()

    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")

    # 使用任务配置的平台，或使用传入的平台
    target_platforms = platforms or task.platforms

    # TODO: 调用爬虫服务执行
    # 这里应该启动异步爬虫任务

    # 记录运行状态
    running_tasks[task_id] = {
        "task_id": task_id,
        "platforms": target_platforms,
        "progress": 0,
        "content_count": 0,
        "status": "running"
    }

    return ApiResponse(message="爬虫任务已启动")


@router.get("/status", response_model=ApiResponse)
async def get_crawler_status():
    """获取爬虫运行状态"""
    running_list = [
        info for info in running_tasks.values()
        if info.get("status") == "running"
    ]

    return ApiResponse(data={"running_tasks": running_list})


@router.post("/stop", response_model=ApiResponse)
async def stop_crawler(data: dict):
    """停止爬虫任务"""
    task_id = data.get("task_id")
    platform = data.get("platform")

    if not task_id:
        raise HTTPException(status_code=400, detail="task_id 不能为空")

    if task_id in running_tasks:
        running_tasks[task_id]["status"] = "stopped"
        # TODO: 实际停止爬虫执行

    return ApiResponse(message="爬虫任务已停止")
