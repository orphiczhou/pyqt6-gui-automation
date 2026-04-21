"""
WebSocket 事件处理模块

处理 WebSocket 连接、订阅、取消订阅等事件
"""

from flask_socketio import SocketIO
from typing import Dict, Set, Any
import logging
from flask import request

# 配置日志
logger = logging.getLogger(__name__)

# 订阅管理字典: {widget_name: set_of_session_ids}
widget_subscriptions: Dict[str, Set[str]] = {}

# 会话管理字典: {session_id: set_of_widget_names}
session_subscriptions: Dict[str, Set[str]] = {}


def setup_websocket_events(socketio: SocketIO, mcp):
    """
    设置所有 WebSocket 事件处理器

    Args:
        socketio: SocketIO 实例
        mcp: MCP 服务器实例（用于后续扩展功能）
    """

    @socketio.on('connect')
    def handle_connect():
        """处理客户端连接事件"""
        session_id = request.sid
        logger.info(f"✓ 客户端已连接 - Session ID: {session_id}")
        logger.info(f"🐞 DEBUG: [WebSocket] - 连接事件，Session ID: {session_id}")

        # 初始化会话的订阅集合
        session_subscriptions[session_id] = set()

        # 发送连接成功响应
        socketio.emit('connection_established', {
            'status': 'connected',
            'session_id': session_id
        }, to=session_id)

    @socketio.on('disconnect')
    def handle_disconnect():
        """处理客户端断开连接事件"""
        session_id = request.sid
        logger.info(f"✓ 客户端已断开 - Session ID: {session_id}")
        logger.info(f"🐞 DEBUG: [WebSocket] - 断开事件，Session ID: {session_id}")

        # 清理该会话的所有订阅
        if session_id in session_subscriptions:
            widgets_to_unsubscribe = session_subscriptions[session_id].copy()

            for widget_name in widgets_to_unsubscribe:
                unsubscribe_widget_internal(session_id, widget_name)

            # 删除会话记录
            del session_subscriptions[session_id]

        logger.info(f"🐞 DEBUG: [WebSocket] - 清理会话订阅完成: {session_id}")

    @socketio.on('widget_state_request')
    def handle_widget_state_request(widget_name):
        """
        处理客户端请求当前状态
        """
        session_id = request.sid
        logger.info(f"🐞 DEBUG: [WebSocket] - 请求状态 - Widget: {widget_name}, Session: {session_id}")

        try:
            # TODO: 这里可以集成 MCP 服务器获取实际状态
            # 暂时返回空状态
            current_state = {
                'widget_name': widget_name,
                'state': None,
                'status': 'no_state'
            }

            socketio.emit('widget_state_response', current_state, to=session_id)

        except Exception as e:
            logger.error(f"✗ 获取状态失败 - Widget: {widget_name}, Error: {e}")
            logger.error(f"🐞 DEBUG: [WebSocket] - 状态请求错误详情", exc_info=True)

    @socketio.on('subscribe_widget')
    def handle_subscribe_widget(data):
        """
        处理订阅控件事件

        Args:
            data: 包含 widget_name 的字典
        """
        session_id = request.sid
        widget_name = data.get('widget_name') if isinstance(data, dict) else data

        logger.info(f"✓ 订阅控件 - Widget: {widget_name}, Session: {session_id}")
        logger.info(f"🐞 DEBUG: [WebSocket] - 订阅请求 - Widget: {widget_name}, Session: {session_id}, Data: {data}")

        try:
            # 执行订阅
            result = subscribe_widget_internal(session_id, widget_name)

            # 发送订阅成功响应
            socketio.emit('subscription_confirmed', {
                'widget_name': widget_name,
                'session_id': session_id,
                'status': 'subscribed',
                'success': result
            }, to=session_id)

            logger.info(f"✓ 订阅成功 - Widget: {widget_name}, Session: {session_id}")

        except Exception as e:
            logger.error(f"✗ 订阅失败 - Widget: {widget_name}, Session: {session_id}, Error: {e}")
            logger.error(f"🐞 DEBUG: [WebSocket] - 订阅错误详情", exc_info=True)

            socketio.emit('subscription_error', {
                'widget_name': widget_name,
                'error': str(e)
            }, to=session_id)

    @socketio.on('unsubscribe_widget')
    def handle_unsubscribe_widget(data):
        """
        处理取消订阅控件事件

        Args:
            data: 包含 widget_name 的字典
        """
        result = False

        try:
            session_id = request.sid
            widget_name = data.get('widget_name') if isinstance(data, dict) else data

            logger.info(f"✓ 取消订阅控件 - Widget: {widget_name}, Session: {session_id}")
            logger.info(f"🐞 DEBUG: [WebSocket] - 取消订阅请求 - Widget: {widget_name}, Session: {session_id}, Data: {data}")

            # 执行取消订阅
            result = unsubscribe_widget_internal(session_id, widget_name)

            # 发送取消订阅响应
            socketio.emit('unsubscription_confirmed', {
                'widget_name': widget_name,
                'session_id': session_id,
                'status': 'unsubscribed',
                'success': result
            }, to=session_id)

            logger.info(f"✓ 取消订阅成功 - Widget: {widget_name}, Session: {session_id}")

        except Exception as e:
            session_id = request.sid
            widget_name = data.get('widget_name') if isinstance(data, dict) else data
            logger.error(f"✗ 取消订阅失败 - Widget: {widget_name}, Session: {session_id}, Error: {e}")
            logger.error(f"🐞 DEBUG: [WebSocket] - 取消订阅错误详情", exc_info=True)

            socketio.emit('unsubscription_error', {
                'widget_name': widget_name,
                'error': str(e)
            }, to=session_id)

    logger.info("✓ WebSocket 事件处理器设置完成")


