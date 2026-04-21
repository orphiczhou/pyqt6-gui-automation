#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API Server 路由模块

导出所有路由设置函数，方便在 api_server.py 中统一注册。

Usage:
    from flask import Flask
    from backend.api_server.routes import setup_widget_routes

    app = Flask(__name__)
    setup_widget_routes(app)
"""

from .widget_routes import setup_widget_routes
from .app_routes import setup_app_routes
from .batch_routes import setup_batch_routes

__all__ = [
    "setup_widget_routes",
    "setup_app_routes",
    "setup_batch_routes"
]
