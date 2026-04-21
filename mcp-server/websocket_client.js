#!/usr/bin/env node

/**
 * WebSocket 客户端
 * 使用 socket.io-client 连接到 PyQt6 应用的 WebSocket 服务器
 *
 * 功能:
 * - 连接/断开 WebSocket 服务器
 * - 发送/接收事件
 * - 订阅/取消订阅控件更新
 */

import { io } from 'socket.io-client';

// 🐞 DEBUG: 模块加载
console.error('🐞 DEBUG: WebSocketClient 模块加载');

/**
 * WebSocket 客户端类
 */
class WebSocketClient {
  constructor(url) {
    // 🐞 DEBUG: 构造函数
    console.error('🐞 DEBUG: WebSocketClient 构造函数', { url });

    this.url = url;
    this.socket = null;
    this.connected = false;
    this.eventHandlers = new Map();
    this.subscribedWidgets = new Set();
  }

  /**
   * 连接到服务器
   */
  async connect() {
    // 🐞 DEBUG: 连接开始
    console.error('🐞 DEBUG: WebSocketClient.connect() - 开始连接', { url: this.url });

    if (this.socket && this.connected) {
      console.error('🐞 DEBUG: WebSocketClient.connect() - 已连接');
      return true;
    }

    return new Promise((resolve, reject) => {
      try {
        // 创建 socket.io 客户端实例
        this.socket = io(this.url, {
          transports: ['websocket', 'polling'],
          reconnection: true,
          reconnectionDelay: 1000,
          reconnectionAttempts: 5,
        });

        // 监听连接事件
        this.socket.on('connect', () => {
          // 🐞 DEBUG: 连接成功
          console.error('🐞 DEBUG: WebSocketClient.connect() - 连接成功', {
            socketId: this.socket.id,
          });

          this.connected = true;
          resolve(true);
        });

        // 监听断开事件
        this.socket.on('disconnect', (reason) => {
          // 🐞 DEBUG: 断开连接
          console.error('🐞 DEBUG: WebSocketClient - 断开连接', { reason });

          this.connected = false;

          // 通知事件处理器
          this._emitToHandlers('disconnect', { reason });
        });

        // 监听错误事件
        this.socket.on('connect_error', (error) => {
          // 🐞 DEBUG: 连接错误
          console.error('🐞 DEBUG: WebSocketClient - 连接错误', {
            error: error.message,
          });

          reject(error);
        });

        // 监听服务器消息
        this.socket.on('message', (data) => {
          // 🐞 DEBUG: 收到消息
          console.error('🐞 DEBUG: WebSocketClient - 收到消息', { data });

          this._emitToHandlers('message', data);
        });

        // 监听控件更新事件
        this.socket.on('widget_update', (data) => {
          // 🐞 DEBUG: 控件更新
          console.error('🐞 DEBUG: WebSocketClient - 控件更新', {
            widgetName: data.widgetName,
            properties: Object.keys(data.properties),
          });

          this._emitToHandlers('widget_update', data);
        });

        // 监听错误消息
        this.socket.on('error', (error) => {
          // 🐞 DEBUG: 服务器错误
          console.error('🐞 DEBUG: WebSocketClient - 服务器错误', {
            error: error.message || error,
          });

          this._emitToHandlers('error', error);
        });

        // 监听订阅确认
        this.socket.on('subscribed', (data) => {
          // 🐞 DEBUG: 订阅确认
          console.error('🐞 DEBUG: WebSocketClient - 订阅确认', { data });

          this._emitToHandlers('subscribed', data);
        });

        // 监听取消订阅确认
        this.socket.on('unsubscribed', (data) => {
          // 🐞 DEBUG: 取消订阅确认
          console.error('🐞 DEBUG: WebSocketClient - 取消订阅确认', { data });

          this._emitToHandlers('unsubscribed', data);
        });
      } catch (error) {
        // 🐞 DEBUG: 创建 socket 失败
        console.error('🐞 DEBUG: WebSocketClient.connect() - 创建 socket 失败', {
          error: error.message,
        });

        reject(error);
      }
    });
  }

  /**
   * 断开连接
   */
  disconnect() {
    // 🐞 DEBUG: 断开连接
    console.error('🐞 DEBUG: WebSocketClient.disconnect() - 断开连接');

    if (this.socket) {
      this.socket.disconnect();
      this.socket = null;
      this.connected = false;
      this.eventHandlers.clear();
      this.subscribedWidgets.clear();

      console.error('🐞 DEBUG: WebSocketClient.disconnect() - 已断开');
    }
  }

  /**
   * 监听事件
   * @param {string} event - 事件名称
   * @param {Function} handler - 事件处理器
   */
  on(event, handler) {
    // 🐞 DEBUG: 注册事件处理器
    console.error('🐞 DEBUG: WebSocketClient.on() - 注册事件处理器', { event });

    if (!this.eventHandlers.has(event)) {
      this.eventHandlers.set(event, []);
    }

    this.eventHandlers.get(event).push(handler);
  }

