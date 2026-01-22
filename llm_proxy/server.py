"""
FastAPI HTTP服务器 - OpenAPI兼容的LLM工具调用转发器
"""

from fastapi import FastAPI, Request, HTTPException, Depends, Header
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from typing import Optional
import logging

from .models import ChatCompletionRequest, ModelsResponse
from .proxy import LLMProxy
from .config_loader import ConfigLoader

# 加载配置
config = ConfigLoader("config/config.yaml")

# 配置日志
logging.basicConfig(level=config.get("logging.level", "INFO"))
logger = logging.getLogger(__name__)

# 创建FastAPI应用
app = FastAPI(
    title="LLM Tool Call Proxy",
    description="OpenAI兼容的LLM工具调用转发器",
    version="0.1.0",
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 初始化代理器
proxy: Optional[LLMProxy] = None


async def verify_api_key(authorization: Optional[str] = Header(None)):
    """
    验证API Key

    Args:
        authorization: Authorization header

    Returns:
        True if valid

    Raises:
        HTTPException: if API key invalid
    """
    server_config = config.get_server_config()
    require_api_key = server_config.get("require_api_key", False)

    if not require_api_key:
        return True  # 不需要验证

    expected_key = server_config.get("api_key")

    if not authorization:
        raise HTTPException(status_code=401, detail="Missing API Key")

    # 支持 "Bearer token" 格式
    if authorization.startswith("Bearer "):
        token = authorization[7:]
    else:
        token = authorization

    if token != expected_key:
        raise HTTPException(status_code=403, detail="Invalid API Key")

    return True


@app.on_event("startup")
async def startup():
    """启动事件"""
    global proxy
    logger.info("Starting LLM Tool Call Proxy...")
    proxy = LLMProxy(config)
    logger.info("Proxy initialized successfully")


@app.on_event("shutdown")
async def shutdown():
    """关闭事件"""
    global proxy
    if proxy:
        logger.info("Shutting down proxy...")
        await proxy.close()
        logger.info("Proxy shut down successfully")


@app.get("/")
async def root():
    """根路径"""
    server_config = config.get_server_config()
    upstream_config = config.get_upstream_config()

    return {
        "service": "LLM Tool Call Proxy",
        "version": "0.1.0",
        "upstream_url": upstream_config.get("url"),
        "model": upstream_config.get("model"),
        "api_key_required": server_config.get("require_api_key", False),
    }


@app.get("/v1/models")
async def list_models(_: bool = Depends(verify_api_key)):
    """
    列出可用模型

    Returns:
        模型列表
    """
    upstream_config = config.get_upstream_config()

    return {
        "object": "list",
        "data": [
            {
                "id": upstream_config.get("model", "default-model"),
                "object": "model",
                "created": 1700000000,
                "owned_by": "proxy",
            }
        ],
    }


@app.post("/v1/chat/completions")
async def chat_completions(
    request: ChatCompletionRequest, _: bool = Depends(verify_api_key)
):
    """
    聊天完成接口（OpenAI兼容）

    Args:
        request: 聊天完成请求
        _: API Key验证结果

    Returns:
        聊天完成响应（流式或非流式）
    """
    if not proxy:
        raise HTTPException(status_code=500, detail="Proxy not initialized")

    logger.info(f"Received chat completion request - stream: {request.stream}")

    # 检查是否流式
    response_config = config.get_response_config()
    stream_enabled = response_config.get("stream_enabled", True)

    if request.stream and stream_enabled:
        # 流式响应
        async def generate():
            async for chunk in proxy.process_request_stream(request):
                yield chunk

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )
    else:
        # 非流式响应
        response = await proxy.process_request(request)
        return JSONResponse(content=response.model_dump())


def main():
    """主函数"""
    server_config = config.get_server_config()
    host = server_config.get("host", "0.0.0.0")
    port = server_config.get("port", 8000)

    logger.info(f"Starting server on {host}:{port}")
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
