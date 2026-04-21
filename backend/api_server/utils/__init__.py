"""
API Server 工具模块

导出响应格式化和错误处理工具。

Usage:
    from backend.api_server.utils import (
        success_response,
        error_response,
        paginated_response,
        handle_api_error,
        validate_required_fields
    )

    @handle_api_error()
    async def my_api_function(data: dict):
        # 验证必需字段
        error = validate_required_fields(data, ["id", "name"])
        if error:
            return error

        # 业务逻辑
        result = process_data(data)
        return success_response(result, "处理成功")
"""

from .response_formatter import (
    success_response,
    error_response,
    paginated_response
)

from .error_handler import (
    handle_api_error,
    validate_required_fields
)

__all__ = [
    # Response formatters
    "success_response",
    "error_response",
    "paginated_response",
    # Error handlers
    "handle_api_error",
    "validate_required_fields"
]
