"""
API 响应格式化工具

提供统一的响应格式，包含时间戳和标准字段。
"""

from datetime import datetime
from typing import Any, Optional
import logging

logger = logging.getLogger(__name__)


def success_response(
    data: Any = None,
    message: str = "操作成功",
    status_code: int = 200
) -> dict:
    """
    生成成功响应格式

    Args:
        data: 响应数据，可以是任意类型
        message: 成功消息
        status_code: HTTP 状态码（仅用于日志）

    Returns:
        标准格式的成功响应字典

    Example:
        >>> success_response({"id": 1}, "创建成功")
        {
            "success": True,
            "data": {"id": 1},
            "message": "创建成功",
            "timestamp": "2026-02-20T10:30:00.000000"
        }
    """
    logger.debug(f'🐞 DEBUG: [response_formatter] 生成成功响应 - message: {message}, status_code: {status_code}')

    response = {
        "success": True,
        "data": data,
        "message": message,
        "timestamp": datetime.now().isoformat()
    }

    logger.debug(f'🐞 DEBUG: [response_formatter] 响应生成完成: {response}')
    return response


def error_response(
    message: str,
    code: int = 500,
    hint: Optional[str] = None,
    error_type: Optional[str] = None
) -> dict:
    """
    生成错误响应格式

    Args:
        message: 错误消息
        code: 错误代码（HTTP 状态码）
        hint: 错误提示或建议（可选）
        error_type: 错误类型名称（可选）

    Returns:
        标准格式的错误响应字典

    Example:
        >>> error_response("用户不存在", 404, "检查用户ID")
        {
            "success": False,
            "error": {
                "code": 404,
                "message": "用户不存在",
                "hint": "检查用户ID",
                "type": "NotFoundError"
            },
            "timestamp": "2026-02-20T10:30:00.000000"
        }
    """
    logger.debug(f'🐞 DEBUG: [response_formatter] 生成错误响应 - message: {message}, code: {code}')

    error_info = {
        "code": code,
        "message": message
    }

    if hint:
        error_info["hint"] = hint

    if error_type:
        error_info["type"] = error_type

    response = {
        "success": False,
        "error": error_info,
        "timestamp": datetime.now().isoformat()
    }

    logger.debug(f'🐞 DEBUG: [response_formatter] 错误响应生成完成: {response}')
    return response


def paginated_response(
    items: list,
    total: int,
    page: int,
    page_size: int,
    message: str = "查询成功"
) -> dict:
    """
    生成分页响应格式

    Args:
        items: 当前页的数据列表
        total: 总记录数
        page: 当前页码（从1开始）
        page_size: 每页大小
        message: 成功消息

    Returns:
        包含分页信息的响应字典

    Example:
        >>> paginated_response([{"id": 1}], 10, 1, 5)
        {
            "success": True,
            "data": [{"id": 1}],
            "pagination": {
                "total": 10,
                "page": 1,
                "page_size": 5,
                "total_pages": 2,
                "has_next": True
            },
            "message": "查询成功",
            "timestamp": "2026-02-20T10:30:00.000000"
        }
    """
    logger.debug(f'🐞 DEBUG: [response_formatter] 生成分页响应 - page: {page}, page_size: {page_size}, total: {total}')

    total_pages = (total + page_size - 1) // page_size
    has_next = page < total_pages

    response = {
        "success": True,
        "data": items,
        "pagination": {
            "total": total,
            "page": page,
            "page_size": page_size,
            "total_pages": total_pages,
            "has_next": has_next
        },
        "message": message,
        "timestamp": datetime.now().isoformat()
    }

    logger.debug(f'🐞 DEBUG: [response_formatter] 分页响应生成完成')
    return response
