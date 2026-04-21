#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
控件事件监听器

监听 PyQt6 控件属性变化，通过 WebSocket 实时推送变化事件
"""

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtWidgets import QWidget
from typing import Dict, Set, Any, Optional, Callable
import logging

logger = logging.getLogger(__name__)


class WidgetEventWatcher(QObject):
    """
    控件事件监听器

    功能：
    - 监听控件属性变化（text, checked, value 等）
    - 通过回调函数推送变化事件

    信号：
        widget_changed: 控件属性变化信号
        widget_clicked: 控件被点击信号
    """

    widget_changed = pyqtSignal(str, str, object)  # (object_name, property, new_value)
    widget_clicked = pyqtSignal(str)  # (object_name)
    widget_focused = pyqtSignal(str, bool)  # (object_name, has_focus)

    # 默认监听属性
    DEFAULT_PROPERTIES = {
        'text': 'text',
        'checked': 'checkState',
        'value': 'value',
        'currentIndex': 'currentIndex',
        'currentText': 'currentText',
    }

    def __init__(self, main_window: QWidget, socketio_callback: Optional[Callable] = None):
        """
        初始化事件监听器

        Args:
            main_window: PyQt6 主窗口
            socketio_callback: SocketIO 推送回调函数 (widget_name, state)
        """
        super().__init__()
        self.main_window = main_window
        self.socketio_callback = socketio_callback

        # 订阅管理: {object_name: {properties}}
        self._watched_widgets: Dict[str, Set[str]] = {}

        # 属性缓存: {object_name: {property: value}}
        self._property_cache: Dict[str, Dict[str, Any]] = {}

        # 定时器用于轮询检查
        self._monitor_timer: Optional[QTimer] = None
        self._interval_ms = 200  # 默认 200ms 检查一次

        logger.info("WidgetEventWatcher initialized")

    def subscribe(self, object_name: str, properties: list[str] = None):
        """
        订阅控件变化事件

        Args:
            object_name: 控件名称
            properties: 要监听的属性列表，None 表示监听所有默认属性
        """
        if properties is None:
            properties = list(self.DEFAULT_PROPERTIES.keys())

        self._watched_widgets[object_name] = set(properties)
        self._init_property_cache(object_name)

        logger.info(f"Subscribed to widget: {object_name} with properties: {properties}")

    def unsubscribe(self, object_name: str):
        """取消订阅"""
        self._watched_widgets.pop(object_name, None)
        self._property_cache.pop(object_name, None)
        logger.info(f"Unsubscribed from widget: {object_name}")

    def start_monitoring(self, interval_ms: int = None):
        """
        开始监控（定时轮询）

        Args:
            interval_ms: 轮询间隔（毫秒），None 表示使用默认值
        """
        if interval_ms:
            self._interval_ms = interval_ms

        if self._monitor_timer is None:
            self._monitor_timer = QTimer()
            self._monitor_timer.timeout.connect(self._check_changes)

        self._monitor_timer.start(self._interval_ms)
        logger.info(f"Started monitoring widgets (interval: {self._interval_ms}ms)")

    def stop_monitoring(self):
        """停止监控"""
        if self._monitor_timer:
            self._monitor_timer.stop()
            logger.info("Stopped monitoring widgets")

    def _init_property_cache(self, object_name: str):
        """初始化属性缓存"""
        widget = self._find_widget(object_name)
        if not widget:
            logger.warning(f"Widget not found: {object_name}")
            return

        cache = {}
        properties = self._watched_widgets.get(object_name, set())

        for prop in properties:
            cache[prop] = self._get_property_value(widget, prop)

        self._property_cache[object_name] = cache

    def _find_widget(self, object_name: str) -> Optional[QWidget]:
        """查找控件"""
        if self.main_window.objectName() == object_name:
            return self.main_window

        return self.main_window.findChild(QWidget, object_name)

    def _get_property_value(self, widget: QWidget, property_name: str) -> Any:
        """获取控件属性值"""
        try:
            # 根据属性名获取对应的 Qt 属性
            if property_name == 'text':
                # QLineEdit, QTextEdit, QLabel, QPushButton
                if hasattr(widget, 'text'):
                    return widget.text()
                elif hasattr(widget, 'toPlainText'):
                    return widget.toPlainText()
                elif hasattr(widget, 'displayText'):
                    return widget.displayText()
            elif property_name == 'checked':
                # QCheckBox, QRadioButton
                if hasattr(widget, 'isChecked'):
                    return widget.isChecked()
                elif hasattr(widget, 'checkState'):
                    return widget.checkState()
            elif property_name == 'value':
                # QSlider, QSpinBox, QDial
                if hasattr(widget, 'value'):
                    return widget.value()
            elif property_name == 'currentIndex':
                # QComboBox, QTabWidget
                if hasattr(widget, 'currentIndex'):
                    return widget.currentIndex()
            elif property_name == 'currentText':
                # QComboBox
                if hasattr(widget, 'currentText'):
                    return widget.currentText()

        except Exception as e:
            logger.error(f"Error getting property {property_name}: {e}")

        return None

    def _check_changes(self):
        """检查控件变化"""
        for object_name in list(self._watched_widgets.keys()):
            widget = self._find_widget(object_name)
            if not widget:
                continue

            properties = self._watched_widgets.get(object_name, set())
            old_cache = self._property_cache.get(object_name, {})

            for prop in properties:
                new_value = self._get_property_value(widget, prop)
                old_value = old_cache.get(prop)

                if new_value != old_value:
                    # 属性发生变化
                    logger.info(f"Widget changed: {object_name}.{prop}: {old_value} -> {new_value}")

                    # 更新缓存
                    old_cache[prop] = new_value

                    # 发送信号
                    self.widget_changed.emit(object_name, prop, new_value)

                    # 如果有 SocketIO 回调，调用它
                    if self.socketio_callback:
                        self.socketio_callback(object_name, {
                            'property': prop,
                            'old_value': old_value,
                            'new_value': new_value
                        })

    def get_watched_widgets(self) -> Dict[str, Set[str]]:
        """获取所有被监听的控件"""
        return self._watched_widgets.copy()

    def get_property_cache(self) -> Dict[str, Dict[str, Any]]:
        """获取属性缓存副本"""
        return self._property_cache.copy()
