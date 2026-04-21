# PyQt6 GUI Automation - 集成指南

本文档详细说明如何将 PyQt6 GUI Automation 集成到您的 PyQt6 应用中。

## 完整集成示例

### 基础应用示例

```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys
from PyQt6.QtWidgets import QApplication, QMainWindow, QLineEdit, QPushButton, QLabel, QVBoxLayout, QWidget

# 导入 MCP 集成
from backend.mcp_integration import MCPIntegration

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PyQt6 GUI Automation Demo")
        self.resize(400, 300)

        # 创建 UI
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)

        # 创建输入框（设置 objectName）
        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("请输入内容...")
        self.input_field.setObjectName("input_field")  # 必须：设置 objectName
        layout.addWidget(self.input_field)

        # 创建按钮（设置 objectName）
        self.button = QPushButton("点击我")
        self.button.setObjectName("my_button")  # 必须：设置 objectName
        self.button.clicked.connect(self.on_click)
        layout.addWidget(self.button)

        # 创建状态标签
        self.status_label = QLabel("等待操作...")
        self.status_label.setObjectName("status_label")
        layout.addWidget(self.status_label)

        # 关键：嵌入 MCP 集成（必须在所有控件创建之后）
        self.mcp = MCPIntegration(self)

        # 可选：启动 HTTP API Server（供外部 Agent 调用）
        # self.mcp.enable_api_server(host='127.0.0.1', port=5000)

    def on_click(self):
        text = self.input_field.text()
        self.status_label.setText(f"按钮被点击，输入内容: {text}")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
```

## objectName 命名规范

### 推荐命名规则

| 控件类型 | objectName 示例 | 说明 |
|---------|-----------------|------|
| QLineEdit | `username_input`, `password_input` | 输入框加 `_input` 后缀 |
| QTextEdit | `content_editor`, `description_text` | 文本编辑器加 `_editor` 或 `_text` 后缀 |
| QPushButton | `submit_button`, `cancel_button` | 按钮加 `_button` 后缀 |
| QCheckBox | `agree_checkbox`, `remember_checkbox` | 复选框加 `_checkbox` 后缀 |
| QRadioButton | `option_a_radio`, `option_b_radio` | 单选按钮加 `_radio` 后缀 |
| QComboBox | `country_combo`, `language_combo` | 下拉框加 `_combo` 后缀 |
| QSpinBox | `age_spinbox`, `quantity_spinbox` | 数字框加 `_spinbox` 后缀 |
| QSlider | `volume_slider`, `brightness_slider` | 滑块加 `_slider` 后缀 |
| QTableWidget | `data_table`, `users_table` | 表格加 `_table` 后缀 |
| QListWidget | `file_list`, `item_list` | 列表加 `_list` 后缀 |
| QTabWidget | `main_tabs`, `settings_tabs` | 标签页加 `_tabs` 后缀 |
| QProgressBar | `download_progress`, `upload_progress` | 进度条加 `_progress` 后缀 |
| QLabel | `status_label`, `error_label` | 标签加 `_label` 后缀 |

### 命名原则

**推荐**：
```python
username_input, password_input  # 输入框
submit_button, cancel_button    # 按钮
agree_checkbox                  # 复选框
```

**避免**：
```python
input1, button1                # 太通用，不具描述性
field1, widget2                # 无意义的命名
```

## 通信模式

### 模式 1：直接调用（同进程）

适用于测试脚本与 PyQt6 应用在同一进程中运行。

```python
# 测试脚本中直接获取 MCPIntegration 实例
mcp = window.mcp
result = mcp.click_button("my_button")
text = mcp.get_text("input_field")
```

**优点**：零延迟，无需额外依赖
**适用场景**：单元测试、洁净室测试、开发调试

### 模式 2：HTTP API（跨进程）

适用于外部 Agent 通过网络控制 PyQt6 应用。

```python
# 在 PyQt6 应用中启动 API Server
self.mcp.enable_api_server(host='127.0.0.1', port=5000)

# 外部通过 HTTP 请求操作
# curl -X POST http://localhost:5000/api/widget/click_button \
#   -H "Content-Type: application/json" \
#   -d '{"object_name":"my_button"}'
```

**优点**：支持远程操作、多客户端、实时交互
**适用场景**：AI Agent 自动化、集成测试、MCP Server 集成

### 控件查找原理

`find_widget` 使用 `findChildren(QWidget, object_name)` 全量搜索：

```python
def find_widget(self, object_name, widget_type=None):
    # 1. 检查缓存（带 sip.isdeleted 验证）
    # 2. 使用 findChildren() 全量搜索所有后代
    # 3. 缓存结果加速后续查找
```

**精度保证**：
- `findChildren()` 是 PyQt6 原生方法，100% 可靠
- 支持任意深度嵌套的控件
- 即使控件隐藏在多层布局/QTabWidget 中也能找到

## 高级配置

### 启用状态日志

```python
self.mcp = MCPIntegration(self, enable_state_log=True)
# 日志文件：mcp_logs/state_log_YYYYMMDD_HHMMSS.jsonl
```

### API Server 配置

```python
# 启动 API Server（自定义端口）
self.mcp.enable_api_server(host='127.0.0.1', port=8080)

# 停止 API Server
self.mcp.disable_api_server()
```

### 通过环境变量控制

```bash
# 启动时自动开启 API Server
set MCP_API_ENABLED=true
python your_app.py
```

## 部署检查清单

### 开发阶段

- [ ] 为所有需要操作的控件设置 `objectName`
- [ ] `objectName` 使用推荐的命名规范
- [ ] 导入 `MCPIntegration`
- [ ] 在主窗口初始化的最后创建 `MCPIntegration` 实例

### 测试阶段

- [ ] 启动应用
- [ ] 运行 `list_widgets()` 检查所有控件是否被识别
- [ ] 测试基础操作（点击、输入、勾选）
- [ ] 测试扩展操作（下拉框、表格、标签页）
- [ ] 验证错误处理（不存在的控件、无效参数）

### 生产部署

- [ ] 确认 API Server 端口未被占用
- [ ] 验证 API Server 不影响应用性能
- [ ] 按需启用/禁用 API Server

## 常见问题

### Q1: 控件未找到

**症状**：
```json
{"success": false, "error": "控件未找到: submit_button"}
```

**解决方案**：
```python
# 运行 list_widgets() 检查所有控件及其 objectName
mcp.list_widgets()
```

### Q2: API Server 无响应

**解决方案**：
```bash
# 检查应用是否运行
tasklist | findstr python

# 检查端口占用
netstat -ano | findstr :5000
```

### Q3: 控件操作无效果

**可能原因**：
1. 控件被禁用（`setEnabled(false)`）
2. 控件在不可见的标签页
3. 信号连接问题

**解决方案**：
```python
mcp.get_widget_info("my_button")
# 查看 "enabled" 和 "visible" 字段
```

## 安全考虑

### API Server 安全

API Server 默认绑定 `127.0.0.1`，仅本机可访问。如需远程访问，请确保网络环境安全。

### 输入验证

`MCPIntegration` 会验证参数类型和范围，防止无效输入导致应用崩溃。

### 错误隔离

所有方法都包含 try-except 错误处理，单个操作失败不会影响应用运行。
