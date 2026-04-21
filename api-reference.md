# PyQt6 GUI Automation - API 完整参考

本文档包含所有公共方法的详细说明（v2.1.0 共 50+ 个方法）。

## 基础控件操作

### click_button(object_name: str)

点击按钮。

**参数**：
- `object_name` (string): 按钮的 objectName

**返回值**：
```json
{"success": true, "button": "submit_button"}
```

**错误示例**：
```json
{"success": false, "error": "按钮未找到: submit_button"}
```

**调用示例**：
```python
mcp.click_button("submit_button")
# HTTP: POST /api/widget/click_button {"object_name": "submit_button"}
```

---

### set_text(object_name: str, text: str)

设置文本框内容（支持 QLineEdit 和 QTextEdit）。

**参数**：
- `object_name` (string): 文本框的 objectName
- `text` (string): 要设置的文本内容

**返回值**：
```json
{"success": true, "widget": "input_field", "text": "Hello World"}
```

**调用示例**：
```python
mcp.set_text("username", "admin")
# HTTP: POST /api/widget/set_text {"object_name": "username", "text": "admin"}
```

---

### get_text(object_name: str)

获取文本内容（支持 QLineEdit, QTextEdit, QLabel）。

**参数**：
- `object_name` (string): 控件的 objectName

**返回值**：
```json
{"success": true, "widget": "username", "text": "admin"}
```

---

### clear_text(object_name: str)

清空文本框。

**参数**：
- `object_name` (string): 文本框的 objectName

**返回值**：
```json
{"success": true, "widget": "input_field"}
```

---

### set_checkbox(object_name: str, checked: bool)

设置复选框状态。

**参数**：
- `object_name` (string): 复选框的 objectName
- `checked` (boolean): true 表示勾选，false 表示取消勾选

**返回值**：
```json
{"success": true, "widget": "agree_checkbox", "checked": true}
```

**调用示例**：
```python
mcp.set_checkbox("agree", True)
# HTTP: POST /api/widget/set_checkbox {"object_name": "agree", "checked": true}
```

---

### get_checkbox(object_name: str)

获取复选框状态。

**参数**：
- `object_name` (string): 复选框的 objectName

**返回值**：
```json
{"success": true, "widget": "agree_checkbox", "checked": true}
```

---

### set_slider(object_name: str, value: int)

设置滑块值。

**参数**：
- `object_name` (string): 滑块的 objectName
- `value` (integer): 滑块值（必须在 minimum 和 maximum 之间）

**返回值**：
```json
{"success": true, "widget": "volume_slider", "value": 50}
```

**错误示例**：
```json
{"success": false, "error": "值超出范围 [0, 100]: 150"}
```

---

### get_slider(object_name: str)

获取滑块值和范围。

**参数**：
- `object_name` (string): 滑块的 objectName

**返回值**：
```json
{
  "success": true,
  "widget": "volume_slider",
  "value": 50,
  "minimum": 0,
  "maximum": 100
}
```

---

## 验证工具

### list_widgets()

列出窗口中所有设置了 `objectName` 的控件。

**返回值**：
```json
{
  "success": true,
  "count": 8,
  "widgets": [
    {"objectName": "username_input", "type": "QLineEdit", "visible": true},
    {"objectName": "password_input", "type": "QLineEdit", "visible": true},
    {"objectName": "login_button", "type": "QPushButton", "visible": true}
  ]
}
```

---

### get_widget_info(object_name: str)

获取控件的详细信息（位置、大小、状态等）。

**参数**：
- `object_name` (string): 控件的 objectName

**返回值**：
```json
{
  "success": true,
  "widget": "username_input",
  "type": "QLineEdit",
  "visible": true,
  "enabled": true,
  "text": "admin",
  "placeholder": "请输入用户名",
  "readonly": false,
  "geometry": {"x": 120, "y": 50, "width": 200, "height": 30}
}
```

---

### screenshot_widget(object_name: str, save_path: str = None)

截取控件的截图。

**参数**：
- `object_name` (string): 控件的 objectName
- `save_path` (string, 可选): 截图保存路径

**返回值**：
```json
{
  "success": true,
  "widget": "login_button",
  "width": 100,
  "height": 30,
  "base64": "iVBORw0KGgoAAAANSUhEUgAA...",
  "path": "screenshot.png"
}
```

---

## 扩展控件操作

### QComboBox 操作

#### set_combobox_index(object_name: str, index: int)

通过索引设置下拉框选项。

