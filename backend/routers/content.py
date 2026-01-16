"""
内容数据 API 路由
"""
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
import csv
import io

from database import get_db
from models import Content
from schemas.common import ApiResponse, PaginatedResponse
from schemas.content import ContentResponse

router = APIRouter(prefix="/api/contents", tags=["内容数据"])


@router.get("", response_model=ApiResponse[PaginatedResponse[ContentResponse]])
async def get_contents(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    task_id: Optional[int] = None,
    platform: Optional[str] = None,
    keyword: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """获取内容列表"""
    # 构建查询条件
    conditions = []

    if task_id:
        conditions.append(Content.task_id == task_id)
    if platform:
        conditions.append(Content.platform == platform)
    if keyword:
        conditions.append(
            (Content.title.contains(keyword)) |
            (Content.content.contains(keyword))
        )
    if start_date:
        try:
            start_dt = datetime.fromisoformat(start_date)
            conditions.append(Content.publish_time >= start_dt)
        except ValueError:
            pass
    if end_date:
        try:
            end_dt = datetime.fromisoformat(end_date)
            conditions.append(Content.publish_time <= end_dt)
        except ValueError:
            pass

    # 构建查询
    query = select(Content)
    count_query = select(func.count(Content.id))

    if conditions:
        query = query.where(and_(*conditions))
        count_query = count_query.where(and_(*conditions))

    # 获取总数
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # 分页查询
    query = query.order_by(Content.crawled_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    contents = result.scalars().all()

    return ApiResponse(data=PaginatedResponse(
        items=[content.to_dict() for content in contents],
        total=total,
        page=page,
        page_size=page_size
    ))


@router.get("/export")
async def export_contents(
    task_id: Optional[int] = None,
    platform: Optional[str] = None,
    format: str = Query("csv", enum=["csv", "json"]),
    db: AsyncSession = Depends(get_db)
):
    """导出内容数据"""
    # 构建查询条件
    conditions = []
    if task_id:
        conditions.append(Content.task_id == task_id)
    if platform:
        conditions.append(Content.platform == platform)

    # 查询数据
    query = select(Content)
    if conditions:
        query = query.where(and_(*conditions))
    query = query.order_by(Content.crawled_at.desc()).limit(10000)

    result = await db.execute(query)
    contents = result.scalars().all()

    if format == "csv":
        # 生成 CSV
        output = io.StringIO()
        writer = csv.writer(output)

        # 写入表头
        writer.writerow([
            "ID", "平台", "标题", "作者", "发布时间",
            "点赞数", "评论数", "链接", "爬取时间"
        ])

        # 写入数据
        for content in contents:
            writer.writerow([
                content.id,
                content.platform,
                content.title or "",
                content.author_name or "",
                content.publish_time.isoformat() if content.publish_time else "",
                content.like_count,
                content.comment_count,
                content.url or "",
                content.crawled_at.isoformat() if content.crawled_at else ""
            ])

        output.seek(0)
        return StreamingResponse(
            iter([output.getvalue()]),
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename=contents_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"}
        )
    else:
        # 返回 JSON
        import json
        data = [content.to_dict() for content in contents]
        return StreamingResponse(
            iter([json.dumps(data, ensure_ascii=False, indent=2)]),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=contents_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"}
        )


@router.get("/{content_id}", response_model=ApiResponse[ContentResponse])
async def get_content(
    content_id: int,
    db: AsyncSession = Depends(get_db)
):
    """获取内容详情"""
    result = await db.execute(select(Content).where(Content.id == content_id))
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(status_code=404, detail="内容不存在")

    return ApiResponse(data=content.to_dict())


@router.delete("/{content_id}", response_model=ApiResponse)
async def delete_content(
    content_id: int,
    db: AsyncSession = Depends(get_db)
):
    """删除内容"""
    result = await db.execute(select(Content).where(Content.id == content_id))
    content = result.scalar_one_or_none()

    if not content:
        raise HTTPException(status_code=404, detail="内容不存在")

    await db.delete(content)
    await db.commit()

    return ApiResponse(message="删除成功")
