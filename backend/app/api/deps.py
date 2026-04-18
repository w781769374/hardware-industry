# -*- coding: utf-8 -*-
"""
API 依赖注入模块

提供路由处理函数依赖的可注入对象
"""
from typing import AsyncGenerator, Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.database import AsyncSessionLocal
from sqlalchemy.ext.asyncio import AsyncSession

# 安全方案
security = HTTPBearer(auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    获取数据库会话依赖

    Yields:
        AsyncSession: 异步数据库会话
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> dict:
    """
    获取当前用户依赖

    预留的用户认证依赖，暂时返回模拟用户
    后续可接入 JWT 认证

    Args:
        credentials: HTTP 认证凭据

    Returns:
        dict: 用户信息

    Raises:
        HTTPException: 认证失败时抛出 401 错误
    """
    # TODO: 实现 JWT 认证
    # 暂时返回模拟用户
    return {
        "id": 1,
        "username": "admin",
        "is_active": True
    }

    # 实际 JWT 实现示例:
    # if not credentials:
    #     raise HTTPException(
    #         status_code=status.HTTP_401_UNAUTHORIZED,
    #         detail="未提供认证凭据",
    #         headers={"WWW-Authenticate": "Bearer"},
    #     )
    # token = credentials.credentials
    # try:
    #     payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    #     user_id: int = payload.get("sub")
    #     if user_id is None:
    #         raise HTTPException(status_code=401, detail="无效令牌")
    #     return {"id": user_id}
    # except JWTError:
    #     raise HTTPException(status_code=401, detail="无效令牌")


def get_current_active_user(
    current_user: dict = Depends(get_current_user)
) -> dict:
    """
    获取当前活跃用户依赖

    确保用户处于活跃状态

    Args:
        current_user: 当前用户信息

    Returns:
        dict: 用户信息

    Raises:
        HTTPException: 用户未激活时抛出 400 错误
    """
    if not current_user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户未激活"
        )
    return current_user


class CommonQueryParams:
    """
    通用查询参数类

    可用于分页列表查询
    """
    def __init__(
        self,
        page: int = 1,
        page_size: int = 20,
        keyword: Optional[str] = None,
        sort_by: Optional[str] = None,
        sort_order: str = "desc"
    ):
        self.page = page
        self.page_size = min(page_size, 100)  # 限制最大页大小
        self.keyword = keyword
        self.sort_by = sort_by
        self.sort_order = sort_order


def get_common_query_params(
    page: int = 1,
    page_size: int = 20,
    keyword: Optional[str] = None,
    sort_by: Optional[str] = None,
    sort_order: str = "desc"
) -> CommonQueryParams:
    """
    获取通用查询参数依赖

    Args:
        page: 页码
        page_size: 每页大小
        keyword: 搜索关键词
        sort_by: 排序字段
        sort_order: 排序方向 (asc/desc)

    Returns:
        CommonQueryParams: 查询参数对象
    """
    return CommonQueryParams(
        page=page,
        page_size=page_size,
        keyword=keyword,
        sort_by=sort_by,
        sort_order=sort_order
    )
