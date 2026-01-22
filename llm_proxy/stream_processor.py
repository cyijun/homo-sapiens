"""
流式响应处理器 - 处理上游流式响应并转换为下游格式
"""

import json
import uuid
import time
import asyncio
from typing import AsyncGenerator, Dict, Any, List
from .xml_parser import XMLToolParser


class StreamProcessor:
    """流式响应处理器"""

    def __init__(self, request_id: str, model: str):
        """
        初始化流式处理器

        Args:
            request_id: 请求ID
            model: 模型名称
        """
        self.request_id = request_id
        self.model = model
        self.xml_parser = XMLToolParser()
        self.buffer = ""  # 累积的文本
        self.tool_calls = []  # 解析出的工具调用
        self.current_tool_id = None
        self.current_tool_call = None
        self.sent_tool_calls = set()  # 已发送的工具调用ID

    async def process_upstream_stream(
        self, upstream_stream: AsyncGenerator[str, None]
    ) -> AsyncGenerator[str, None]:
        """
        处理上游流式响应，转换为下游格式

        Args:
            upstream_stream: 上游SSE流

        Yields:
            SSE格式字符串
        """
        text_buffer = ""

        async for chunk in upstream_stream:
            # 解析SSE数据
            if chunk.startswith("data: "):
                data_str = chunk[6:]  # 移除 'data: '

                if data_str == "[DONE]":
                    # 处理剩余的文本
                    chunks = await self._process_accumulated_text(text_buffer)
                    for chunk in chunks:
                        yield chunk
                    yield "data: [DONE]\n\n"
                    continue

                try:
                    data = json.loads(data_str)

                    # 提取内容
                    content = ""
                    if "choices" in data:
                        choice = data["choices"][0]
                        if "delta" in choice:
                            delta = choice["delta"]
                            if "content" in delta:
                                content = delta["content"]

                    # 累积文本
                    text_buffer += content

                    # 检查是否有工具调用
                    if self.xml_parser.has_tool_calls(text_buffer):
                        # 解析工具调用
                        tool_calls, remaining_text = self.xml_parser.parse_tool_calls(
                            text_buffer
                        )

                        # 发送工具调用
                        for tool_call in tool_calls:
                            if tool_call["id"] not in self.sent_tool_calls:
                                self.sent_tool_calls.add(tool_call["id"])
                                yield self._format_tool_call_chunk(tool_call)

                        # 更新buffer
                        text_buffer = remaining_text
                    else:
                        # 没有工具调用，发送普通文本
                        if content:
                            yield self._format_text_chunk(content)

                except json.JSONDecodeError:
                    # JSON解析失败，直接透传
                    yield chunk

        # 发送结束标记
        yield self._format_final_chunk()

    async def _process_accumulated_text(self, text: str):
        """处理累积的文本，返回生成器"""
        # 解析工具调用
        tool_calls, remaining_text = self.xml_parser.parse_tool_calls(text)

        chunks = []
        # 发送剩余文本
        if remaining_text:
            chunks.append(self._format_text_chunk(remaining_text))

        # 发送工具调用
        for tool_call in tool_calls:
            if tool_call["id"] not in self.sent_tool_calls:
                self.sent_tool_calls.add(tool_call["id"])
                chunks.append(self._format_tool_call_chunk(tool_call))

        return chunks

    def _format_text_chunk(self, content: str) -> str:
        """格式化文本内容块"""
        chunk = {
            "id": self.request_id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": self.model,
            "choices": [
                {"index": 0, "delta": {"content": content}, "finish_reason": None}
            ],
        }
        return f"data: {json.dumps(chunk)}\n\n"

    def _format_tool_call_chunk(self, tool_call: Dict[str, Any]) -> str:
        """格式化工具调用块"""
        chunk = {
            "id": self.request_id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": self.model,
            "choices": [
                {
                    "index": 0,
                    "delta": {"tool_calls": [tool_call]},
                    "finish_reason": None,
                }
            ],
        }
        return f"data: {json.dumps(chunk)}\n\n"

    def _format_final_chunk(self) -> str:
        """格式化结束块"""
        finish_reason = "tool_calls" if self.sent_tool_calls else "stop"
        chunk = {
            "id": self.request_id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": self.model,
            "choices": [{"index": 0, "delta": {}, "finish_reason": finish_reason}],
        }
        return f"data: {json.dumps(chunk)}\n\n"
