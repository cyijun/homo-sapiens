import json
from openai import OpenAI

# 1. 配置代理 URL 和 API Key
PROXY_URL = "http://127.0.0.1:8888/v1"
PROXY_API_KEY = "default-key"

# 2. 初始化客户端
client = OpenAI(
    base_url=PROXY_URL,
    api_key=PROXY_API_KEY
)

# 3. 定义实际执行的本地函数 (Mock 数据)
def get_current_weather(location, unit="celsius"):
    """
    这是一个模拟函数，实际应用中这里通常会调用第三方天气 API
    """
    if "北京" in location or "Beijing" in location:
        return json.dumps({"location": "Beijing", "temperature": "22", "unit": unit, "forecast": "sunny"})
    elif "上海" in location or "Shanghai" in location:
        return json.dumps({"location": "Shanghai", "temperature": "18", "unit": unit, "forecast": "rainy"})
    else:
        return json.dumps({"location": location, "temperature": "unknown"})

# 4. 定义发送给 OpenAI 的工具描述 (JSON Schema)
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_current_weather",
            "description": "获取指定地点的当前天气情况",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {
                        "type": "string",
                        "description": "城市或地点名称，例如: 北京, San Francisco",
                    },
                    "unit": {"type": "string", "enum": ["celsius", "fahrenheit"]},
                },
                "required": ["location"],
            },
        },
    }
]

def run_conversation():
    # 5. 第一步：发送用户问题和工具定义给模型
    messages = [{"role": "user", "content": "北京今天的天气怎么样？"}]
    
    print(">>> 发送请求给模型...")
    response = client.chat.completions.create(
        model="Qwen/Qwen2-7B-Instruct", # 或者 gpt-4o
        messages=messages,
        tools=tools,
        tool_choice="auto",  # 让模型自己决定是否调用工具
    )

    response_message = response.choices[0].message
    tool_calls = response_message.tool_calls

    # 6. 第二步：检查模型是否想要调用工具
    if tool_calls:
        print(f">>> 模型决定调用工具: {len(tool_calls)} 个")
        
        # 必须把模型的回复（包含 tool_calls）追加到消息历史中
        messages.append(response_message)

        # 7. 第三步：在本地执行函数并获取结果
        available_functions = {
            "get_current_weather": get_current_weather,
        }

        for tool_call in tool_calls:
            function_name = tool_call.function.name
            function_to_call = available_functions[function_name]
            function_args = json.loads(tool_call.function.arguments)
            
            print(f">>> 执行本地函数: {function_name}, 参数: {function_args}")
            
            function_response = function_to_call(
                location=function_args.get("location"),
                unit=function_args.get("unit"),
            )

            # 8. 第四步：将函数执行结果返回给模型
            # 注意：role 必须是 "tool"，且必须包含 tool_call_id
            messages.append(
                {
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": function_response,
                }
            )

        # 9. 第五步：模型利用函数结果生成最终自然语言回复
        print(">>> 发送函数结果给模型，等待最终回复...")
        second_response = client.chat.completions.create(
            model="Qwen/Qwen2-7B-Instruct",
            messages=messages,
        )
        
        return second_response.choices[0].message.content

    return "模型没有调用任何工具。"

# 运行
if __name__ == "__main__":
    final_answer = run_conversation()
    print("-" * 30)
    print(f"最终回复: {final_answer}")