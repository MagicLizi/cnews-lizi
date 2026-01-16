"""
账号管理 API 路由
"""
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from loguru import logger
import sys

from database import get_db
from models import Account
from schemas.common import ApiResponse
from schemas.account import AccountResponse, LoginQrcodeResponse, LoginStatusResponse, LoginStartResponse
from services.account_service import AccountService

print("=" * 60, file=sys.stderr)
print("[LOAD] account.py 路由模块已加载!", file=sys.stderr)
print("=" * 60, file=sys.stderr)

router = APIRouter(prefix="/api/accounts", tags=["账号管理"])

# 支持的平台（暂时只支持小红书、抖音、快手）
SUPPORTED_PLATFORMS = {"xiaohongshu", "douyin", "kuaishou"}


@router.get("", response_model=ApiResponse)
async def get_accounts(db: AsyncSession = Depends(get_db)):
    """获取所有平台账号状态"""
    logger.debug("获取所有平台账号状态")
    accounts = []

    for platform in SUPPORTED_PLATFORMS:
        # 查询账号
        result = await db.execute(
            select(Account).where(Account.platform == platform)
        )
        account = result.scalar_one_or_none()

        if account:
            accounts.append(account.to_dict())
        else:
            # 返回默认未登录状态
            accounts.append({
                "platform": platform,
                "username": None,
                "loginStatus": "logout",
                "loginTime": None,
                "expireTime": None,
                "updatedAt": None
            })

    return ApiResponse(data={"accounts": accounts})


@router.post("/{platform}/login/start", response_model=ApiResponse[LoginStartResponse])
async def start_login(
    platform: str,
    db: AsyncSession = Depends(get_db)
):
    """
    启动登录流程 - 返回二维码图片

    返回:
        - session_key: 会话标识，用于后续状态查询
        - expire_in: 二维码过期时间（秒）
        - qrcode_base64: 二维码 base64 图片（无前缀，需前端添加 data:image/png;base64,）
    """
    print(f"[路由] 启动登录: {platform}", file=sys.stderr, flush=True)

    if platform not in SUPPORTED_PLATFORMS:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")

    try:
        result = await AccountService.start_login(db, platform)
        print(f"[路由] 登录启动成功: session_key={result['session_key'][:8]}...", file=sys.stderr, flush=True)

        return ApiResponse(data=LoginStartResponse(
            session_key=result["session_key"],
            expire_in=result["expire_in"],
            qrcode_base64=result.get("qrcode_base64")
        ))
    except Exception as e:
        import traceback
        print(f"[路由] 启动登录失败: {traceback.format_exc()}", file=sys.stderr, flush=True)
        raise HTTPException(status_code=500, detail=f"启动登录失败: {str(e)}")


@router.get("/{platform}/login/status", response_model=ApiResponse[LoginStatusResponse])
async def check_login_status(
    platform: str,
    session_key: str,
    db: AsyncSession = Depends(get_db)
):
    """
    检查登录状态

    状态说明:
        - waiting: 等待扫码
        - scanned: 已扫码，等待确认
        - confirmed: 登录成功
        - expired: 会话过期
        - need_refresh: 二维码过期，需要刷新（返回新二维码）
        - need_verify: 需要验证码验证
    """
    if platform not in SUPPORTED_PLATFORMS:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")

    try:
        result = await AccountService.check_login_status(db, platform, session_key)

        print(f"[路由] 状态: {result.get('status')}", file=sys.stderr, flush=True)

        return ApiResponse(data=LoginStatusResponse(
            status=result.get("status", "expired"),
            username=result.get("username"),
            cookies=result.get("cookies"),
            qrcode_base64=result.get("qrcode_base64")  # 刷新后的二维码
        ))
    except Exception as e:
        import traceback
        print(f"[路由] 检查状态失败: {traceback.format_exc()}", file=sys.stderr, flush=True)
        return ApiResponse(data=LoginStatusResponse(
            status="expired",
            username=None,
            cookies=None,
            qrcode_base64=None
        ))


@router.post("/{platform}/login/refresh", response_model=ApiResponse)
async def refresh_qrcode(
    platform: str,
    session_key: str,
):
    """
    刷新二维码

    Args:
        session_key: 会话标识

    Returns:
        新的二维码 base64 图片
    """
    if platform not in SUPPORTED_PLATFORMS:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")

    from services.login_service import LoginService
    qrcode_base64 = await LoginService.refresh_qrcode(session_key)

    if not qrcode_base64:
        raise HTTPException(status_code=400, detail="刷新二维码失败，会话可能已过期")

    return ApiResponse(data={"qrcode_base64": qrcode_base64})


@router.post("/{platform}/login/cancel", response_model=ApiResponse)
async def cancel_login(
    platform: str,
    session_key: str,
):
    """
    取消登录（关闭浏览器）

    Args:
        session_key: 会话标识
    """
    if platform not in SUPPORTED_PLATFORMS:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")

    from services.login_service import LoginService
    await LoginService.cancel_login(session_key)

    return ApiResponse(message="已取消登录")


@router.post("/{platform}/logout", response_model=ApiResponse)
async def logout_account(
    platform: str,
    db: AsyncSession = Depends(get_db)
):
    """退出登录"""
    logger.debug(f"退出登录: platform={platform}")
    if platform not in SUPPORTED_PLATFORMS:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")

    # 查询账号
    result = await db.execute(
        select(Account).where(Account.platform == platform)
    )
    account = result.scalar_one_or_none()

    if account:
        # 清除登录信息
        account.cookies = None
        account.login_status = "logout"
        account.username = None
        account.user_id = None
        await db.commit()
        logger.info(f"账号已退出登录: platform={platform}")

    return ApiResponse(message="已退出登录")


@router.get("/{platform}/verify", response_model=ApiResponse)
async def verify_login(
    platform: str,
    db: AsyncSession = Depends(get_db)
):
    """
    验证账号登录状态是否有效
    返回: is_valid: bool, message: str
    """
    if platform not in SUPPORTED_PLATFORMS:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")

    # 查询账号
    result = await db.execute(
        select(Account).where(Account.platform == platform)
    )
    account = result.scalar_one_or_none()

    if not account:
        return ApiResponse(data={
            "is_valid": False,
            "message": "账号未登录"
        })

    if account.login_status != "login":
        return ApiResponse(data={
            "is_valid": False,
            "message": "账号未登录"
        })

    if not account.cookies:
        return ApiResponse(data={
            "is_valid": False,
            "message": "登录信息已失效"
        })

    # 检查是否过期
    if account.expire_time and account.expire_time < datetime.now():
        # 更新状态为过期
        account.login_status = "expired"
        await db.commit()
        return ApiResponse(data={
            "is_valid": False,
            "message": "登录已过期，请重新登录"
        })

    return ApiResponse(data={
        "is_valid": True,
        "message": "登录有效",
        "username": account.username
    })


@router.delete("/{platform}", response_model=ApiResponse)
async def delete_account(
    platform: str,
    db: AsyncSession = Depends(get_db)
):
    """删除账号"""
    if platform not in SUPPORTED_PLATFORMS:
        raise HTTPException(status_code=400, detail=f"不支持的平台: {platform}")

    result = await db.execute(
        select(Account).where(Account.platform == platform)
    )
    account = result.scalar_one_or_none()

    if account:
        await db.delete(account)
        await db.commit()

    return ApiResponse(message="删除成功")
