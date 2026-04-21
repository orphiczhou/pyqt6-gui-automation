"""
Flask API 服务器 - 主服务器模块
提供 RESTful API 和 WebSocket 支持
"""

import sys
import logging
from typing import Optional

# Windows 控制台编码修复
if sys.platform == 'win32':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except:
        pass

# PyQt6 相关导入
from PyQt6.QtCore import QObject, QThread, pyqtSignal

# 安全打印函数（处理编码问题）——必须在其他 import 之前定义，因为后续 import 可能使用它
def safe_print(*args, **kwargs):
    """安全的打印函数，处理 Windows 编码问题"""
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        # 编码失败时使用 ASCII 替换
        ascii_args = []
        for arg in args:
            if isinstance(arg, str):
                ascii_args.append(arg.encode('ascii', 'replace').decode('ascii'))
            else:
                ascii_args.append(str(arg).encode('ascii', 'replace').decode('ascii'))
        print(*ascii_args, **kwargs)

# Flask 相关导入
try:
    from flask import Flask, jsonify, request
    from flask_cors import CORS
    from flask_socketio import SocketIO
    FLASK_AVAILABLE = True
except ImportError as e:
    safe_print("DEBUG: [API Server] Flask import failed:", str(e))
    FLASK_AVAILABLE = False
    Flask = None
    CORS = None
    SocketIO = None

# 配置日志
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


# ============ 全局变量 ============

_mcp_instance = None  # 存储 MCP 实例
_app = None  # Flask 应用实例
_socketio = None  # SocketIO 实例
_flask_thread = None  # Flask 线程实例


# ============ 辅助函数 ============

def get_mcp_instance():
    """获取 MCP 实例（供路由和事件处理器使用）"""
    safe_print("DEBUG: [API Server] Getting MCP instance")
    return _mcp_instance


def set_mcp_instance(instance):
    """设置 MCP 实例"""
    global _mcp_instance
    safe_print("DEBUG: [API Server] Setting MCP instance:", instance)
    _mcp_instance = instance


def initialize_flask_app():
    """初始化 Flask 应用和 SocketIO"""
    global _app, _socketio

    safe_print("DEBUG: [API Server] Initializing Flask application")

    if not FLASK_AVAILABLE:
        error_msg = "Flask not installed, cannot initialize server"
        safe_print("DEBUG: [API Server]", error_msg)
        raise ImportError(error_msg)

    try:
        # 创建 Flask 应用
        _app = Flask(__name__)
        _app.config['SECRET_KEY'] = 'mcp-server-secret-key'

        safe_print("DEBUG: [API Server] Flask application created successfully")

        # 初始化 CORS
        CORS(_app, resources={
            r"/*": {
                "origins": "*",
                "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS"],
                "allow_headers": ["Content-Type", "Authorization"]
            }
        })
        safe_print("DEBUG: [API Server] CORS initialized successfully")

        # 初始化 SocketIO (使用 threading 异步模式，无额外依赖)
        _socketio = SocketIO(
            _app,
            cors_allowed_origins="*",
            async_mode='threading',
            logger=False,
            engineio_logger=False
        )
        safe_print("DEBUG: [API Server] SocketIO initialized successfully (threading mode)")

        # 设置基本路由
        _setup_routes()

        # 设置 SocketIO 事件
        _setup_socketio_events()

        return _app, _socketio

    except Exception as e:
        error_msg = f"Failed to initialize Flask application: {e}"
        safe_print("DEBUG: [API Server]", error_msg)
        raise


def _setup_routes():
    """设置 Flask 路由（占位符 - 后续从 routes 模块导入））"""
    safe_print("DEBUG: [API Server] Setting up routes")

    try:
        @_app.route('/')
        def index():
            """主页 - 返回服务器状态"""
            safe_print("DEBUG: [API Server] Accessing home page")
            return jsonify({
                'status': 'running',
                'service': 'MCP API Server',
                'version': '1.0.0'
            })

        @_app.route('/health')
        def health():
            """健康检查端点"""
            safe_print("DEBUG: [API Server] Health check")
            return jsonify({'status': 'healthy'})

        @_app.route('/api/status')
        def api_status():
            """API 状态端点"""
            safe_print("DEBUG: [API Server] API status check")
            return jsonify({
                'server': 'MCP API Server',
                'status': 'active',
                'mcp_instance': _mcp_instance is not None
            })

        # 导入并注册路由模块
        try:
            from .routes import setup_app_routes
            setup_app_routes(_app)
            safe_print("DEBUG: [API Server] App routes registered")
        except Exception as e:
            safe_print(f"DEBUG: [API Server] Failed to register app routes: {e}")

        try:
            from .routes.widget_routes import setup_widget_routes
            setup_widget_routes(_app)
            safe_print("DEBUG: [API Server] Widget routes registered")
        except Exception as e:
            safe_print(f"DEBUG: [API Server] Failed to register widget routes: {e}")

        try:
            from .routes.batch_routes import setup_batch_routes
            setup_batch_routes(_app)
            safe_print("DEBUG: [API Server] Batch routes registered")
        except Exception as e:
            safe_print(f"DEBUG: [API Server] Failed to register batch routes: {e}")

        safe_print("DEBUG: [API Server] Basic routes setup completed")

    except Exception as e:
        error_msg = f"Failed to setup routes: {e}"
        safe_print("DEBUG: [API Server]", error_msg)
        raise


