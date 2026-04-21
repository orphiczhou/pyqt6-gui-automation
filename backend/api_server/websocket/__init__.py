"""
WebSocket 模块初始化文件

导出 WebSocket 服务器的设置函数和事件处理器
"""

from .socket_server import setup_socketio
from .event_handlers import (
    setup_websocket_events,
    notify_widget_change,
    get_subscription_stats,
    clear_all_subscriptions,
    widget_subscriptions,
    session_subscriptions
)

__all__ = [
    # Socket 服务器设置
    'setup_socketio',

    # 事件处理
    'setup_websocket_events',

    # 推送函数
    'notify_widget_change',

    # 订阅管理（用于调试和监控）
    'get_subscription_stats',
    'clear_all_subscriptions',
    'widget_subscriptions',
    'session_subscriptions'
]