**参数**：
- `object_name` (string): 下拉框的 objectName
- `index` (integer): 要选中的索引（从 0 开始）

**返回值**：
```json
{"success": true, "widget": "country_combo", "index": 2}
```

#### get_combobox_index(object_name: str)

获取下拉框当前选中索引和文本。

**返回值**：
```json
{"success": true, "widget": "country_combo", "index": 2, "text": "中国"}
```

#### get_combobox_items(object_name: str)

获取下拉框所有选项列表。

**返回值**：
```json
{"success": true, "widget": "country_combo", "items": ["美国", "中国", "日本"], "count": 3}
```

#### set_combobox_by_text(object_name: str, text: str)

通过文本内容设置下拉框选项。

**参数**：
- `object_name` (string): 下拉框的 objectName
- `text` (string): 要选中的选项文本

**返回值**：
```json
{"success": true, "widget": "country_combo", "text": "中国", "index": 1}
```

#### get_combobox_count(object_name: str)

获取下拉框选项数量（便捷方法，也可使用 get_combobox_items 获取 count 字段）。

**返回值**：
```json
{"success": true, "widget": "country_combo", "count": 3}
```

---

### QSpinBox 操作

#### set_spinbox_value(object_name: str, value: int)

设置数字输入框值。

**返回值**：
```json
{"success": true, "widget": "age_spinbox", "value": 25}
```

#### get_spinbox_value(object_name: str)

获取数字输入框当前值。

**返回值**：
```json
{"success": true, "widget": "age_spinbox", "value": 25}
```

#### get_spinbox_range(object_name: str)

获取数字输入框范围。

**返回值**：
```json
{"success": true, "widget": "age_spinbox", "minimum": 0, "maximum": 150}
```

---

### QTableWidget 操作

#### get_cell(object_name: str, row: int, col: int)

获取表格单元格的文本内容。

**返回值**：
```json
{"success": true, "widget": "data_table", "row": 0, "col": 0, "text": "张三"}
```

#### set_cell(object_name: str, row: int, col: int, text: str)

设置表格单元格的文本内容。

**返回值**：
```json
{"success": true, "widget": "data_table", "row": 0, "col": 0, "text": "张三"}
```

#### get_row_count(object_name: str)

获取表格行数。

**返回值**：
```json
{"success": true, "widget": "data_table", "row_count": 10}
```

#### get_column_count(object_name: str)

获取表格列数。

**返回值**：
```json
{"success": true, "widget": "data_table", "column_count": 3}
```

#### select_row(object_name: str, row: int)

选中表格的指定行。

**返回值**：
```json
{"success": true, "widget": "data_table", "row": 2}
```

#### get_selected_row(object_name: str)

获取表格当前选中行号。

**返回值**：
```json
{"success": true, "widget": "data_table", "row": 2}
```

#### get_selected_cell(object_name: str)

获取表格当前选中单元格信息。

**返回值**：
```json
{"success": true, "widget": "data_table", "row": 2, "col": 1, "text": "李四"}
```

---

### QTabWidget 操作

#### set_tab(object_name: str, index: int)

切换标签页到指定索引。

**返回值**：
```json
{"success": true, "widget": "main_tabs", "index": 1}
```

#### get_tab(object_name: str)

获取当前标签页索引。

**返回值**：
```json
{"success": true, "widget": "main_tabs", "index": 0}
```

#### get_tab_count(object_name: str)

获取标签页总数。

**返回值**：
```json
{"success": true, "widget": "main_tabs", "count": 3}
```

#### get_tab_text(object_name: str, index: int)

获取指定标签页的标题文本。

**返回值**：
```json
{"success": true, "widget": "main_tabs", "index": 0, "text": "首页"}
```

---

### QRadioButton 操作

#### set_radio(object_name: str, checked: bool)

设置单选按钮的选中状态。

**返回值**：
```json
{"success": true, "widget": "option_a_radio", "checked": true}
```

#### get_radio(object_name: str)

获取单选按钮的选中状态。

**返回值**：
```json
{"success": true, "widget": "option_a_radio", "checked": true}
```

---

### QProgressBar 操作

#### set_progress(object_name: str, value: int)

设置进度条的值。

**返回值**：
```json
{"success": true, "widget": "download_progress", "value": 75}
```

#### get_progress(object_name: str)

获取进度条的当前值、最小值和最大值。

**返回值**：
```json
{"success": true, "widget": "download_progress", "value": 75, "minimum": 0, "maximum": 100}
```

---

### QListWidget 操作

#### get_list_items(object_name: str)

获取列表中所有项。