  /**
   * 取消监听事件
   * @param {string} event - 事件名称
   * @param {Function} handler - 事件处理器
   */
  off(event, handler) {
    // 🐞 DEBUG: 取消事件处理器
    console.error('🐞 DEBUG: WebSocketClient.off() - 取消事件处理器', { event });

    if (this.eventHandlers.has(event)) {
      const handlers = this.eventHandlers.get(event);

      if (handler) {
        // 移除指定的处理器
        const index = handlers.indexOf(handler);
        if (index > -1) {
          handlers.splice(index, 1);
        }
      } else {
        // 移除所有处理器
        this.eventHandlers.delete(event);
      }
    }
  }

  /**
   * 发送事件
   * @param {string} event - 事件名称
   * @param {*} data - 事件数据
   */
  emit(event, data) {
    // 🐞 DEBUG: 发送事件
    console.error('🐞 DEBUG: WebSocketClient.emit() - 发送事件', {
      event,
      dataType: typeof data,
    });

    if (!this.socket || !this.connected) {
      console.error('🐞 DEBUG: WebSocketClient.emit() - 未连接');
      throw new Error('WebSocket 未连接');
    }

    this.socket.emit(event, data);
  }

  /**
   * 订阅控件
   * @param {string} widgetName - 控件名称
   */
  async subscribeWidget(widgetName) {
    // 🐞 DEBUG: 订阅控件
    console.error('🐞 DEBUG: WebSocketClient.subscribeWidget() - 订阅控件', {
      widgetName,
    });

    if (!this.socket || !this.connected) {
      console.error('🐞 DEBUG: WebSocketClient.subscribeWidget() - 未连接');
      throw new Error('WebSocket 未连接');
    }

    this.subscribedWidgets.add(widgetName);

    return new Promise((resolve, reject) => {
      this.socket.emit('subscribe', { widgetName }, (response) => {
        // 🐞 DEBUG: 订阅响应
        console.error('🐞 DEBUG: WebSocketClient.subscribeWidget() - 订阅响应', {
          response,
        });

        if (response.success) {
          resolve(response);
        } else {
          reject(new Error(response.error || '订阅失败'));
        }
      });
    });
  }

  /**
   * 取消订阅控件
   * @param {string} widgetName - 控件名称
   */
  async unsubscribeWidget(widgetName) {
    // 🐞 DEBUG: 取消订阅控件
    console.error('🐞 DEBUG: WebSocketClient.unsubscribeWidget() - 取消订阅控件', {
      widgetName,
    });

    if (!this.socket || !this.connected) {
      console.error('🐞 DEBUG: WebSocketClient.unsubscribeWidget() - 未连接');
      throw new Error('WebSocket 未连接');
    }

    this.subscribedWidgets.delete(widgetName);

    return new Promise((resolve, reject) => {
      this.socket.emit('unsubscribe', { widgetName }, (response) => {
        // 🐞 DEBUG: 取消订阅响应
        console.error('🐞 DEBUG: WebSocketClient.unsubscribeWidget() - 取消订阅响应', {
          response,
        });

        if (response.success) {
          resolve(response);
        } else {
          reject(new Error(response.error || '取消订阅失败'));
        }
      });
    });
  }

  /**
   * 获取已订阅的控件列表
   * @returns {Array<string>} 已订阅的控件名称列表
   */
  getSubscribedWidgets() {
    // 🐞 DEBUG: 获取已订阅的控件
    console.error('🐞 DEBUG: WebSocketClient.getSubscribedWidgets() - 获取已订阅的控件');

    return Array.from(this.subscribedWidgets);
  }

  /**
   * 检查是否已连接
   * @returns {boolean} 连接状态
   */
  isConnected() {
    // 🐞 DEBUG: 检查连接状态
    console.error('🐞 DEBUG: WebSocketClient.isConnected() - 检查连接状态', {
      connected: this.connected,
    });

    return this.connected;
  }

  /**
   * 获取 Socket 实例
   * @returns {Socket} socket.io 实例
   */
  getSocket() {
    // 🐞 DEBUG: 获取 Socket 实例
    console.error('🐞 DEBUG: WebSocketClient.getSocket() - 获取 Socket 实例');

    return this.socket;
  }

  /**
   * 内部方法：触发事件处理器
   * @param {string} event - 事件名称
   * @param {*} data - 事件数据
   * @private
   */
  _emitToHandlers(event, data) {
    if (this.eventHandlers.has(event)) {
      const handlers = this.eventHandlers.get(event);

      for (const handler of handlers) {
        try {
          handler(data);
        } catch (error) {
          console.error(
            '🐞 DEBUG: WebSocketClient - 事件处理器错误',
            { event, error: error.message }
          );
        }
      }
    }
  }
}

// 🐞 DEBUG: 创建默认实例
console.error('🐞 DEBUG: 创建默认 wsClient 实例');

/**
 * 默认 WebSocket 客户端实例
 * 使用默认 URL: http://localhost:3000
 */
const wsClient = new WebSocketClient('http://localhost:3000');

export default wsClient;
export { WebSocketClient };
