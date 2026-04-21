#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
批量操作 HTTP REST API 路由

提供对 PyQt6 控件的批量操作接口。
"""

import logging
from typing import Dict, Any, List

# Flask
try:
    from flask import Blueprint, request, jsonify
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False
    Blueprint = None

# 工具导入
from ..utils import handle_api_error, validate_required_fields

# 配置日志
logger = logging.getLogger(__name__)

# 创建蓝图
batch_bp = Blueprint('batch', __name__, url_prefix='/api/batch')


# ========== 辅助函数 ==========

def get_mcp_instance():
    """
    获取 MCP 实例

    Returns:
        MCP 实例对象

    Raises:
        RuntimeError: 如果 MCP 实例未初始化
    """
    from ..api_server import get_mcp_instance as get_instance
    mcp = get_instance()

    if mcp is None:
        raise RuntimeError("MCP 实例未初始化")

    return mcp


# ========== 批量操作路由 ==========

@batch_bp.route('/execute', methods=['POST'])
@handle_api_error(default_message="批量操作失败")
def batch_execute() -> Dict[str, Any]:
    """
    批量执行操作

    Request JSON:
        {
            "operations": [
                {"method": "click_button", "args": {"object_name": "btn1"}},
                {"method": "set_text", "args": {"object_name": "input1", "text": "hello"}},
                {"method": "get_text", "args": {"object_name": "input1"}}
            ],
            "stop_on_error": false  // 可选，是否遇错停止，默认 false
        }

    Returns:
        操作结果字典

    Example:
        POST /api/batch/execute
        {
            "operations": [
                {"method": "click_button", "args": {"object_name": "btn1"}},
                {"method": "set_text", "args": {"object_name": "input1", "text": "hello"}}
            ]
        }

        Response:
        {
            "success": true,
            "results": [
                {"success": true, "button": "btn1"},
                {"success": true, "widget": "input1", "text": "hello"}
            ],
            "failed_count": 0,
            "total_count": 2
        }
    """
    logger.info("Received batch execute request")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    # 验证必需字段
    operations = data.get('operations')
    if not operations:
        raise ValueError("operations 字段不能为空")

    if not isinstance(operations, list):
        raise ValueError("operations 必须是数组")

    stop_on_error = data.get('stop_on_error', False)

    logger.info(f"Batch execute: {len(operations)} operations, stop_on_error={stop_on_error}")

    mcp = get_mcp_instance()
    results: List[Dict[str, Any]] = []
    failed_count = 0

    for i, op in enumerate(operations):
        # 验证操作格式
        if not isinstance(op, dict):
            result = {
                "success": False,
                "error": f"Operation {i} 格式错误，应该是对象",
                "index": i
            }
            results.append(result)
            failed_count += 1

            if stop_on_error:
                break
            continue

        method = op.get('method')
        args = op.get('args', {})

        if not method:
            result = {
                "success": False,
                "error": f"Operation {i} 缺少 method 字段",
                "index": i
            }
            results.append(result)
            failed_count += 1

            if stop_on_error:
                break
            continue

        # 执行操作
        try:
            method_func = getattr(mcp, method, None)
            if method_func is None:
                result = {
                    "success": False,
                    "error": f"未知方法: {method}",
                    "method": method,
                    "index": i
                }
                results.append(result)
                failed_count += 1

                if stop_on_error:
                    break
                continue

            # 调用方法
            result = method_func(**args)
            result['index'] = i
            results.append(result)

            if not result.get('success'):
                failed_count += 1
                if stop_on_error:
                    logger.warning(f"Operation {i} failed, stopping batch execution")
                    break

        except TypeError as e:
            # 参数错误
            result = {
                "success": False,
                "error": f"参数错误: {str(e)}",
                "method": method,
                "index": i
            }
            results.append(result)
            failed_count += 1

            if stop_on_error:
                break

        except Exception as e:
            # 其他错误
            result = {
                "success": False,
                "error": str(e),
                "method": method,
                "index": i
            }
            results.append(result)
            failed_count += 1

            if stop_on_error:
                break

    response = {
        "success": failed_count == 0,
        "results": results,
        "failed_count": failed_count,
        "total_count": len(operations)
    }

    logger.info(f"Batch execute completed: {failed_count}/{len(operations)} failed")
    return jsonify(response)


@batch_bp.route('/validate', methods=['POST'])
@handle_api_error(default_message="验证批量操作失败")
def batch_validate() -> Dict[str, Any]:
    """
    验证批量操作（不执行，只检查有效性）

    Request JSON:
        {
            "operations": [
                {"method": "click_button", "args": {"object_name": "btn1"}},
                {"method": "set_text", "args": {"object_name": "input1", "text": "hello"}}
            ]
        }

    Returns:
        验证结果字典

    Example:
        POST /api/batch/validate
        {
            "operations": [
                {"method": "click_button", "args": {"object_name": "btn1"}}
            ]
        }

        Response:
        {
            "valid": true,
            "operations": [
                {"method": "click_button", "args": {"object_name": "btn1"}, "valid": true}
            ],
            "errors": []
        }
    """
    logger.info("Received batch validate request")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    operations = data.get('operations', [])

    if not operations:
        raise ValueError("operations 字段不能为空")

    if not isinstance(operations, list):
        raise ValueError("operations 必须是数组")

    mcp = get_mcp_instance()
    validated_ops = []
    errors = []

    for i, op in enumerate(operations):
        op_result = {
            "index": i,
            "method": op.get('method'),
            "args": op.get('args', {}),
            "valid": True,
            "error": None
        }

        # 检查方法是否存在
        method = op.get('method')
        if not method:
            op_result["valid"] = False
            op_result["error"] = "缺少 method 字段"
            errors.append(op_result)
            validated_ops.append(op_result)
            continue

        method_func = getattr(mcp, method, None)
        if method_func is None:
            op_result["valid"] = False
            op_result["error"] = f"未知方法: {method}"
            errors.append(op_result)
            validated_ops.append(op_result)
            continue

        # 检查参数
        import inspect
        try:
            sig = inspect.signature(method_func)
            required_params = [
                p.name for p in sig.parameters.values()
                if p.default == inspect.Parameter.empty
                and p.name != 'self'
            ]
            args = op.get('args', {})

            for param in required_params:
                if param not in args:
                    op_result["valid"] = False
                    op_result["error"] = f"缺少必需参数: {param}"
                    errors.append(op_result)
                    break
        except Exception as e:
            # 参数检查失败不阻断
            logger.warning(f"参数检查失败: {e}")

        validated_ops.append(op_result)

    response = {
        "valid": len(errors) == 0,
        "operations": validated_ops,
        "errors": errors,
        "total_count": len(operations),
        "valid_count": len(operations) - len(errors)
    }

    logger.info(f"Batch validate completed: {len(errors)}/{len(operations)} errors")
    return jsonify(response)


# ========== 路由设置函数 ==========

def setup_batch_routes(app):
    """
    设置批量操作路由到 Flask 应用

    Args:
        app: Flask 应用实例

    Usage:
        from flask import Flask
        from backend.api_server.routes.batch_routes import setup_batch_routes

        app = Flask(__name__)
        setup_batch_routes(app)
    """
    logger.info("Registering batch operation routes")

    if not FLASK_AVAILABLE:
        logger.error("Flask not installed, cannot register routes")
        return False

    try:
        app.register_blueprint(batch_bp)
        logger.info("Batch operation routes registered successfully")

        # 打印注册的路由
        for rule in app.url_map.iter_rules():
            if '/api/batch/' in rule.rule:
                logger.debug(f"  Route: {rule.methods} {rule.rule}")

        return True

    except Exception as e:
        logger.error(f"Failed to register batch operation routes: {e}")
        return False


# ========== 导出 ==========

__all__ = [
    "batch_bp",
    "setup_batch_routes"
]
