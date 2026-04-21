# PyQt6 GUI Automation

让 AI Agent 能够精确操作 PyQt6 应用程序界面控件的工具，通过 MCP (Model Context Protocol) 集成实现 **100% 精确**的控件定位和操作，无需坐标猜测。

## 核心特性

- **精确控件定位**：通过 `objectName` 属性精确定位控件，100% 可靠
- **线程安全**：所有 GUI 操作通过信号/槽机制安全转发到主线程
- **双通信模式**：支持直接调用（同进程）和 HTTP API（跨进程）
- **全面控件支持**：50+ 方法，覆盖所有主流 PyQt6 控件
- **AI Agent 集成**：通过 MCP Server 与 AI Agent 无缝协作

## 支持的控件

| 控件类型 | 方法数量 | 说明 |
|---------|---------|------|
| QLineEdit | 4 | 单行文本输入 |
| QTextEdit | 4 | 多行文本编辑 |
| QLabel | 2 | 文本/图片显示 |
| QPushButton | 1 | 按钮点击 |
| QCheckBox | 2 | 复选框 |
| QRadioButton | 2 | 单选按钮 |
| QComboBox | 5 | 下拉框 |
| QSpinBox | 3 | 数字输入 |
| QSlider | 2 | 滑块 |
| QProgressBar | 2 | 进度条 |
| QTableWidget | 8 | 表格 |
| QTabWidget | 4 | 标签页 |
| QListWidget | 4 | 列表 |
| QTreeWidget | 3 | 树形控件 |
| QDateTimeEdit | 2 | 日期时间 |
| QDial | 2 | 旋钮 |
| QScrollBar | 2 | 滚动条 |

## 快速开始

### 1. 安装依赖

```bash
# Python 依赖
pip install PyQt6 Flask

# Node.js 依赖 (用于 MCP Server)
cd mcp-server
npm install --registry=https://registry.npmmirror.com
```

### 2. 集成到 PyQt6 应用

修改你的 PyQt6 主窗口：

```python
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backend.mcp_integration import MCPIntegration

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        # 创建控件并设置 objectName
        self.input_field = QLineEdit()
        self.input_field.setObjectName("input_field")
        self.submit_button = QPushButton("提交")
        self.submit_button.setObjectName("submit_button")

        # 嵌入 MCP 集成
        self.mcp = MCPIntegration(self)

        # 可选：启用 HTTP API Server
        self.mcp.enable_api_server(host='127.0.0.1', port=5000)
```

### 3. 使用示例

**直接调用模式**（同进程测试）：
```python
mcp = window.mcp
mcp.set_text("username", "admin")
mcp.click_button("login_button")
result = mcp.get_text("status_label")
```

**HTTP API 模式**（远程 AI Agent）：
```bash
# 列出所有控件
curl http://localhost:5000/api/widget/list

# 点击按钮
curl -X POST http://localhost:5000/api/widget/click_button \
  -H "Content-Type: application/json" \
  -d '{"object_name":"submit_button"}'

# 设置文本
curl -X POST http://localhost:5000/api/widget/set_text \
  -H "Content-Type: application/json" \
  -d '{"object_name":"username","text":"admin"}'
```

## 项目结构

```
pyqt6-gui-automation/
├── SKILL.md                    # Skill 完整定义（Agent 使用）
├── README.md                   # 本文件
├── api-reference.md            # API 完整参考
├── integration-guide.md        # 集成详细指南
├── examples/                   # 使用示例
│   └── basic-automation.md    # 基础自动化示例
├── backend/                    # Python 运行时
│   ├── mcp_integration.py     # 核心 MCPIntegration 类
│   └── api_server/            # Flask HTTP API Server
│       ├── api_server.py
│       ├── routes/
│       └── websocket/
└── mcp-server/                # Node.js MCP Server
    ├── index.js               # 入口文件
    ├── pyqt6-tools.js         # 55 个工具定义
    ├── http_client.js         # HTTP 请求客户端
    └── package.json           # 依赖声明
```

## 工作原理

### 通信架构

```
AI Agent → HTTP POST → Flask API Server → MCPIntegration → Qt 控件
                ↓
          WebSocket (实时事件)
```

### 核心组件

1. **MCPIntegration**：嵌入 PyQt6 应用的集成层
2. **APIServer**：Flask HTTP 服务器，提供 RESTful API
3. **WebSocket Server**：实时事件推送（控件状态变化）
4. **MCP Server**：Node.js 实现，标准化 AI Agent 接口

## 命名规范

为控件设置 `objectName` 时请遵循以下规范：

| 控件类型 | objectName 示例 | 后缀 |
|---------|----------------|-----|
| QLineEdit | `username_input` | `_input` |
| QPushButton | `submit_button` | `_button` |
| QCheckBox | `agree_checkbox` | `_checkbox` |
| QComboBox | `country_combo` | `_combo` |
| QTableWidget | `data_table` | `_table` |
| QListWidget | `file_list` | `_list` |
| QTabWidget | `main_tabs` | `_tabs` |

**注意**：`objectName` 必须使用 ASCII 字符，不要使用中文或特殊字符。

## 测试验证

经过 **6 轮洁净室测试**，100+ 控件项目 **117/117 (100%)** 通过率：

- 基础控件操作：QLineEdit, QPushButton, QCheckBox
- 复杂控件操作：QTableWidget, QTabWidget, QComboBox
- 线程安全验证：跨线程 GUI 操作无崩溃
- 中文输入支持：非 ASCII 字符正常处理

## 与 AI Agent 集成

### Claude Code 集成

1. 将 `runtime/backend/` 复制到你的项目
2. 修改主窗口代码（如上所示）
3. 配置 MCP Server：
   ```bash
   cd mcp-server
   npm install
   PYQT6_API_URL=http://127.0.0.1:5000 node index.js
   ```

### 自定义 Agent 集成

通过 HTTP API 与任何 AI Agent 集成：

```python
import requests

# 健康检查
requests.get("http://localhost:5000/api/app/health")

# 执行操作
requests.post("http://localhost:5000/api/widget/click_button", 
    json={"object_name": "my_button"})
```

## 许可证

MIT License

## 更新日志

### v2.3.0 (2026-04-21)
- 架构改进 - 自包含 Skill
- 所有运行时代码打包进 `runtime/` 目录
- Agent 操作指南明确从 `runtime/` 复制文件流程

### v2.2.1 (2026-04-21)
- P0: Qt 线程安全修复 - 26 个控件方法使用 `_run_on_gui_thread()`
- P0: 截图改用 `main_window.grab()` 替代对象查找
- P1: Windows cp1252 编码安全
- 测试：6 轮洁净室测试 117/117 (100%)

### v2.0.0
- HTTP API Server 模式（Flask + WebSocket）
- 模态对话框、焦点管理、键盘鼠标操作
- 方法总数扩展到 64 个
