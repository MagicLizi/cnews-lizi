"""
评论数据 API 路由
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from database import get_db
from models import Comment
from schemas.common import ApiResponse, PaginatedResponse
from schemas.comment import CommentResponse

router = APIRouter(prefix="/api/comments", tags=["评论数据"])


@router.get("", response_model=ApiResponse[PaginatedResponse[CommentResponse]])
async def get_comments(
    content_id: int = Query(..., description="内容ID"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db)
):
    """获取指定内容的评论列表"""
    # 构建查询条件
    conditions = [Comment.content_id == content_id]

    # 构建查询
    query = select(Comment)
    count_query = select(func.count(Comment.id))

    query = query.where(and_(*conditions))
    count_query = count_query.where(and_(*conditions))

    # 获取总数
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    # 分页查询，按时间倒序
    query = query.order_by(Comment.create_time.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    comments = result.scalars().all()

    return ApiResponse(data=PaginatedResponse(
        items=[comment.to_dict() for comment in comments],
        total=total,
        page=page,
        page_size=page_size
    ))


@router.get("/count", response_model=ApiResponse[int])
async def get_comment_count(
    content_id: int = Query(..., description="内容ID"),
    db: AsyncSession = Depends(get_db)
):
    """获取指定内容的评论总数"""
    count_query = select(func.count(Comment.id)).where(Comment.content_id == content_id)
    result = await db.execute(count_query)
    count = result.scalar() or 0

    return ApiResponse(data=count)
