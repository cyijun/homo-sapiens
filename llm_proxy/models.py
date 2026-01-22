"""
OpenAI API兼容的数据模型
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any, Union


class Message(BaseModel):
    """消息模型"""

    role: str
    content: Optional[Union[str, List[Dict[str, Any]]]] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None


class ToolFunction(BaseModel):
    """工具函数定义"""

    name: str
    description: str
    parameters: Dict[str, Any]


class Tool(BaseModel):
    """工具定义"""

    type: str = "function"
    function: ToolFunction


class ChatCompletionRequest(BaseModel):
    """聊天完成请求"""

    model: str
    messages: List[Message]
    tools: Optional[List[Tool]] = None
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = None
    stream: bool = False
    tool_choice: Optional[Union[str, Dict[str, Any]]] = None
    top_p: Optional[float] = 1.0
    frequency_penalty: Optional[float] = 0.0
    presence_penalty: Optional[float] = 0.0


class ToolCall(BaseModel):
    """工具调用"""

    id: str
    type: str = "function"
    function: Dict[str, str]


class AssistantMessage(BaseModel):
    """助手消息"""

    role: str = "assistant"
    content: Optional[str] = None
    tool_calls: Optional[List[ToolCall]] = None


class Choice(BaseModel):
    """选择结果"""

    index: int
    message: AssistantMessage
    finish_reason: str


class Usage(BaseModel):
    """令牌使用情况"""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0


class ChatCompletionResponse(BaseModel):
    """聊天完成响应"""

    id: str
    object: str = "chat.completion"
    created: int
    model: str
    choices: List[Choice]
    usage: Usage


class ModelInfo(BaseModel):
    """模型信息"""

    id: str
    object: str = "model"
    created: int
    owned_by: str


class ModelsResponse(BaseModel):
    """模型列表响应"""

    object: str = "list"
    data: List[ModelInfo]