def _setup_socketio_events():
    """设置 SocketIO 事件（占位符 - 后续从 websocket 模块导入））"""
    safe_print("DEBUG: [API Server] Setting up SocketIO events")

    try:
        @_socketio.on('connect')
        def handle_connect():
            """处理客户端连接"""
            safe_print("DEBUG: [API Server] Client connected:", request.sid)
            return {'status': 'connected'}

        @_socketio.on('disconnect')
        def handle_disconnect():
            """处理客户端断开"""
            safe_print("DEBUG: [API Server] Client disconnected:", request.sid)

        @_socketio.on('ping')
        def handle_ping(data):
            """处理 ping 事件"""
            safe_print("DEBUG: [API Server] Received ping:", data)
            return {'status': 'pong'}

        # TODO: 后续从这里导入 WebSocket 事件处理
        # from backend.api_server.websocket import setup_events
        # setup_events(_socketio)

        safe_print("DEBUG: [API Server] Basic SocketIO events setup completed")

    except Exception as e:
        error_msg = f"Failed to setup SocketIO events: {e}"
        safe_print("DEBUG: [API Server]", error_msg)
        raise


# ============ FlaskThread 类 ============

class FlaskThread(QThread):
    """
    Flask 服务器线程
    在单独的线程中运行 Flask 应用
    """

    def __init__(self, app, socketio, host='127.0.0.1', port=5000, parent=None):
        super().__init__(parent)
        self.app = app
        self.socketio = socketio
        self.host = host
        self.port = port
        self._running = False
        safe_print("DEBUG: [FlaskThread] Initializing - host:", host, "port:", port)

    def run(self):
        """运行 Flask 服务器"""
        safe_print("DEBUG: [FlaskThread] Starting server thread")
        self._running = True

        try:
            if not FLASK_AVAILABLE:
                error_msg = "Flask not installed, cannot start server"
                safe_print("DEBUG: [FlaskThread]", error_msg)
                return

            # 使用 SocketIO 运行服务器
            safe_print("DEBUG: [FlaskThread] Starting server on", f"{self.host}:{self.port}")
            self.socketio.run(
                self.app,
                host=self.host,
                port=self.port,
                debug=False,
                use_reloader=False,
                log_output=True
            )

        except Exception as e:
            error_msg = f"Flask server run failed: {e}"
            safe_print("DEBUG: [FlaskThread]", error_msg)
            logger.error(error_msg, exc_info=True)
        finally:
            self._running = False
            safe_print("DEBUG: [FlaskThread] Server thread stopped")

    def is_running(self):
        """检查服务器是否正在运行"""
        return self._running

    def stop(self):
        """停止服务器线程"""
        safe_print("DEBUG: [FlaskThread] Requesting server stop")
        self._running = False
        # SocketIO 会在主线程结束时自动停止


# ============ APIServer 类 ============

