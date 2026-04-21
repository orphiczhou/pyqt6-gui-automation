---
name: pyqt6-gui-automation
description: Use when the user needs to automate, test, or debug PyQt6 applications through GUI controls, or when the user mentions PyQt6 GUI automation, programmatic interface operation, or widget testing
---

# PyQt6 GUI Automation - AI Agent 界面自动化 Skill

让 AI Agent 能够精确操作 PyQt6 应用程序的界面控件，100% 精确，无需坐标猜测。

## 核心概念

### 工作原理

通过 **HTTP API** 通信实现 AI Agent 与 PyQt6 应用的交互。MCPIntegration 类嵌入在 PyQt6 应用进程中，Flask API Server 在独立线程中运行。

**通信流程（HTTP API 模式）**：
```
AI Agent → HTTP POST → Flask API Server (嵌入在 PyQt6 进程中) → MCPIntegration → Qt 控件 → JSON 响应
```

**直接调用模式（同进程测试）**：
```
测试脚本 → mcp = window.mcp → mcp.click_button("btn") → Qt 控件 → 返回结果
```

**控件查找**：`find_widget` 使用 `findChildren(QWidget, object_name)` 全量搜索所有后代控件，不限层级和布局嵌套。

### 三大关键要素

1. **objectName 属性** - 为控件设置唯一标识
2. **MCPIntegration 类** - 嵌入到应用中的集成层
3. **HTTP API Server** - Flask 线程提供 RESTful 接口（推荐）

## 快速开始

### 前提条件
- 有一个集成了 MCP 的 PyQt6 应用正在运行，且 API Server 已启动

### 基础操作（HTTP API）
```bash
# 列出所有控件
curl http://localhost:5000/api/widget/list

# 点击按钮
curl -X POST http://localhost:5000/api/widget/click_button -H "Content-Type: application/json" -d '{"object_name":"submit_button"}'

# 设置文本
curl -X POST http://localhost:5000/api/widget/set_text -H "Content-Type: application/json" -d '{"object_name":"username","text":"admin"}'
```

### 基础操作（直接调用）
```python
# 在测试脚本中直接使用
mcp = window.mcp
mcp.click_button("submit_button")
mcp.set_text("username", "admin")
result = mcp.get_text("username")
```

### 核心能力

| 能力 | 说明 | 精度 |
|------|------|------|
| 控件定位 | 通过 `objectName` 精确定位控件 | 100% |
| 控件操作 | 直接调用 PyQt6 API 方法 | 100% |
| 状态读取 | 读取程序内部状态 | 100% |
| 通信机制 | HTTP API（远程）/ 直接调用（本地） | 稳定 |

## 集成指南

### Skill 目录结构

本 Skill 是**自包含**的，所有运行时代码都在 Skill 目录的 `runtime/` 子目录中：

```
.claude/skills/pyqt6-gui-automation/
├── SKILL.md                          ← 你正在读的这个文件
├── api-reference.md                  ← 完整 API 参考
├── runtime/                          ← 运行时代码（需复制到目标项目）
│   ├── backend/                      ← Python 运行时
│   │   ├── mcp_integration.py        ← 核心集成类 MCPIntegration
│   │   └── api_server/               ← Flask HTTP API Server
│   │       ├── api_server.py
│   │       ├── routes/               ← REST API 路由
│   │       └── utils/
│   └── mcp-server/                   ← Node.js MCP Server（可选）
│       ├── index.js                  ← MCP Server 入口
│       ├── pyqt6-tools.js            ← 55 个工具定义
│       ├── http_client.js            ← HTTP 请求客户端
│       └── package.json              ← 依赖声明
```

### 集成步骤（Agent 操作指南）

**关键：Agent 必须从本 Skill 的 `runtime/` 目录复制文件到目标项目，不从其他任何位置。**

#### 步骤 1：定位 Skill 目录

本文件 (SKILL.md) 所在目录就是 Skill 根目录。`runtime/` 就在同级目录下。