**返回值**：
```json
{"success": true, "widget": "file_list", "items": ["file1.txt", "file2.txt"], "count": 2}
```

#### add_list_item(object_name: str, text: str)

向列表添加一个新项。

**返回值**：
```json
{"success": true, "widget": "file_list", "text": "file3.txt"}
```

#### select_list_item(object_name: str, index: int)

选中列表中的指定项。

**返回值**：
```json
{"success": true, "widget": "file_list", "index": 1}
```

#### get_selected_list_item(object_name: str)

获取列表当前选中项的信息。

**返回值**：
```json
{"success": true, "widget": "file_list", "index": 0, "text": "file1.txt"}
```

---

## QTreeWidget 操作

### get_tree_items(object_name: str)

获取树形控件的所有项（递归）。

**返回值**：
```json
{"success": true, "widget": "tree1", "items": [{"text": "Root", "child_count": 2, "children": [...]}]}
```

---

### expand_tree_item(object_name: str, index: int)

展开指定索引的树节点。

**参数**：
- `object_name` (string): QTreeWidget 的 objectName
- `index` (int): 节点索引（从 0 开始）

**返回值**：
```json
{"success": true, "widget": "tree1", "expanded_index": 0}
```

---

### collapse_tree_item(object_name: str, index: int)

收起指定索引的树节点。

**参数**：同 `expand_tree_item`

**返回值**：同 `expand_tree_item`

---

## QDateTimeEdit 操作

### get_datetime_value(object_name: str)

获取日期时间控件的值。

**返回值**：
```json
{"success": true, "widget": "datetime1", "value": "2025-01-15 10:30:00", "format": "yyyy-MM-dd HH:mm:ss"}
```

---

### set_datetime_value(object_name: str, value: str)

设置日期时间控件的值。

**参数**：
- `object_name` (string): QDateTimeEdit 的 objectName
- `value` (string): 日期时间字符串，格式 `YYYY-MM-DD HH:MM:SS`

**返回值**：
```json
{"success": true, "widget": "datetime1", "value": "2025-06-15 10:30:00"}
```

---

## QDial 操作

### get_dial_value(object_name: str)

获取旋钮控件的当前值。

**返回值**：
```json
{"success": true, "widget": "dial1", "value": 50, "minimum": 0, "maximum": 100}
```

---

### set_dial_value(object_name: str, value: int)

设置旋钮控件的值。

**参数**：
- `object_name` (string): QDial 的 objectName
- `value` (int): 目标值

**返回值**：
```json
{"success": true, "widget": "dial1", "value": 75}
```

---

## QScrollBar 操作

### get_scrollbar_value(object_name: str)

获取滚动条的当前值。

**返回值**：
```json
{"success": true, "widget": "scroll1", "value": 30, "minimum": 0, "maximum": 100, "pageStep": 20}
```

---

### set_scrollbar_value(object_name: str, value: int)

设置滚动条的值。

**参数**：
- `object_name` (string): QScrollBar 的 objectName
- `value` (int): 目标值（需在 min~max 范围内）

**返回值**：
```json
{"success": true, "widget": "scroll1", "value": 50, "minimum": 0, "maximum": 100}
```

---

## 模态对话框操作

### find_modal_dialog()

查找当前活跃的模态对话框。

**参数**：无

**返回值**：
```json
{"success": true, "has_modal": true, "title": "确认删除", "objectName": "dialog1"}
```

无对话框时：
```json
{"success": true, "has_modal": false}
```

---

### accept_dialog(object_name: str = None)

接受（确认）对话框。等效于点击 OK/Yes 按钮。

**参数**：
- `object_name` (string, 可选): 对话框的 objectName，为空则自动查找模态对话框

**返回值**：
```json
{"success": true, "action": "accepted"}
```

---

### reject_dialog(object_name: str = None)

拒绝（取消）对话框。等效于点击 Cancel/No 按钮。

**参数**：同 `accept_dialog`

**返回值**：
```json
{"success": true, "action": "rejected"}
```

---

## 焦点管理

### get_focus_widget()

获取当前拥有焦点的控件。

**参数**：无

**返回值**：
```json
{"success": true, "widget": "input1", "type": "QLineEdit"}
```

无焦点控件时：
```json
{"success": true, "widget": null}
```

---

### set_focus(object_name: str)

将焦点设置到指定控件。

**参数**：
- `object_name` (string): 控件的 objectName

**返回值**：
```json
{"success": true, "widget": "input1"}
```

---

