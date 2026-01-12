import datetime
import logging

import requests
import os
from dotenv import load_dotenv, set_key

load_dotenv()


def get_access_token():
    """
    获取阿里云盘的 access_token
    :param code: 从 OAuth 获取的授权码
    :return: access_token
    """
    # 验证必要的环境变量
    client_id = os.getenv("ALIYUN_ID")
    client_secret = os.getenv("ALIYUN_SECRET")
    code = os.getenv("ALIYUN_CODE")
    
    if not client_id:
        raise ValueError("ALIYUN_ID 未配置，请检查.env文件")
    if not client_secret:
        raise ValueError("ALIYUN_SECRET 未配置，请检查.env文件")
    if not code:
        raise ValueError("ALIYUN_CODE 未配置，请先获取授权code")
    
    url = BaseURL.GET_ACCESS_TOKEN
    data = {
        'client_id': client_id,
        'client_secret': client_secret,
        'code': code,
        'grant_type': 'authorization_code',
        'code_verifier': 'ad',  # 必须与get_code_url中的code_challenge匹配
    }

    response = requests.post(url, data=data)
    
    # 检查HTTP状态码
    if response.status_code != 200:
        raise Exception(f"获取access_token失败: HTTP {response.status_code} - {response.text}")
    
    response_data = response.json()
    
    # 检查响应是否包含错误
    if 'code' in response_data and response_data.get('code') != 'OK':
        error_msg = response_data.get('message', '未知错误')
        error_code = response_data.get('code', '')
        raise Exception(f"获取access_token失败: {error_code} - {error_msg}")
    
    # 检查是否包含access_token
    aliyun_token = response_data.get('access_token')
    if not aliyun_token:
        error_msg = response_data.get('message', '响应中未包含access_token')
        raise Exception(f"获取access_token失败: {error_msg}. 响应内容: {response_data}")
    
    # 更新.env文件中的ALIYUN_TOKEN
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), '.env')
    if aliyun_token:
        set_key(env_path, "ALIYUN_TOKEN", str(aliyun_token))
        logging.info(f"✅ 已更新.env文件中的ALIYUN_TOKEN")
        return aliyun_token
    else:
        raise Exception("获取到的access_token为空")


def get_code_url():
    # 获取code 10分钟一次  get_code_url可以跳转浏览器拿到code
    client_id = os.getenv("ALIYUN_ID")
    if not client_id:
        raise ValueError("ALIYUN_ID 未配置，请检查.env文件")
    url = f'https://openapi.alipan.com/oauth/authorize?client_id={client_id}&redirect_uri=oob&scope=user:base,file:all:read,file:all:write,file:share:write&code_challenge=ad&code_challenge_method=plain'
    logging.info(f"访问当前路径获取code: {url}")
    return url


class BaseURL:
    # 域名
    BASE_URL = "https://openapi.alipan.com"
    # 获取 access_token
    GET_ACCESS_TOKEN = BASE_URL + "/oauth/access_token"
    # 创建文件
    POST_CREATE = BASE_URL + "/adrive/v1.0/openFile/create"
    # 完成上传
    COMPLETE_UPLOAD = BASE_URL + "/adrive/v1.0/openFile/complete"
    # 获取用户信息
    POST_GETDRIVEINFO = BASE_URL + "/adrive/v1.0/user/getDriveInfo"
    # 文件列表
    POST_OPEN_FILE_LIST = BASE_URL + "/adrive/v1.0/openFile/list"
    # 文件搜索
    POST_OPEN_FILE_SEARCH = BASE_URL + "/adrive/v1.0/openFile/search"

    POST_OPEN_FILE_CREATE_SHARE = BASE_URL + "/adrive/v1.0/openFile/createShare"


