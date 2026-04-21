#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
异步任务模块
提供 QThread 包装的异步任务执行器
"""

import uuid
from typing import Optional, Dict, Any, List
from PyQt6.QtCore import QThread, pyqtSignal


class AsyncTask(QThread):
    """
    异步任务基类

    所有异步任务的基类，提供统一的任务管理和信号机制。
    """

    # 信号定义
    result_ready = pyqtSignal(str, dict)  # (task_id, result)
    error_occurred = pyqtSignal(str, str)  # (task_id, error_message)

    def __init__(self, parent=None):
        super().__init__(parent)

        # 生成唯一任务 ID
        self.task_id = str(uuid.uuid4())

        # 任务执行方法（由子类实现）
        self._task_method = None

        # 任务参数
        self._task_args = {}
        self._task_kwargs = {}

        print(f"🐞 DEBUG: [AsyncTask] 创建任务 - task_id={self.task_id}")

    def set_task(self, method, *args, **kwargs):
        """
        设置任务执行方法

        Args:
            method: 可执行的任务方法
            *args: 位置参数
            **kwargs: 关键字参数
        """
        self._task_method = method
        self._task_args = args
        self._task_kwargs = kwargs

        print(f"🐞 DEBUG: [AsyncTask] 设置任务方法 - task_id={self.task_id}, method={method.__name__ if hasattr(method, '__name__') else 'lambda'}")

    def run(self):
        """
        执行任务（QThread 入口点）

        在单独的线程中执行任务，捕获异常并通过信号返回结果或错误。
        """
        print(f"🐞 DEBUG: [AsyncTask] 开始执行 - task_id={self.task_id}")

        try:
            if self._task_method is None:
                raise ValueError("任务方法未设置，请先调用 set_task()")

            # 执行任务方法
            result = self._task_method(*self._task_args, **self._task_kwargs)

            print(f"🐞 DEBUG: [AsyncTask] 执行成功 - task_id={self.task_id}")

            # 发射结果信号
            self.result_ready.emit(self.task_id, result)

        except Exception as e:
            error_message = str(e)
            print(f"🐞 DEBUG: [AsyncTask] 执行失败 - task_id={self.task_id}, error={error_message}")

            # 发射错误信号
            self.error_occurred.emit(self.task_id, error_message)


class ScreenshotTask(AsyncTask):
    """
    截图任务

    异步执行控件截图操作。
    """

    def __init__(self, mcp_instance, object_name: str, save_path: Optional[str] = None, parent=None):
        super().__init__(parent)

        self.mcp_instance = mcp_instance
        self.object_name = object_name
        self.save_path = save_path

        print(f"🐞 DEBUG: [ScreenshotTask] 初始化 - task_id={self.task_id}, object_name={object_name}")

        # 设置任务方法
        self.set_task(mcp_instance.screenshot_widget, object_name, save_path)


