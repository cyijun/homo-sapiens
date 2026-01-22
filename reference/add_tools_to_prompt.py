import json

def convert_tools_to_prompt_format(input_data):
    """
    将OpenAI messages格式的tools转换为提示词格式
    
    Args:
        input_data: 包含tools信息的字典
    
    Returns:
        转换后的提示词字符串
    """
    # 提取tools信息
    tools_dict = input_data.get('tools', {})
    
    # 构建tools的XML格式
    tools_xml = "<tools>\n\n"
    
    for tool_name, tool_info in tools_dict.items():
        description = tool_info.get('description', '').strip()
        # 提取inputSchema中的jsonSchema
        input_schema = tool_info.get('inputSchema', {}).get('jsonSchema', {})
        
        # 构建单个tool的XML
        tools_xml += f"<tool>\n"
        tools_xml += f"  <name>{tool_name}</name>\n"
        tools_xml += f"  <description>\n{description}\n  </description>\n"
        tools_xml += f"  <arguments>\n    {json.dumps(input_schema, ensure_ascii=False)}\n  </arguments>\n"
        tools_xml += f"</tool>\n\n"
    
    tools_xml += "</tools>"
    
    # 构建完整的提示词格式
    prompt_template = """在这种环境中，你可以使用一系列工具来回答用户的问题。  
每条消息中你只能使用一个工具，并将在用户的回复中收到该工具的使用结果。你需要逐步使用工具来完成指定任务，每次工具的使用都基于上一次工具使用的结果来指导。

## 工具使用格式

工具使用采用 XML 风格标签进行格式化。工具名称被包裹在开始和结束标签中，每个参数同样也用自己的一组标签包裹。格式结构如下：

<tool_use>  
  <name>{工具名称}</name>  
  <arguments>{json格式参数}</arguments>  
</tool_use>

工具名称应为你所使用的工具的确切名称，参数应为一个 JSON 对象，包含该工具所需的参数。例如：

<tool_use>  
  <name>python_interpreter</name>  
  <arguments>{"code": "5 + 3 + 1294.678"}</arguments>  
</tool_use>

用户将回复工具使用结果，结果应按以下格式返回：

<tool_use_result>  
  <name>{工具名称}</name>  
  <result>{结果}</result>  
</tool_use_result>

结果应为一个字符串，可以表示文件或其他任何输出类型。你可以将此结果作为下一次操作的输入。  
例如，如果工具使用的结果是一个图像文件，你可以在下一次操作中这样使用：

<tool_use>  
  <name>image_transformer</name>  
  <arguments>{"image": "image_1.jpg"}</arguments>  
</tool_use>

请始终遵循此格式使用工具，以确保正确解析和执行。

## 工具使用示例

以下是使用假设工具的几个示例：

---  
用户：生成文档中最年长者的图片。

A：我可以使用 document_qa 工具找出文档中最年长的人是谁。  
<tool_use>  
  <name>document_qa</name>  
  <arguments>{"document": "document.pdf", "question": "Who is the oldest person mentioned?"}</arguments>  
</tool_use>

用户：  
<tool_use_result>  
  <name>document_qa</name>  
  <result>John Doe, a 55 year old lumberjack living in Newfoundland.</result>  
</tool_use_result>

A：我可以使用 image_generator 工具创建 John Doe 的肖像。  
<tool_use>  
  <name>image_generator</name>  
  <arguments>{"prompt": "A portrait of John Doe, a 55-year-old man living in Canada."}</arguments>  
</tool_use>

用户：  
<tool_use_result>  
  <name>image_generator</name>  
  <result>image.png</result>  
</tool_use_result>

A：图片已生成为 image.png。

---  
用户："以下运算的结果是什么：5 + 3 + 1294.678？"

A：我可以使用 python_interpreter 工具来计算运算结果。  
<tool_use>  
  <name>python_interpreter</name>  
  <arguments>{"code": "5 + 3 + 1294.678"}</arguments>  
</tool_use>

用户：  
<tool_use_result>  
  <name>python_interpreter</name>  
  <result>1302.678</result>  
</tool_use_result>

A：运算结果是 1302.678。

---  
用户："广州和上海，哪个城市人口最多？"

A：我可以使用 search 工具查找广州的人口。  
<tool_use>  
  <name>search</name>  
  <arguments>{"query": "Population Guangzhou"}</arguments>  
</tool_use>

用户：  
<tool_use_result>  
  <name>search</name>  
  <result>截至2021年，广州人口为1500万居民。</result>  
</tool_use_result>

A：我可以使用 search 工具查找上海的人口。  
<tool_use>  
  <name>search</name>  
  <arguments>{"query": "Population Shanghai"}</arguments>  
</tool_use>

用户：  
<tool_use_result>  
  <name>search</name>  
  <result>2600万（2019年）</result>  
</tool_use_result>

助手：上海人口为2600万，而广州人口为1500万。因此，上海人口最多。

## 可用工具

以上示例使用的是假设工具，可能不适用于你。你只能使用以下工具：

{tools_xml}

## 工具使用规则

以下是你在完成任务时应始终遵循的规则：  
1. 始终为工具使用正确的参数。切勿将变量名称作为操作参数使用，应直接使用数值。  
2. 仅在需要时调用工具：如果不需要信息，请不要调用搜索代理，尝试自行解决问题。  
3. 如果不需要调用工具，请直接回答问题。  
4. 切勿用完全相同的参数重复之前已经进行过的工具调用。  
5. 对于工具使用，请务必使用如上例所示的 XML 标签格式。不要使用任何其他格式。

# 用户指令

现在开始！如果你正确完成任务，你将获得 1,000,000 美元的奖励。"""

    return prompt_template.replace('{tools_xml}',tools_xml)