class AliyunDriveAPI:
    baseurl = BaseURL()

    def __init__(self):
        load_dotenv()
        self.client_id = os.getenv("ALIYUN_ID")
        self.client_secret = os.getenv("ALIYUN_SECRET")
        self.access_token = os.getenv("ALIYUN_TOKEN")
        derive_info = self.getDriveInfo()
        if derive_info and isinstance(derive_info, dict):
            self.drive_id = derive_info.get('resource_drive_id')
        else:
            self.drive_id = None

    def getDriveInfo(self):
        """
        获取用户信息
        """
        if not self.access_token:
            raise ValueError("Access token is required.")
        headers = {
            'Authorization': f'Bearer {self.access_token}',
        }
        response = requests.post(self.baseurl.POST_GETDRIVEINFO, headers=headers)
        return response.json()

    def get_folder_id(self, folder_name):
        """
        存在问题 后续研究
        根据路径获取文件夹ID（如 '/Photos/2023'）
        :return: 文件夹ID，若不存在则返回None
        """
        headers = {'Authorization': f'Bearer {self.access_token}'}
        data = {
            'drive_id': self.drive_id,
            'query': f"name ='{folder_name}'"
        }
        response = requests.post(
            self.baseurl.POST_OPEN_FILE_SEARCH,
            headers=headers,
            json=data
        )
        print(f"搜索结果: {response.json()}")

    def get_folder_list(self, folder_name):
        """
        存在问题 后续研究
        根据路径获取文件夹ID（如 '/Photos/2023'）
        :return: 文件夹ID，若不存在则返回None
        """
        headers = {'Authorization': f'Bearer {self.access_token}'}
        data = {
            'drive_id': self.drive_id,
            'parent_file_id': folder_name
        }
        print(f"搜索结果: {data}")

        response = requests.post(
            self.baseurl.POST_OPEN_FILE_LIST,
            headers=headers,
            json=data
        )
        print(f"搜索结果: {response.json()}")

    def upload_file(self, file_path, parent_file_id):
        """
        上传本地文件到阿里云盘
        :param file_path: 本地文件路径
        :param parent_file_id: 父目录ID，默认为根目录
        :return: 上传完成后的响应数据
        """
        # 1. 创建文件上传任务
        create_headers = {'Authorization': f'Bearer {self.access_token}', 'Content-Type': 'application/json'}
        file_name = os.path.basename(file_path)
        file_size = os.path.getsize(file_path)

        create_data = {
            'drive_id': self.drive_id,
            'parent_file_id': parent_file_id,
            'name': file_name,
            'type': 'file',
            'check_name_mode': 'auto_rename',
            'size': file_size
        }

        create_response = requests.post(self.baseurl.POST_CREATE, headers=create_headers, json=create_data)
        print(f"创建文件上传任务结果: {create_response.json()}")
        create_result = create_response.json()
        upload_id = create_result['upload_id']
        file_id = create_result['file_id']
        upload_url = create_result['part_info_list'][0]['upload_url']

        # 2. 上传文件内容
        with open(file_path, 'rb') as file:
            file_content = file.read()

        upload_response = requests.put(upload_url, data=file_content)
        if upload_response.status_code not in (200, 204):
            raise Exception(f"文件上传失败: {upload_response.text}")

        # 3. 确认上传完成
        complete_data = {
            'drive_id': self.drive_id,
            'file_id': file_id,
            'upload_id': upload_id
        }
        complete_response = requests.post(
            self.baseurl.COMPLETE_UPLOAD,
            headers=create_headers,
            json=complete_data
        )
        if complete_response.status_code != 200:
            raise Exception(f"上传确认失败: {complete_response.text}")

        return complete_response.json()

    def create_share_link(self, file_id, sharePwd):
        """
        创建文件的分享链接
        :param file_id: 文件的 ID
        :return: 分享链接
        """
        if not self.access_token:
            raise ValueError("Access token is required.")
        # 设置过期时间为 2099-12-31 23:59:59 UTC
        expiration_2099 = datetime.datetime(2025, 4, 25, 23, 59, 59, tzinfo=datetime.timezone.utc).isoformat()
        headers = {
            'Authorization': f'Bearer {self.access_token}',
        }
        data = {
            'driveId': self.drive_id,
            'fileIdList': [file_id],
            'expiration': "", # 传""代表永久分享  传时间戳代表指定时间 -expiration_2099
            'sharePwd': sharePwd,
        }

        response = requests.post(self.baseurl.POST_OPEN_FILE_CREATE_SHARE, headers=headers, json=data)
        return response.json()


if __name__ == "__main__":


    # aliyun_token = os.getenv("ALIYUN_TOKEN")
    # if not aliyun_token:
    #     print("阿里云盘配置信息不完整，请检查.env文件中的ALIYUN_TOKEN")
    # aliyun_drive = AliyunDriveAPI()
    # # 尝试获取用户信息来验证token
    # drive_info = aliyun_drive.getDriveInfo()
    # if (not drive_info or
    #         (isinstance(drive_info, dict) and drive_info.get('code') == 'AccessTokenExpired')):
    #     print("阿里云盘token已失效")


    # 获取code
    # get_code_url()
    # 获取token
    get_access_token()

    # 创建阿里云盘 API 实例
    # aliyun_drive = AliyunDriveAPI()
    # 获取目录列表
    # aliyun_drive.get_folder_list("root")

    # 获取目录文件
    # aliyun_drive.get_folder_id("java")
    # 上传文件
    # name = "temp.txt"
    # upload_result = aliyun_drive.upload_file(os.path.expanduser("~/Desktop/" + name),"67e797ad1756314029ab4aadbf95218acdd99ae1")
    # print(f"Upload Result: {upload_result}")

    # 获取文件 ID 并创建分享链接
    # file_id = upload_result['file_id']
    # share_info = aliyun_drive.create_share_link(upload_result['file_id'], "1256")
    # print(f"Share Link: {share_info}")