def subscribe_widget_internal(session_id: str, widget_name: str) -> bool:
    """
    内部函数：执行订阅逻辑

    Args:
        session_id: 会话 ID
        widget_name: 控件名称

    Returns:
        bool: 订阅是否成功
    """
    try:
        # 确保控件订阅集合存在
        if widget_name not in widget_subscriptions:
            widget_subscriptions[widget_name] = set()

        # 添加会话到控件订阅者
        widget_subscriptions[widget_name].add(session_id)

        # 确保会话订阅集合存在
        if session_id not in session_subscriptions:
            session_subscriptions[session_id] = set()

        # 添加控件到会话订阅
        session_subscriptions[session_id].add(widget_name)

        logger.info(f"🐞 DEBUG: [WebSocket] - 订阅完成 - Widget: {widget_name} 现在有 {len(widget_subscriptions[widget_name])} 个订阅者")
        logger.info(f"🐞 DEBUG: [WebSocket] - 订阅完成 - Session: {session_id} 现在订阅了 {len(session_subscriptions[session_id])} 个控件")

        return True

    except Exception as e:
        logger.error(f"🐞 DEBUG: [WebSocket] - 内部订阅失败: {e}", exc_info=True)
        return False


def unsubscribe_widget_internal(session_id: str, widget_name: str) -> bool:
    """
    内部函数：执行取消订阅逻辑

    Args:
        session_id: 会话 ID
        widget_name: 控件名称

    Returns:
        bool: 取消订阅是否成功
    """
    try:
        # 从控件订阅者中移除会话
        if widget_name in widget_subscriptions:
            widget_subscriptions[widget_name].discard(session_id)

            # 如果没有订阅者了，删除该控件记录
            if not widget_subscriptions[widget_name]:
                del widget_subscriptions[widget_name]

        # 从会话订阅中移除控件
        if session_id in session_subscriptions:
            session_subscriptions[session_id].discard(widget_name)

            # 如果会话没有订阅了，删除该会话记录
            if not session_subscriptions[session_id]:
                del session_subscriptions[session_id]

        logger.info(f"🐞 DEBUG: [WebSocket] - 取消订阅完成 - Widget: {widget_name}")
        logger.info(f"🐞 DEBUG: [WebSocket] - 当前订阅统计 - 控件数: {len(widget_subscriptions)}, 会话数: {len(session_subscriptions)}")

        return True

    except Exception as e:
        logger.error(f"🐞 DEBUG: [WebSocket] - 内部取消订阅失败: {e}", exc_info=True)
        return False


def notify_widget_change(widget_name: str, state: Any, socketio: SocketIO):
    """
    推送控件状态变化通知

    Args:
        widget_name: 控件名称
        state: 新的状态数据（可以是任意 JSON 可序列化的对象）
        socketio: SocketIO 实例
    """
    logger.info(f"🐞 DEBUG: [WebSocket] - 推送状态变更 - Widget: {widget_name}, State: {state}")

    try:
        # 检查是否有订阅者
        if widget_name not in widget_subscriptions or not widget_subscriptions[widget_name]:
            logger.warning(f"⚠ 控件 {widget_name} 没有订阅者，跳过推送")
            logger.warning(f"🐞 DEBUG: [WebSocket] - 无订阅者 - Widget: {widget_name}")
            return

        # 获取订阅者的会话 ID 列表
        subscribers = list(widget_subscriptions[widget_name])

        # 构建通知数据
        notification_data = {
            'widget_name': widget_name,
            'state': state,
            'timestamp': __import__('time').time()
        }

        # 推送给所有订阅者
        socketio.emit('widget_changed', notification_data, to=subscribers)

        logger.info(f"✓ 状态变更已推送 - Widget: {widget_name}, 订阅者数: {len(subscribers)}")
        logger.info(f"🐞 DEBUG: [WebSocket] - 推送完成 - Widget: {widget_name}, Subscribers: {subscribers}")

    except Exception as e:
        logger.error(f"✗ 状态变更推送失败 - Widget: {widget_name}, Error: {e}")
        logger.error(f"🐞 DEBUG: [WebSocket] - 推送错误详情", exc_info=True)


def get_subscription_stats() -> dict:
    """
    获取当前订阅统计信息

    Returns:
        dict: 包含订阅统计的字典
    """
    try:
        stats = {
            'total_widgets': len(widget_subscriptions),
            'total_sessions': len(session_subscriptions),
            'widget_subscriptions': {
                widget: len(subscribers)
                for widget, subscribers in widget_subscriptions.items()
            },
            'session_subscriptions': {
                session: len(widgets)
                for session, widgets in session_subscriptions.items()
            }
        }

        logger.info(f"🐞 DEBUG: [WebSocket] - 获取订阅统计: {stats}")
        return stats

    except Exception as e:
        logger.error(f"🐞 DEBUG: [WebSocket] - 获取统计失败: {e}", exc_info=True)
        return {
            'error': str(e)
        }


def clear_all_subscriptions():
    """
    清除所有订阅（用于测试或重置）
    """
    global widget_subscriptions, session_subscriptions

    logger.info("🐞 DEBUG: [WebSocket] - 清除所有订阅")

    old_widget_count = len(widget_subscriptions)
    old_session_count = len(session_subscriptions)

    widget_subscriptions.clear()
    session_subscriptions.clear()

    logger.info(f"✓ 已清除所有订阅 - 清理前: 控件 {old_widget_count}, 会话 {old_session_count}")
    logger.info(f"🐞 DEBUG: [WebSocket] - 清除完成")
