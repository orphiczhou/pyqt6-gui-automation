"""
API 错误处理装饰器

捕获异常并返回格式化的错误响应。
"""

from functools import wraps
from typing import Callable, Any, Dict, Optional
import logging
import traceback

from .response_formatter import error_response

logger = logging.getLogger(__name__)


def handle_api_error(
    default_message: str = "操作失败",
    log_error: bool = True,
    reraise: bool = False
) -> Callable:
    """
    API 错误处理装饰器

    捕获常见异常并返回格式化的错误响应。

    Args:
        default_message: 默认错误消息
        log_error: 是否记录错误日志
        reraise: 是否重新抛出异常（用于装饰器链）

    Returns:
        装饰器函数

    Exception Mapping:
        ValueError → 400 Bad Request
        KeyError → 400 Bad Request
        FileNotFoundError → 404 Not Found
        PermissionError → 403 Forbidden
        Exception → 500 Internal Server Error

    Example:
        @handle_api_error()
        async def get_user(user_id: str):
            if not user_id:
                raise ValueError("用户ID不能为空")
            return {"id": user_id}

        # 调用 get_user("") 返回:
        # {
        #     "success": False,
        #     "error": {
        #         "code": 400,
        #         "message": "用户ID不能为空",
        #         "type": "ValueError"
        #     },
        #     "timestamp": "2026-02-20T10:30:00.000000"
        # }
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Dict[str, Any]:
            logger.debug(f'🐞 DEBUG: [error_handler] 进入异步函数: {func.__name__}')

            try:
                logger.debug(f'🐞 DEBUG: [error_handler] 函数参数 - args: {len(args)}, kwargs: {list(kwargs.keys())}')
                result = await func(*args, **kwargs)
                logger.debug(f'🐞 DEBUG: [error_handler] 函数执行成功: {func.__name__}')
                return result

            except ValueError as e:
                return _handle_value_error(e, func.__name__, log_error, reraise)

            except KeyError as e:
                return _handle_key_error(e, func.__name__, log_error, reraise)

            except FileNotFoundError as e:
                return _handle_not_found_error(e, func.__name__, log_error, reraise)

            except PermissionError as e:
                return _handle_permission_error(e, func.__name__, log_error, reraise)

            except Exception as e:
                return _handle_generic_error(e, func.__name__, default_message, log_error, reraise)

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Dict[str, Any]:
            logger.debug(f'🐞 DEBUG: [error_handler] 进入同步函数: {func.__name__}')

            try:
                logger.debug(f'🐞 DEBUG: [error_handler] 函数参数 - args: {len(args)}, kwargs: {list(kwargs.keys())}')
                result = func(*args, **kwargs)
                logger.debug(f'🐞 DEBUG: [error_handler] 函数执行成功: {func.__name__}')
                return result

            except ValueError as e:
                return _handle_value_error(e, func.__name__, log_error, reraise)

            except KeyError as e:
                return _handle_key_error(e, func.__name__, log_error, reraise)

            except FileNotFoundError as e:
                return _handle_not_found_error(e, func.__name__, log_error, reraise)

            except PermissionError as e:
                return _handle_permission_error(e, func.__name__, log_error, reraise)

            except Exception as e:
                return _handle_generic_error(e, func.__name__, default_message, log_error, reraise)

        # 检测函数类型，返回对应的包装器
        import inspect
        if inspect.iscoroutinefunction(func):
            return async_wrapper
        else:
            return sync_wrapper

    return decorator


def _handle_value_error(error: ValueError, func_name: str, log_error: bool, reraise: bool) -> Dict[str, Any]:
    """处理 ValueError (400 Bad Request)"""
    error_msg = str(error) or "无效的请求参数"

    if log_error:
        logger.error(f'🐞 DEBUG: [error_handler] ValueError in {func_name}: {error_msg}')
        logger.debug(f'🐞 DEBUG: [error_handler] 堆栈跟踪:\n{traceback.format_exc()}')

    response = error_response(
        message=error_msg,
        code=400,
        hint="检查请求参数是否正确",
        error_type="ValueError"
    )

    if reraise:
        raise

    return response


def _handle_key_error(error: KeyError, func_name: str, log_error: bool, reraise: bool) -> Dict[str, Any]:
    """处理 KeyError (400 Bad Request)"""
    error_msg = f"缺少必需的字段: {str(error)}"

    if log_error:
        logger.error(f'🐞 DEBUG: [error_handler] KeyError in {func_name}: {error_msg}')
        logger.debug(f'🐞 DEBUG: [error_handler] 堆栈跟踪:\n{traceback.format_exc()}')

    response = error_response(
        message=error_msg,
        code=400,
        hint="确保所有必需字段都已提供",
        error_type="KeyError"
    )

    if reraise:
        raise

    return response


def _handle_not_found_error(error: FileNotFoundError, func_name: str, log_error: bool, reraise: bool) -> Dict[str, Any]:
    """处理 FileNotFoundError (404 Not Found)"""
    error_msg = f"文件或资源不存在: {str(error)}"

    if log_error:
        logger.error(f'🐞 DEBUG: [error_handler] FileNotFoundError in {func_name}: {error_msg}')
        logger.debug(f'🐞 DEBUG: [error_handler] 堆栈跟踪:\n{traceback.format_exc()}')

    response = error_response(
        message=error_msg,
        code=404,
        hint="确认资源路径正确",
        error_type="FileNotFoundError"
    )

    if reraise:
        raise

    return response


def _handle_permission_error(error: PermissionError, func_name: str, log_error: bool, reraise: bool) -> Dict[str, Any]:
    """处理 PermissionError (403 Forbidden)"""
    error_msg = "权限不足，无法执行此操作"

    if log_error:
        logger.error(f'🐞 DEBUG: [error_handler] PermissionError in {func_name}: {error_msg}')
        logger.debug(f'🐞 DEBUG: [error_handler] 堆栈跟踪:\n{traceback.format_exc()}')

    response = error_response(
        message=error_msg,
        code=403,
        hint="检查权限设置或联系管理员",
        error_type="PermissionError"
    )

    if reraise:
        raise

    return response


def _handle_generic_error(
    error: Exception,
    func_name: str,
    default_message: str,
    log_error: bool,
    reraise: bool
) -> Dict[str, Any]:
    """处理通用异常 (500 Internal Server Error)"""
    error_msg = str(error) or default_message

    if log_error:
        logger.error(f'🐞 DEBUG: [error_handler] {type(error).__name__} in {func_name}: {error_msg}')
        logger.debug(f'🐞 DEBUG: [error_handler] 堆栈跟踪:\n{traceback.format_exc()}')

    response = error_response(
        message=error_msg,
        code=500,
        hint="服务器内部错误，请稍后重试",
        error_type=type(error).__name__
    )

    if reraise:
        raise

    return response


def validate_required_fields(data: dict, required_fields: list) -> Optional[Dict[str, Any]]:
    """
    验证请求中是否包含必需字段

    Args:
        data: 请求数据字典
        required_fields: 必需字段列表

    Returns:
        如果验证失败，返回错误响应；如果验证通过，返回 None

    Example:
        data = {"name": "test"}
        error = validate_required_fields(data, ["name", "age"])
        if error:
            return error
    """
    logger.debug(f'🐞 DEBUG: [error_handler] 验证必需字段: {required_fields}')

    missing_fields = [field for field in required_fields if field not in data]

    if missing_fields:
        logger.warning(f'🐞 DEBUG: [error_handler] 缺少必需字段: {missing_fields}')
        return error_response(
            message=f"缺少必需字段: {', '.join(missing_fields)}",
            code=400,
            hint=f"请提供以下字段: {', '.join(missing_fields)}",
            error_type="ValidationError"
        )

    logger.debug(f'🐞 DEBUG: [error_handler] 字段验证通过')
    return None
