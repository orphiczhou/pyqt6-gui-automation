"""
WebSocket 服务器设置模块

提供 Flask-SocketIO 服务器的初始化和配置
"""

from flask import Flask
from flask_socketio import SocketIO
import logging

# 配置日志
logger = logging.getLogger(__name__)


def setup_socketio(app: Flask, mcp):
    """
    设置并返回 SocketIO 实例

    Args:
        app: Flask 应用实例
        mcp: MCP 服务器实例（用于后续事件处理）

    Returns:
        SocketIO: 配置好的 SocketIO 实例
    """
    logger.info("🐞 DEBUG: [Socket Server] - 初始化 SocketIO 服务器")

    try:
        # 创建 SocketIO 实例
        socketio = SocketIO(
            app,
            cors_allowed_origins="*",  # 允许跨域（生产环境应限制）
            async_mode='threading',     # 使用线程模式
            logger=True,                # 启用日志
            engineio_logger=True         # 启用底层引擎日志
        )

        logger.info(f"✓ SocketIO 服务器初始化成功")
        logger.info(f"🐞 DEBUG: [Socket Server] - SocketIO 实例: {socketio}")
        logger.info(f"🐞 DEBUG: [Socket Server] - Flask 应用: {app}")

        return socketio

    except Exception as e:
        logger.error(f"✗ SocketIO 服务器初始化失败: {e}")
        logger.error(f"🐞 DEBUG: [Socket Server] - 错误详情: {type(e).__name__}", exc_info=True)
        raise
