"""
LLM请求转发器 - 核心转发逻辑
"""

import httpx
import time
import uuid
import json
from typing import Optional, Dict, Any, AsyncGenerator
from .models import ChatCompletionRequest, ChatCompletionResponse
from .tool_formatter import ToolFormatter
from .xml_parser import XMLToolParser
from .stream_processor import StreamProcessor
from .config_loader import ConfigLoader


class LLMProxy:
    """LLM请求转发器"""

    def __init__(self, config: ConfigLoader):
        """
        初始化转发器

        Args:
            config: 配置加载器
        """
        self.config = config

        # 加载配置
        upstream_config = config.get_upstream_config()
        self.upstream_url = upstream_config["url"].rstrip("/")
        self.upstream_api_key = upstream_config.get("api_key", "")
        self.upstream_timeout = upstream_config.get("timeout", 60)
        self.default_model = upstream_config.get("model", "default")

        # 工具配置
        tools_config = config.get_tools_config()
        self.tool_formatter = ToolFormatter(
            tools_config.get("placeholder", "{tools_xml}")
        )
        self.xml_parser = XMLToolParser()

        # HTTP客户端
        self.http_client = httpx.AsyncClient(timeout=self.upstream_timeout)

    async def process_request(
        self, request: ChatCompletionRequest
    ) -> ChatCompletionResponse:
        """
        处理聊天完成请求（非流式）

        Args:
            request: 聊天完成请求

        Returns:
            聊天完成响应
        """
        # 转换请求
        modified_request = self._transform_request(request)

        # 转发到上游
        upstream_response = await self._forward_to_upstream(modified_request)

        # 转换响应
        final_response = self._transform_response(upstream_response, request)

        return final_response

    async def process_request_stream(
        self, request: ChatCompletionRequest
    ) -> AsyncGenerator[str, None]:
        """
        处理流式聊天完成请求

        Args:
            request: 聊天完成请求

        Yields:
            SSE格式字符串
        """
        # 转换请求
        modified_request = self._transform_request(request)
        modified_request["stream"] = True

        # 转发到上游流式端点
        upstream_stream = self._forward_to_upstream_stream(modified_request)

        # 处理流式响应
        request_id = f"chatcmpl-{uuid.uuid4().hex}"
        model = request.model if request.model else self.default_model
        processor = StreamProcessor(request_id, model)

        async for chunk in processor.process_upstream_stream(upstream_stream):
            yield chunk

    def _transform_request(self, request: ChatCompletionRequest) -> Dict[str, Any]:
        """
        转换请求：将tools转换为系统提示词

        Args:
            request: 原始请求

        Returns:
            转换后的请求
        """
        forward_data = {
            "model": request.model if request.model else self.default_model,
            "messages": [],
            "temperature": request.temperature,
            "max_tokens": request.max_tokens,
            "stream": False,
        }

        # 如果没有tools，直接返回
        if not request.tools:
            for msg in request.messages:
                forward_data["messages"].append(msg.model_dump(exclude_none=True))
            return forward_data

        # 构建工具系统提示词
        system_tools = [tool.model_dump(exclude_none=True) for tool in request.tools]
        system_prompt = self.tool_formatter.build_system_prompt(system_tools)

        # 转换消息
        has_system = False

        for msg in request.messages:
            if msg.role == "system":
                # 合并系统提示词
                combined_content = (msg.content or "") + "\n\n" + system_prompt
                forward_data["messages"].append(
                    {"role": "system", "content": combined_content}
                )
                has_system = True
            elif msg.role == "tool":
                # 转换工具结果为XML格式
                content = msg.content if msg.content is not None else ""
                if isinstance(content, list):
                    content = json.dumps(content, ensure_ascii=False)

                tool_result_xml = f"""<tool_use_result>
  <name>{msg.tool_call_id}</name>
  <result>{content}</result>
</tool_use_result>"""

                forward_data["messages"].append(
                    {"role": "user", "content": tool_result_xml}
                )
            else:
                forward_data["messages"].append(msg.model_dump(exclude_none=True))

        # 添加系统消息（如果没有）
        if not has_system:
            forward_data["messages"].insert(
                0, {"role": "system", "content": system_prompt}
            )

        return forward_data

    async def _forward_to_upstream(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        转发请求到上游LLM服务器

        Args:
            data: 请求数据

        Returns:
            上游响应
        """
        url = f"{self.upstream_url}/chat/completions"

        headers = {"Content-Type": "application/json"}
        if self.upstream_api_key:
            headers["Authorization"] = f"Bearer {self.upstream_api_key}"

        response = await self.http_client.post(url, json=data, headers=headers)
        response.raise_for_status()

        return response.json()

    async def _forward_to_upstream_stream(
        self, data: Dict[str, Any]
    ) -> AsyncGenerator[str, None]:
        """
        流式转发到上游

        Args:
            data: 请求数据

        Yields:
            SSE数据行
        """
        url = f"{self.upstream_url}/chat/completions"

        headers = {"Content-Type": "application/json"}
        if self.upstream_api_key:
            headers["Authorization"] = f"Bearer {self.upstream_api_key}"

        async with self.http_client.stream(
            "POST", url, json=data, headers=headers
        ) as response:
            response.raise_for_status()

            async for line in response.aiter_lines():
                if line:
                    yield line + "\n"

    def _transform_response(
        self, upstream_response: Dict[str, Any], original_request: ChatCompletionRequest
    ) -> ChatCompletionResponse:
        """
        转换响应：解析XML工具调用

        Args:
            upstream_response: 上游响应
            original_request: 原始请求

        Returns:
            转换后的响应
        """
        # 提取内容
        content = ""
        if upstream_response.get("choices"):
            choice = upstream_response["choices"][0]
            message = choice.get("message", {})
            content = message.get("content", "")

        # 解析工具调用
        tool_calls, remaining_content = self.xml_parser.parse_tool_calls(content)

        # 构建响应消息
        response_message = {
            "role": "assistant",
            "content": remaining_content if remaining_content else None,
        }

        if tool_calls:
            response_message["tool_calls"] = tool_calls

        # 构建完整响应
        response = {
            "id": upstream_response.get("id", f"chatcmpl-{uuid.uuid4().hex}"),
            "object": "chat.completion",
            "created": upstream_response.get("created", int(time.time())),
            "model": original_request.model
            if original_request.model
            else self.default_model,
            "choices": [
                {
                    "index": 0,
                    "message": response_message,
                    "finish_reason": "tool_calls" if tool_calls else "stop",
                }
            ],
            "usage": upstream_response.get(
                "usage", {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
            ),
        }

        return ChatCompletionResponse(**response)

    async def close(self):
        """关闭HTTP客户端"""
        await self.http_client.aclose()