#### 步骤 2：复制运行时代码到目标项目

```bash
# 将 runtime/backend/ 整个目录复制到目标项目根目录
cp -r <SKILL_DIR>/runtime/backend/ <目标项目>/backend/
```

复制后目标项目结构：
```
目标项目/
├── main.py              ← 用户的 PyQt6 应用（需修改）
├── backend/             ← 从 Skill runtime/ 复制来的
│   ├── mcp_integration.py
│   └── api_server/
```

#### 步骤 3：修改 main.py — 3 处修改

```python
# ① 文件顶部添加导入（在所有 import 之后）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backend.mcp_integration import MCPIntegration

# ② 为每个需要操作的控件设置 objectName（紧跟控件创建之后）
self.input_field.setObjectName("input_field")
self.submit_button.setObjectName("submit_button")
# ... 每个控件都要设置 ...

# ③ 在 MainWindow.__init__() 末尾创建 MCPIntegration
self.mcp = MCPIntegration(self)
```

#### 步骤 4（可选）：启动 HTTP API Server

```python
# 在 __init__ 末尾或独立启动文件中
self.mcp.enable_api_server(host='127.0.0.1', port=5000)
```

#### 步骤 5（可选）：配置 MCP Server

```bash
# 复制 runtime/mcp-server/ 到目标项目
cp -r <SKILL_DIR>/runtime/mcp-server/ <目标项目>/mcp-server/
cd <目标项目>/mcp-server
npm install --registry=https://registry.npmmirror.com

# 启动时设置环境变量
PYQT6_API_URL=http://127.0.0.1:5000 node index.js
```

### 最小集成示例

```python
# 修改前
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.input = QLineEdit()
        self.btn = QPushButton("提交")

# 修改后（新增 3 行）
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backend.mcp_integration import MCPIntegration

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.input = QLineEdit()
        self.input.setObjectName("input")          # 新增
        self.btn = QPushButton("提交")
        self.btn.setObjectName("btn")               # 新增
        self.mcp = MCPIntegration(self)             # 新增
```

### 完整集成教程

见：[integration-guide.md](./integration-guide.md)

## API 参考

### 基础方法（10 个）
- `click_button(object_name)` - 点击按钮
- `set_text(object_name, text)` - 设置文本（支持 QLineEdit, QTextEdit）
- `get_text(object_name)` - 获取文本（支持 QLineEdit, QTextEdit, **QLabel**）
- `clear_text(object_name)` - 清空文本
- `set_checkbox(object_name, checked)` - 设置复选框
- `get_checkbox(object_name)` - 获取复选框状态
- `set_slider(object_name, value)` - 设置滑块
- `get_slider(object_name)` - 获取滑块值
- `list_widgets()` - 列出所有控件
- `get_widget_info(object_name)` - 获取控件信息

### 扩展方法（27 个）
见：[api-reference.md](./api-reference.md)

- QComboBox（5 个）- 下拉框操作（含 `get_combobox_count`）
- QSpinBox（3 个）- 数字输入框
- QTableWidget（6 个）- 表格操作
- QTabWidget（4 个）- 标签页切换
- QRadioButton（2 个）- 单选按钮
- QProgressBar（2 个）- 进度条
- QListWidget（4 个）- 列表控件
- 视觉验证（3 个）- 截图、颜色、样式重置

## 使用场景

见：[examples/](./examples/)

### 快速示例

```python
# GUI 自动化测试（直接调用模式）
mcp = window.mcp
widgets = mcp.list_widgets()
mcp.set_text("username", "testuser")
mcp.click_button("login_button")
```

```bash
# GUI 自动化测试（HTTP API 模式）
curl http://localhost:5000/api/widget/list
curl -X POST http://localhost:5000/api/widget/set_text -d '{"object_name":"username","text":"testuser"}'
curl -X POST http://localhost:5000/api/widget/click_button -d '{"object_name":"login_button"}'
```

## 故障排查

