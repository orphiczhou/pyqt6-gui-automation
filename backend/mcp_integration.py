#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PyQt6 MCP 集成层
嵌入到 PyQt6 应用中，提供控件操作接口
"""

import sys
import os
import json
import threading
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any, Callable
from PyQt6.QtWidgets import QWidget, QApplication
from PyQt6.QtCore import QObject, QMetaObject, Q_ARG, Qt, pyqtSignal, QThread
from PyQt6.QtGui import QPixmap
from io import BytesIO
from base64 import b64encode


def _safe_print(msg):
    """跨平台安全打印：处理 Windows cp1252 等编码环境下的中文输出"""
    try:
        print(msg)
    except (UnicodeEncodeError, UnicodeDecodeError):
        try:
            # 使用 os.write 直接写入 stdout 文件描述符，避免 print() 递归崩溃
            encoded = (str(msg) + '\n').encode('utf-8', errors='replace')
            os.write(1, encoded)
        except Exception:
            pass


class _GuiCallSignal(QObject):
    """
    线程安全的 GUI 操作信号中转器

    通过信号/槽机制将非 GUI 线程的操作安全地转发到主线程执行。
    这是解决 Flask HTTP API 跨线程操作 Qt Widget 导致 SIGSEGV 的核心机制。

    工作原理：
    1. 非 GUI 线程（Flask）调用 call_on_gui_thread()
    2. 发出 gui_call 信号，携带 callable 和参数
    3. 信号通过 QueuedConnection 传递到主线程
    4. 主线程的事件循环处理信号，执行 _execute_call 槽函数
    5. 结果存入 result_holder，Event 通知调用线程
    """
    gui_call = pyqtSignal(object, tuple, dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.gui_call.connect(self._execute_call, Qt.ConnectionType.QueuedConnection)

    def _execute_call(self, func: Callable, args: tuple, kwargs: dict):
        """在主线程中执行 GUI 操作，存储结果"""
        # 先从 kwargs 中取出控制参数，避免传给目标函数
        result_holder = kwargs.pop('__result_holder__', None)
        event = kwargs.pop('__event__', None)
        try:
            result = func(*args, **kwargs)
        except Exception as e:
            result = e
        if result_holder is not None:
            result_holder['result'] = result
        if event is not None:
            event.set()


class MCPIntegration(QObject):
    """
    MCP Server 集成层 - 嵌入在目标进程内

    使用方式：
        1. 在主窗口初始化后创建实例
        2. 通过 IPC 或直接调用方法操作控件

    线程安全说明：
        - 所有修改 GUI 的操作通过 _run_on_gui_thread() 确保在主线程执行
        - 当调用来自非 GUI 线程（如 Flask HTTP API）时自动转发
        - 当调用来自 GUI 线程时直接执行，无额外开销
    """

    def __init__(self, main_window: QWidget, enable_state_log: bool = False,
                 enable_api: bool = None):
        """
        初始化 MCP 集成层

        Args:
            main_window: PyQt6 主窗口
            enable_state_log: 是否启用状态日志
            enable_api: 是否启用 API 服务器。
                       - True: 启用
                       - False: 禁用
                       - None: 从环境变量 MCP_API_ENABLED 读取（向后兼容）
        """
        super().__init__()

        # DEBUG: MCP Integration initialization
        _safe_print("DEBUG: MCPIntegration - initialization started")

        # 线程安全的 GUI 操作信号中转器
        # 确保从非 GUI 线程（如 Flask HTTP 线程）的 Widget 操作被安全地转发到主线程
        self._gui_signal = _GuiCallSignal(self)
        _safe_print("DEBUG: MCPIntegration - 线程安全 GUI 信号中转器已初始化")

        self.main_window = main_window
        self.widgets_cache: Dict[str, QWidget] = {}

        # State logging (optional)
        self.enable_state_log = enable_state_log
        self.state_log_file = None
        if enable_state_log:
            self._setup_state_log()

        # API 服务器（可选）
        self.api_server = None
        # 决定是否启动 API 服务器
        should_start = self._should_start_api_server(enable_api)
        if should_start:
            self._init_api_server()

        _safe_print("DEBUG: MCPIntegration - initialization completed")

    def _run_on_gui_thread(self, func: Callable, *args, timeout_ms: int = 5000) -> Any:
        """
        在 GUI 主线程中安全执行函数

        如果当前已经是 GUI 线程，直接执行并返回结果。
        如果当前是其他线程（如 Flask HTTP 线程），通过信号/槽机制
        将操作转发到 GUI 线程执行，并阻塞等待结果。

        Args:
            func: 要执行的函数（必须是 GUI 操作）
            *args: 函数参数
            timeout_ms: 超时时间（毫秒），默认 5000ms

        Returns:
            函数执行结果。如果超时或发生异常，返回异常对象。

        Raises:
            TimeoutError: 如果 GUI 线程在超时时间内未响应
            RuntimeError: 如果 GUI 操作本身抛出异常
        """
        # 获取主线程（QApplication 所在线程）
        app = QApplication.instance()
        if app is None:
            _safe_print("🐞 DEBUG: MCPIntegration._run_on_gui_thread - QApplication 不存在，直接执行")
            return func(*args)

        gui_thread = app.thread()

        # 检查当前是否已在 GUI 线程中
        if gui_thread is not None and QThread.currentThread() == gui_thread:
            # 已在主线程，直接执行，无额外开销
            return func(*args)

        # 非 GUI 线程：通过信号/槽机制转发到主线程
        _safe_print(f"🐞 DEBUG: MCPIntegration._run_on_gui_thread - 检测到跨线程调用，转发到 GUI 线程: {func.__name__ if hasattr(func, '__name__') else func}")

        result_holder = {}
        event = threading.Event()

        # 通过信号将操作发送到主线程
        self._gui_signal.gui_call.emit(
            func,
            args,
            {'__result_holder__': result_holder, '__event__': event}
        )

        # 阻塞等待主线程执行完成
        if not event.wait(timeout_ms / 1000.0):
            _safe_print(f"🐞 DEBUG: MCPIntegration._run_on_gui_thread - 超时！GUI 线程在 {timeout_ms}ms 内未响应")
            raise TimeoutError(f"GUI 线程操作超时 ({timeout_ms}ms): {func.__name__ if hasattr(func, '__name__') else func}")

        result = result_holder.get('result')

        # 如果结果是异常，重新抛出
        if isinstance(result, Exception):
            raise result

        return result

    def _should_start_api_server(self, enable_api: bool = None) -> bool:
        """
        检查是否应该启动 API Server

        Args:
            enable_api: True=启用, False=禁用, None=从环境变量读取

        Returns:
            bool: 是否应该启动 API 服务器
        """
        import os
        # 优先级：参数 > 环境变量
        if enable_api is True:
            return True
        elif enable_api is False:
            return False
        else:
            # 从环境变量读取（向后兼容）
            return os.getenv('MCP_API_ENABLED', 'false').lower() == 'true'

    def enable_api_server(self, host: str = '127.0.0.1', port: int = 5000):
        """
        运行时启用 API 服务器

        Args:
            host: 服务器地址
            port: 服务器端口

        Example:
            mcp = MCPIntegration(window)  # 默认不启动 API
            mcp.enable_api_server()  # 运行时启动
        """
        if self.api_server is not None:
            _safe_print("[WARNING] API Server already running")
            return

        self._init_api_server(host, port)
        _safe_print("[INFO] API Server enabled at runtime")

    def disable_api_server(self):
        """
        运行时禁用 API 服务器

        Example:
            mcp.disable_api_server()  # 停止 API 服务器
        """
        if self.api_server is None:
            _safe_print("[WARNING] API Server not running")
            return

        try:
            self.api_server.stop()
            _safe_print("[INFO] API Server stopped")
        except Exception as e:
            _safe_print(f"[ERROR] Failed to stop API Server: {e}")
        finally:
            self.api_server = None

    def _init_api_server(self, host: str = '127.0.0.1', port: int = 5000):
        """
        初始化并启动 API Server

        Args:
            host: 服务器地址
            port: 服务器端口
        """
        import os
        try:
            from .api_server import APIServer
            self.api_server = APIServer(self)

            # 设置全局 MCP 实例
            from .api_server.api_server import set_mcp_instance
            set_mcp_instance(self)

            # 连接信号
            self.api_server.server_started.connect(
                lambda h, p: _safe_print(f"[API] Server started at http://{h}:{p}")
            )
            self.api_server.server_error.connect(
                lambda e: _safe_print(f"[API Error] {e}")
            )

            # 启动服务器（优先使用参数，其次使用环境变量）
            actual_port = int(os.getenv('MCP_API_PORT', port))
            actual_host = os.getenv('MCP_API_HOST', host)
            self.api_server.start(host=actual_host, port=actual_port)

        except ImportError as e:
            _safe_print(f"[WARNING] Flask not installed. API server disabled: {e}")
        except Exception as e:
            _safe_print(f"[WARNING] Failed to start API server: {e}")

    def _setup_state_log(self):
        """Setup state logging"""
        # Create logs directory
        logs_dir = Path(__file__).parent.parent / "mcp_logs"
        logs_dir.mkdir(exist_ok=True, parents=True)

        # Create log file with timestamp
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.state_log_file = logs_dir / f"state_log_{timestamp}.jsonl"

        _safe_print(f"DEBUG: MCPIntegration - state logging enabled: {self.state_log_file}")

    def _log_state_change(self, object_name: str, action: str, state: Dict[str, Any]):
        """Log state change to file"""
        if not self.enable_state_log or not self.state_log_file:
            return

        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "widget": object_name,
            "action": action,
            "state": state
        }

        with open(self.state_log_file, 'a', encoding='utf-8') as f:
            f.write(json.dumps(log_entry, ensure_ascii=False) + '\n')

    def find_widget(self, object_name: str, widget_type: Optional[type] = None) -> Optional[QWidget]:
        """
        查找控件（使用 findChildren 全量搜索，覆盖所有层级和布局）

        Args:
            object_name: 控件的 objectName 属性
            widget_type: 控件类型（可选，加速查找）

        Returns:
            找到的控件，如果不存在返回 None

        注意：
            - 使用 `if widget is None:` 检查控件是否存在，而非 `if not widget:`
            - 原因：PyQt6 中 bool(QWidget) 取决于 __bool__ 或 __len__ 实现，
              空容器控件（QTabWidget/QListWidget/QComboBox）在无内容时 bool() 返回 False
        """
        #  DEBUG: 查找控件
        _safe_print(f" DEBUG: MCPIntegration.find_widget - objectName={object_name}, type={widget_type}")

        # 构建缓存 key：如果指定了 widget_type，则包含类型信息
        # 这样 find_widget("x", QTextEdit) 和 find_widget("x", QLineEdit) 使用不同缓存槽
        cache_key = (object_name, widget_type) if widget_type else object_name

        # 检查缓存 - 验证控件未被销毁且类型匹配
        if cache_key in self.widgets_cache:
            widget = self.widgets_cache[cache_key]
            if widget is not None:
                # 类型二次验证：确保缓存的控件确实是请求的类型
                if widget_type is not None and not isinstance(widget, widget_type):
                    del self.widgets_cache[cache_key]
                else:
                    # 检查底层 C++ 对象是否仍有效
                    try:
                        import sip
                        if not sip.isdeleted(widget):
                            _safe_print(f" DEBUG: MCPIntegration.find_widget - 从缓存获取")
                            return widget
                    except (ImportError, AttributeError):
                        _safe_print(f" DEBUG: MCPIntegration.find_widget - 从缓存获取")
                        return widget
            # 控件已销毁或失效，清除缓存
            del self.widgets_cache[cache_key]

        # 检查主窗口本身
        if hasattr(self.main_window, 'objectName') and self.main_window.objectName() == object_name:
            if widget_type is None or isinstance(self.main_window, widget_type):
                self.widgets_cache[cache_key] = self.main_window
                return self.main_window

        # 🔑 全量搜索：使用 findChildren 查找所有后代控件（不限层级）
        search_type = widget_type if widget_type else QWidget
        candidates = self.main_window.findChildren(search_type, object_name)

        widget = candidates[0] if candidates else None

        if widget is not None:
            self.widgets_cache[cache_key] = widget
            _safe_print(f" DEBUG: MCPIntegration.find_widget - 搜索到控件: {type(widget).__name__}")
        else:
            _safe_print(f" DEBUG: MCPIntegration.find_widget - 未找到控件")

        return widget

    # ========== 按钮操作 ==========
    def click_button(self, object_name: str) -> Dict[str, Any]:
        """点击按钮（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.click_button - {object_name}")

        def _do_click():
            from PyQt6.QtWidgets import QPushButton

            widget = self.find_widget(object_name, QPushButton)
            if widget is None:
                error_msg = f"按钮未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.click_button - {error_msg}")
                return {"success": False, "error": error_msg}

            widget.click()
            _safe_print(f" DEBUG: MCPIntegration.click_button - 成功")

            # Log state change
            self._log_state_change(object_name, "clicked", {
                "text": widget.text(),
                "enabled": widget.isEnabled()
            })

            return {"success": True, "button": object_name}

        try:
            return self._run_on_gui_thread(_do_click)
        except Exception as e:
            error_msg = f"点击失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.click_button - {error_msg}")
            return {"success": False, "error": error_msg}

    # ========== 文本框操作 ==========
    def set_text(self, object_name: str, text: str) -> Dict[str, Any]:
        """设置文本框内容（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.set_text - {object_name} = '{text}'")

        def _do_set_text():
            """在 GUI 线程中执行的实际 setText 操作"""
            from PyQt6.QtWidgets import QLineEdit, QTextEdit

            # 尝试 QLineEdit
            widget = self.find_widget(object_name, QLineEdit)
            if widget:
                widget.setText(text)
                _safe_print(f" DEBUG: MCPIntegration.set_text - QLineEdit 成功")

                # Log state change
                self._log_state_change(object_name, "text_set", {
                    "text": text,
                    "widget_type": "QLineEdit"
                })

                return {"success": True, "widget": object_name, "text": text}

            # 尝试 QTextEdit
            widget = self.find_widget(object_name, QTextEdit)
            if widget:
                widget.setText(text)
                _safe_print(f" DEBUG: MCPIntegration.set_text - QTextEdit 成功")

                # Log state change
                self._log_state_change(object_name, "text_set", {
                    "text": text,
                    "widget_type": "QTextEdit"
                })

                return {"success": True, "widget": object_name, "text": text}

            error_msg = f"文本框未找到: {object_name}"
            _safe_print(f" DEBUG: MCPIntegration.set_text - {error_msg}")
            return {"success": False, "error": error_msg}

        try:
            return self._run_on_gui_thread(_do_set_text)
        except TimeoutError as e:
            error_msg = f"设置文本超时: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.set_text - {error_msg}")
            return {"success": False, "error": error_msg}
        except Exception as e:
            error_msg = f"设置文本失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.set_text - {error_msg}")
            return {"success": False, "error": error_msg}

    def get_text(self, object_name: str) -> Dict[str, Any]:
        """获取文本内容（线程安全，支持 QLineEdit, QTextEdit, QLabel）"""
        _safe_print(f" DEBUG: MCPIntegration.get_text - {object_name}")

        def _do_get_text():
            from PyQt6.QtWidgets import QLineEdit, QTextEdit, QLabel  # 🔑 添加 QLabel

            # 尝试 QLineEdit
            widget = self.find_widget(object_name, QLineEdit)
            if widget:
                text = widget.text()
                _safe_print(f" DEBUG: MCPIntegration.get_text - QLineEdit: '{text}'")
                return {"success": True, "widget": object_name, "text": text}

            # 尝试 QTextEdit
            widget = self.find_widget(object_name, QTextEdit)
            if widget:
                text = widget.toPlainText()
                _safe_print(f" DEBUG: MCPIntegration.get_text - QTextEdit: '{text}'")
                return {"success": True, "widget": object_name, "text": text}

            # 🔑 新增：尝试 QLabel
            widget = self.find_widget(object_name, QLabel)
            if widget:
                text = widget.text()
                _safe_print(f" DEBUG: MCPIntegration.get_text - QLabel: '{text}'")
                return {"success": True, "widget": object_name, "text": text}

            error_msg = f"文本控件未找到: {object_name}"
            _safe_print(f" DEBUG: MCPIntegration.get_text - {error_msg}")
            return {"success": False, "error": error_msg}

        try:
            return self._run_on_gui_thread(_do_get_text)
        except TimeoutError as e:
            error_msg = f"获取文本超时: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.get_text - {error_msg}")
            return {"success": False, "error": error_msg}
        except Exception as e:
            error_msg = f"获取文本失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.get_text - {error_msg}")
            return {"success": False, "error": error_msg}

    def clear_text(self, object_name: str) -> Dict[str, Any]:
        """清空文本框（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.clear_text - {object_name}")

        def _do_clear():
            from PyQt6.QtWidgets import QLineEdit, QTextEdit

            # 尝试 QLineEdit
            widget = self.find_widget(object_name, QLineEdit)
            if widget:
                widget.clear()
                _safe_print(f" DEBUG: MCPIntegration.clear_text - QLineEdit 成功")
                return {"success": True, "widget": object_name}

            # 尝试 QTextEdit
            widget = self.find_widget(object_name, QTextEdit)
            if widget:
                widget.clear()
                _safe_print(f" DEBUG: MCPIntegration.clear_text - QTextEdit 成功")
                return {"success": True, "widget": object_name}

            error_msg = f"文本框未找到: {object_name}"
            _safe_print(f" DEBUG: MCPIntegration.clear_text - {error_msg}")
            return {"success": False, "error": error_msg}

        try:
            return self._run_on_gui_thread(_do_clear)
        except Exception as e:
            error_msg = f"清空文本失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.clear_text - {error_msg}")
            return {"success": False, "error": error_msg}

    # ========== 复选框操作 ==========
    def set_checkbox(self, object_name: str, checked: bool) -> Dict[str, Any]:
        """设置复选框状态（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.set_checkbox - {object_name} = {checked}")

        def _do_set():
            from PyQt6.QtWidgets import QCheckBox

            widget = self.find_widget(object_name, QCheckBox)
            if widget is None:
                error_msg = f"复选框未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.set_checkbox - {error_msg}")
                return {"success": False, "error": error_msg}

            widget.setChecked(checked)
            _safe_print(f" DEBUG: MCPIntegration.set_checkbox - 成功")
            return {"success": True, "widget": object_name, "checked": checked}

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            error_msg = f"设置失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.set_checkbox - {error_msg}")
            return {"success": False, "error": error_msg}

    def get_checkbox(self, object_name: str) -> Dict[str, Any]:
        """获取复选框状态"""
        _safe_print(f" DEBUG: MCPIntegration.get_checkbox - {object_name}")

        from PyQt6.QtWidgets import QCheckBox

        widget = self.find_widget(object_name, QCheckBox)
        if widget is None:
            error_msg = f"复选框未找到: {object_name}"
            _safe_print(f" DEBUG: MCPIntegration.get_checkbox - {error_msg}")
            return {"success": False, "error": error_msg}

        checked = widget.isChecked()
        _safe_print(f" DEBUG: MCPIntegration.get_checkbox - 状态: {checked}")
        return {"success": True, "widget": object_name, "checked": checked}

    # ========== 滑块操作 ==========
    def set_slider(self, object_name: str, value: int) -> Dict[str, Any]:
        """设置滑块值（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.set_slider - {object_name} = {value}")

        def _do_set():
            from PyQt6.QtWidgets import QSlider

            widget = self.find_widget(object_name, QSlider)
            if widget is None:
                error_msg = f"滑块未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.set_slider - {error_msg}")
                return {"success": False, "error": error_msg}

            # 验证值范围
            min_val = widget.minimum()
            max_val = widget.maximum()
            if value < min_val or value > max_val:
                error_msg = f"值超出范围 [{min_val}, {max_val}]: {value}"
                _safe_print(f" DEBUG: MCPIntegration.set_slider - {error_msg}")
                return {"success": False, "error": error_msg}

            widget.setValue(value)
            _safe_print(f" DEBUG: MCPIntegration.set_slider - 成功")
            return {"success": True, "widget": object_name, "value": value}

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            error_msg = f"设置失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.set_slider - {error_msg}")
            return {"success": False, "error": error_msg}

    def get_slider(self, object_name: str) -> Dict[str, Any]:
        """获取滑块值"""
        _safe_print(f" DEBUG: MCPIntegration.get_slider - {object_name}")

        from PyQt6.QtWidgets import QSlider

        widget = self.find_widget(object_name, QSlider)
        if widget is None:
            error_msg = f"滑块未找到: {object_name}"
            _safe_print(f" DEBUG: MCPIntegration.get_slider - {error_msg}")
            return {"success": False, "error": error_msg}

        value = widget.value()
        _safe_print(f" DEBUG: MCPIntegration.get_slider - 值: {value}")
        return {
            "success": True,
            "widget": object_name,
            "value": value,
            "minimum": widget.minimum(),
            "maximum": widget.maximum()
        }

    # ========== 验证工具 ==========
    def screenshot_widget(self, object_name: str, save_path: Optional[str] = None) -> Dict[str, Any]:
        """截取控件截图"""
        _safe_print(f" DEBUG: MCPIntegration.screenshot_widget - {object_name}")

        widget = self.find_widget(object_name)
        if widget is None:
            error_msg = f"控件未找到: {object_name}"
            _safe_print(f" DEBUG: MCPIntegration.screenshot_widget - {error_msg}")
            return {"success": False, "error": error_msg}

        try:
            # 截图
            pixmap = widget.grab()

            # 确定保存路径
            final_save_path = save_path
            if not final_save_path:
                # 默认保存到 test_artifacts/screenshots/
                from pathlib import Path
                artifacts_dir = Path(__file__).parent.parent / "test_artifacts" / "screenshots"
                artifacts_dir.mkdir(parents=True, exist_ok=True)
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')[:-3]  # 毫秒精度
                final_save_path = str(artifacts_dir / f"{object_name}_{timestamp}.png")

            # 保存到文件
            pixmap.save(final_save_path)
            _safe_print(f" DEBUG: MCPIntegration.screenshot_widget - 保存到: {final_save_path}")

            # 转换为 Base64
            from PyQt6.QtCore import QByteArray, QBuffer

            # Convert QPixmap to QByteArray
            byte_array = QByteArray()
            buffer = QBuffer(byte_array)
            buffer.open(QBuffer.OpenModeFlag.WriteOnly)
            pixmap.save(buffer, 'PNG')
            buffer.close()

            base64_data = b64encode(byte_array.data()).decode('utf-8')

            _safe_print(f" DEBUG: MCPIntegration.screenshot_widget - 成功")
            return {
                "success": True,
                "widget": object_name,
                "width": pixmap.width(),
                "height": pixmap.height(),
                "base64": base64_data,
                "path": final_save_path
            }
        except Exception as e:
            error_msg = f"截图失败: {str(e)}"
            _safe_print(f" DEBUG: MCPIntegration.screenshot_widget - {error_msg}")
            return {"success": False, "error": error_msg}

    def get_widget_info(self, object_name: str) -> Dict[str, Any]:
        """获取控件详细信息"""
        _safe_print(f" DEBUG: MCPIntegration.get_widget_info - {object_name}")

        widget = self.find_widget(object_name)
        if widget is None:
            error_msg = f"控件未找到: {object_name}"
            _safe_print(f" DEBUG: MCPIntegration.get_widget_info - {error_msg}")
            return {"success": False, "error": error_msg}

        try:
            info = {
                "success": True,
                "widget": object_name,
                "type": type(widget).__name__,
                "visible": widget.isVisible(),
                "enabled": widget.isEnabled(),
                "geometry": {
                    "x": widget.x(),
                    "y": widget.y(),
                    "width": widget.width(),
                    "height": widget.height()
                },
                "size_hint": {
                    "width": widget.sizeHint().width(),
                    "height": widget.sizeHint().height()
                }
            }

            # 类型特定信息
            from PyQt6.QtWidgets import (
                QPushButton, QLineEdit, QCheckBox, QSlider,
                QLabel, QTextEdit
            )

            if isinstance(widget, QPushButton):
                info["text"] = widget.text()
                info["clickable"] = widget.isEnabled()

            elif isinstance(widget, QLineEdit):
                info["text"] = widget.text()
                info["placeholder"] = widget.placeholderText()
                info["readonly"] = widget.isReadOnly()

            elif isinstance(widget, QTextEdit):
                info["text"] = widget.toPlainText()
                info["readonly"] = widget.isReadOnly()

            elif isinstance(widget, QCheckBox):
                info["text"] = widget.text()
                info["checked"] = widget.isChecked()

            elif isinstance(widget, QSlider):
                info["value"] = widget.value()
                info["minimum"] = widget.minimum()
                info["maximum"] = widget.maximum()

            elif isinstance(widget, QLabel):
                info["text"] = widget.text()

            _safe_print(f" DEBUG: MCPIntegration.get_widget_info - 成功")
            return info
        except Exception as e:
            error_msg = f"获取信息失败: {str(e)}"
            _safe_print(f" DEBUG: MCPIntegration.get_widget_info - {error_msg}")
            return {"success": False, "error": error_msg}

    def list_widgets(self) -> Dict[str, Any]:
        """列出所有设置了 objectName 的控件（使用 findChildren 全量搜索）"""
        _safe_print(" DEBUG: MCPIntegration.list_widgets")

        widgets = []

        try:
            # 全量搜索所有后代控件
            all_children = self.main_window.findChildren(QWidget)
            for child in all_children:
                name = child.objectName() if hasattr(child, 'objectName') else ""
                if name:
                    widgets.append({
                        "objectName": name,
                        "type": type(child).__name__,
                        "visible": child.isVisible(),
                        "enabled": child.isEnabled()
                    })
            _safe_print(f" DEBUG: MCPIntegration.list_widgets - 找到 {len(widgets)} 个控件")
            return {"success": True, "widgets": widgets, "count": len(widgets)}
        except Exception as e:
            error_msg = f"列出控件失败: {str(e)}"
            _safe_print(f" DEBUG: MCPIntegration.list_widgets - {error_msg}")
            return {"success": False, "error": error_msg}

    # ========== ========== ==========
    # ========== 扩展控件支持 (P0) ==========
    # ========== ========== ==========

    # ========== QComboBox 操作 ==========
    def set_combobox_index(self, object_name: str, index: int) -> Dict[str, Any]:
        """设置下拉框选中项索引（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.set_combobox_index - {object_name} = {index}")

        def _do_set():
            from PyQt6.QtWidgets import QComboBox

            widget = self.find_widget(object_name, QComboBox)
            if widget is None:
                return {"success": False, "error": f"下拉框未找到: {object_name}"}

            if 0 <= index < widget.count():
                widget.setCurrentIndex(index)
                _safe_print(f" DEBUG: MCPIntegration.set_combobox_index - 成功")
                return {"success": True, "widget": object_name, "index": index}
            else:
                return {"success": False, "error": f"索引超出范围 [0, {widget.count()-1}]: {index}"}

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            return {"success": False, "error": f"设置失败: {str(e)}"}

    def get_combobox_index(self, object_name: str) -> Dict[str, Any]:
        """获取下拉框当前选中索引"""
        _safe_print(f" DEBUG: MCPIntegration.get_combobox_index - {object_name}")

        from PyQt6.QtWidgets import QComboBox

        widget = self.find_widget(object_name, QComboBox)
        if widget is None:
            return {"success": False, "error": f"下拉框未找到: {object_name}"}

        index = widget.currentIndex()
        text = widget.currentText()
        _safe_print(f" DEBUG: MCPIntegration.get_combobox_index - 索引: {index}, 文本: '{text}'")
        return {"success": True, "widget": object_name, "index": index, "text": text}

    def get_combobox_items(self, object_name: str) -> Dict[str, Any]:
        """获取下拉框所有选项列表"""
        _safe_print(f" DEBUG: MCPIntegration.get_combobox_items - {object_name}")

        from PyQt6.QtWidgets import QComboBox

        widget = self.find_widget(object_name, QComboBox)
        if widget is None:
            return {"success": False, "error": f"下拉框未找到: {object_name}"}

        items = [widget.itemText(i) for i in range(widget.count())]
        _safe_print(f" DEBUG: MCPIntegration.get_combobox_items - 找到 {len(items)} 个选项")
        return {"success": True, "widget": object_name, "items": items, "count": len(items)}

    def get_combobox_count(self, object_name: str) -> Dict[str, Any]:
        """获取下拉框选项数量（便捷方法）"""
        _safe_print(f" DEBUG: MCPIntegration.get_combobox_count - {object_name}")

        from PyQt6.QtWidgets import QComboBox

        widget = self.find_widget(object_name, QComboBox)
        if widget is None:
            return {"success": False, "error": f"下拉框未找到: {object_name}"}

        try:
            count = widget.count()
            _safe_print(f" DEBUG: MCPIntegration.get_combobox_count - 数量: {count}")
            return {"success": True, "widget": object_name, "count": count}
        except Exception as e:
            error_msg = f"获取数量失败: {str(e)}"
            _safe_print(f" DEBUG: MCPIntegration.get_combobox_count - {error_msg}")
            return {"success": False, "error": error_msg}

    def set_combobox_by_text(self, object_name: str, text: str) -> Dict[str, Any]:
        """通过文本设置下拉框选项（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.set_combobox_by_text - {object_name} = '{text}'")

        def _do_set():
            from PyQt6.QtWidgets import QComboBox

            widget = self.find_widget(object_name, QComboBox)
            if widget is None:
                return {"success": False, "error": f"下拉框未找到: {object_name}"}

            index = widget.findText(text)
            if index >= 0:
                widget.setCurrentIndex(index)
                _safe_print(f" DEBUG: MCPIntegration.set_combobox_by_text - 成功，索引: {index}")
                return {"success": True, "widget": object_name, "text": text, "index": index}
            else:
                return {"success": False, "error": f"未找到选项: '{text}'"}

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            return {"success": False, "error": f"设置失败: {str(e)}"}

    # ========== QSpinBox 操作 ==========
    def set_spinbox_value(self, object_name: str, value: int) -> Dict[str, Any]:
        """设置数字输入框值（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.set_spinbox_value - {object_name} = {value}")

        def _do_set():
            from PyQt6.QtWidgets import QSpinBox

            widget = self.find_widget(object_name, QSpinBox)
            if widget is None:
                return {"success": False, "error": f"数字输入框未找到: {object_name}"}

            widget.setValue(value)
            _safe_print(f" DEBUG: MCPIntegration.set_spinbox_value - 成功")
            return {"success": True, "widget": object_name, "value": value}

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            return {"success": False, "error": f"设置失败: {str(e)}"}

    def get_spinbox_value(self, object_name: str) -> Dict[str, Any]:
        """获取数字输入框值"""
        _safe_print(f" DEBUG: MCPIntegration.get_spinbox_value - {object_name}")

        from PyQt6.QtWidgets import QSpinBox

        widget = self.find_widget(object_name, QSpinBox)
        if widget is None:
            return {"success": False, "error": f"数字输入框未找到: {object_name}"}

        value = widget.value()
        _safe_print(f" DEBUG: MCPIntegration.get_spinbox_value - 值: {value}")
        return {"success": True, "widget": object_name, "value": value}

    def get_spinbox_range(self, object_name: str) -> Dict[str, Any]:
        """获取数字输入框范围"""
        _safe_print(f" DEBUG: MCPIntegration.get_spinbox_range - {object_name}")

        from PyQt6.QtWidgets import QSpinBox

        widget = self.find_widget(object_name, QSpinBox)
        if widget is None:
            return {"success": False, "error": f"数字输入框未找到: {object_name}"}

        return {
            "success": True,
            "widget": object_name,
            "minimum": widget.minimum(),
            "maximum": widget.maximum()
        }

    # ========== QTableWidget 操作 ==========
    def get_cell(self, object_name: str, row: int, col: int) -> Dict[str, Any]:
        """获取单元格文本"""
        _safe_print(f" DEBUG: MCPIntegration.get_cell - {object_name}[{row},{col}]")

        from PyQt6.QtWidgets import QTableWidget

        widget = self.find_widget(object_name, QTableWidget)
        if widget is None:
            return {"success": False, "error": f"表格未找到: {object_name}"}

        try:
            item = widget.item(row, col)
            if item:
                text = item.text()
                _safe_print(f" DEBUG: MCPIntegration.get_cell - '{text}'")
                return {"success": True, "widget": object_name, "row": row, "col": col, "text": text}
            else:
                return {"success": False, "error": "单元格为空或不存在"}
        except Exception as e:
            return {"success": False, "error": f"获取失败: {str(e)}"}

    def set_cell(self, object_name: str, row: int, col: int, text: str) -> Dict[str, Any]:
        """设置单元格文本（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.set_cell - {object_name}[{row},{col}] = '{text}'")

        def _do_set():
            from PyQt6.QtWidgets import QTableWidget

            widget = self.find_widget(object_name, QTableWidget)
            if widget is None:
                return {"success": False, "error": f"表格未找到: {object_name}"}

            from PyQt6.QtWidgets import QTableWidgetItem
            item = QTableWidgetItem(text)
            widget.setItem(row, col, item)
            _safe_print(f" DEBUG: MCPIntegration.set_cell - 成功")
            return {"success": True, "widget": object_name, "row": row, "col": col, "text": text}

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            return {"success": False, "error": f"设置失败: {str(e)}"}

    def get_row_count(self, object_name: str) -> Dict[str, Any]:
        """获取表格行数"""
        _safe_print(f" DEBUG: MCPIntegration.get_row_count - {object_name}")

        from PyQt6.QtWidgets import QTableWidget

        widget = self.find_widget(object_name, QTableWidget)
        if widget is None:
            return {"success": False, "error": f"表格未找到: {object_name}"}

        count = widget.rowCount()
        _safe_print(f" DEBUG: MCPIntegration.get_row_count - {count} 行")
        return {"success": True, "widget": object_name, "row_count": count}

    def get_column_count(self, object_name: str) -> Dict[str, Any]:
        """获取表格列数"""
        _safe_print(f" DEBUG: MCPIntegration.get_column_count - {object_name}")

        from PyQt6.QtWidgets import QTableWidget

        widget = self.find_widget(object_name, QTableWidget)
        if widget is None:
            return {"success": False, "error": f"表格未找到: {object_name}"}

        count = widget.columnCount()
        _safe_print(f" DEBUG: MCPIntegration.get_column_count - {count} 列")
        return {"success": True, "widget": object_name, "column_count": count}

    def select_row(self, object_name: str, row: int) -> Dict[str, Any]:
        """选中指定行（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.select_row - {object_name} 行 {row}")

        def _do_select():
            from PyQt6.QtWidgets import QTableWidget

            widget = self.find_widget(object_name, QTableWidget)
            if widget is None:
                return {"success": False, "error": f"表格未找到: {object_name}"}

            widget.selectRow(row)
            _safe_print(f" DEBUG: MCPIntegration.select_row - 成功")
            return {"success": True, "widget": object_name, "row": row}

        try:
            return self._run_on_gui_thread(_do_select)
        except Exception as e:
            return {"success": False, "error": f"选中失败: {str(e)}"}

    # Fix: 添加 click_table_cell 方法 - 修复 QTableWidget 点击操作失败的缺陷
    def click_table_cell(self, object_name: str, row: int = 0, col: int = 0) -> Dict[str, Any]:
        """
        点击表格单元格（线程安全）

        Args:
            object_name: 控件 objectName
            row: 行号 (默认 0)
            col: 列号 (默认 0)

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.click_table_cell - {object_name}[{row},{col}]")

        def _do_click():
            from PyQt6.QtWidgets import QTableWidget

            widget = self.find_widget(object_name, QTableWidget)
            if widget is None:
                error_msg = f"表格控件未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.click_table_cell - {error_msg}")
                return {"success": False, "error": error_msg}

            # 验证行列范围
            if row < 0 or row >= widget.rowCount():
                return {"success": False, "error": f"行索引超出范围 [0, {widget.rowCount()-1}]: {row}"}
            if col < 0 or col >= widget.columnCount():
                return {"success": False, "error": f"列索引超出范围 [0, {widget.columnCount()-1}]: {col}"}

            # 选中并点击单元格 - 通过触发 cellClicked 信号模拟点击
            widget.selectRow(row)
            widget.cellClicked.emit(row, col)
            _safe_print(f" DEBUG: MCPIntegration.click_table_cell - 成功")

            # Log state change
            self._log_state_change(object_name, "cell_clicked", {
                "row": row,
                "col": col,
                "row_count": widget.rowCount(),
                "col_count": widget.columnCount()
            })

            return {"success": True, "widget": object_name, "row": row, "col": col}

        try:
            return self._run_on_gui_thread(_do_click)
        except Exception as e:
            error_msg = f"点击单元格失败: {str(e)}"
            _safe_print(f" DEBUG: MCPIntegration.click_table_cell - {error_msg}")
            return {"success": False, "error": error_msg}

    def get_selected_row(self, object_name: str) -> Dict[str, Any]:
        """获取当前选中行号"""
        _safe_print(f" DEBUG: MCPIntegration.get_selected_row - {object_name}")

        from PyQt6.QtWidgets import QTableWidget

        widget = self.find_widget(object_name, QTableWidget)
        if widget is None:
            return {"success": False, "error": f"表格未找到: {object_name}"}

        selected = widget.selectedItems()
        if selected:
            row = selected[0].row()
            _safe_print(f" DEBUG: MCPIntegration.get_selected_row - 行 {row}")
            return {"success": True, "widget": object_name, "row": row}
        else:
            return {"success": False, "error": "没有选中任何行"}

    def get_selected_cell(self, object_name: str) -> Dict[str, Any]:
        """获取当前选中单元格"""
        _safe_print(f" DEBUG: MCPIntegration.get_selected_cell - {object_name}")

        from PyQt6.QtWidgets import QTableWidget

        widget = self.find_widget(object_name, QTableWidget)
        if widget is None:
            return {"success": False, "error": f"表格未找到: {object_name}"}

        selected = widget.selectedItems()
        if selected:
            item = selected[0]
            _safe_print(f" DEBUG: MCPIntegration.get_selected_cell - [{item.row()},{item.column()}]")
            return {
                "success": True,
                "widget": object_name,
                "row": item.row(),
                "col": item.column(),
                "text": item.text()
            }
        else:
            return {"success": False, "error": "没有选中任何单元格"}

    # Fix: 修改 set_tab 方法 - 修复 QTabBar 控件查找失败的问题
    # 支持通过 QTabBar 控件自动查找其父 QTabWidget
    def set_tab(self, object_name: str, index: int) -> Dict[str, Any]:
        """切换到指定标签页（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.set_tab - {object_name} 标签 {index}")

        def _do_set():
            from PyQt6.QtWidgets import QTabWidget, QTabBar

            # 首先尝试直接查找 QTabWidget
            widget = self.find_widget(object_name, QTabWidget)

            # 如果找不到，尝试查找 QTabBar 并获取其父控件
            if widget is None:
                tab_bar = self.find_widget(object_name, QTabBar)
                if tab_bar:
                    # 向上查找父控件 QTabWidget
                    parent = tab_bar.parent()
                    while parent:
                        if isinstance(parent, QTabWidget):
                            widget = parent
                            _safe_print(f" DEBUG: MCPIntegration.set_tab - 通过 QTabBar 找到父控件 QTabWidget")
                            break
                        parent = parent.parent()

            if widget is None:
                return {"success": False, "error": f"标签页控件未找到: {object_name}"}

            if 0 <= index < widget.count():
                widget.setCurrentIndex(index)
                _safe_print(f" DEBUG: MCPIntegration.set_tab - 成功")
                return {"success": True, "widget": object_name, "index": index}
            else:
                return {"success": False, "error": f"索引超出范围 [0, {widget.count()-1}]: {index}"}

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            return {"success": False, "error": f"切换失败: {str(e)}"}

    # Fix: 修改 get_tab 方法 - 支持 QTabBar 自动查找父控件
    def get_tab(self, object_name: str) -> Dict[str, Any]:
        """获取当前标签页索引"""
        _safe_print(f" DEBUG: MCPIntegration.get_tab - {object_name}")

        from PyQt6.QtWidgets import QTabWidget, QTabBar

        # 首先尝试直接查找 QTabWidget
        widget = self.find_widget(object_name, QTabWidget)

        # 如果找不到，尝试查找 QTabBar 并获取其父控件
        if widget is None:
            tab_bar = self.find_widget(object_name, QTabBar)
            if tab_bar:
                # 向上查找父控件 QTabWidget
                parent = tab_bar.parent()
                while parent:
                    if isinstance(parent, QTabWidget):
                        widget = parent
                        _safe_print(f" DEBUG: MCPIntegration.get_tab - 通过 QTabBar 找到父控件 QTabWidget")
                        break
                    parent = parent.parent()

        if widget is None:
            return {"success": False, "error": f"标签页控件未找到: {object_name}"}

        index = widget.currentIndex()
        _safe_print(f" DEBUG: MCPIntegration.get_tab - 当前标签: {index}")
        return {"success": True, "widget": object_name, "index": index}

    def get_tab_count(self, object_name: str) -> Dict[str, Any]:
        """获取标签页数量"""
        _safe_print(f" DEBUG: MCPIntegration.get_tab_count - {object_name}")

        from PyQt6.QtWidgets import QTabWidget

        widget = self.find_widget(object_name, QTabWidget)
        if widget is None:
            return {"success": False, "error": f"标签页控件未找到: {object_name}"}

        count = widget.count()
        _safe_print(f" DEBUG: MCPIntegration.get_tab_count - {count} 个标签")
        return {"success": True, "widget": object_name, "count": count}

    def get_tab_text(self, object_name: str, index: int) -> Dict[str, Any]:
        """获取标签页标题"""
        _safe_print(f" DEBUG: MCPIntegration.get_tab_text - {object_name} 标签 {index}")

        from PyQt6.QtWidgets import QTabWidget

        widget = self.find_widget(object_name, QTabWidget)
        if widget is None:
            return {"success": False, "error": f"标签页控件未找到: {object_name}"}

        try:
            if 0 <= index < widget.count():
                text = widget.tabText(index)
                _safe_print(f" DEBUG: MCPIntegration.get_tab_text - '{text}'")
                return {"success": True, "widget": object_name, "index": index, "text": text}
            else:
                return {"success": False, "error": f"索引超出范围 [0, {widget.count()-1}]: {index}"}
        except Exception as e:
            return {"success": False, "error": f"获取失败: {str(e)}"}

    # ========== ========== ==========
    # ========== 辅助控件支持 (P1) ==========
    # ========== ========== ==========

    # ========== QRadioButton 操作 ==========
    def set_radio(self, object_name: str, checked: bool) -> Dict[str, Any]:
        """设置单选按钮状态（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.set_radio - {object_name} = {checked}")

        def _do_set():
            from PyQt6.QtWidgets import QRadioButton

            widget = self.find_widget(object_name, QRadioButton)
            if widget is None:
                return {"success": False, "error": f"单选按钮未找到: {object_name}"}

            widget.setChecked(checked)
            _safe_print(f" DEBUG: MCPIntegration.set_radio - 成功")
            return {"success": True, "widget": object_name, "checked": checked}

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            return {"success": False, "error": f"设置失败: {str(e)}"}

    def get_radio(self, object_name: str) -> Dict[str, Any]:
        """获取单选按钮状态"""
        _safe_print(f" DEBUG: MCPIntegration.get_radio - {object_name}")

        from PyQt6.QtWidgets import QRadioButton

        widget = self.find_widget(object_name, QRadioButton)
        if widget is None:
            return {"success": False, "error": f"单选按钮未找到: {object_name}"}

        checked = widget.isChecked()
        _safe_print(f" DEBUG: MCPIntegration.get_radio - 状态: {checked}")
        return {"success": True, "widget": object_name, "checked": checked}

    # ========== QProgressBar 操作 ==========
    def get_progress(self, object_name: str) -> Dict[str, Any]:
        """获取进度条值"""
        _safe_print(f" DEBUG: MCPIntegration.get_progress - {object_name}")

        from PyQt6.QtWidgets import QProgressBar

        widget = self.find_widget(object_name, QProgressBar)
        if widget is None:
            return {"success": False, "error": f"进度条未找到: {object_name}"}

        value = widget.value()
        _safe_print(f" DEBUG: MCPIntegration.get_progress - 值: {value}")
        return {
            "success": True,
            "widget": object_name,
            "value": value,
            "minimum": widget.minimum(),
            "maximum": widget.maximum()
        }

    def set_progress(self, object_name: str, value: int) -> Dict[str, Any]:
        """设置进度条值（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.set_progress - {object_name} = {value}")

        def _do_set():
            from PyQt6.QtWidgets import QProgressBar

            widget = self.find_widget(object_name, QProgressBar)
            if widget is None:
                return {"success": False, "error": f"进度条未找到: {object_name}"}

            widget.setValue(value)
            _safe_print(f" DEBUG: MCPIntegration.set_progress - 成功")
            return {"success": True, "widget": object_name, "value": value}

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            return {"success": False, "error": f"设置失败: {str(e)}"}

    # ========== QListWidget 操作 ==========
    def get_list_items(self, object_name: str) -> Dict[str, Any]:
        """获取列表所有项"""
        _safe_print(f" DEBUG: MCPIntegration.get_list_items - {object_name}")

        from PyQt6.QtWidgets import QListWidget

        widget = self.find_widget(object_name, QListWidget)
        if widget is None:
            return {"success": False, "error": f"列表控件未找到: {object_name}"}

        items = [widget.item(i).text() for i in range(widget.count())]
        _safe_print(f" DEBUG: MCPIntegration.get_list_items - 找到 {len(items)} 个项")
        return {"success": True, "widget": object_name, "items": items, "count": len(items)}

    def add_list_item(self, object_name: str, text: str) -> Dict[str, Any]:
        """添加列表项（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.add_list_item - {object_name} 添加 '{text}'")

        def _do_add():
            from PyQt6.QtWidgets import QListWidget

            widget = self.find_widget(object_name, QListWidget)
            if widget is None:
                return {"success": False, "error": f"列表控件未找到: {object_name}"}

            widget.addItem(text)
            _safe_print(f" DEBUG: MCPIntegration.add_list_item - 成功")
            return {"success": True, "widget": object_name, "text": text}

        try:
            return self._run_on_gui_thread(_do_add)
        except Exception as e:
            return {"success": False, "error": f"添加失败: {str(e)}"}

    def select_list_item(self, object_name: str, index: int) -> Dict[str, Any]:
        """选中列表项（线程安全）"""
        _safe_print(f" DEBUG: MCPIntegration.select_list_item - {object_name} 项 {index}")

        def _do_select():
            from PyQt6.QtWidgets import QListWidget

            widget = self.find_widget(object_name, QListWidget)
            if widget is None:
                return {"success": False, "error": f"列表控件未找到: {object_name}"}

            if 0 <= index < widget.count():
                widget.setCurrentRow(index)
                _safe_print(f" DEBUG: MCPIntegration.select_list_item - 成功")
                return {"success": True, "widget": object_name, "index": index}
            else:
                return {"success": False, "error": f"索引超出范围 [0, {widget.count()-1}]: {index}"}

        try:
            return self._run_on_gui_thread(_do_select)
        except Exception as e:
            return {"success": False, "error": f"选中失败: {str(e)}"}

    def get_selected_list_item(self, object_name: str) -> Dict[str, Any]:
        """获取当前选中项"""
        _safe_print(f" DEBUG: MCPIntegration.get_selected_list_item - {object_name}")

        from PyQt6.QtWidgets import QListWidget

        widget = self.find_widget(object_name, QListWidget)
        if widget is None:
            return {"success": False, "error": f"列表控件未找到: {object_name}"}

        selected = widget.selectedItems()
        if selected:
            item = selected[0]
            row = widget.row(item)
            _safe_print(f" DEBUG: MCPIntegration.get_selected_list_item - 项 {row}: '{item.text()}'")
            return {"success": True, "widget": object_name, "index": row, "text": item.text()}
        else:
            return {"success": False, "error": "没有选中任何项"}

    # ========== ========== ==========
    # ========== 视觉验证功能 ==========
    # ========== ========== ==========

    def set_widget_color(self, object_name: str, color: str) -> Dict[str, Any]:
        """
        设置控件背景颜色（用于视觉验证，线程安全）

        Args:
            object_name: 控件 objectName
            color: 颜色值（如 "#FF0000", "red", "rgb(255, 0, 0)"）

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.set_widget_color - {object_name} = {color}")

        def _do_set():
            widget = self.find_widget(object_name)
            if widget is None:
                error_msg = f"控件未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.set_widget_color - {error_msg}")
                return {"success": False, "error": error_msg}

            # 使用 QStyleSheet 设置背景颜色
            widget.setStyleSheet(f"background-color: {color};")
            _safe_print(f" DEBUG: MCPIntegration.set_widget_color - 成功")

            # 记录状态变化
            self._log_state_change(object_name, "color_changed", {
                "color": color
            })

            return {
                "success": True,
                "widget": object_name,
                "color": color
            }

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            error_msg = f"设置颜色失败: {str(e)}"
            _safe_print(f" DEBUG: MCPIntegration.set_widget_color - {error_msg}")
            return {"success": False, "error": error_msg}

    def reset_widget_style(self, object_name: str) -> Dict[str, Any]:
        """
        重置控件样式（清除自定义颜色，线程安全）

        Args:
            object_name: 控件 objectName

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.reset_widget_style - {object_name}")

        def _do_reset():
            widget = self.find_widget(object_name)
            if widget is None:
                error_msg = f"控件未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.reset_widget_style - {error_msg}")
                return {"success": False, "error": error_msg}

            # 清除样式表
            widget.setStyleSheet("")
            _safe_print(f" DEBUG: MCPIntegration.reset_widget_style - 成功")

            return {
                "success": True,
                "widget": object_name
            }

        try:
            return self._run_on_gui_thread(_do_reset)
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== ========== ==========
    # ========== QTreeWidget 支持 ==========
    # ========== ========== ==========

    def get_tree_items(self, object_name: str) -> Dict[str, Any]:
        """
        获取树形控件的所有项

        Args:
            object_name: 控件 objectName

        Returns:
            包含树项列表的结果字典
        """
        from PyQt6.QtWidgets import QTreeWidget

        widget = self.find_widget(object_name, QTreeWidget)
        if widget is None:
            return {"success": False, "error": f"控件未找到: {object_name} 或类型不匹配"}

        try:
            items = []
            root = widget.invisibleRootItem()
            self._collect_tree_items(root, items, 0)

            return {
                "success": True,
                "widget": object_name,
                "items": items,
                "count": len(items)
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _collect_tree_items(self, parent, items: list, level: int):
        """递归收集树项"""
        from PyQt6.QtWidgets import QTreeWidgetItem

        for i in range(parent.childCount()):
            child = parent.child(i)
            if isinstance(child, QTreeWidgetItem):
                item_data = {
                    "text": child.text(0),
                    "level": level,
                    "childCount": child.childCount()
                }
                items.append(item_data)
                # 递归处理子项
                self._collect_tree_items(child, items, level + 1)

    def expand_tree_item(self, object_name: str, index: int = 0) -> Dict[str, Any]:
        """
        展开树节点（线程安全）

        Args:
            object_name: 控件 objectName
            index: 要展开的节点索引（顶层索引）

        Returns:
            操作结果字典
        """
        def _do_expand():
            from PyQt6.QtWidgets import QTreeWidget

            widget = self.find_widget(object_name, QTreeWidget)
            if widget is None:
                return {"success": False, "error": f"控件未找到: {object_name}"}

            item = widget.topLevelItem(index)
            if item:
                item.setExpanded(True)
                return {"success": True, "widget": object_name, "index": index, "expanded": True}
            return {"success": False, "error": f"索引超出范围: {index}"}

        try:
            return self._run_on_gui_thread(_do_expand)
        except Exception as e:
            return {"success": False, "error": str(e)}

    def collapse_tree_item(self, object_name: str, index: int = 0) -> Dict[str, Any]:
        """
        收起树节点（线程安全）

        Args:
            object_name: 控件 objectName
            index: 要收起的节点索引（顶层索引）

        Returns:
            操作结果字典
        """
        def _do_collapse():
            from PyQt6.QtWidgets import QTreeWidget

            widget = self.find_widget(object_name, QTreeWidget)
            if widget is None:
                return {"success": False, "error": f"控件未找到: {object_name}"}

            item = widget.topLevelItem(index)
            if item:
                item.setExpanded(False)
                return {"success": True, "widget": object_name, "index": index, "expanded": False}
            return {"success": False, "error": f"索引超出范围: {index}"}

        try:
            return self._run_on_gui_thread(_do_collapse)
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== ========== ==========
    # ========== QDateTimeEdit 支持 ==========
    # ========== ========== ==========

    def get_datetime_value(self, object_name: str) -> Dict[str, Any]:
        """
        获取日期时间控件的值

        Args:
            object_name: 控件 objectName

        Returns:
            包含日期时间值的结果字典
        """
        from PyQt6.QtWidgets import QDateTimeEdit

        widget = self.find_widget(object_name, QDateTimeEdit)
        if widget is None:
            return {"success": False, "error": f"控件未找到: {object_name}"}

        try:
            dt = widget.dateTime()
            return {
                "success": True,
                "widget": object_name,
                "datetime": dt.toString("yyyy-MM-dd HH:mm:ss"),
                "timestamp": dt.toSecsSinceEpoch()
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def set_datetime_value(self, object_name: str, value: str) -> Dict[str, Any]:
        """
        设置日期时间控件的值（线程安全）

        Args:
            object_name: 控件 objectName
            value: 日期时间字符串 (如 "2024-01-01 12:00:00")

        Returns:
            操作结果字典
        """
        def _do_set():
            from PyQt6.QtWidgets import QDateTimeEdit
            from PyQt6.QtCore import QDateTime

            widget = self.find_widget(object_name, QDateTimeEdit)
            if widget is None:
                return {"success": False, "error": f"控件未找到: {object_name}"}

            dt = QDateTime.fromString(value, "yyyy-MM-dd HH:mm:ss")
            if not dt.isValid():
                return {"success": False, "error": f"无效的日期时间格式: {value}"}

            widget.setDateTime(dt)
            return {
                "success": True,
                "widget": object_name,
                "datetime": value
            }

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== ========== ==========
    # ========== QDial 支持 ==========
    # ========== ========== ==========

    def get_dial_value(self, object_name: str) -> Dict[str, Any]:
        """
        获取旋钮控件的值

        Args:
            object_name: 控件 objectName

        Returns:
            包含旋钮值的结果字典
        """
        from PyQt6.QtWidgets import QDial

        widget = self.find_widget(object_name, QDial)
        if widget is None:
            return {"success": False, "error": f"控件未找到: {object_name}"}

        try:
            return {
                "success": True,
                "widget": object_name,
                "value": widget.value(),
                "minimum": widget.minimum(),
                "maximum": widget.maximum()
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def set_dial_value(self, object_name: str, value: int) -> Dict[str, Any]:
        """
        设置旋钮控件的值（线程安全）

        Args:
            object_name: 控件 objectName
            value: 要设置的值

        Returns:
            操作结果字典
        """
        def _do_set():
            from PyQt6.QtWidgets import QDial

            widget = self.find_widget(object_name, QDial)
            if widget is None:
                return {"success": False, "error": f"控件未找到: {object_name}"}

            widget.setValue(value)
            return {
                "success": True,
                "widget": object_name,
                "value": widget.value()
            }

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ========== ========== ==========
    # ========== QScrollBar 支持 ==========
    # ========== ========== ==========

    def get_scrollbar_value(self, object_name: str) -> Dict[str, Any]:
        """
        获取滚动条的值

        Args:
            object_name: 控件 objectName

        Returns:
            包含滚动条值的结果字典
        """
        from PyQt6.QtWidgets import QScrollBar

        widget = self.find_widget(object_name, QScrollBar)
        if widget is None:
            return {"success": False, "error": f"控件未找到: {object_name}"}

        try:
            return {
                "success": True,
                "widget": object_name,
                "value": widget.value(),
                "minimum": widget.minimum(),
                "maximum": widget.maximum(),
                "pageStep": widget.pageStep()
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def set_scrollbar_value(self, object_name: str, value: int) -> Dict[str, Any]:
        """
        设置滚动条的值（线程安全）

        Args:
            object_name: 控件 objectName
            value: 要设置的值

        Returns:
            包含设置结果的结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.set_scrollbar_value - {object_name} = {value}")

        def _do_set():
            from PyQt6.QtWidgets import QScrollBar

            widget = self.find_widget(object_name, QScrollBar)
            if widget is None:
                error_msg = f"滚动条未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.set_scrollbar_value - {error_msg}")
                return {"success": False, "error": error_msg}

            # 验证值范围
            min_val = widget.minimum()
            max_val = widget.maximum()
            if value < min_val or value > max_val:
                error_msg = f"值超出范围 [{min_val}, {max_val}]: {value}"
                _safe_print(f" DEBUG: MCPIntegration.set_scrollbar_value - {error_msg}")
                return {"success": False, "error": error_msg}

            widget.setValue(value)
            _safe_print(f" DEBUG: MCPIntegration.set_scrollbar_value - 成功")
            return {"success": True, "widget": object_name, "value": value}

        try:
            return self._run_on_gui_thread(_do_set)
        except Exception as e:
            error_msg = f"设置失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.set_scrollbar_value - {error_msg}")
            return {"success": False, "error": error_msg}

    # ========== Sprint 1: 模态对话框与焦点管理 ==========

    def find_modal_dialog(self) -> Dict[str, Any]:
        """
        检测是否存在模态对话框

        模态对话框会阻塞父窗口，检测当前是否有活动的模态对话框。

        Returns:
            包含对话框信息的字典
        """
        _safe_print(f" DEBUG: MCPIntegration.find_modal_dialog - 开始检测")

        from PyQt6.QtWidgets import QApplication, QDialog
        from PyQt6.QtCore import Qt

        try:
            # 获取顶层窗口（可能包含模态对话框）
            app = QApplication.instance()
            if not app:
                return {"success": False, "error": "无法获取 QApplication 实例"}

            # 查找所有活动的模态对话框
            modal_dialogs = []
            for widget in app.topLevelWidgets():
                if isinstance(widget, QDialog):
                    # 检查对话框是否可见且是模态
                    if widget.isVisible() and widget.windowModality() == Qt.WindowModality.WindowModal:
                        modal_dialogs.append({
                            "objectName": widget.objectName() or "",
                            "windowTitle": widget.windowTitle(),
                            "className": widget.__class__.__name__
                        })

            _safe_print(f" DEBUG: MCPIntegration.find_modal_dialog - 找到 {len(modal_dialogs)} 个模态对话框")
            return {
                "success": True,
                "has_modal": len(modal_dialogs) > 0,
                "dialogs": modal_dialogs,
                "count": len(modal_dialogs)
            }
        except Exception as e:
            error_msg = f"检测模态对话框失败: {str(e)}"
            _safe_print(f" DEBUG: MCPIntegration.find_modal_dialog - {error_msg}")
            return {"success": False, "error": error_msg}

    def accept_dialog(self, object_name: str = None) -> Dict[str, Any]:
        """
        确认/关闭对话框（点击确定/OK按钮）

        Args:
            object_name: 对话框的 objectName（可选，如果不指定则关闭第一个找到的模态对话框）

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.accept_dialog - {object_name or '自动查找'}")

        from PyQt6.QtWidgets import QApplication, QDialog
        from PyQt6.QtCore import QMetaObject
        from PyQt6.QtCore import Qt as QtCore

        try:
            app = QApplication.instance()
            if not app:
                return {"success": False, "error": "无法获取 QApplication 实例"}

            target_dialog = None

            if object_name:
                # 查找指定名称的对话框
                for widget in app.topLevelWidgets():
                    if isinstance(widget, QDialog) and widget.objectName() == object_name:
                        if widget.isVisible():
                            target_dialog = widget
                            break
            else:
                # 查找第一个可见的模态对话框
                for widget in app.topLevelWidgets():
                    if isinstance(widget, QDialog) and widget.isVisible():
                        target_dialog = widget
                        break

            if not target_dialog:
                return {"success": False, "error": "未找到活动对话框"}

            # 使用 QMetaObject.invokeMethod 配合 QueuedConnection
            # 这会在主线程的事件队列中添加调用，即使主线程被 exec() 阻塞也能工作
            dialog_name = target_dialog.objectName() or ""
            QMetaObject.invokeMethod(
                target_dialog,
                "accept",
                QtCore.ConnectionType.QueuedConnection
            )

            _safe_print(f" DEBUG: MCPIntegration.accept_dialog - 已安排关闭对话框")
            return {
                "success": True,
                "dialog": dialog_name,
                "action": "accepted"
            }
        except Exception as e:
            error_msg = f"确认对话框失败: {str(e)}"
            _safe_print(f" DEBUG: MCPIntegration.accept_dialog - {error_msg}")
            return {"success": False, "error": error_msg}

    def reject_dialog(self, object_name: str = None) -> Dict[str, Any]:
        """
        取消/关闭对话框（点击取消/Cancel按钮或关闭按钮）

        Args:
            object_name: 对话框的 objectName（可选，如果不指定则关闭第一个找到的模态对话框）

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.reject_dialog - {object_name or '自动查找'}")

        from PyQt6.QtWidgets import QApplication, QDialog
        from PyQt6.QtCore import QMetaObject
        from PyQt6.QtCore import Qt as QtCore

        try:
            app = QApplication.instance()
            if not app:
                return {"success": False, "error": "无法获取 QApplication 实例"}

            target_dialog = None

            if object_name:
                for widget in app.topLevelWidgets():
                    if isinstance(widget, QDialog) and widget.objectName() == object_name:
                        if widget.isVisible():
                            target_dialog = widget
                            break
            else:
                for widget in app.topLevelWidgets():
                    if isinstance(widget, QDialog) and widget.isVisible():
                        target_dialog = widget
                        break

            if not target_dialog:
                return {"success": False, "error": "未找到活动对话框"}

            # 使用 QMetaObject.invokeMethod 配合 QueuedConnection
            # 这会在主线程的事件队列中添加调用，即使主线程被 exec() 阻塞也能工作
            dialog_name = target_dialog.objectName() or ""
            QMetaObject.invokeMethod(
                target_dialog,
                "reject",
                QtCore.ConnectionType.QueuedConnection
            )

            _safe_print(f" DEBUG: MCPIntegration.reject_dialog - 已安排关闭对话框")
            return {
                "success": True,
                "dialog": dialog_name,
                "action": "rejected"
            }
        except Exception as e:
            error_msg = f"取消对话框失败: {str(e)}"
            _safe_print(f" DEBUG: MCPIntegration.reject_dialog - {error_msg}")
            return {"success": False, "error": error_msg}

    def get_focus_widget(self) -> Dict[str, Any]:
        """
        获取当前焦点控件

        Returns:
            包含焦点控件信息的字典
        """
        _safe_print(f" DEBUG: MCPIntegration.get_focus_widget - 开始获取")

        from PyQt6.QtWidgets import QApplication

        try:
            app = QApplication.instance()
            if not app:
                return {"success": False, "error": "无法获取 QApplication 实例"}

            focused_widget = app.focusWidget()

            if not focused_widget:
                return {"success": True, "has_focus": False, "widget": None}

            # 获取控件信息
            widget_info = {
                "objectName": focused_widget.objectName() or "",
                "className": focused_widget.__class__.__name__,
                "visible": focused_widget.isVisible(),
                "enabled": focused_widget.isEnabled()
            }

            _safe_print(f" DEBUG: MCPIntegration.get_focus_widget - {widget_info['className']}:{widget_info['objectName']}")
            return {
                "success": True,
                "has_focus": True,
                "widget": widget_info
            }
        except Exception as e:
            error_msg = f"获取焦点控件失败: {str(e)}"
            _safe_print(f" DEBUG: MCPIntegration.get_focus_widget - {error_msg}")
            return {"success": False, "error": error_msg}

    def set_focus(self, object_name: str) -> Dict[str, Any]:
        """
        强制聚焦到指定控件（线程安全）

        Args:
            object_name: 控件的 objectName

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.set_focus - {object_name}")

        def _do_set_focus():
            widget = self.find_widget(object_name)
            if widget is None:
                error_msg = f"控件未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.set_focus - {error_msg}")
                return {"success": False, "error": error_msg}

            # 尝试设置焦点
            widget.setFocus()

            # 检查是否成功获取焦点
            if widget.hasFocus():
                _safe_print(f" DEBUG: MCPIntegration.set_focus - 成功聚焦到 {object_name}")
                return {
                    "success": True,
                    "widget": object_name,
                    "has_focus": True
                }
            else:
                _safe_print(f" DEBUG: MCPIntegration.set_focus - 警告：无法聚焦到 {object_name}")
                return {
                    "success": True,
                    "widget": object_name,
                    "has_focus": False,
                    "warning": "控件可能无法获取焦点"
                }

        try:
            return self._run_on_gui_thread(_do_set_focus)
        except Exception as e:
            error_msg = f"设置焦点失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.set_focus - {error_msg}")
            return {"success": False, "error": error_msg}

    def wait_for_visible(self, object_name: str, timeout_ms: int = 5000) -> Dict[str, Any]:
        """
        等待控件可见

        Args:
            object_name: 控件的 objectName
            timeout_ms: 超时时间（毫秒），默认 5000ms

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.wait_for_visible - {object_name}, timeout={timeout_ms}ms")

        from PyQt6.QtCore import QEventLoop, QTimer
        from PyQt6.QtWidgets import QApplication

        widget = self.find_widget(object_name)
        if widget is None:
            return {"success": False, "error": f"控件未找到: {object_name}"}

        # 如果已经可见，直接返回
        if widget.isVisible():
            _safe_print(f" DEBUG: MCPIntegration.wait_for_visible - 控件已可见")
            return {
                "success": True,
                "widget": object_name,
                "visible": True,
                "waited": False
            }

        # 创建一个事件循环来等待
        loop = QEventLoop()
        check_timer = QTimer()
        check_timer.setInterval(100)  # 每 100ms 检查一次

        def check_visibility():
            if widget.isVisible():
                check_timer.stop()
                loop.quit()

        check_timer.timeout.connect(check_visibility)
        check_timer.start()

        # 设置超时
        QTimer.singleShot(timeout_ms, lambda: (check_timer.stop(), loop.quit()))

        loop.exec()

        is_visible = widget.isVisible()
        _safe_print(f" DEBUG: MCPIntegration.wait_for_visible - 结果: {is_visible}")

        return {
            "success": True,
            "widget": object_name,
            "visible": is_visible,
            "waited": True,
            "timeout": not is_visible
        }

    def wait_for_enabled(self, object_name: str, timeout_ms: int = 5000) -> Dict[str, Any]:
        """
        等待控件可用（enabled）

        Args:
            object_name: 控件的 objectName
            timeout_ms: 超时时间（毫秒），默认 5000ms

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.wait_for_enabled - {object_name}, timeout={timeout_ms}ms")

        from PyQt6.QtCore import QEventLoop, QTimer

        widget = self.find_widget(object_name)
        if widget is None:
            return {"success": False, "error": f"控件未找到: {object_name}"}

        # 如果已经可用，直接返回
        if widget.isEnabled():
            _safe_print(f" DEBUG: MCPIntegration.wait_for_enabled - 控件已可用")
            return {
                "success": True,
                "widget": object_name,
                "enabled": True,
                "waited": False
            }

        # 创建一个事件循环来等待
        loop = QEventLoop()
        check_timer = QTimer()
        check_timer.setInterval(100)  # 每 100ms 检查一次

        def check_enabled():
            if widget.isEnabled():
                check_timer.stop()
                loop.quit()

        check_timer.timeout.connect(check_enabled)
        check_timer.start()

        # 设置超时
        QTimer.singleShot(timeout_ms, lambda: (check_timer.stop(), loop.quit()))

        loop.exec()

        is_enabled = widget.isEnabled()
        _safe_print(f" DEBUG: MCPIntegration.wait_for_enabled - 结果: {is_enabled}")

        return {
            "success": True,
            "widget": object_name,
            "enabled": is_enabled,
            "waited": True,
            "timeout": not is_enabled
        }

    # ========== 键盘操作 ==========
    def send_key(self, object_name: str, key: str, modifier: str = "") -> Dict[str, Any]:
        """
        模拟键盘按键（线程安全）

        Args:
            object_name: 控件的 objectName
            key: 按键名称（如 'a', 'Enter', 'Return', 'Tab', 'Backspace', 'Delete', 'Space' 等）
            modifier: 修饰键（如 'Ctrl', 'Shift', 'Alt', 'Ctrl+Shift'）

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.send_key - {object_name}, key={key}, modifier={modifier}")

        def _do_send_key():
            from PyQt6.QtTest import QTest
            from PyQt6.QtCore import Qt

            widget = self.find_widget(object_name)
            if widget is None:
                error_msg = f"控件未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.send_key - {error_msg}")
                return {"success": False, "error": error_msg}

            # 将字符串转换为 Qt Key
            key_map = {
                'a': Qt.Key.Key_A, 'b': Qt.Key.Key_B, 'c': Qt.Key.Key_C, 'd': Qt.Key.Key_D,
                'e': Qt.Key.Key_E, 'f': Qt.Key.Key_F, 'g': Qt.Key.Key_G, 'h': Qt.Key.Key_H,
                'i': Qt.Key.Key_I, 'j': Qt.Key.Key_J, 'k': Qt.Key.Key_K, 'l': Qt.Key.Key_L,
                'm': Qt.Key.Key_M, 'n': Qt.Key.Key_N, 'o': Qt.Key.Key_O, 'p': Qt.Key.Key_P,
                'q': Qt.Key.Key_Q, 'r': Qt.Key.Key_R, 's': Qt.Key.Key_S, 't': Qt.Key.Key_T,
                'u': Qt.Key.Key_U, 'v': Qt.Key.Key_V, 'w': Qt.Key.Key_W, 'x': Qt.Key.Key_X,
                'y': Qt.Key.Key_Y, 'z': Qt.Key.Key_Z,
                '0': Qt.Key.Key_0, '1': Qt.Key.Key_1, '2': Qt.Key.Key_2, '3': Qt.Key.Key_3,
                '4': Qt.Key.Key_4, '5': Qt.Key.Key_5, '6': Qt.Key.Key_6, '7': Qt.Key.Key_7,
                '8': Qt.Key.Key_8, '9': Qt.Key.Key_9,
                'Enter': Qt.Key.Key_Return, 'Return': Qt.Key.Key_Return,
                'Tab': Qt.Key.Key_Tab, 'Backspace': Qt.Key.Key_Backspace,
                'Delete': Qt.Key.Key_Delete, 'Space': Qt.Key.Key_Space,
                'Up': Qt.Key.Key_Up, 'Down': Qt.Key.Key_Down,
                'Left': Qt.Key.Key_Left, 'Right': Qt.Key.Key_Right,
                'Home': Qt.Key.Key_Home, 'End': Qt.Key.Key_End,
                'PageUp': Qt.Key.Key_PageUp, 'PageDown': Qt.Key.Key_PageDown,
                'Escape': Qt.Key.Key_Escape, 'Esc': Qt.Key.Key_Escape,
                'F1': Qt.Key.Key_F1, 'F2': Qt.Key.Key_F2, 'F3': Qt.Key.Key_F3,
                'F4': Qt.Key.Key_F4, 'F5': Qt.Key.Key_F5, 'F6': Qt.Key.Key_F6,
                'F7': Qt.Key.Key_F7, 'F8': Qt.Key.Key_F8, 'F9': Qt.Key.Key_F9,
                'F10': Qt.Key.Key_F10, 'F11': Qt.Key.Key_F11, 'F12': Qt.Key.Key_F12,
            }

            # 转换按键名称
            if key in key_map:
                qt_key = key_map[key]
            elif len(key) == 1 and key.isalpha():
                qt_key = getattr(Qt.Key, f'Key_{key.upper()}')
            elif len(key) == 1 and key.isdigit():
                qt_key = getattr(Qt.Key, f'Key_{key}')
            else:
                error_msg = f"不支持的按键: {key}"
                _safe_print(f" DEBUG: MCPIntegration.send_key - {error_msg}")
                return {"success": False, "error": error_msg}

            # 解析修饰键
            modifiers = Qt.KeyboardModifier.NoModifier
            if modifier:
                mod_list = modifier.split('+')
                for mod in mod_list:
                    mod = mod.strip()
                    if mod.lower() == 'ctrl':
                        modifiers |= Qt.KeyboardModifier.ControlModifier
                    elif mod.lower() == 'shift':
                        modifiers |= Qt.KeyboardModifier.ShiftModifier
                    elif mod.lower() == 'alt':
                        modifiers |= Qt.KeyboardModifier.AltModifier

            # 仅当控件没有焦点时才获取焦点，避免破坏文本选区
            if not widget.hasFocus():
                widget.setFocus()

            # 发送按键事件 - 使用 QTest.keyClick
            QTest.keyClick(widget, qt_key, modifiers)

            _safe_print(f" DEBUG: MCPIntegration.send_key - 成功发送按键: {key}")
            return {
                "success": True,
                "widget": object_name,
                "key": key,
                "modifier": modifier
            }

        try:
            return self._run_on_gui_thread(_do_send_key)
        except Exception as e:
            error_msg = f"发送按键失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.send_key - {error_msg}")
            return {"success": False, "error": error_msg}

    def send_text(self, object_name: str, text: str, clear_first: bool = False) -> Dict[str, Any]:
        """
        模拟文本输入（线程安全，通过键盘事件逐字符输入）

        Args:
            object_name: 控件的 objectName
            text: 要输入的文本
            clear_first: 是否在输入前清空文本框，默认 False

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.send_text - {object_name}, text='{text}', clear_first={clear_first}")

        def _do_send_text():
            from PyQt6.QtTest import QTest
            from PyQt6.QtCore import Qt
            from PyQt6.QtWidgets import QLineEdit, QTextEdit

            widget = self.find_widget(object_name)
            if widget is None:
                error_msg = f"控件未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.send_text - {error_msg}")
                return {"success": False, "error": error_msg}

            # 先确保控件获取焦点
            widget.setFocus()

            # 如果需要先清空
            if clear_first:
                # 使用 Ctrl+A 全选然后 Delete
                QTest.keyClick(widget, Qt.Key.Key_A, Qt.KeyboardModifier.ControlModifier)
                QTest.keyClick(widget, Qt.Key.Key_Delete)

            # 判断是否包含非 ASCII 字符（中文、日文等需要 IME 输入的字符）
            has_non_ascii = any(ord(c) > 127 for c in text)

            if has_non_ascii:
                # 非 ASCII 字符无法通过 QTest.keyClicks 模拟（需要 IME 输入法）
                # 改用直接插入 + 信号触发的方式
                _safe_print(f" DEBUG: MCPIntegration.send_text - 检测到非ASCII字符，使用直接插入模式")
                if isinstance(widget, QLineEdit):
                    old_text = widget.text()
                    widget.setText(old_text + text)
                elif isinstance(widget, QTextEdit):
                    cursor = widget.textCursor()
                    cursor.insertText(text)
                    widget.setTextCursor(cursor)
                else:
                    if hasattr(widget, 'setText'):
                        old_text = widget.text() if hasattr(widget, 'text') else ''
                        widget.setText(old_text + text)
                    elif hasattr(widget, 'insert'):
                        widget.insert(text)
                    else:
                        return {"success": False, "error": f"控件不支持文本输入: {type(widget).__name__}"}
            else:
                # ASCII 文本使用 QTest.keyClicks 模拟真实键盘输入
                QTest.keyClicks(widget, text)

            _safe_print(f" DEBUG: MCPIntegration.send_text - 成功输入文本: {text}")
            return {
                "success": True,
                "widget": object_name,
                "text": text,
                "clear_first": clear_first
            }

        try:
            return self._run_on_gui_thread(_do_send_text)
        except Exception as e:
            error_msg = f"发送文本失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.send_text - {error_msg}")
            return {"success": False, "error": error_msg}

    # ========== 鼠标操作 ==========
    def double_click(self, object_name: str) -> Dict[str, Any]:
        """
        模拟鼠标双击操作（线程安全）

        Args:
            object_name: 控件的 objectName

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.double_click - {object_name}")

        def _do_double_click():
            from PyQt6.QtTest import QTest
            from PyQt6.QtCore import Qt, QPoint

            widget = self.find_widget(object_name)
            if widget is None:
                error_msg = f"控件未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.double_click - {error_msg}")
                return {"success": False, "error": error_msg}

            # 获取控件中心位置
            rect = widget.rect()
            x = rect.width() // 2
            y = rect.height() // 2

            # 使用 QTest.mouseDClick 进行双击
            QTest.mouseDClick(widget, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(x, y))

            _safe_print(f" DEBUG: MCPIntegration.double_click - 成功双击: {object_name}")
            return {
                "success": True,
                "widget": object_name,
                "action": "double_click"
            }

        try:
            return self._run_on_gui_thread(_do_double_click)
        except Exception as e:
            error_msg = f"双击失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.double_click - {error_msg}")
            return {"success": False, "error": error_msg}

    def right_click(self, object_name: str) -> Dict[str, Any]:
        """
        模拟鼠标右键点击操作（线程安全）

        Args:
            object_name: 控件的 objectName

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.right_click - {object_name}")

        def _do_right_click():
            from PyQt6.QtTest import QTest
            from PyQt6.QtCore import Qt, QPoint

            widget = self.find_widget(object_name)
            if widget is None:
                error_msg = f"控件未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.right_click - {error_msg}")
                return {"success": False, "error": error_msg}

            # 获取控件中心位置
            rect = widget.rect()
            x = rect.width() // 2
            y = rect.height() // 2

            # 使用 QTest.mouseClick 进行右键点击
            QTest.mouseClick(widget, Qt.MouseButton.RightButton, Qt.KeyboardModifier.NoModifier, QPoint(x, y))

            _safe_print(f" DEBUG: MCPIntegration.right_click - 成功右键点击: {object_name}")
            return {
                "success": True,
                "widget": object_name,
                "action": "right_click"
            }

        try:
            return self._run_on_gui_thread(_do_right_click)
        except Exception as e:
            error_msg = f"右键点击失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.right_click - {error_msg}")
            return {"success": False, "error": error_msg}

    def show_context_menu(self, object_name: str) -> Dict[str, Any]:
        """
        触发/显示目标控件的上下文菜单（线程安全）

        Args:
            object_name: 控件的 objectName

        Returns:
            操作结果字典
        """
        _safe_print(f" DEBUG: MCPIntegration.show_context_menu - {object_name}")

        def _do_show_menu():
            from PyQt6.QtCore import Qt, QPointF
            from PyQt6.QtGui import QContextMenuEvent

            widget = self.find_widget(object_name)
            if widget is None:
                error_msg = f"控件未找到: {object_name}"
                _safe_print(f" DEBUG: MCPIntegration.show_context_menu - {error_msg}")
                return {"success": False, "error": error_msg}

            # 获取控件中心位置
            rect = widget.rect()
            x = rect.width() // 2
            y = rect.height() // 2
            global_pos = widget.mapToGlobal(QPointF(x, y).toPoint())

            # 创建并发送 QContextMenuEvent
            event = QContextMenuEvent(
                QContextMenuEvent.Reason.Mouse,
                QPointF(x, y).toPoint(),
                global_pos
            )

            # 发送上下文菜单事件
            if widget.contextMenuPolicy() == Qt.ContextMenuPolicy.DefaultContextMenu:
                from PyQt6.QtWidgets import QApplication
                QApplication.instance().postEvent(widget, event)
                _safe_print(f" DEBUG: MCPIntegration.show_context_menu - 已发送 QContextMenuEvent")
            else:
                _safe_print(f" DEBUG: MCPIntegration.show_context_menu - 控件使用非默认上下文菜单策略: {widget.contextMenuPolicy()}")

            _safe_print(f" DEBUG: MCPIntegration.show_context_menu - 成功触发上下文菜单: {object_name}")
            return {
                "success": True,
                "widget": object_name,
                "action": "show_context_menu"
            }

        try:
            return self._run_on_gui_thread(_do_show_menu)
        except Exception as e:
            error_msg = f"触发上下文菜单失败: {str(e)}"
            _safe_print(f"🐞 DEBUG: MCPIntegration.show_context_menu - {error_msg}")
            return {"success": False, "error": error_msg}
