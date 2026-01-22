"""
XML解析器 - 解析模型输出的XML格式工具调用
"""

import re
import json
import uuid
from typing import List, Dict, Any, Optional, Tuple


class XMLToolParser:
    """解析XML格式的工具调用"""

    # 匹配 <tool_use>...</tool_use>
    TOOL_USE_PATTERN = re.compile(
        r"<tool_use>\s*"
        r"<name>([^<]+)</name>\s*"
        r"<arguments>([^<]+)</arguments>\s*"
        r"</tool_use>",
        re.DOTALL,
    )

    def parse_tool_calls(self, text: str) -> Tuple[List[Dict[str, Any]], str]:
        """
        从文本中解析工具调用

        Args:
            text: 包含工具调用的文本

        Returns:
            (tool_calls, remaining_text) - 工具调用列表和剩余文本
        """
        tool_calls = []
        remaining_text = text

        matches = self.TOOL_USE_PATTERN.findall(text)

        for tool_name, args_json in matches:
            try:
                arguments = json.loads(args_json)
                tool_call = {
                    "id": f"call_{uuid.uuid4().hex[:24]}",
                    "type": "function",
                    "function": {
                        "name": tool_name.strip(),
                        "arguments": json.dumps(arguments, ensure_ascii=False),
                    },
                }
                tool_calls.append(tool_call)
            except json.JSONDecodeError:
                # JSON解析失败，跳过这个工具调用
                continue

        # 移除工具调用部分，保留普通文本
        remaining_text = self.TOOL_USE_PATTERN.sub("", text).strip()

        return tool_calls, remaining_text

    def has_tool_calls(self, text: str) -> bool:
        """
        检查文本中是否包含工具调用

        Args:
            text: 要检查的文本

        Returns:
            是否包含工具调用
        """
        return bool(self.TOOL_USE_PATTERN.search(text))

    def parse_tool_result(self, text: str) -> Optional[Dict[str, Any]]:
        """
        解析 <tool_use_result> 格式

        Args:
            text: 包含工具结果的文本

        Returns:
            {"name": str, "result": str} 或 None
        """
        pattern = re.compile(
            r"<tool_use_result>\s*"
            r"<name>([^<]+)</name>\s*"
            r"<result>([^<]+)</result>\s*"
            r"</tool_use_result>",
            re.DOTALL,
        )

        match = pattern.search(text)
        if match:
            return {"name": match.group(1).strip(), "result": match.group(2).strip()}
        return None