### wait_for_visible(object_name: str, timeout: int = 5000)

等待控件变为可见。

**参数**：
- `object_name` (string): 控件的 objectName
- `timeout` (int): 超时时间（毫秒），默认 5000

**返回值**：
```json
{"success": true, "widget": "panel1", "waited_ms": 200}
```

---

### wait_for_enabled(object_name: str, timeout: int = 5000)

等待控件变为可用（enabled）。

**参数**：同 `wait_for_visible`

**返回值**：同 `wait_for_visible`

---

## 键盘操作

### send_key(object_name: str, key: str)

向指定控件发送键盘按键。

**参数**：
- `object_name` (string): 控件的 objectName
- `key` (string): 按键名称（如 `'a'`, `'Enter'`, `'Tab'`, `'Ctrl+A'`）

**返回值**：
```json
{"success": true, "widget": "input1", "key": "a"}
```

---

### send_text(object_name: str, text: str, clear_first: bool = False)

向指定控件模拟键盘输入文本。

**参数**：
- `object_name` (string): 控件的 objectName
- `text` (string): 要输入的文本（支持中文等多语言字符）
- `clear_first` (boolean, 可选): 是否在输入前清空文本框，默认 False

**返回值**：
```json
{"success": true, "widget": "input1", "text": "hello", "clear_first": false}
```

**输入模式**：
- **ASCII 文本**：使用 `QTest.keyClicks` 模拟真实键盘逐字符输入，触发 `textChanged`、`textEdited` 等信号
- **非 ASCII 文本**（中文、日文等）：通过直接插入 + 信号触发方式实现（因非 ASCII 字符无法通过模拟单键事件输入）

**与 set_text 的区别**：`send_text` 模拟键盘输入行为，支持 `clear_first` 参数；`set_text` 直接调用 `setText()` 方法设置完整文本。

---

## 鼠标操作

### double_click(object_name: str)

双击控件。

**参数**：
- `object_name` (string): 控件的 objectName

**返回值**：
```json
{"success": true, "widget": "list_item"}
```

---

### right_click(object_name: str)

右键点击控件。

**参数**：
- `object_name` (string): 控件的 objectName

**返回值**：
```json
{"success": true, "widget": "table1"}
```

---

### show_context_menu(object_name: str)

显示控件的上下文菜单。

**参数**：
- `object_name` (string): 控件的 objectName

**返回值**：
```json
{"success": true, "widget": "input1"}
```

---

## 视觉验证

### set_widget_color(object_name: str, color: str)

临时修改控件背景色（用于视觉验证）。

**参数**：
- `object_name` (string): 控件的 objectName
- `color` (string): CSS 颜色值（如 `'#FF0000'`, `'red'`, `'rgb(255,0,0)'`）

**返回值**：
```json
{"success": true, "widget": "btn1", "color": "#FF0000"}
```

---

### reset_widget_style(object_name: str)

恢复控件原始样式。

**参数**：
- `object_name` (string): 控件的 objectName

**返回值**：
```json
{"success": true, "widget": "btn1"}
```

---

## API Server 管理

### enable_api_server()

启用 HTTP API 服务器。服务器在后台线程中启动 Flask 应用。

**参数**：无

**返回值**：
```json
{"success": true, "message": "API server enabled", "port": 5000}
```

---

### disable_api_server()

停止 HTTP API 服务器。

**参数**：无

**返回值**：
```json
{"success": true, "message": "API server disabled"}
```

---

## 跨平台注意事项

### Windows
- 默认控制台编码为 cp1252，中文输出可能出错。建议在入口处设置：
  ```python
  sys.stdout.reconfigure(encoding='utf-8', errors='replace')
  ```
- 文件路径使用反斜杠，Python 的 `os.path.join()` 自动处理

### macOS
- 系统编码为 UTF-8，通常无编码问题
- 需要通过 `xattr -cr` 解除应用隔离限制

### Linux
- 系统编码通常为 UTF-8
- 需要安装 `libxcb-xinerama0` 等依赖以支持 PyQt6

### objectName 命名
- **必须**使用 ASCII 字符（字母、数字、下划线、连字符）
- **不要**使用中文或特殊字符作为 objectName
- 控件显示文本（如按钮文字、标签内容）可以使用任何语言

---

## 错误处理

所有方法在失败时都会返回包含 `error` 字段的 JSON：

```json
{"success": false, "error": "错误描述信息"}
```

常见错误：
- `Widget not found` - 控件未找到
- `Timeout` - 应用未响应
- `Index out of range` - 索引超出范围