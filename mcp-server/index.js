#!/usr/bin/env node

/**
 * PyQt6 MCP Server v2.0.0
 * 让 AI 能够通过 MCP 协议精确操作 PyQt6 应用程序的 GUI 控件
 *
 * 技术栈:
 * - Node.js + MCP SDK（stdio 传输）
 * - HTTP + WebSocket 客户端（连接嵌入在 PyQt6 进程中的 Flask API Server）
 * - Python 脚本（PyAutoGUI 辅助功能）
 */

import { Server } from '@modelcontextprotocol/sdk/server/index.js';
import { StdioServerTransport } from '@modelcontextprotocol/sdk/server/stdio.js';
import {
  CallToolRequestSchema,
  ListToolsRequestSchema,
} from '@modelcontextprotocol/sdk/types.js';
import { spawn } from 'child_process';
import { existsSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';
import httpClient from './http_client.js';
import wsClient from './websocket_client.js';
import { PYQT6_TOOLS } from './pyqt6-tools.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

console.error('[MCP Server] PyQt6 MCP Server v2.0.0 - initializing');

// 创建 MCP 服务器
const server = new Server(
  {
    name: 'pyqt6-mcp-server',
    version: '2.0.0',
  },
  {
    capabilities: {
      tools: {},
    },
  }
);

// Python 脚本路径（PyAutoGUI 辅助功能）
const SCRIPT_DIR = join(__dirname, 'scripts');

// 构建 PyQt6 工具名到定义的映射
const pyqt6ToolMap = new Map();
for (const tool of PYQT6_TOOLS) {
  pyqt6ToolMap.set(tool.name, tool);
}

// 辅助函数：执行 Python 脚本（PyAutoGUI 功能）
async function runPython(scriptName, args = []) {
  console.error(`[Python] Executing ${scriptName}`, { args });

  const scriptPath = join(SCRIPT_DIR, scriptName);

  if (!existsSync(scriptPath)) {
    throw new Error(`Python script not found: ${scriptPath}`);
  }

  return new Promise((resolve, reject) => {
    const python = spawn('python', [scriptPath, ...args], {
      stdio: ['ignore', 'pipe', 'pipe'],
    });

    let stdout = '';
    let stderr = '';

    python.stdout.on('data', (data) => {
      stdout += data.toString();
    });

    python.stderr.on('data', (data) => {
      stderr += data.toString();
    });

    python.on('close', (code) => {
      console.error(`[Python] ${scriptName} exited with code ${code}`);

      if (code !== 0) {
        reject(new Error(`Python script failed (code ${code}): ${stderr}`));
      } else {
        try {
          resolve(JSON.parse(stdout));
        } catch (e) {
          resolve({ raw: stdout });
        }
      }
    });

    python.on('error', (err) => {
      console.error(`[Python] ${scriptName} error: ${err.message}`);
      reject(new Error(`Cannot execute Python script: ${err.message}`));
    });
  });
}

// ========== PyAutoGUI 基础工具定义 ==========

const PYAUTOGUI_TOOLS = [
  {
    name: 'click',
    description: '在屏幕指定坐标点击鼠标',
    inputSchema: {
      type: 'object',
      properties: {
        x: { type: 'number', description: 'X 坐标' },
        y: { type: 'number', description: 'Y 坐标' },
        button: { type: 'string', enum: ['left', 'right', 'middle'], description: '鼠标按钮 (默认: left)', default: 'left' },
        clicks: { type: 'number', description: '点击次数 (默认: 1)', default: 1 },
      },
      required: ['x', 'y'],
    },
  },
  {
    name: 'screenshot',
    description: '截取屏幕内容并返回 Base64 编码的图片',
    inputSchema: {
      type: 'object',
      properties: {
        region: { type: 'string', description: '截图区域 (格式: "x,y,width,height"，可选)' },
      },
    },
  },
  {
    name: 'type_text',
    description: '在当前位置输入文本',
    inputSchema: {
      type: 'object',
      properties: {
        text: { type: 'string', description: '要输入的文本' },
        interval: { type: 'number', description: '每个字符之间的间隔（秒，默认: 0）', default: 0 },
      },
      required: ['text'],
    },
  },
  {
    name: 'press_key',
    description: '按下并释放一个键盘按键',
    inputSchema: {
      type: 'object',
      properties: {
        key: { type: 'string', description: '按键名称 (如: enter, tab, esc, space, f1, etc.)' },
        presses: { type: 'number', description: '按压次数 (默认: 1)', default: 1 },
      },
      required: ['key'],
    },
  },
  {
    name: 'hotkey',
    description: '按下组合键 (如: ctrl+c, ctrl+v, alt+tab)',
    inputSchema: {
      type: 'object',
      properties: {
        keys: { type: 'string', description: '组合键，用 + 分隔 (如: "ctrl+c")' },
      },
      required: ['keys'],
    },
  },
  {
    name: 'move_mouse',
    description: '移动鼠标到指定坐标',
    inputSchema: {
      type: 'object',
      properties: {
        x: { type: 'number', description: '目标 X 坐标' },
        y: { type: 'number', description: '目标 Y 坐标' },
        duration: { type: 'number', description: '移动持续时间（秒，默认: 0）', default: 0 },
      },
      required: ['x', 'y'],
    },
  },
  {
    name: 'get_mouse_position',
    description: '获取当前鼠标位置',
    inputSchema: { type: 'object', properties: {} },
  },
  {
    name: 'get_screen_size',
    description: '获取屏幕分辨率',
    inputSchema: { type: 'object', properties: {} },
  },
  {
    name: 'locate_on_screen',
    description: '在屏幕上查找图像并返回位置',
    inputSchema: {
      type: 'object',
      properties: {
        image_path: { type: 'string', description: '要查找的图片路径' },
        confidence: { type: 'number', description: '匹配置信度 (0-1，默认: 0.9)', default: 0.9 },
      },
      required: ['image_path'],
    },
  },
  {
    name: 'drag_to',
    description: '拖拽鼠标到指定位置',
    inputSchema: {
      type: 'object',
      properties: {
        x: { type: 'number', description: '目标 X 坐标' },
        y: { type: 'number', description: '目标 Y 坐标' },
        duration: { type: 'number', description: '拖拽持续时间（秒，默认: 1）', default: 1 },
        button: { type: 'string', enum: ['left', 'right', 'middle'], description: '鼠标按钮 (默认: left)', default: 'left' },
      },
      required: ['x', 'y'],
    },
  },
];

// ========== 注册工具列表处理器 ==========

server.setRequestHandler(ListToolsRequestSchema, async () => {
  console.error('[MCP Server] Tools list requested');
  return {
    tools: [...PYAUTOGUI_TOOLS, ...PYQT6_TOOLS],
  };
});

// ========== 注册工具调用处理器 ==========

server.setRequestHandler(CallToolRequestSchema, async (request) => {
  const { name, arguments: args } = request.params;

  console.error(`[MCP] Tool call: ${name}`, { args });

  try {
    // ===== PyAutoGUI 工具 =====
    switch (name) {
      case 'click': {
        const { x, y, button = 'left', clicks = 1 } = args;
        const result = await runPython('click.py', [String(x), String(y), button, String(clicks)]);
        return { content: [{ type: 'text', text: `Click completed (${button} x${clicks}) at (${x}, ${y})\nResult: ${JSON.stringify(result)}` }] };
      }
      case 'screenshot': {
        const { region } = args || {};
        const pyArgs = region ? [region] : [];
        const result = await runPython('screenshot.py', pyArgs);
        return {
          content: [
            { type: 'image', data: result.base64, mimeType: 'image/png' },
            { type: 'text', text: `Screenshot: ${result.width}x${result.height}, file: ${result.path}` },
          ],
        };
      }
      case 'type_text': {
        const { text, interval = 0 } = args;
        const result = await runPython('type_text.py', [text, String(interval)]);
        return { content: [{ type: 'text', text: `Text input completed: "${text}" (${text.length} chars)` }] };
      }
      case 'press_key': {
        const { key, presses = 1 } = args;
        const result = await runPython('press_key.py', [key, String(presses)]);
        return { content: [{ type: 'text', text: `Key press completed: ${key} x${presses}` }] };
      }
      case 'hotkey': {
        const { keys } = args;
        const keyList = keys.split('+').map(k => k.trim());
        const result = await runPython('hotkey.py', keyList);
        return { content: [{ type: 'text', text: `Hotkey completed: ${keys}` }] };
      }
      case 'move_mouse': {
        const { x, y, duration = 0 } = args;
        const result = await runPython('move_mouse.py', [String(x), String(y), String(duration)]);
        return { content: [{ type: 'text', text: `Mouse moved to (${x}, ${y}) in ${duration}s` }] };
      }
      case 'get_mouse_position': {
        const result = await runPython('get_mouse_position.py');
        return { content: [{ type: 'text', text: `Mouse position: X=${result.x}, Y=${result.y}` }] };
      }
      case 'get_screen_size': {
        const result = await runPython('get_screen_size.py');
        return { content: [{ type: 'text', text: `Screen size: ${result.width}x${result.height}` }] };
      }
      case 'locate_on_screen': {
        const { image_path, confidence = 0.9 } = args;
        const result = await runPython('locate_on_screen.py', [image_path, String(confidence)]);
        if (result.found) {
          return { content: [{ type: 'text', text: `Image found at (${result.left}, ${result.top}), size: ${result.width}x${result.height}, center: (${result.center_x}, ${result.center_y})` }] };
        } else {
          return { content: [{ type: 'text', text: `Image not found: ${image_path} (confidence: ${confidence})` }] };
        }
      }
      case 'drag_to': {
        const { x, y, duration = 1, button = 'left' } = args;
        const result = await runPython('drag_to.py', [String(x), String(y), String(duration), button]);
        return { content: [{ type: 'text', text: `Drag completed to (${x}, ${y}) with ${button} button in ${duration}s` }] };
      }
    }

    // ===== PyQt6 工具（通过 HTTP API 通用调用） =====
    const toolDef = pyqt6ToolMap.get(name);
    if (toolDef) {
      console.error(`[PyQt6] ${name} -> ${toolDef.method} ${toolDef.endpoint}`, { args });

      try {
        let result;
        if (toolDef.method === 'GET') {
          result = await httpClient.get(toolDef.endpoint);
        } else {
          result = await httpClient.post(toolDef.endpoint, args);
        }
        return {
          content: [{ type: 'text', text: `${name} succeeded\nResult: ${JSON.stringify(result, null, 2)}` }],
        };
      } catch (error) {
        return {
          content: [{ type: 'text', text: `${name} failed: ${error.message}` }],
          isError: true,
        };
      }
    }

    throw new Error(`Unknown tool: ${name}`);
  } catch (error) {
    console.error(`[MCP] Tool error: ${name}`, { error: error.message });
    return {
      content: [{ type: 'text', text: `Operation failed: ${error.message}` }],
      isError: true,
    };
  }
});

// ========== 启动服务器 ==========

async function main() {
  console.error('[MCP Server] Starting stdio transport');

  // 连接 WebSocket（可选）
  try {
    await wsClient.connect();
    console.error('[MCP Server] WebSocket connected');

    wsClient.on('state_change', (data) => {
      console.error('[MCP Server] Widget state change:', data);
    });

    wsClient.on('widget_update', (data) => {
      console.error('[MCP Server] Widget update:', data);
    });
  } catch (error) {
    console.error('[MCP Server] WebSocket connection failed, using HTTP-only mode:', error.message);
  }

  // 设置 HTTP 客户端基础 URL（支持环境变量覆盖）
  const apiURL = process.env.PYQT6_API_URL || 'http://127.0.0.1:5000';
  httpClient.setBaseURL(apiURL);
  console.error('[MCP Server] HTTP client configured:', apiURL);

  const transport = new StdioServerTransport();
  await server.connect(transport);

  console.error(`[MCP Server] PyQt6 MCP Server v2.0.0 started`);
  console.error(`[MCP Server] Available tools: ${PYAUTOGUI_TOOLS.length} PyAutoGUI + ${PYQT6_TOOLS.length} PyQt6 = ${PYAUTOGUI_TOOLS.length + PYQT6_TOOLS.length} total`);
  console.error('[MCP Server] Safety: FAILSAFE enabled (move mouse to top-left corner to abort)');
}

main().catch((error) => {
  console.error('[MCP Server] Startup failed:', { error: error.message });
  process.exit(1);
});