### 控件未找到
```python
# 检查所有已注册控件
mcp.list_widgets()
# 确认目标控件的 objectName 已设置
mcp.get_widget_info("my_button")
```

### API Server 无响应
```bash
# 检查应用是否运行
tasklist | findstr python

# 检查端口占用
netstat -ano | findstr :5000
```

## objectName 命名规范

| 控件类型 | objectName 示例 | 说明 |
|---------|-----------------|------|
| QLineEdit | `username_input`, `password_input` | 输入框加 `_input` 后缀 |
| QPushButton | `submit_button`, `cancel_button` | 按钮加 `_button` 后缀 |
| QCheckBox | `agree_checkbox`, `remember_checkbox` | 复选框加 `_checkbox` 后缀 |
| QComboBox | `country_combo`, `language_combo` | 下拉框加 `_combo` 后缀 |
| QTableWidget | `data_table`, `users_table` | 表格加 `_table` 后缀 |

---

## 更新日志

### v2.3.0 (2026-04-21)
**架构改进 - 自包含 Skill**：
- 将 backend/ 和 mcp-server/ 运行时代码打包进 Skill runtime/ 目录
- SKILL.md 新增完整 Agent 操作指南，明确从 runtime/ 复制文件的流程
- Agent 不再依赖外部路径，Skill 可独立分发

### v2.2.1 (2026-04-21)
**修复（v2 洁净室 6 轮测试发现）**：
- **P0**: Qt 线程安全 — 26 个控件方法包裹 `_run_on_gui_thread()`，防止 Flask 线程直接操作 Qt 控件导致 SIGSEGV
- **P0**: `/api/app/screenshot` 改用 `main_window.grab()` 替代 objectName 查找
- **P1**: Windows cp1252 编码 — `print()` → `_safe_print()` 防止中文输出崩溃
- **P1**: pyqt6-tools.js 补齐 `app_health/app_info/app_screenshot/send_text/send_key` 工具定义
- **P1**: MCP Server `PYQT6_API_URL` 环境变量支持
- **P1**: 补齐 Table API 7 个路由 (`get_cell/set_cell/select_row/get_selected_row/get_selected_cell/get_row_count/get_column_count`)
- **P1**: 补齐 List API 2 个路由 (`add_list_item/select_list_item`)
- **测试**：6 轮洁净室测试（23 控件项目），R6 最终 117/117 (100%)

### v2.2.0 (2026-04-19)
**清理**：
- **移除文件队列模式**：删除 `backend/file_queue.py`、`mcp-functions/` 目录，统一使用 HTTP API 和直接调用两种模式
- 更新所有 Skill 文档，移除过时的 `call_mcp.py` 示例

### v2.1.1 (2026-04-19)
**修复（洁净室测试发现）**：
- **P0**: `send_text` 修复中文/非 ASCII 字符支持
- **P0**: `find_widget` 缓存类型混淆修复
- **P1**: `bool(QWidget)` 行为修正（56 处）
- **P1**: `_safe_print()` 跨平台编码安全（162 处）
- **P1**: `set_scrollbar_value` 新增方法 + 范围验证
- **测试**：100 步洁净室测试连续 2 轮 100% 通过

### v2.1.0 (2026-04-19)
**从 Smart-Ops-Term 集成中总结的修复**：
- **P0**: `find_widget` 改为 `findChildren` 全量搜索
- **P0**: API Server 使用相对导入
- **P1**: 缓存增加 `sip.isdeleted()` 验证
- **测试**: 独立快速测试 51/51 通过 (100%)

### v2.0.0
**架构升级**：
- HTTP API Server 模式（Flask + WebSocket）
- 模态对话框、焦点管理、键盘鼠标操作
- 方法总数扩展到 64 个

### v1.1.0 (2025-01-23)
**修复**：
- `find_widget` 递归遍历，能找到深层嵌套控件
- `get_text` 添加 QLabel 支持
- 新增 `get_combobox_count` 便捷方法
