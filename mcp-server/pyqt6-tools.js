/**
 * PyQt6 MCP Server 工具定义
 *
 * 定义所有 PyQt6 专用 MCP 工具的接口规范。
 * 参数名统一使用 snake_case，与 Python Flask API 保持一致。
 * 每个工具包含 endpoint 字段，指向对应的 HTTP API 路径。
 */

export const PYQT6_TOOLS = [
  // ========== 窗口管理 ==========
  {
    name: 'pyqt6_find_window',
    description: '查找 PyQt6 窗口（通过窗口标题关键词）',
    endpoint: '/api/widget/find',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        title_keyword: {
          type: 'string',
          description: '窗口标题关键词'
        }
      },
      required: ['title_keyword']
    }
  },

  {
    name: 'pyqt6_activate_window',
    description: '激活窗口到前台',
    endpoint: '/api/widget/activate',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        hwnd: {
          type: 'string',
          description: '窗口句柄（十六进制字符串）'
        }
      },
      required: ['hwnd']
    }
  },

  // ========== 控件查找 ==========
  {
    name: 'pyqt6_find_widget',
    description: '通过 object_name 查找控件',
    endpoint: '/api/widget/find',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '控件的 objectName 属性'
        },
        widget_type: {
          type: 'string',
          enum: ['QPushButton', 'QLineEdit', 'QCheckBox', 'QSlider', 'QLabel', 'QTextEdit'],
          description: '控件类型（可选，加速查找）'
        }
      },
      required: ['object_name']
    }
  },

  // ========== 按钮操作 ==========
  {
    name: 'pyqt6_click_button',
    description: '点击按钮',
    endpoint: '/api/widget/click',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '按钮的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  // ========== 文本框操作 ==========
  {
    name: 'pyqt6_set_text',
    description: '设置文本框内容',
    endpoint: '/api/widget/set_text',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '文本框的 objectName'
        },
        text: {
          type: 'string',
          description: '要设置的文本'
        }
      },
      required: ['object_name', 'text']
    }
  },

  {
    name: 'pyqt6_get_text',
    description: '获取文本框内容（支持 QLineEdit, QTextEdit, QLabel）',
    endpoint: '/api/widget/get_text',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '文本框的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_clear_text',
    description: '清空文本框',
    endpoint: '/api/widget/clear_text',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '文本框的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_send_text',
    description: '向控件追加输入文本（模拟键盘输入）',
    endpoint: '/api/widget/send_text',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '控件的 objectName'
        },
        text: {
          type: 'string',
          description: '要追加输入的文本'
        }
      },
      required: ['object_name', 'text']
    }
  },

  {
    name: 'pyqt6_send_key',
    description: '向控件发送键盘按键（模拟按键操作）',
    endpoint: '/api/widget/send_key',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '控件的 objectName'
        },
        key: {
          type: 'string',
          description: '要发送的按键（如 Enter, Tab, Escape 等）'
        }
      },
      required: ['object_name', 'key']
    }
  },

  // ========== 复选框操作 ==========
  {
    name: 'pyqt6_set_checkbox',
    description: '设置复选框状态',
    endpoint: '/api/widget/set_checkbox',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '复选框的 objectName'
        },
        checked: {
          type: 'boolean',
          description: '是否勾选'
        }
      },
      required: ['object_name', 'checked']
    }
  },

  {
    name: 'pyqt6_get_checkbox',
    description: '获取复选框状态',
    endpoint: '/api/widget/get_checkbox',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '复选框的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  // ========== 滑块操作 ==========
  {
    name: 'pyqt6_set_slider',
    description: '设置滑块值',
    endpoint: '/api/widget/set_slider',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '滑块的 objectName'
        },
        value: {
          type: 'integer',
          description: '滑块值（在 min 和 max 之间）',
          minimum: 0,
          maximum: 100
        }
      },
      required: ['object_name', 'value']
    }
  },

  {
    name: 'pyqt6_get_slider',
    description: '获取滑块值',
    endpoint: '/api/widget/get_slider',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '滑块的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  // ========== 验证工具 ==========
  {
    name: 'pyqt6_screenshot_widget',
    description: '截取控件截图',
    endpoint: '/api/widget/screenshot',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '控件的 objectName'
        },
        save_path: {
          type: 'string',
          description: '保存路径（可选）'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_get_widget_info',
    description: '获取控件详细信息（位置、大小、状态等）',
    endpoint: '/api/widget/info',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '控件的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_list_widgets',
    description: '列出窗口中所有设置了 objectName 的控件',
    endpoint: '/api/widget/list',
    method: 'GET',
    inputSchema: {
      type: 'object',
      properties: {}
    }
  },

  // ========== ========== ==========
  // ========== 扩展控件工具 (P0) ==========
  // ========== ========== ==========

  // ========== QComboBox ==========
  {
    name: 'pyqt6_set_combobox_index',
    description: '设置下拉框选中项索引',
    endpoint: '/api/widget/set_combobox',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '下拉框的 objectName'
        },
        index: {
          type: 'integer',
          description: '要选中的索引（从0开始）'
        }
      },
      required: ['object_name', 'index']
    }
  },

  {
    name: 'pyqt6_get_combobox_index',
    description: '获取下拉框当前选中索引和文本',
    endpoint: '/api/widget/get_combobox',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '下拉框的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_get_combobox_items',
    description: '获取下拉框所有选项列表',
    endpoint: '/api/widget/get_combobox_items',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '下拉框的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_set_combobox_by_text',
    description: '通过文本内容设置下拉框选项',
    endpoint: '/api/widget/set_combobox',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '下拉框的 objectName'
        },
        text: {
          type: 'string',
          description: '要选中的选项文本'
        }
      },
      required: ['object_name', 'text']
    }
  },

  // ========== QSpinBox ==========
  {
    name: 'pyqt6_set_spinbox_value',
    description: '设置数字输入框值',
    endpoint: '/api/widget/set_spinbox',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '数字输入框的 objectName'
        },
        value: {
          type: 'integer',
          description: '要设置的数值'
        }
      },
      required: ['object_name', 'value']
    }
  },

  {
    name: 'pyqt6_get_spinbox_value',
    description: '获取数字输入框当前值',
    endpoint: '/api/widget/get_spinbox',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '数字输入框的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_get_spinbox_range',
    description: '获取数字输入框的最小值和最大值',
    endpoint: '/api/widget/get_spinbox',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '数字输入框的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  // ========== QTableWidget ==========
  {
    name: 'pyqt6_get_cell',
    description: '获取表格单元格的文本内容',
    endpoint: '/api/widget/get_cell',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '表格的 objectName'
        },
        row: {
          type: 'integer',
          description: '行号（从0开始）'
        },
        col: {
          type: 'integer',
          description: '列号（从0开始）'
        }
      },
      required: ['object_name', 'row', 'col']
    }
  },

  {
    name: 'pyqt6_set_cell',
    description: '设置表格单元格的文本内容',
    endpoint: '/api/widget/set_cell',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '表格的 objectName'
        },
        row: {
          type: 'integer',
          description: '行号（从0开始）'
        },
        col: {
          type: 'integer',
          description: '列号（从0开始）'
        },
        text: {
          type: 'string',
          description: '要设置的文本内容'
        }
      },
      required: ['object_name', 'row', 'col', 'text']
    }
  },

  {
    name: 'pyqt6_get_row_count',
    description: '获取表格行数',
    endpoint: '/api/widget/get_cell',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '表格的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_get_column_count',
    description: '获取表格列数',
    endpoint: '/api/widget/get_cell',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '表格的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_select_row',
    description: '选中表格的指定行',
    endpoint: '/api/widget/select_row',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '表格的 objectName'
        },
        row: {
          type: 'integer',
          description: '要选中的行号（从0开始）'
        }
      },
      required: ['object_name', 'row']
    }
  },

  {
    name: 'pyqt6_get_selected_row',
    description: '获取表格当前选中行号',
    endpoint: '/api/widget/get_cell',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '表格的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_get_selected_cell',
    description: '获取表格当前选中单元格信息',
    endpoint: '/api/widget/get_cell',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '表格的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  // ========== QTabWidget ==========
  {
    name: 'pyqt6_set_tab',
    description: '切换标签页到指定索引',
    endpoint: '/api/widget/set_tab',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '标签页控件的 objectName'
        },
        index: {
          type: 'integer',
          description: '要切换到的标签页索引（从0开始）'
        }
      },
      required: ['object_name', 'index']
    }
  },

  {
    name: 'pyqt6_get_tab',
    description: '获取当前标签页索引',
    endpoint: '/api/widget/get_tab',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '标签页控件的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_get_tab_count',
    description: '获取标签页总数',
    endpoint: '/api/widget/get_tab',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '标签页控件的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_get_tab_text',
    description: '获取指定标签页的标题文本',
    endpoint: '/api/widget/get_tab',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '标签页控件的 objectName'
        },
        index: {
          type: 'integer',
          description: '标签页索引（从0开始）'
        }
      },
      required: ['object_name', 'index']
    }
  },

  // ========== ========== ==========
  // ========== 辅助控件工具 (P1) ==========
  // ========== ========== ==========

  // ========== QRadioButton ==========
  {
    name: 'pyqt6_set_radio',
    description: '设置单选按钮的选中状态',
    endpoint: '/api/widget/set_radio',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '单选按钮的 objectName'
        },
        checked: {
          type: 'boolean',
          description: '是否选中（true=选中，false=取消）'
        }
      },
      required: ['object_name', 'checked']
    }
  },

  {
    name: 'pyqt6_get_radio',
    description: '获取单选按钮的选中状态',
    endpoint: '/api/widget/get_radio',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '单选按钮的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  // ========== QProgressBar ==========
  {
    name: 'pyqt6_set_progress',
    description: '设置进度条的值',
    endpoint: '/api/widget/set_progress',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '进度条的 objectName'
        },
        value: {
          type: 'integer',
          description: '要设置的进度值（在 minimum 和 maximum 之间）'
        }
      },
      required: ['object_name', 'value']
    }
  },

  {
    name: 'pyqt6_get_progress',
    description: '获取进度条的当前值、最小值和最大值',
    endpoint: '/api/widget/get_progress',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '进度条的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  // ========== QListWidget ==========
  {
    name: 'pyqt6_get_list_items',
    description: '获取列表中所有项',
    endpoint: '/api/widget/get_list_items',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '列表控件的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  {
    name: 'pyqt6_add_list_item',
    description: '向列表添加一个新项',
    endpoint: '/api/widget/add_list_item',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '列表控件的 objectName'
        },
        text: {
          type: 'string',
          description: '要添加的项文本内容'
        }
      },
      required: ['object_name', 'text']
    }
  },

  {
    name: 'pyqt6_select_list_item',
    description: '选中列表中的指定项',
    endpoint: '/api/widget/select_list_item',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '列表控件的 objectName'
        },
        index: {
          type: 'integer',
          description: '要选中的项索引（从0开始）'
        }
      },
      required: ['object_name', 'index']
    }
  },

  {
    name: 'pyqt6_get_selected_list_item',
    description: '获取列表当前选中项的信息',
    endpoint: '/api/widget/get_list_items',
    method: 'POST',
    inputSchema: {
      type: 'object',
      properties: {
        object_name: {
          type: 'string',
          description: '列表控件的 objectName'
        }
      },
      required: ['object_name']
    }
  },

  // ========== 应用信息工具 ==========

  {
    name: 'pyqt6_app_health',
    description: '检查应用健康状态',
    endpoint: '/api/app/health',
    method: 'GET',
    inputSchema: {
      type: 'object',
      properties: {}
    }
  },

  {
    name: 'pyqt6_app_info',
    description: '获取应用信息（应用名称、版本、Python 版本、PyQt 版本等）',
    endpoint: '/api/app/info',
    method: 'GET',
    inputSchema: {
      type: 'object',
      properties: {}
    }
  },

  {
    name: 'pyqt6_app_screenshot',
    description: '截取应用窗口截图',
    endpoint: '/api/app/screenshot',
    method: 'GET',
    inputSchema: {
      type: 'object',
      properties: {
        save_path: {
          type: 'string',
          description: '保存路径（可选）'
        }
      }
    }
  }
];
