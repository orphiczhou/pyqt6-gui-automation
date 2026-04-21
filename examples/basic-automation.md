# PyQt6 GUI Automation - 使用示例

本文档提供实际使用场景的示例代码。所有示例均使用**直接调用模式**（`mcp = window.mcp`），可通过 HTTP API 等效实现。

## GUI 自动化测试

### 登录功能测试

```python
# 1. 列出所有控件，了解界面结构
result = mcp.list_widgets()
print(result)
# 输出:
# {"success": true, "widgets": [
#   {"objectName": "username_input", "type": "QLineEdit", ...},
#   {"objectName": "password_input", "type": "QLineEdit", ...},
#   {"objectName": "login_button", "type": "QPushButton", ...},
#   {"objectName": "status_label", "type": "QLabel", ...}
# ]}

# 2. 填写用户名
mcp.set_text("username_input", "testuser")

# 3. 填写密码
mcp.set_text("password_input", "password123")

# 4. 点击登录按钮
mcp.click_button("login_button")

# 5. 验证登录结果
result = mcp.get_text("status_label")
if "登录成功" in result.get('text', ''):
    print("登录测试通过")
```

### 表单填写测试

```python
test_data = [
    {"name": "张三", "age": 25, "city": "北京", "agree": True},
    {"name": "李四", "age": 30, "city": "上海", "agree": False},
]

for data in test_data:
    mcp.set_text("name_input", data["name"])
    mcp.set_spinbox_value("age_spinbox", data["age"])
    mcp.set_combobox_by_text("city_combo", data["city"])
    mcp.set_checkbox("agree_checkbox", data["agree"])
    mcp.click_button("submit_button")

    result = mcp.get_text("status_label")
    print(f"测试 {data['name']}: {result.get('text', '')}")
```

## 表格操作示例

### 数据导入

```python
data = [
    ["张三", 25, "北京"],
    ["李四", 30, "上海"],
    ["王五", 28, "广州"],
]

for row, person in enumerate(data):
    name, age, city = person
    mcp.set_cell("data_table", row, 0, name)
    mcp.set_cell("data_table", row, 1, str(age))
    mcp.set_cell("data_table", row, 2, city)
```

### 表格选择和读取

```python
# 选择第二行
mcp.select_row("data_table", 1)

# 获取选中行的数据
result = mcp.get_selected_cell("data_table")
print(f"选中: 行 {result['row']}, 列 {result['col']}")

# 读取整个表格
rows = mcp.get_row_count("data_table")["row_count"]
cols = mcp.get_column_count("data_table")["column_count"]

for r in range(rows):
    for c in range(cols):
        cell = mcp.get_cell("data_table", r, c)
        print(f"[{r},{c}]: {cell.get('text', '')}")
```

## 标签页操作示例

### 批量切换标签页

```python
tab_count = mcp.get_tab_count("main_tabs")["count"]
for i in range(tab_count):
    mcp.set_tab("main_tabs", i)
    title = mcp.get_tab_text("main_tabs", i)
    print(f"标签页 {i}: {title['text']}")
```

### 特定标签页操作

```python
mcp.set_tab("main_tabs", 2)  # 切换到"设置"标签页
mcp.set_checkbox("dark_mode_checkbox", True)
mcp.set_slider("font_size_slider", 14)
mcp.click_button("save_settings_button")
```

## 列表操作示例

### 批量添加项目

```python
items = ["文件1.txt", "文件2.txt", "文件3.txt"]
for item in items:
    mcp.add_list_item("file_list", item)
```

### 列表选择

```python
mcp.select_list_item("file_list", 0)
result = mcp.get_selected_list_item("file_list")
print(f"选中: {result['text']} (索引: {result['index']})")

all_items = mcp.get_list_items("file_list")
print(f"所有项: {all_items['items']}")
```

## 错误处理示例

### 完整的错误处理

```python
def safe_mcp_call(method_name, *args, **kwargs):
    """安全调用 MCP 方法"""
    method = getattr(mcp, method_name, None)
    if method is None:
        print(f"方法不存在: {method_name}")
        return None

    try:
        result = method(*args, **kwargs)
        if result.get('success'):
            return result
        else:
            print(f"错误: {result.get('error')}")
            return None
    except Exception as e:
        print(f"异常: {e}")
        return None

# 使用示例
result = safe_mcp_call('set_text', 'username', 'admin')
```

### 控件存在性检查

```python
def widget_exists(object_name):
    """检查控件是否存在"""
    result = mcp.list_widgets()
    if result.get('success'):
        for widget in result.get('widgets', []):
            if widget['objectName'] == object_name:
                return True
    return False
```

## 调试技巧

### 截图验证

```python
result = mcp.screenshot_widget("login_button")
if result.get('success'):
    import base64
    img_data = base64.b64decode(result['base64'])
    # 保存或显示图片
```

### 控件信息检查

```python
result = mcp.get_widget_info("login_button")
if result.get('success'):
    print(f"类型: {result['type']}")
    print(f"可见: {result['visible']}")
    print(f"可用: {result['enabled']}")
    print(f"位置: ({result['geometry']['x']}, {result['geometry']['y']})")
    print(f"大小: {result['geometry']['width']}x{result['geometry']['height']}")
```

## 组合场景示例

### 完整的用户注册流程

```python
def complete_registration(username, email, password, confirm):
    mcp.set_tab("auth_tabs", 1)                    # 切换到注册标签页
    mcp.set_text("reg_username", username)          # 填写用户名
    mcp.set_text("reg_email", email)                # 填写邮箱
    mcp.set_text("reg_password", password)          # 填写密码
    mcp.set_text("reg_confirm", confirm)            # 确认密码
    mcp.set_checkbox("reg_agree", True)             # 同意条款
    mcp.set_radio("reg_type_individual", True)      # 选择用户类型
    mcp.click_button("reg_submit_button")           # 提交注册

    result = mcp.get_text("reg_status_label")       # 验证结果
    return "注册成功" in result.get('text', '')

# 使用
success = complete_registration("testuser", "test@example.com", "Pass123!", "Pass123!")
```

### 数据表格编辑流程

```python
def edit_table_row(row_index, data):
    mcp.select_row("data_table", row_index)         # 选定行
    mcp.click_button("edit_button")                 # 点击编辑
    mcp.set_text("edit_name", data["name"])         # 修改名称
    mcp.set_spinbox_value("edit_age", data["age"])  # 修改年龄
    mcp.click_button("save_button")                 # 保存

# 使用
edit_table_row(0, {"name": "张三", "age": 26})
```

## HTTP API 等效调用

上述所有直接调用示例均可通过 HTTP API 实现：

```bash
# 直接调用: mcp.click_button("login_button")
# HTTP 等效:
curl -X POST http://localhost:5000/api/widget/click_button \
  -H "Content-Type: application/json" \
  -d '{"object_name":"login_button"}'

# 直接调用: mcp.set_text("username", "admin")
# HTTP 等效:
curl -X POST http://localhost:5000/api/widget/set_text \
  -H "Content-Type: application/json" \
  -d '{"object_name":"username","text":"admin"}'

# 直接调用: mcp.list_widgets()
# HTTP 等效:
curl http://localhost:5000/api/widget/list
```
