"""
客户端示例 - 使用LLM Tool Call Proxy

演示如何使用OpenAI SDK连接到转发器，并使用工具调用功能。
"""

import os
import json
from openai import OpenAI

# 配置
PROXY_URL = "http://localhost:8000/v1"
PROXY_API_KEY = os.getenv("PROXY_API_KEY", "default-key")


def main():
    """主函数"""
    print("=== LLM Tool Call Proxy 客户端示例 ===\n")

    # 初始化客户端
    client = OpenAI(base_url=PROXY_URL, api_key=PROXY_API_KEY)

    # 定义工具
    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "获取指定城市的当前天气",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {
                            "type": "string",
                            "description": "城市名称，例如：北京、上海",
                        },
                        "unit": {
                            "type": "string",
                            "enum": ["celsius", "fahrenheit"],
                            "description": "温度单位",
                        },
                    },
                    "required": ["city"],
                },
            },
        },
        {
            "type": "function",
            "function": {
                "name": "calculate",
                "description": "执行数学计算",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "数学表达式，例如：5 + 3 * 2",
                        }
                    },
                    "required": ["expression"],
                },
            },
        },
    ]

    # 示例1：简单文本请求（不使用工具）
    print("示例1：简单文本请求")
    print("-" * 50)

    response_1 = client.chat.completions.create(
        model="Qwen/Qwen2-7B-Instruct",
        messages=[{"role": "user", "content": "你好！请自我介绍一下。"}],
    )

    print(f"回复: {response_1.choices[0].message.content}\n")

    # 示例2：使用工具调用
    print("\n示例2：工具调用 - 获取天气")
    print("-" * 50)

    messages_2 = [{"role": "user", "content": "请问北京现在的天气怎么样？"}]

    response_2 = client.chat.completions.create(
        model="Qwen/Qwen2-7B-Instruct", messages=messages_2, tools=tools
    )

    message_2 = response_2.choices[0].message

    if message_2.tool_calls:
        print(f"模型请求调用工具:")
        for tool_call in message_2.tool_calls:
            print(f"  工具: {tool_call.function.name}")
            print(f"  参数: {tool_call.function.arguments}")
            print(f"  ID: {tool_call.id}\n")

            # 模拟工具执行
            if tool_call.function.name == "get_weather":
                args = json.loads(tool_call.function.arguments)
                tool_result = f"北京当前温度: 22°C, 天气: 晴朗, 空气质量: 优"
            else:
                tool_result = "工具执行结果"

            print(f"工具执行结果: {tool_result}\n")

            # 将工具结果发送回模型
            messages_2.append(message_2.model_dump())
            messages_2.append(
                {"role": "tool", "tool_call_id": tool_call.id, "content": tool_result}
            )

            # 获取模型的最终回复
            response_2_final = client.chat.completions.create(
                model="Qwen/Qwen2-7B-Instruct", messages=messages_2, tools=tools
            )

            print(f"最终回复: {response_2_final.choices[0].message.content}\n")
    else:
        print(f"直接回复: {message_2.content}\n")

    # 示例3：流式响应
    print("\n示例3：流式响应")
    print("-" * 50)

    print("流式输出:")
    stream = client.chat.completions.create(
        model="Qwen/Qwen2-7B-Instruct",
        messages=[{"role": "user", "content": "用三句话介绍一下Python编程语言。"}],
        stream=True,
    )

    for chunk in stream:
        if chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="", flush=True)

    print("\n\n示例完成！")


if __name__ == "__main__":
    main()
