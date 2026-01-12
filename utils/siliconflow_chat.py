"""
SiliconFlow平台聊天模型服务
使用openai库，兼容OpenAI API格式
"""
from typing import List, Dict, Any, Optional, Generator
import logging
from openai import OpenAI
import os
from dotenv import load_dotenv

logger = logging.getLogger(__name__)


class SiliconFlowChatModel:
    """SiliconFlow平台聊天模型服务（使用OpenAI库）"""
    
    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, model: Optional[str] = None):
        """
        初始化SiliconFlow聊天模型
        
        Args:
            api_key: API Key（如果为None则使用环境变量或默认值）
            base_url: Base URL（如果为None则使用默认值）
            model: 模型名称（如果为None则使用默认值）
        """
        load_dotenv()
        self.api_key = api_key or os.getenv("SILICONFLOW_API_KEY", "sk-xwlaermhkcntbidrrot")
        self.base_url = base_url or os.getenv("SILICONFLOW_BASE_URL", "https://api.siliconflow.cn/v1")
        self.default_model = model or os.getenv("SILICONFLOW_MODEL", "deepseek-ai/DeepSeek-V3.2")
        
        if not self.api_key:
            raise ValueError("请配置SiliconFlow平台的API Key")
        
        # 初始化OpenAI客户端（使用SiliconFlow的base_url）
        # OpenAI库会自动添加 /chat/completions 路径
        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
        )
        logger.info(f"SiliconFlow聊天模型初始化完成 - Base URL: {self.base_url}, Model: {self.default_model}")
    
    def chat(
        self,
        messages: List[Dict[str, Any]],
        model: Optional[str] = None,
        stream: bool = False,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        发送聊天请求
        
        Args:
            messages: 消息列表，每个消息格式为 {"role": "user", "content": "..."}
            model: 模型名称（可选，默认使用配置中的模型）
            stream: 是否流式输出
            temperature: 温度参数
            max_tokens: 最大token数
            
        Returns:
            聊天响应字典
        """
        model = model or self.default_model
        
        # 打印输入
        print("=" * 50)
        print("【输入】")
        for msg in messages:
            role = msg.get('role', 'unknown')
            content = msg.get('content', '')
            # 压缩内容：移除换行符和多余空格，压缩成一行
            compressed_content = ' '.join(content.split())
            print(f"{role}: {compressed_content}")
        print("=" * 50)
        
        # 构建请求参数
        kwargs: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": stream
        }
        
        if temperature is not None:
            kwargs["temperature"] = temperature
        
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens
        
        try:
            # 使用OpenAI库的标准方式调用
            response = self.client.chat.completions.create(**kwargs)
            
            # 返回响应内容
            if response.choices and len(response.choices) > 0:
                message = response.choices[0].message
                content = message.content or ""
                
                # 打印输出
                print("=" * 50)
                print("【输出】")
                print(content)
                print("=" * 50)
                
                return {
                    "success": True,
                    "content": content,
                    "role": message.role,
                    "usage": {
                        "prompt_tokens": response.usage.prompt_tokens if response.usage else 0,
                        "completion_tokens": response.usage.completion_tokens if response.usage else 0,
                        "total_tokens": response.usage.total_tokens if response.usage else 0
                    } if response.usage else None
                }
            else:
                error_msg = "响应中没有choices"
                print("=" * 50)
                print("【输出】")
                print(f"错误: {error_msg}")
                print("=" * 50)
                return {
                    "success": False,
                    "content": "",
                    "error": error_msg
                }
        except Exception as e:
            # 如果请求失败，返回错误响应
            error_msg = str(e)
            if hasattr(e, 'response') and hasattr(e.response, 'json'):
                try:
                    error_data = e.response.json()
                    if "error" in error_data:
                        error_msg = error_data["error"].get("message", error_msg)
                except:
                    pass
            
            logger.error(f"SiliconFlow聊天请求失败: {error_msg}")
            print("=" * 50)
            print("【输出】")
            print(f"错误: {error_msg}")
            print("=" * 50)
            return {
                "success": False,
                "content": "",
                "error": error_msg
            }

    def stream_chat(
        self,
        messages: List[Dict[str, Any]],
        model: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None
    ) -> Generator[str, None, None]:
        """
        以流式方式发送聊天请求

        Yields:
            str: 每次返回模型增量文本
        """
        model = model or self.default_model

        kwargs: Dict[str, Any] = {
            "model": model,
            "messages": messages,
            "stream": True
        }

        if temperature is not None:
            kwargs["temperature"] = temperature

        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens

        try:
            stream = self.client.chat.completions.create(**kwargs)
            for chunk in stream:
                if not chunk or not chunk.choices:
                    continue
                choice = chunk.choices[0]
                delta = getattr(choice, "delta", None)
                if not delta:
                    continue
                content = ""
                delta_content = getattr(delta, "content", None)
                if isinstance(delta_content, list):
                    for item in delta_content:
                        text = getattr(item, "text", None) or getattr(item, "content", None)
                        if text:
                            content += text
                elif isinstance(delta_content, str):
                    content = delta_content
                if content:
                    yield content
        except Exception as e:
            logger.error(f"流式输出错误: {str(e)}")
            yield f"[流式输出错误] {str(e)}"
    
    def generate_project_introduction(
        self,
        ocr_text: str,
        project_name: Optional[str] = None,
        system_prompt: Optional[str] = None
    ) -> str:
        """
        根据OCR识别的文字生成项目介绍
        
        Args:
            ocr_text: OCR识别出的文字
            project_name: 项目名称（可选）
            system_prompt: 系统提示词（可选）
            
        Returns:
            生成的项目介绍文本
        """
        if not ocr_text or not ocr_text.strip():
            logger.warning("OCR文本为空，无法生成项目介绍")
            return ""
        
        # 默认系统提示词
        default_system_prompt = """你是一个系统源码介绍助手。根据用户提供的图片识别文字内容生成项目介绍。
要求:
1.一段话文本 不需要分段 200-400字  
2.开头为：是一个基于XXX语言 + XX框架，采用XXX数据库存储数据
3.只输出最终答案，不要输出任何思考过程、推理步骤或中间过程"""

        system_prompt = system_prompt or default_system_prompt
        
        user_prompt = f"请根据以下图片识别出的文字内容，直接生成项目介绍（只输出最终答案，不要任何思考过程）：\n\n{ocr_text}"
        if project_name:
            user_prompt = f"项目名称：{project_name}\n\n{user_prompt}"
        
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        
        logger.info("开始调用SiliconFlow生成项目介绍...")
        response = self.chat(messages=messages, temperature=0.7)
        
        if response.get("success"):
            introduction = response.get("content", "").strip()
            
            # 筛选最后一个"基于"和后面的所有文字
            # last_based_index = introduction.rfind("基于")
            # if last_based_index != -1:
            #     introduction = introduction[last_based_index:]
            
            logger.info("项目介绍生成成功")
            return introduction
        else:
            error = response.get("error", "未知错误")
            logger.error(f"项目介绍生成失败: {error}")
            return f"生成项目介绍失败: {error}"
