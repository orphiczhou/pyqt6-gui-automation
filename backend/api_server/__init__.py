"""
Backend API Server 模块
提供 Flask RESTful API 和 WebSocket 支持
"""

from .api_server import (
    APIServer,
    FlaskThread,
    get_mcp_instance,
    set_mcp_instance,
    _mcp_instance,
)

__all__ = [
    'APIServer',
    'FlaskThread',
    'get_mcp_instance',
    'set_mcp_instance',
    '_mcp_instance',
]