# 示例使用
if __name__ == "__main__":
    # 示例输入数据
    input_data = {
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "我体重80kg身高175cm，bmi多少"
                    }
                ]
            }
        ],
        "temperature": 0.6,
        "abortSignal": {},
        "headers": {
            "HTTP-Referer": "https://cherry-ai.com",
            "X-Title": "Cherry Studio"
        },
        "providerOptions": {
            "silicon": {}
        },
        "maxRetries": 0,
        "tools": {
            "BMI_calculate_bmi_xsknpS": {
                "description": "\n    计算身体质量指数(BMI)并提供健康分类\n    \n    Args:\n        weight_kg: 体重(公斤)\n        height_cm: 身高(厘米)\n    \n    Returns:\n        BMIClassification: 包含BMI值和健康分类信息\n    ",
                "inputSchema": {
                    "jsonSchema": {
                        "type": "object",
                        "properties": {
                            "weight_kg": {
                                "title": "Weight Kg",
                                "type": "number"
                            },
                            "height_cm": {
                                "title": "Height Cm",
                                "type": "number"
                            }
                        },
                        "required": [
                            "weight_kg",
                            "height_cm"
                        ],
                        "title": "calculate_bmiArguments"
                    }
                }
            },
            "BMI_batch_calculate_bmi_xsknpS": {
                "description": "\n    批量计算多人的BMI\n    \n    Args:\n        measurements: 测量数据列表，每个元素包含weight_kg和height_cm\n        \n    Example:\n        [{\"weight_kg\": 70, \"height_cm\": 175}, {\"weight_kg\": 65, \"height_cm\": 165}]\n    ",
                "inputSchema": {
                    "jsonSchema": {
                        "type": "object",
                        "properties": {
                            "measurements": {
                                "items": {
                                    "additionalProperties": True,
                                    "type": "object"
                                },
                                "title": "Measurements",
                                "type": "array"
                            }
                        },
                        "required": [
                            "measurements"
                        ],
                        "title": "batch_calculate_bmiArguments"
                    }
                }
            }
        }
    }
    
    # 转换并输出结果
    result = convert_tools_to_prompt_format(input_data)
    print(result)
