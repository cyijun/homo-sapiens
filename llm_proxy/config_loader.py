"""
YAML配置加载器，支持环境变量引用

配置文件支持以下环境变量格式：
- ${VAR_NAME} - 必须设置的环境变量
- ${VAR_NAME:default} - 可选环境变量，有默认值
"""

import os
import re
import yaml
from typing import Any, Dict
from pathlib import Path


class ConfigLoader:
    """YAML配置加载器，支持环境变量"""

    def __init__(self, config_path: str = "config/config.yaml"):
        """
        初始化配置加载器

        Args:
            config_path: 配置文件路径
        """
        self.config_path = Path(config_path)
        self.config = self._load_config()

    def _load_config(self) -> Dict[str, Any]:
        """加载并解析YAML配置"""
        if not self.config_path.exists():
            raise FileNotFoundError(f"配置文件不存在: {self.config_path}")

        with open(self.config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # 递归解析环境变量
        return self._resolve_env_vars(config)

    def _resolve_env_vars(self, config: Any) -> Any:
        """
        递归解析配置中的环境变量

        支持格式：
        - "${VAR_NAME}" - 必须的环境变量
        - "${VAR_NAME:default}" - 可选环境变量，有默认值
        """
        if isinstance(config, str):
            return self._resolve_env_string(config)
        elif isinstance(config, dict):
            return {k: self._resolve_env_vars(v) for k, v in config.items()}
        elif isinstance(config, list):
            return [self._resolve_env_vars(item) for item in config]
        else:
            return config

    def _resolve_env_string(self, value: str) -> str:
        """解析单个字符串中的环境变量"""
        def replace_env_var(match):
            var_expr = match.group(1)

            if ':' in var_expr:
                var_name, default_value = var_expr.split(':', 1)
                return os.getenv(var_name, default_value)
            else:
                var_name = var_expr
                if var_name not in os.environ:
                    raise ValueError(f"必须设置环境变量: {var_name}")
                return os.environ[var_name]

        # 匹配 ${VAR_NAME} 或 ${VAR_NAME:default}
        pattern = r'\$\{([^}]+)\}'
        return re.sub(pattern, replace_env_var, value)

    def get(self, key_path: str, default: Any = None) -> Any:
        """
        获取配置值（支持点分隔路径）

        Args:
            key_path: 配置键路径，如 "server.port"
            default: 默认值

        Returns:
            配置值或默认值

        示例:
            config.get("server.port")
        """
        keys = key_path.split('.')
        value = self.config

        for key in keys:
            if isinstance(value, dict) and key in value:
                value = value[key]
            else:
                return default

        return value

    def get_server_config(self) -> Dict[str, Any]:
        """获取服务器配置"""
        return self.config.get('server', {})

    def get_upstream_config(self) -> Dict[str, Any]:
        """获取上游配置"""
        return self.config.get('upstream', {})

    def get_tools_config(self) -> Dict[str, Any]:
        """获取工具配置"""
        return self.config.get('tools', {})

    def get_response_config(self) -> Dict[str, Any]:
        """获取响应配置"""
        return self.config.get('response', {})

    def get_logging_config(self) -> Dict[str, Any]:
        """获取日志配置"""
        return self.config.get('logging', {})
