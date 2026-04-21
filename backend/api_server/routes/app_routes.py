#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用信息 HTTP REST API 路由

提供对 PyQt6 应用信息的 RESTful API 访接口。
"""

import logging
from typing import Dict, Any
from datetime import datetime

# Flask
try:
    from flask import Blueprint, request, jsonify
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False
    Blueprint = None

# 工具导入
from ..utils import handle_api_error
from ...mcp_integration import MCPIntegration

# 配置日志
logger = logging.getLogger(__name__)

# 创建蓝图
app_bp = Blueprint('app', __name__, url_prefix='/api/app')


# ========== 辅助函数 ==========

def get_mcp_instance() -> MCPIntegration:
    """
    获取 MCP 实例

    Returns:
        MCP 实例对象

    Raises:
        RuntimeError: 如果 MCP 实例未初始化
    """
    # 从 api_server 模块导入 get_mcp_instance
    from ..api_server import get_mcp_instance as get_instance
    mcp = get_instance()

    if mcp is None:
        raise RuntimeError("MCP 实例未初始化")

    return mcp


# ========== 应用信息路由 ==========

@app_bp.route('/info', methods=['GET'])
@handle_api_error(default_message="获取应用信息失败")
def get_app_info() -> Dict[str, Any]:
    """
    获取应用信息

    Returns:
        应用信息字典

    Example:
        GET /api/app/info

        Response:
        {
            "success": true,
            "app": {
                "name": "MyApplication",
                "version": "1.0.0",
                "python_version": "3.11.0",
                "pyqt_version": "6.4.0"
            }
        }
    """
    logger.debug("🐞 DEBUG: [app_routes] 接收到获取应用信息请求")

    try:
        import sys
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtCore import PYQT_VERSION_STR
        from PyQt6.QtCore import QT_VERSION_STR as QT_CORE_VERSION_STR

        # 获取 Qt 应用实例
        qt_app = QApplication.instance()
        if qt_app is None:
            raise RuntimeError("Qt 应用未初始化")

        app_info = {
            "success": True,
            "app": {
                "application_name": qt_app.applicationName(),
                "application_display_name": qt_app.applicationDisplayName(),
                "organization_name": qt_app.organizationName(),
                "organization_domain": qt_app.organizationDomain(),
                "python_version": sys.version,
                "pyqt_version": PYQT_VERSION_STR,
                "qt_version": QT_CORE_VERSION_STR,
                "platform": sys.platform
            }
        }

        logger.debug(f"🐞 DEBUG: [app_routes] 获取应用信息成功: {app_info['app']['application_name']}")
        return jsonify(app_info)

    except ImportError as e:
        logger.error(f"🐞 DEBUG: [app_routes] 获取应用信息失败: {e}")
        raise RuntimeError(f"无法获取应用信息: {e}")


@app_bp.route('/health', methods=['GET'])
@handle_api_error(default_message="健康检查失败")
def health_check() -> Dict[str, Any]:
    """
    健康检查端点

    Returns:
        健康状态字典

    Example:
        GET /api/app/health

        Response:
        {
            "success": true,
            "status": "healthy",
            "timestamp": "2026-02-20T10:30:00.000000"
        }
    """
    logger.debug("🐞 DEBUG: [app_routes] 接收到健康检查请求")

    health_info = {
        "success": True,
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "mcp_instance": True
    }

    # 检查 MCP 实例是否可用
    try:
        mcp = get_mcp_instance()
        health_info["mcp_instance"] = (mcp is not None)
        health_info["main_window"] = getattr(mcp, 'main_window', None) is not None
    except Exception as e:
        logger.warning(f"🐞 DEBUG: [app_routes] MCP 实例检查失败: {e}")
        health_info["mcp_instance"] = False

    logger.debug(f"🐞 DEBUG: [app_routes] 健康检查完成: {health_info['status']}")
    return jsonify(health_info)


@app_bp.route('/screenshot', methods=['GET'])
@handle_api_error(default_message="全局截图失败")
def screenshot_app() -> Dict[str, Any]:
    """
    获取应用全局截图

    Query Parameters:
        save_path: (可选) 保存路径

    Returns:
        截图结果字典

    Example:
        GET /api/app/screenshot

        Response:
        {
            "success": true,
            "width": 1920,
            "height": 1080,
            "base64": "iVBORw0KGgoAAAANS...",
            "path": "/path/to/screenshot.png"
        }
    """
    logger.debug("🐞 DEBUG: [app_routes] 接收到全局截图请求")

    mcp = get_mcp_instance()

    # 获取保存路径（可选）
    save_path = request.args.get('save_path', None)

    # 获取主窗口并截图（直接使用 main_window 对象，不通过 objectName 查找）
    try:
        main_window = mcp.main_window
        if main_window is None:
            raise RuntimeError("主窗口未初始化")

        # 直接使用 main_window 对象截图
        from PyQt6.QtCore import QByteArray, QBuffer
        from base64 import b64encode
        from datetime import datetime

        pixmap = main_window.grab()

        # 确定保存路径
        final_save_path = save_path
        if not final_save_path:
            from pathlib import Path
            artifacts_dir = Path(__file__).parent.parent.parent / "test_artifacts" / "screenshots"
            artifacts_dir.mkdir(parents=True, exist_ok=True)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]
            final_save_path = str(artifacts_dir / f"main_window_{timestamp}.png")

        # 保存到文件
        pixmap.save(final_save_path)
        logger.debug(f"🐞 DEBUG: [app_routes] 全局截图保存到: {final_save_path}")

        # 转换为 Base64
        byte_array = QByteArray()
        buffer = QBuffer(byte_array)
        buffer.open(QBuffer.OpenModeFlag.WriteOnly)
        pixmap.save(buffer, 'PNG')
        buffer.close()

        base64_data = b64encode(byte_array.data()).decode('utf-8')

        result = {
            "success": True,
            "widget": "main_window",
            "width": pixmap.width(),
            "height": pixmap.height(),
            "base64": base64_data,
            "path": final_save_path
        }

        logger.debug(f"🐞 DEBUG: [app_routes] 全局截图完成: {result.get('success', False)}")
        return jsonify(result)

    except Exception as e:
        logger.error(f"🐞 DEBUG: [app_routes] 全局截图失败: {e}")
        raise RuntimeError(f"全局截图失败: {e}")


# ========== 路由设置函数 ==========

def setup_app_routes(app):
    """
    设置应用信息路由到 Flask 应用

    Args:
        app: Flask 应用实例

    Usage:
        from flask import Flask
        from backend.api_server.routes.app_routes import setup_app_routes

        app = Flask(__name__)
        setup_app_routes(app)
    """
    logger.info("🐞 DEBUG: [app_routes] 注册应用信息路由")

    if not FLASK_AVAILABLE:
        logger.error("Flask 未安装，无法注册路由")
        return False

    try:
        app.register_blueprint(app_bp)
        logger.info("✅ 应用信息路由注册成功")

        # 打印注册的路由
        for rule in app.url_map.iter_rules():
            if '/api/app/' in rule.rule:
                logger.debug(f"  路由: {rule.methods} {rule.rule}")

        return True

    except Exception as e:
        logger.error(f"❌ 应用信息路由注册失败: {e}")
        return False


# ========== 导出 ==========

__all__ = [
    "app_bp",
    "setup_app_routes"
]