class APIServer(QObject):
    """
    Flask API 服务器管理器
    管理 Flask 应用的启动和停止
    """

    # 信号定义
    server_started = pyqtSignal(str, int)  # (host, port)
    server_stopped = pyqtSignal()
    server_error = pyqtSignal(str)  # error_message

    def __init__(self, parent=None):
        super().__init__(parent)
        self.host = '127.0.0.1'
        self.port = 5000
        self._thread: Optional[FlaskThread] = None
        self._initialized = False
        safe_print("DEBUG: [APIServer] Initializing API server")

    def initialize(self):
        """初始化 Flask 应用"""
        safe_print("DEBUG: [APIServer] Starting initialization")

        if self._initialized:
            safe_print("DEBUG: [APIServer] Already initialized, skipping")
            return True

        try:
            initialize_flask_app()
            self._initialized = True
            safe_print("DEBUG: [APIServer] Initialization successful")
            return True

        except ImportError as e:
            error_msg = f"Initialization failed - missing dependency: {e}"
            safe_print("DEBUG: [APIServer]", error_msg)
            self.server_error.emit(error_msg)
            return False

        except Exception as e:
            error_msg = f"Initialization failed: {e}"
            safe_print("DEBUG: [APIServer]", error_msg)
            logger.error(error_msg, exc_info=True)
            self.server_error.emit(error_msg)
            return False

    def start(self, host='127.0.0.1', port=5000):
        """
        启动 API 服务器

        Args:
            host: 服务器主机地址
            port: 服务器端口
        """
        safe_print("DEBUG: [APIServer] Received start request - host:", host, "port:", port)

        # 检查是否已经运行
        if self._thread is not None and self._thread.is_running():
            error_msg = f"Server already running: {self.host}:{self.port}"
            safe_print("DEBUG: [APIServer]", error_msg)
            self.server_error.emit(error_msg)
            return False

        # 初始化 Flask 应用
        if not self._initialized:
            if not self.initialize():
                error_msg = "Initialization failed, cannot start server"
                safe_print("DEBUG: [APIServer]", error_msg)
                self.server_error.emit(error_msg)
                return False

        try:
            # 更新配置
            self.host = host
            self.port = port

            # 创建并启动 Flask 线程
            safe_print("DEBUG: [APIServer] Creating Flask thread")
            self._thread = FlaskThread(_app, _socketio, host, port, self)

            # 连接线程信号
            self._thread.started.connect(self._on_thread_started)
            self._thread.finished.connect(self._on_thread_finished)

            # 启动线程
            self._thread.start()
            safe_print("DEBUG: [APIServer] Flask thread started")

            # 发出服务器启动信号
            self.server_started.emit(host, port)

            return True

        except Exception as e:
            error_msg = f"Failed to start server: {e}"
            safe_print("DEBUG: [APIServer]", error_msg)
            logger.error(error_msg, exc_info=True)
            self.server_error.emit(error_msg)
            return False

    def stop(self):
        """停止 API 服务器"""
        safe_print("DEBUG: [APIServer] Received stop request")

        if self._thread is None:
            safe_print("DEBUG: [APIServer] Server not running")
            return True

        try:
            # 停止线程
            self._thread.stop()
            self._thread.wait(5000)  # 等待最多 5 秒

            if self._thread.isRunning():
                safe_print("DEBUG: [APIServer] Force terminating thread")
                self._thread.terminate()
                self._thread.wait()

            self._thread = None

            safe_print("DEBUG: [APIServer] Server stopped")
            self.server_stopped.emit()

            return True

        except Exception as e:
            error_msg = f"Failed to stop server: {e}"
            safe_print("DEBUG: [APIServer]", error_msg)
            logger.error(error_msg, exc_info=True)
            self.server_error.emit(error_msg)
            return False

    def is_running(self):
        """检查服务器是否正在运行"""
        return self._thread is not None and self._thread.is_running()

    def _on_thread_started(self):
        """线程启动回调"""
        safe_print("DEBUG: [APIServer] Flask thread started (callback)")

    def _on_thread_finished(self):
        """线程结束回调"""
        safe_print("DEBUG: [APIServer] Flask thread finished (callback)")
        self.server_stopped.emit()


# ============ 测试代码 ============

if __name__ == '__main__':
    safe_print("DEBUG: [API Server] Direct run - test mode")

    if not FLASK_AVAILABLE:
        safe_print("ERROR: Flask not installed, please run: pip install flask flask-cors flask-socketio eventlet")
        sys.exit(1)

    try:
        from PyQt6.QtWidgets import QApplication

        # 创建 Qt 应用
        app = QApplication(sys.argv)

        # 创建 API 服务器
        api_server = APIServer()

        # 连接信号
        api_server.server_started.connect(lambda h, p: safe_print("SUCCESS: Server started:", f"{h}:{p}"))
        api_server.server_stopped.connect(lambda: safe_print("SUCCESS: Server stopped"))
        api_server.server_error.connect(lambda e: safe_print("ERROR: Server error:", e))

        # 启动服务器
        if api_server.start(host='127.0.0.1', port=5000):
            safe_print("DEBUG: [API Server] Server started successfully")
            safe_print("DEBUG: [API Server] Press Ctrl+C to stop server")

            # 运行 Qt 应用
            sys.exit(app.exec())
        else:
            safe_print("ERROR: Server start failed")
            sys.exit(1)

    except ImportError as e:
        safe_print("ERROR: PyQt6 not installed:", e)
        sys.exit(1)
    except KeyboardInterrupt:
        safe_print("\nDEBUG: [API Server] Received interrupt signal, stopping server")
        if api_server.is_running():
            api_server.stop()
        sys.exit(0)
    except Exception as e:
        safe_print("ERROR: Runtime error:", e)
        import traceback
        traceback.print_exc()
        sys.exit(1)
