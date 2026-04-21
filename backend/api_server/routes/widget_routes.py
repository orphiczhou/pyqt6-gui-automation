#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
控件操作 HTTP REST API 路由

提供对 PyQt6 控件的 RESTful API 访问接口。
"""

import logging
from typing import Dict, Any

# Flask
try:
    from flask import Blueprint, request, jsonify
    FLASK_AVAILABLE = True
except ImportError:
    FLASK_AVAILABLE = False
    Blueprint = None

# 工具导入
from ..utils import handle_api_error, validate_required_fields
from ...mcp_integration import MCPIntegration

# 配置日志
logger = logging.getLogger(__name__)

# 创建蓝图
widget_bp = Blueprint('widget', __name__, url_prefix='/api/widget')


# ========== 辅助函数 ==========

def get_mcp_instance() -> MCPIntegration:
    """
    获取 MCP 实例

    Returns:
        MCP 实例对象

    Raises:
        RuntimeError: 如果 MCP 实例未初始化
    """
    # 从 api_server 模块导入 get_mcp_instance
    from ..api_server import get_mcp_instance as get_instance
    mcp = get_instance()

    if mcp is None:
        raise RuntimeError("MCP 实例未初始化")

    return mcp


# ========== 控件列表路由 ==========

@widget_bp.route('/list', methods=['GET'])
@handle_api_error(default_message="列出控件失败")
def list_widgets() -> Dict[str, Any]:
    """
    列出所有设置了 objectName 的控件

    Returns:
        包含控件列表的响应字典

    Example:
        GET /api/widget/list

        Response:
        {
            "success": true,
            "widgets": [
                {
                    "objectName": "button1",
                    "type": "QPushButton",
                    "visible": true,
                    "enabled": true
                },
                ...
            ],
            "count": 5
        }
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到列出控件请求")

    mcp = get_mcp_instance()
    result = mcp.list_widgets()

    logger.debug(f"🐞 DEBUG: [widget_routes] 列出控件完成: {result.get('count', 0)} 个控件")
    return jsonify(result)


# ========== 控件信息路由 ==========

@widget_bp.route('/info', methods=['POST'])
@handle_api_error(default_message="获取控件信息失败")
def get_widget_info() -> Dict[str, Any]:
    """
    获取控件详细信息（位置、大小、状态等）

    Request JSON:
        {
            "object_name": "button1"
        }

    Returns:
        包含控件详细信息的响应字典

    Example:
        POST /api/widget/info
        {
            "object_name": "button1"
        }

        Response:
        {
            "success": true,
            "widget": "button1",
            "type": "QPushButton",
            "visible": true,
            "enabled": true,
            "geometry": {
                "x": 10,
                "y": 20,
                "width": 100,
                "height": 30
            },
            "size_hint": {
                "width": 80,
                "height": 24
            }
        }
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到获取控件信息请求")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    # 验证必需字段
    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    logger.debug(f"🐞 DEBUG: [widget_routes] 获取控件信息: {object_name}")

    mcp = get_mcp_instance()
    result = mcp.get_widget_info(object_name)

    logger.debug(f"🐞 DEBUG: [widget_routes] 获取控件信息完成: {result.get('success', False)}")
    return jsonify(result)


# ========== 按钮操作路由 ==========

@widget_bp.route('/click', methods=['POST'])
@handle_api_error(default_message="点击按钮失败")
def click_button() -> Dict[str, Any]:
    """
    点击按钮

    Request JSON:
        {
            "object_name": "button1"
        }

    Returns:
        操作结果字典

    Example:
        POST /api/widget/click
        {
            "object_name": "button1"
        }

        Response:
        {
            "success": true,
            "button": "button1"
        }
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到点击按钮请求")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    # 验证必需字段
    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    logger.debug(f"🐞 DEBUG: [widget_routes] 点击按钮: {object_name}")

    mcp = get_mcp_instance()
    result = mcp.click_button(object_name)

    logger.debug(f"🐞 DEBUG: [widget_routes] 点击按钮完成: {result.get('success', False)}")
    return jsonify(result)


