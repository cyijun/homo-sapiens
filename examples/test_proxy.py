"""
测试脚本 - 使用硅基流动API测试LLM Tool Call Proxy
"""

import os
import sys
import json
import asyncio
from openai import OpenAI, AsyncOpenAI

# 配置
PROXY_URL = "http://127.0.0.1:8888/v1"
PROXY_API_KEY = os.getenv("PROXY_API_KEY", "default-key")

# 检查环境变量
if "SILICONFLOW_API_KEY" not in os.environ:
    print("错误: 请设置 SILICONFLOW_API_KEY 环境变量")
    sys.exit(1)


def test_simple_chat():
    """测试1：简单聊天（不使用工具）"""
    print("\n" + "=" * 60)
    print("测试1：简单聊天（不使用工具）")
    print("=" * 60)

    client = OpenAI(base_url=PROXY_URL, api_key=PROXY_API_KEY)

    try:
        response = client.chat.completions.create(
            model="Qwen/Qwen2-7B-Instruct",
            messages=[{"role": "user", "content": "你好！请用一句话自我介绍一下。"}],
        )

        content = response.choices[0].message.content
        print(f"✅ 成功！")
        print(f"模型回复: {content}")
        return True
    except Exception as e:
        print(f"❌ 失败: {e}")
        return False


def test_tool_calling():
    """测试2：工具调用"""
    print("\n" + "=" * 60)
    print("测试2：工具调用")
    print("=" * 60)

    client = OpenAI(base_url=PROXY_URL, api_key=PROXY_API_KEY)

    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "获取指定城市的当前天气",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string", "description": "城市名称"}
                    },
                    "required": ["city"],
                },
            },
        }
    ]

    messages = [{"role": "user", "content": "请问北京现在的天气怎么样？"}]

    try:
        response = client.chat.completions.create(
            model="Qwen/Qwen2-7B-Instruct", messages=messages, tools=tools
        )

        message = response.choices[0].message

        if message.tool_calls:
            print(f"✅ 成功！模型请求调用工具")
            for tool_call in message.tool_calls:
                print(f"  工具名称: {tool_call.function.name}")
                print(f"  工具参数: {tool_call.function.arguments}")
            return True
        else:
            print(f"⚠️  警告：模型没有调用工具")
            print(f"  模型回复: {message.content}")
            return False
    except Exception as e:
        print(f"❌ 失败: {e}")
        import traceback

        traceback.print_exc()
        return False


async def test_streaming():
    """测试3：流式响应"""
    print("\n" + "=" * 60)
    print("测试3：流式响应")
    print("=" * 60)

    client = AsyncOpenAI(base_url=PROXY_URL, api_key=PROXY_API_KEY)

    try:
        stream = await client.chat.completions.create(
            model="Qwen/Qwen2-7B-Instruct",
            messages=[{"role": "user", "content": "用20字以内介绍一下Python。"}],
            stream=True,
        )

        print(f"流式输出: ", end="", flush=True)
        async for chunk in stream:
            if chunk.choices[0].delta.content:
                print(chunk.choices[0].delta.content, end="", flush=True)

        print("\n✅ 成功！")
        return True
    except Exception as e:
        print(f"\n❌ 失败: {e}")
        import traceback

        traceback.print_exc()
        return False


def test_tool_result():
    """测试4：工具结果处理"""
    print("\n" + "=" * 60)
    print("测试4：工具结果处理")
    print("=" * 60)

    client = OpenAI(base_url=PROXY_URL, api_key=PROXY_API_KEY)

    tools = [
        {
            "type": "function",
            "function": {
                "name": "calculate",
                "description": "执行数学计算",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "expression": {"type": "string", "description": "数学表达式"}
                    },
                    "required": ["expression"],
                },
            },
        }
    ]

    try:
        # 第一步：请求
        messages = [{"role": "user", "content": "计算 123 + 456 的结果"}]

        response = client.chat.completions.create(
            model="Qwen/Qwen2-7B-Instruct", messages=messages, tools=tools
        )

        message = response.choices[0].message

        if not message.tool_calls:
            print(f"⚠️  模型没有调用工具")
            print(f"  回复: {message.content}")
            return False

        tool_call = message.tool_calls[0]
        print(f"步骤1: 模型调用工具 {tool_call.function.name}")

        # 第二步：执行工具并发送结果
        args = json.loads(tool_call.function.arguments)
        expr = args.get("expression", "")

        # 模拟工具执行
        try:
            result = str(eval(expr))
        except:
            result = "计算错误"

        print(f"步骤2: 工具执行结果 = {result}")

        # 构建新消息
        messages.append(message.model_dump())
        messages.append(
            {"role": "tool", "tool_call_id": tool_call.id, "content": result}
        )

        # 第三步：获取最终回复
        response_2 = client.chat.completions.create(
            model="Qwen/Qwen2-7B-Instruct", messages=messages, tools=tools
        )

        final_message = response_2.choices[0].message.content
        print(f"步骤3: 最终回复: {final_message}")
        print("✅ 成功！")
        return True

    except Exception as e:
        print(f"❌ 失败: {e}")
        import traceback

        traceback.print_exc()
        return False


def main():
    """主函数"""
    print("\n" + "=" * 60)
    print("LLM Tool Call Proxy - 测试套件")
    print("=" * 60)
    print(f"代理服务器: {PROXY_URL}")
    print(f"使用模型: Qwen/Qwen2-7B-Instruct")
    print(f"上游API: 硅基流动 (SiliconFlow)")

    results = []

    # 运行测试
    results.append(("简单聊天", test_simple_chat()))
    results.append(("工具调用", test_tool_calling()))
    results.append(("流式响应", asyncio.run(test_streaming())))
    results.append(("工具结果处理", test_tool_result()))

    # 汇总结果
    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"{name}: {status}")

    print("\n" + "=" * 60)
    print(f"总计: {passed}/{total} 通过")
    print("=" * 60)

    if passed == total:
        print("\n🎉 所有测试通过！")
    else:
        print(f"\n⚠️  {total - passed} 个测试失败")


if __name__ == "__main__":
    main()
