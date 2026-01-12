import requests
import os
import base64
import mimetypes
from typing import Optional, List, Dict, Any

class MaxKBChat:
    def __init__(self, application_id: str, api_key: str, base_url: Optional[str] = None):
        """
        :param application_id: 应用ID
        :param api_key: API Key
        :param base_url: API Base URL，默认 https://chat.aiheadn.cn/api/application/{application_id}
        """
        self.application_id = application_id
        self.api_key = api_key
        self.base_url = base_url or f"https://chat.aiheadn.cn/api/application/{self.application_id}"

    def get_chat_id(self) -> Optional[str]:
        """获取 chat_id"""
        url = f"{self.base_url}/chat/open"
        headers = {
            "accept": "application/json",
            "AUTHORIZATION": self.api_key
        }
        resp = requests.get(url, headers=headers)
        try:
            data = resp.json()
            if data.get("code") == 200:
                return data.get("data")
            else:
                print(f"获取chat_id失败: {data}")
                return None
        except Exception as e:
            print(f"解析chat_id响应失败: {e}")
            return None

    @staticmethod
    def image_to_base64(image_path: str) -> str:
        """读取图片并转为base64 data url"""
        ext = os.path.splitext(image_path)[-1].lower().replace('.', '')
        if ext not in ["png", "jpg", "jpeg", "webp", "gif"]:
            ext = "png"
        with open(image_path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode()
        return f"data:image/{ext};base64,{b64}"

    def upload_file(self, chat_id: str, file_path: str) -> Optional[Dict[str, Any]]:
        """
        上传文件到会话
        :param chat_id: 会话ID
        :param file_path: 本地文件路径
        :return: 上传后返回的data内容
        """
        url = f"{self.base_url}/chat/{chat_id}/upload_file"
        headers = {"Authorization": self.api_key}
        file_type = mimetypes.guess_type(file_path)[0] or 'application/octet-stream'
        try:
            with open(file_path, 'rb') as file:
                files = {'file': (os.path.basename(file_path), file, file_type)}
                resp = requests.post(url, headers=headers, files=files)
                if resp.status_code == 200:
                    data = resp.json()
                    if data.get("code") == 200:
                        return data.get("data")
                    else:
                        print(f"文件上传失败: {data}")
                        return None
                else:
                    print(f"文件上传失败，状态码: {resp.status_code}, 错误信息: {resp.text}")
                    return None
        except FileNotFoundError:
            print(f"文件未找到: {file_path}")
        except Exception as e:
            print(f"上传文件时发生错误: {e}")
        return None

    def send_message(
        self,
        chat_id: str,
        question: str,
        document_list: Optional[List[dict]] = None,
        image_list: Optional[List[dict]] = None,
        audio_list: Optional[List[dict]] = None,
        video_list: Optional[List[dict]] = None,
        form_data: Optional[dict] = None,
        re_chat: bool = False,
        stream: bool = False
    ) -> dict:
        """
        发送消息到 MaxKB/aiheadn.cn
        :param chat_id: 会话ID
        :param question: 文本内容
        :param document_list: 文档列表（需为上传接口返回的data）
        :param image_list: 图片列表（需为上传接口返回的data）
        :param audio_list: 音频列表
        :param video_list: 视频列表
        :param form_data: 表单数据
        :param re_chat: 是否重新聊天
        :param stream: 是否流式传输
        :return: 响应json
        """
        url = f"{self.base_url.replace('/'+self.application_id, '')}/chat_message/{chat_id}"
        headers = {
            "Content-Type": "application/json",
            "Authorization": self.api_key
        }
        payload = {
            "message": question,
            "re_chat": str(re_chat).lower(),
            "stream": str(stream).lower(),
            "document_list": document_list or [],
            "image_list": image_list or [],
            "audio_list": audio_list or [],
            "video_list": video_list or [],
            "form_data": form_data or {}
        }
        resp = requests.post(url, headers=headers, json=payload)
        try:
            return resp.json()
        except Exception as e:
            return {"error": str(e), "status_code": resp.status_code, "text": resp.text}

    def extract_final_answer(self, result: dict) -> str:
        """
        提取 send_message 返回结果中的最终回答文本。
        优先 answer_list[0]['content']，其次 content。
        """
        data = result.get('data', {})
        answer_list = data.get('answer_list', [])
        if answer_list and isinstance(answer_list, list):
            return answer_list[0].get('content', '')
        return data.get('content', '')

    def extract_content_only(self, result: dict) -> str:
        """
        只提取 send_message 返回结果中的 content 字段内容。
        """
        return result.get('data', {}).get('content', '')

if __name__ == "__main__":
    # 测试方法
    application_id = "74056e96-55ad-11f0-874b-0242ac120002"
    api_key = "application-0b03008f31914db9f480526202848daa"
    chat = MaxKBChat(application_id, api_key)
    chat_id = chat.get_chat_id()
    print(f"chat_id: {chat_id}")
    if chat_id:
        # 上传文档
        # doc_data = chat.upload_file(chat_id, "test.docx")
        # 上传图片
        img_data = chat.upload_file(chat_id, r"C:\Users\Administrator\Desktop\6.png")
        print("img_data:", img_data)
        # 发送带文档和图片的消息
        result = chat.send_message(
            chat_id,
            "请解析图片意思",
            # document_list=[doc_data] if doc_data else [],
            image_list=img_data if img_data else []
        )
        print(result)
        # 提取最终回答内容
        final_answer = chat.extract_final_answer(result)
        print("最终回答:", final_answer)
        # 只提取 content 字段内容
        content_only = chat.extract_content_only(result)
        print("只取content:", content_only)
    else:
        print("文件上传失败")