# Fix: 添加 click_table_cell 端点 - 修复 QTableWidget 点击操作失败的缺陷
@widget_bp.route('/click_table_cell', methods=['POST'])
@handle_api_error(default_message="点击表格单元格失败")
def click_table_cell() -> Dict[str, Any]:
    """
    点击表格单元格

    Request JSON:
        {
            "object_name": "table1",
            "row": 0,        // 行号，默认 0
            "col": 0         // 列号，默认 0
        }

    Returns:
        操作结果字典

    Example:
        POST /api/widget/click_table_cell
        {
            "object_name": "table1",
            "row": 1,
            "col": 2
        }

        Response:
        {
            "success": true,
            "widget": "table1",
            "row": 1,
            "col": 2
        }
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到点击表格单元格请求")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    # 验证必需字段
    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    row = data.get("row", 0)  # 默认行号 0
    col = data.get("col", 0)  # 默认列号 0

    logger.debug(f"🐞 DEBUG: [widget_routes] 点击表格单元格: {object_name}[{row},{col}]")

    mcp = get_mcp_instance()
    result = mcp.click_table_cell(object_name, row, col)

    logger.debug(f"🐞 DEBUG: [widget_routes] 点击表格单元格完成: {result.get('success', False)}")
    return jsonify(result)


# ========== 文本框操作路由 ==========

@widget_bp.route('/set_text', methods=['POST'])
@handle_api_error(default_message="设置文本失败")
def set_text() -> Dict[str, Any]:
    """
    设置文本框内容

    Request JSON:
        {
            "object_name": "lineEdit1",
            "text": "Hello World"
        }

    Returns:
        操作结果字典

    Example:
        POST /api/widget/set_text
        {
            "object_name": "lineEdit1",
            "text": "Hello World"
        }

        Response:
        {
            "success": true,
            "widget": "lineEdit1",
            "text": "Hello World"
        }
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到设置文本请求")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    # 验证必需字段
    error = validate_required_fields(data, ["object_name", "text"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    text = data["text"]
    logger.debug(f"🐞 DEBUG: [widget_routes] 设置文本: {object_name} = '{text}'")

    mcp = get_mcp_instance()
    result = mcp.set_text(object_name, text)

    logger.debug(f"🐞 DEBUG: [widget_routes] 设置文本完成: {result.get('success', False)}")
    return jsonify(result)


@widget_bp.route('/get_text', methods=['POST'])
@handle_api_error(default_message="获取文本失败")
def get_text() -> Dict[str, Any]:
    """
    获取文本控件内容（支持 QLineEdit, QTextEdit, QLabel）

    Request JSON:
        {
            "object_name": "lineEdit1"
        }

    Returns:
        包含文本内容的响应字典

    Example:
        POST /api/widget/get_text
        {
            "object_name": "lineEdit1"
        }

        Response:
        {
            "success": true,
            "widget": "lineEdit1",
            "text": "Hello World"
        }
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到获取文本请求")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    # 验证必需字段
    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    logger.debug(f"🐞 DEBUG: [widget_routes] 获取文本: {object_name}")

    mcp = get_mcp_instance()
    result = mcp.get_text(object_name)

    logger.debug(f"🐞 DEBUG: [widget_routes] 获取文本完成: {result.get('success', False)}")
    return jsonify(result)


@widget_bp.route('/clear_text', methods=['POST'])
@handle_api_error(default_message="清空文本失败")
def clear_text() -> Dict[str, Any]:
    """
    清空文本框内容

    Request JSON:
        {
            "object_name": "lineEdit1"
        }

    Returns:
        操作结果字典

    Example:
        POST /api/widget/clear_text
        {
            "object_name": "lineEdit1"
        }

        Response:
        {
            "success": true,
            "widget": "lineEdit1"
        }
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到清空文本请求")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    # 验证必需字段
    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    logger.debug(f"🐞 DEBUG: [widget_routes] 清空文本: {object_name}")

    mcp = get_mcp_instance()
    result = mcp.clear_text(object_name)

    logger.debug(f"🐞 DEBUG: [widget_routes] 清空文本完成: {result.get('success', False)}")
    return jsonify(result)


# ========== 复选框操作路由 ==========

@widget_bp.route('/set_checkbox', methods=['POST'])
@handle_api_error(default_message="设置复选框失败")
def set_checkbox() -> Dict[str, Any]:
    """
    设置复选框状态

    Request JSON:
        {
            "object_name": "checkBox1",
            "checked": true
        }

    Returns:
        操作结果字典

    Example:
        POST /api/widget/set_checkbox
        {
            "object_name": "checkBox1",
            "checked": true
        }

        Response:
        {
            "success": true,
            "widget": "checkBox1",
            "checked": true
        }
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到设置复选框请求")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    # 验证必需字段
    error = validate_required_fields(data, ["object_name", "checked"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    checked = data["checked"]
    logger.debug(f"🐞 DEBUG: [widget_routes] 设置复选框: {object_name} = {checked}")

    mcp = get_mcp_instance()
    result = mcp.set_checkbox(object_name, checked)

    logger.debug(f"🐞 DEBUG: [widget_routes] 设置复选框完成: {result.get('success', False)}")
    return jsonify(result)


@widget_bp.route('/get_checkbox', methods=['POST'])
@handle_api_error(default_message="获取复选框状态失败")
def get_checkbox() -> Dict[str, Any]:
    """
    获取复选框状态

    Request JSON:
        {
            "object_name": "checkBox1"
        }

    Returns:
        包含复选框状态的响应字典

    Example:
        POST /api/widget/get_checkbox
        {
            "object_name": "checkBox1"
        }

        Response:
        {
            "success": true,
            "widget": "checkBox1",
            "checked": true
        }
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到获取复选框请求")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    # 验证必需字段
    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    logger.debug(f"🐞 DEBUG: [widget_routes] 获取复选框: {object_name}")

    mcp = get_mcp_instance()
    result = mcp.get_checkbox(object_name)

    logger.debug(f"🐞 DEBUG: [widget_routes] 获取复选框完成: {result.get('success', False)}")
    return jsonify(result)


# ========== 滑块操作路由 ==========

@widget_bp.route('/set_slider', methods=['POST'])
@handle_api_error(default_message="设置滑块失败")
def set_slider() -> Dict[str, Any]:
    """
    设置滑块值

    Request JSON:
        {
            "object_name": "slider1",
            "value": 50
        }

    Returns:
        操作结果字典

    Example:
        POST /api/widget/set_slider
        {
            "object_name": "slider1",
            "value": 50
        }

        Response:
        {
            "success": true,
            "widget": "slider1",
            "value": 50
        }
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到设置滑块请求")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    # 验证必需字段
    error = validate_required_fields(data, ["object_name", "value"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    value = data["value"]

    # 验证 value 类型
    if not isinstance(value, int):
        raise ValueError(f"value 必须是整数类型，收到: {type(value).__name__}")

    logger.debug(f"🐞 DEBUG: [widget_routes] 设置滑块: {object_name} = {value}")

    mcp = get_mcp_instance()
    result = mcp.set_slider(object_name, value)

    logger.debug(f"🐞 DEBUG: [widget_routes] 设置滑块完成: {result.get('success', False)}")
    return jsonify(result)


@widget_bp.route('/get_slider', methods=['POST'])
@handle_api_error(default_message="获取滑块值失败")
def get_slider() -> Dict[str, Any]:
    """
    获取滑块值

    Request JSON:
        {
            "object_name": "slider1"
        }

    Returns:
        包含滑块值的响应字典

    Example:
        POST /api/widget/get_slider
        {
            "object_name": "slider1"
        }

        Response:
        {
            "success": true,
            "widget": "slider1",
            "value": 50,
            "minimum": 0,
            "maximum": 100
        }
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到获取滑块请求")

    # 获取请求数据
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    # 验证必需字段
    error = validate_required_fields(data,["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    logger.debug(f"🐞 DEBUG: [widget_routes] 获取滑块: {object_name}")

    mcp = get_mcp_instance()
    result = mcp.get_slider(object_name)

    logger.debug(f"🐞 DEBUG: [widget_routes] 获取滑块完成: {result.get('success', False)}")
    return jsonify(result)


# ========== ComboBox 端点 ==========

@widget_bp.route('/set_combobox', methods=['POST'])
@handle_api_error(default_message="设置下拉框失败")
def set_combobox() -> Dict[str, Any]:
    """设置下拉框选中项"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "index"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.set_combobox_index(data["object_name"], data["index"]))


@widget_bp.route('/get_combobox', methods=['POST'])
@handle_api_error(default_message="获取下拉框失败")
def get_combobox() -> Dict[str, Any]:
    """获取下拉框选中项"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_combobox_index(data["object_name"]))


@widget_bp.route('/get_combobox_items', methods=['POST'])
@handle_api_error(default_message="获取下拉框选项失败")
def get_combobox_items() -> Dict[str, Any]:
    """获取下拉框所有选项"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_combobox_items(data["object_name"]))


# ========== SpinBox 端点 ==========

@widget_bp.route('/set_spinbox', methods=['POST'])
@handle_api_error(default_message="设置数字框失败")
def set_spinbox() -> Dict[str, Any]:
    """设置数字框值"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "value"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.set_spinbox_value(data["object_name"], data["value"]))


@widget_bp.route('/get_spinbox', methods=['POST'])
@handle_api_error(default_message="获取数字框失败")
def get_spinbox() -> Dict[str, Any]:
    """获取数字框值"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_spinbox_value(data["object_name"]))


# ========== ProgressBar 端点 ==========

@widget_bp.route('/set_progress', methods=['POST'])
@handle_api_error(default_message="设置进度条失败")
def set_progress() -> Dict[str, Any]:
    """设置进度条值"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "value"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.set_progress(data["object_name"], data["value"]))


@widget_bp.route('/get_progress', methods=['POST'])
@handle_api_error(default_message="获取进度条失败")
def get_progress() -> Dict[str, Any]:
    """获取进度条值"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_progress(data["object_name"]))


# ========== RadioButton 端点 ==========

@widget_bp.route('/set_radio', methods=['POST'])
@handle_api_error(default_message="设置单选框失败")
def set_radio() -> Dict[str, Any]:
    """设置单选框选中状态"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "checked"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.set_radio(data["object_name"], data["checked"]))


@widget_bp.route('/get_radio', methods=['POST'])
@handle_api_error(default_message="获取单选框失败")
def get_radio() -> Dict[str, Any]:
    """获取单选框选中状态"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_radio(data["object_name"]))


# ========== ListWidget 端点 ==========

@widget_bp.route('/get_list_items', methods=['POST'])
@handle_api_error(default_message="获取列表项失败")
def get_list_items() -> Dict[str, Any]:
    """获取列表所有项"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_list_items(data["object_name"]))


@widget_bp.route('/add_list_item', methods=['POST'])
@handle_api_error(default_message="添加列表项失败")
def add_list_item() -> Dict[str, Any]:
    """向列表添加一个新项"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "text"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.add_list_item(data["object_name"], data["text"]))


@widget_bp.route('/select_list_item', methods=['POST'])
@handle_api_error(default_message="选中列表项失败")
def select_list_item() -> Dict[str, Any]:
    """选中列表中的指定项"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "index"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.select_list_item(data["object_name"], data["index"]))


# ========== TabWidget 端点 ==========

@widget_bp.route('/set_tab', methods=['POST'])
@handle_api_error(default_message="设置标签页失败")
def set_tab() -> Dict[str, Any]:
    """设置当前标签页"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "index"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.set_tab(data["object_name"], data["index"]))


@widget_bp.route('/get_tab', methods=['POST'])
@handle_api_error(default_message="获取标签页失败")
def get_tab() -> Dict[str, Any]:
    """获取当前标签页索引"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_tab(data["object_name"]))


# ========== TreeWidget 端点 ==========

@widget_bp.route('/get_tree_items', methods=['POST'])
@handle_api_error(default_message="获取树形控件失败")
def get_tree_items() -> Dict[str, Any]:
    """获取树形控件所有项"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_tree_items(data["object_name"]))


# ========== DateTimeEdit 端点 ==========

@widget_bp.route('/set_datetime', methods=['POST'])
@handle_api_error(default_message="设置日期时间失败")
def set_datetime() -> Dict[str, Any]:
    """设置日期时间控件值"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "value"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.set_datetime_value(data["object_name"], data["value"]))


@widget_bp.route('/get_datetime', methods=['POST'])
@handle_api_error(default_message="获取日期时间失败")
def get_datetime() -> Dict[str, Any]:
    """获取日期时间控件值"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_datetime_value(data["object_name"]))


# ========== Dial 端点 ==========

@widget_bp.route('/set_dial', methods=['POST'])
@handle_api_error(default_message="设置Dial失败")
def set_dial() -> Dict[str, Any]:
    """设置Dial值"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "value"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.set_dial_value(data["object_name"], data["value"]))


@widget_bp.route('/get_dial', methods=['POST'])
@handle_api_error(default_message="获取Dial失败")
def get_dial() -> Dict[str, Any]:
    """获取Dial值"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_dial_value(data["object_name"]))


# ========== ScrollBar 端点 ==========

@widget_bp.route('/set_scrollbar', methods=['POST'])
@handle_api_error(default_message="设置滚动条失败")
def set_scrollbar() -> Dict[str, Any]:
    """设置滚动条值"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "value"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.set_scrollbar_value(data["object_name"], data["value"]))


@widget_bp.route('/get_scrollbar', methods=['POST'])
@handle_api_error(default_message="获取滚动条失败")
def get_scrollbar() -> Dict[str, Any]:
    """获取滚动条值"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_scrollbar_value(data["object_name"]))


@widget_bp.route('/set_color', methods=['POST'])
@handle_api_error(default_message="设置控件颜色失败")
def set_widget_color() -> Dict[str, Any]:
    """设置控件颜色（用于测试反馈）"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "color"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.set_widget_color(data["object_name"], data["color"]))


@widget_bp.route('/screenshot', methods=['POST'])
@handle_api_error(default_message="截取控件截图失败")
def screenshot_widget() -> Dict[str, Any]:
    """
    截取控件截图

    Request JSON:
        {
            "object_name": "widget1",
            "save_path": "/path/to/save.png"  // 可选
        }

    Returns:
        包含截图信息的响应字典（含 base64 编码的图片数据）
    """
    logger.debug("🐞 DEBUG: [widget_routes] 接收到截取控件截图请求")

    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    save_path = data.get("save_path")

    logger.debug(f"🐞 DEBUG: [widget_routes] 截取控件截图: {object_name}")

    mcp = get_mcp_instance()
    result = mcp.screenshot_widget(object_name, save_path)

    logger.debug(f"🐞 DEBUG: [widget_routes] 截取控件截图完成: {result.get('success', False)}")
    return jsonify(result)


# ========== Sprint 1: 模态对话框与焦点管理端点 ==========

@widget_bp.route('/find_modal_dialog', methods=['POST'])
@handle_api_error(default_message="检测模态对话框失败")
def find_modal_dialog() -> Dict[str, Any]:
    """检测是否存在模态对话框"""
    logger.debug("🐞 DEBUG: [widget_routes] 接收到检测模态对话框请求")
    mcp = get_mcp_instance()
    result = mcp.find_modal_dialog()
    logger.debug(f"🐞 DEBUG: [widget_routes] 检测模态对话框完成: {result.get('has_modal', False)}")
    return jsonify(result)


@widget_bp.route('/accept_dialog', methods=['POST'])
@handle_api_error(default_message="确认对话框失败")
def accept_dialog() -> Dict[str, Any]:
    """
    确认/关闭对话框

    Request JSON:
        {
            "object_name": "dialog1"  // 可选
        }
    """
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    object_name = data.get("object_name")  # 可选
    mcp = get_mcp_instance()
    return jsonify(mcp.accept_dialog(object_name))


@widget_bp.route('/reject_dialog', methods=['POST'])
@handle_api_error(default_message="取消对话框失败")
def reject_dialog() -> Dict[str, Any]:
    """
    取消/关闭对话框

    Request JSON:
        {
            "object_name": "dialog1"  // 可选
        }
    """
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    object_name = data.get("object_name")  # 可选
    mcp = get_mcp_instance()
    return jsonify(mcp.reject_dialog(object_name))


@widget_bp.route('/get_focus', methods=['POST'])
@handle_api_error(default_message="获取焦点控件失败")
def get_focus() -> Dict[str, Any]:
    """获取当前焦点控件"""
    logger.debug("🐞 DEBUG: [widget_routes] 接收到获取焦点控件请求")
    mcp = get_mcp_instance()
    result = mcp.get_focus_widget()
    logger.debug(f"🐞 DEBUG: [widget_routes] 获取焦点控件完成")
    return jsonify(result)


@widget_bp.route('/set_focus', methods=['POST'])
@handle_api_error(default_message="设置焦点失败")
def set_focus() -> Dict[str, Any]:
    """
    强制聚焦到指定控件

    Request JSON:
        {
            "object_name": "input1"
        }
    """
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    logger.debug(f"🐞 DEBUG: [widget_routes] 设置焦点: {object_name}")

    mcp = get_mcp_instance()
    result = mcp.set_focus(object_name)
    logger.debug(f"🐞 DEBUG: [widget_routes] 设置焦点完成: {result.get('success', False)}")
    return jsonify(result)


@widget_bp.route('/wait_visible', methods=['POST'])
@handle_api_error(default_message="等待控件可见失败")
def wait_visible() -> Dict[str, Any]:
    """
    等待控件可见

    Request JSON:
        {
            "object_name": "input1",
            "timeout_ms": 5000  // 可选，默认 5000ms
        }
    """
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    timeout_ms = data.get("timeout_ms", 5000)

    mcp = get_mcp_instance()
    return jsonify(mcp.wait_for_visible(object_name, timeout_ms))


@widget_bp.route('/wait_enabled', methods=['POST'])
@handle_api_error(default_message="等待控件可用失败")
def wait_enabled() -> Dict[str, Any]:
    """
    等待控件可用

    Request JSON:
        {
            "object_name": "input1",
            "timeout_ms": 5000  // 可选，默认 5000ms
        }
    """
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    timeout_ms = data.get("timeout_ms", 5000)

    mcp = get_mcp_instance()
    return jsonify(mcp.wait_for_enabled(object_name, timeout_ms))


@widget_bp.route('/send_key', methods=['POST'])
@handle_api_error(default_message="发送键盘按键失败")
def send_key() -> Dict[str, Any]:
    """
    模拟键盘按键

    Request JSON:
        {
            "object_name": "input1",
            "key": "a",  // 按键名称
            "modifier": "Ctrl"  // 可选，修饰键
        }
    """
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "key"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    key = data["key"]
    modifier = data.get("modifier", "")

    logger.debug(f"🐞 DEBUG: [widget_routes] 发送按键: {object_name}, key={key}, modifier={modifier}")

    mcp = get_mcp_instance()
    result = mcp.send_key(object_name, key, modifier)
    logger.debug(f"🐞 DEBUG: [widget_routes] 发送按键完成: {result.get('success', False)}")
    return jsonify(result)


@widget_bp.route('/send_text', methods=['POST'])
@handle_api_error(default_message="发送文本失败")
def send_text() -> Dict[str, Any]:
    """
    模拟文本输入（通过键盘事件逐字符输入）

    Request JSON:
        {
            "object_name": "input1",
            "text": "Hello World",  // 要输入的文本
            "clear_first": false  // 可选，是否在输入前清空
        }
    """
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "text"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]
    text = data["text"]
    clear_first = data.get("clear_first", False)

    logger.debug(f"🐞 DEBUG: [widget_routes] 发送文本: {object_name}, text='{text}', clear_first={clear_first}")

    mcp = get_mcp_instance()
    result = mcp.send_text(object_name, text, clear_first)
    logger.debug(f"🐞 DEBUG: [widget_routes] 发送文本完成: {result.get('success', False)}")
    return jsonify(result)


@widget_bp.route('/double_click', methods=['POST'])
@handle_api_error(default_message="鼠标双击失败")
def double_click() -> Dict[str, Any]:
    """
    模拟鼠标双击操作

    Request JSON:
        {
            "object_name": "btn1"
        }
    """
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]

    logger.debug(f"🐞 DEBUG: [widget_routes] 双击: {object_name}")

    mcp = get_mcp_instance()
    result = mcp.double_click(object_name)
    logger.debug(f"🐞 DEBUG: [widget_routes] 双击完成: {result.get('success', False)}")
    return jsonify(result)


@widget_bp.route('/right_click', methods=['POST'])
@handle_api_error(default_message="鼠标右键点击失败")
def right_click() -> Dict[str, Any]:
    """
    模拟鼠标右键点击操作

    Request JSON:
        {
            "object_name": "btn1"
        }
    """
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]

    logger.debug(f"🐞 DEBUG: [widget_routes] 右键点击: {object_name}")

    mcp = get_mcp_instance()
    result = mcp.right_click(object_name)
    logger.debug(f"🐞 DEBUG: [widget_routes] 右键点击完成: {result.get('success', False)}")
    return jsonify(result)


@widget_bp.route('/show_context_menu', methods=['POST'])
@handle_api_error(default_message="显示上下文菜单失败")
def show_context_menu() -> Dict[str, Any]:
    """
    触发/显示目标控件的上下文菜单

    Request JSON:
        {
            "object_name": "btn1"
        }
    """
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    object_name = data["object_name"]

    logger.debug(f"🐞 DEBUG: [widget_routes] 显示上下文菜单: {object_name}")

    mcp = get_mcp_instance()
    result = mcp.show_context_menu(object_name)
    logger.debug(f"🐞 DEBUG: [widget_routes] 显示上下文菜单完成: {result.get('success', False)}")
    return jsonify(result)


# ========== QTableWidget 表格操作路由 ==========

@widget_bp.route('/get_cell', methods=['POST'])
@handle_api_error(default_message="获取单元格失败")
def get_cell() -> Dict[str, Any]:
    """获取表格单元格文本"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "row", "col"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_cell(data["object_name"], data["row"], data["col"]))


@widget_bp.route('/set_cell', methods=['POST'])
@handle_api_error(default_message="设置单元格失败")
def set_cell() -> Dict[str, Any]:
    """设置表格单元格文本"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "row", "col", "text"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.set_cell(data["object_name"], data["row"], data["col"], data["text"]))


@widget_bp.route('/select_row', methods=['POST'])
@handle_api_error(default_message="选中表格行失败")
def select_row() -> Dict[str, Any]:
    """选中表格指定行"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name", "row"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.select_row(data["object_name"], data["row"]))


@widget_bp.route('/get_selected_row', methods=['POST'])
@handle_api_error(default_message="获取选中行失败")
def get_selected_row() -> Dict[str, Any]:
    """获取表格当前选中行"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_selected_row(data["object_name"]))


@widget_bp.route('/get_selected_cell', methods=['POST'])
@handle_api_error(default_message="获取选中单元格失败")
def get_selected_cell() -> Dict[str, Any]:
    """获取表格当前选中单元格"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_selected_cell(data["object_name"]))


@widget_bp.route('/get_row_count', methods=['POST'])
@handle_api_error(default_message="获取行数失败")
def get_row_count() -> Dict[str, Any]:
    """获取表格行数"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_row_count(data["object_name"]))


@widget_bp.route('/get_column_count', methods=['POST'])
@handle_api_error(default_message="获取列数失败")
def get_column_count() -> Dict[str, Any]:
    """获取表格列数"""
    data = request.get_json()
    if data is None:
        raise ValueError("请求数据格式错误，需要 JSON")

    error = validate_required_fields(data, ["object_name"])
    if error:
        return jsonify(error)

    mcp = get_mcp_instance()
    return jsonify(mcp.get_column_count(data["object_name"]))


# ========== 路由设置函数 ==========

def setup_widget_routes(app):
    """
    设置控件操作路由到 Flask 应用

    Args:
        app: Flask 应用实例

    Usage:
        from flask import Flask
        from backend.api_server.routes.widget_routes import setup_widget_routes

        app = Flask(__name__)
        setup_widget_routes(app)
    """
    logger.info("🐞 DEBUG: [widget_routes] 注册控件操作路由")

    if not FLASK_AVAILABLE:
        logger.critical("Flask 未安装，无法注册路由")
        return False

    try:
        app.register_blueprint(widget_bp)
        logger.info("✅ 控件操作路由注册成功")

        # 打印注册的路由
        for rule in app.url_map.iter_rules():
            if '/api/widget/' in rule.rule:
                logger.debug(f"  路由: {rule.methods} {rule.rule}")

        return True

    except Exception as e:
        logger.error(f"❌ 控件操作路由注册失败: {e}")
        return False


# ========== 导出 ==========

__all__ = [
    "widget_bp",
    "setup_widget_routes"
]
