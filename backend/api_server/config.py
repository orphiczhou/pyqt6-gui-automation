#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置管理模块

统一管理 API 服务器和 MCP 集成的配置
"""

import os
import json
import logging
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class APIConfig:
    """API 服务器配置"""
    host: str = "127.0.0.1"
    port: int = 5000
    debug: bool = False
    cors_enabled: bool = True
    cors_origins: str = "*"
    log_level: str = "INFO"
    socketio_async_mode: str = "eventlet"


@dataclass
class MCPConfig:
    """MCP 集成配置"""
    state_log_enabled: bool = False
    widget_cache_ttl: int = 300  # 缓存过期时间(秒)
    auto_start_api: bool = True


@dataclass
class AppConfig:
    """应用配置"""
    api: APIConfig = field(default_factory=APIConfig)
    mcp: MCPConfig = field(default_factory=MCPConfig)

    @classmethod
    def from_env(cls) -> 'AppConfig':
        """从环境变量加载配置"""
        return cls(
            api=APIConfig(
                host=os.getenv('MCP_API_HOST', '127.0.0.1'),
                port=int(os.getenv('MCP_API_PORT', '5000')),
                debug=os.getenv('MCP_API_DEBUG', 'false').lower() == 'true',
                cors_enabled=os.getenv('MCP_API_CORS', 'true').lower() == 'true',
                cors_origins=os.getenv('MCP_API_CORS_ORIGINS', '*'),
                log_level=os.getenv('MCP_API_LOG_LEVEL', 'INFO'),
                socketio_async_mode=os.getenv('MCP_API_SOCKETIO_MODE', 'eventlet'),
            ),
            mcp=MCPConfig(
                state_log_enabled=os.getenv('MCP_STATE_LOG', 'false').lower() == 'true',
                widget_cache_ttl=int(os.getenv('MCP_CACHE_TTL', '300')),
                auto_start_api=os.getenv('MCP_AUTO_START_API', 'true').lower() == 'true',
            )
        )

    @classmethod
    def from_file(cls, file_path: str) -> 'AppConfig':
        """从配置文件加载 (JSON 格式)"""
        path = Path(file_path)

        if not path.exists():
            logger.warning(f"Config file not found: {file_path}, using defaults")
            return cls()

        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # 解析 API 配置
            api_data = data.get('api', {})
            api_config = APIConfig(
                host=api_data.get('host', '127.0.0.1'),
                port=api_data.get('port', 5000),
                debug=api_data.get('debug', False),
                cors_enabled=api_data.get('cors_enabled', True),
                cors_origins=api_data.get('cors_origins', '*'),
                log_level=api_data.get('log_level', 'INFO'),
                socketio_async_mode=api_data.get('socketio_async_mode', 'eventlet'),
            )

            # 解析 MCP 配置
            mcp_data = data.get('mcp', {})
            mcp_config = MCPConfig(
                state_log_enabled=mcp_data.get('state_log_enabled', False),
                widget_cache_ttl=mcp_data.get('widget_cache_ttl', 300),
                auto_start_api=mcp_data.get('auto_start_api', True),
            )

            return cls(api=api_config, mcp=mcp_config)

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in config file: {e}")
            raise
        except Exception as e:
            logger.error(f"Error loading config file: {e}")
            raise

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return asdict(self)

    def to_json(self, indent: int = 2) -> str:
        """转换为 JSON 字符串"""
        return json.dumps(self.to_dict(), indent=indent)

    def save_to_file(self, file_path: str):
        """保存到文件"""
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, 'w', encoding='utf-8') as f:
            f.write(self.to_json())

        logger.info(f"Config saved to: {file_path}")


# 全局配置实例
_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    """
    获取全局配置实例

    优先级：
    1. 环境变量 (如果设置了 MCP_CONFIG_FILE，则先从文件加载)
    2. 配置文件
    3. 默认值
    """
    global _config

    if _config is not None:
        return _config

    # 尝试从配置文件加载
    config_file = os.getenv('MCP_CONFIG_FILE')
    if config_file:
        try:
            _config = AppConfig.from_file(config_file)
            logger.info(f"Loaded config from file: {config_file}")
            return _config
        except Exception as e:
            logger.warning(f"Failed to load config from file: {e}")

    # 尝试从环境变量加载
    try:
        _config = AppConfig.from_env()
        logger.info("Loaded config from environment variables")
    except Exception as e:
        logger.warning(f"Failed to load config from env: {e}, using defaults")
        _config = AppConfig()

    return _config


def set_config(config: AppConfig):
    """设置全局配置实例"""
    global _config
    _config = config
    logger.info("Global config updated")


def reset_config():
    """重置全局配置为默认值"""
    global _config
    _config = None


# 配置验证
def validate_config(config: AppConfig) -> list[str]:
    """
    验证配置有效性

    Returns:
        错误列表，空列表表示有效
    """
    errors = []

    # 验证 API 配置
    if config.api.port < 1 or config.api.port > 65535:
        errors.append(f"Invalid port: {config.api.port}")

    if config.api.host not in ['127.0.0.1', 'localhost', '0.0.0.0']:
        # 警告而非错误（可能是生产环境）
        logger.warning(f"Unusual host: {config.api.host}")

    # 验证 MCP 配置
    if config.mcp.widget_cache_ttl < 0:
        errors.append(f"Invalid cache TTL: {config.mcp.widget_cache_ttl}")

    return errors
