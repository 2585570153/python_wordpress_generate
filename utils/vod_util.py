from qcloud_vod.vod_upload_client import VodUploadClient
from qcloud_vod.model import VodUploadRequest
from qcloud_vod.exception import VodClientException
from tencentcloud.common.exception.tencent_cloud_sdk_exception import TencentCloudSDKException
from tencentcloud.vod.v20180717 import vod_client, models
import time
import logging
import os


class VodUtil:
    """
    腾讯云点播(VOD)工具类
    用于处理视频上传、转码状态查询等功能
    """

    def __init__(self, secret_id: str, secret_key: str, region: str = "ap-beijing"):
        """
        初始化VOD工具类
        
        Args:
            secret_id (str): 腾讯云API密钥ID
            secret_key (str): 腾讯云API密钥Key
            region (str): 地域信息，默认为广州
        """
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.region = region
        self.upload_client = VodUploadClient(secret_id, secret_key)
        self.vod_client = vod_client.VodClient(
            self._get_credential(),
            region
        )

    def _get_credential(self):
        """获取认证信息"""
        from tencentcloud.common import credential
        return credential.Credential(self.secret_id, self.secret_key)

    def upload_video(self, video_path: str, cover_path: str = None,
                     media_name: str = None, procedure: str = "to_m3u8") -> str:
        """
        上传视频文件到腾讯云VOD
        
        Args:
            video_path (str): 视频文件路径
            cover_path (str, optional): 封面图片路径
            media_name (str, optional): 媒体文件名称
            procedure (str, optional): 视频处理任务流名称，默认为to_m3u8
            
        Returns:
            str: 上传成功后的文件ID
            
        Raises:
            VodClientException: 上传过程中的错误
            TencentCloudSDKException: 腾讯云API调用错误
        """
        if not os.path.exists(video_path):
            raise FileNotFoundError(f"视频文件不存在: {video_path}")

        if cover_path and not os.path.exists(cover_path):
            raise FileNotFoundError(f"封面文件不存在: {cover_path}")

        request = VodUploadRequest()
        request.MediaFilePath = video_path
        request.MediaType = "mp4"  # 明确指定媒体类型

        if cover_path:
            request.CoverFilePath = cover_path

        if media_name:
            request.MediaName = media_name

        # 设置转码参数
        setattr(request, 'Procedure', procedure)  # 使用 setattr 设置属性
        logging.info(f"设置转码参数: {procedure}")

        try:
            logging.info(f"开始上传视频: {video_path}")
            # 打印完整的请求信息用于调试
            logging.info(f"上传请求参数: {request.__dict__}")
            response = self.upload_client.upload(self.region, request)
            logging.info(f"视频上传成功，FileId: {response.FileId}")
            return response.FileId
        except (VodClientException, TencentCloudSDKException) as e:
            logging.error(f"视频上传失败: {str(e)}")
            raise

    def get_media_info(self, file_id: str) -> dict:
        """
        获取媒体文件信息
        
        Args:
            file_id (str): 媒体文件ID
            
        Returns:
            dict: 媒体文件信息
        """
        try:
            req = models.DescribeMediaInfosRequest()
            req.FileIds = [file_id]
            resp = self.vod_client.DescribeMediaInfos(req)
            return resp.MediaInfoSet[0]
        except TencentCloudSDKException as e:
            logging.error(f"获取媒体信息失败: {str(e)}")
            raise

    def get_transcode_status(self, file_id: str) -> dict:
        """
        获取视频转码任务状态
        
        Args:
            file_id (str): 媒体文件ID
            
        Returns:
            dict: 包含转码状态的字典，格式如下：
            {
                'status': 'PROCESSING'/'FINISH'/'FAILED',
                'progress': 转码进度(0-100),
                'message': 状态描述,
                'url': 转码后的URL(如果完成)
            }
        """
        try:
            media_info = self.get_media_info(file_id)
            logging.info(f"获取媒体信息: {media_info}")
            
            if not hasattr(media_info, 'TranscodeInfo') or not media_info.TranscodeInfo:
                return {
                    'status': 'WAITING',
                    'progress': 0,
                    'message': '等待转码',
                    'url': None
                }
            
            transcode = media_info.TranscodeInfo
            if hasattr(transcode, 'TranscodeSet'):
                for task in transcode.TranscodeSet:
                    if hasattr(task, 'Url') and task.Url:
                        return {
                            'status': 'FINISH',
                            'progress': 100,
                            'message': '转码完成',
                            'url': task.Url
                        }
                    elif hasattr(task, 'Status'):
                        if task.Status == "FAILED":
                            return {
                                'status': 'FAILED',
                                'progress': 0,
                                'message': task.Message if hasattr(task, 'Message') else '转码失败',
                                'url': None
                            }
                        elif task.Status == "PROCESSING":
                            return {
                                'status': 'PROCESSING',
                                'progress': task.Progress if hasattr(task, 'Progress') else 0,
                                'message': '转码中',
                                'url': None
                            }
            
            return {
                'status': 'UNKNOWN',
                'progress': 0,
                'message': '未知状态',
                'url': None
            }
            
        except TencentCloudSDKException as e:
            logging.error(f"获取转码状态失败: {str(e)}")
            return {
                'status': 'ERROR',
                'progress': 0,
                'message': f'获取状态失败: {str(e)}',
                'url': None
            }

    def wait_for_transcoding(self, file_id: str, timeout: int = 3600,
                             interval: int = 10) -> str:
        """
        等待视频转码完成并返回m3u8地址
        
        Args:
            file_id (str): 媒体文件ID
            timeout (int): 超时时间(秒)，默认1小时
            interval (int): 轮询间隔(秒)，默认10秒
            
        Returns:
            str: 转码完成后的m3u8地址
            
        Raises:
            TimeoutError: 转码超时
        """
        start_time = time.time()
        while True:
            if time.time() - start_time > timeout:
                raise TimeoutError("视频转码超时")

            try:
                media_info = self.get_media_info(file_id)
                logging.info(f"获取媒体信息: {media_info}")
                
                # 检查转码信息
                if hasattr(media_info, 'TranscodeInfo') and media_info.TranscodeInfo:
                    for task in media_info.TranscodeInfo.TranscodeSet:
                        if hasattr(task, 'Url') and task.Url:
                            # 检查URL是否包含.m3u8
                            if '.m3u8' in task.Url:
                                logging.info(f"找到m3u8地址: {task.Url}")
                                return task.Url
                            else:
                                logging.info(f"转码完成，但URL不是m3u8格式: {task.Url}")
                                # 继续等待m3u8格式
                                time.sleep(interval)
                                continue
                        else:
                            # 如果没有URL，说明还在转码中
                            logging.info("转码中，继续等待...")
                            time.sleep(interval)
                            continue

            except TencentCloudSDKException as e:
                logging.error(f"获取转码状态失败: {str(e)}")

            logging.info(f"等待转码完成，已等待 {int(time.time() - start_time)} 秒")
            time.sleep(interval)

    def upload_and_wait_for_m3u8(self, video_path: str, cover_path: str = None,
                                 media_name: str = None, procedure: str = None,
                                 timeout: int = 3600) -> str:
        """
        上传视频并等待获取m3u8地址的便捷方法
        
        Args:
            video_path (str): 视频文件路径
            cover_path (str, optional): 封面图片路径
            media_name (str, optional): 媒体文件名称
            procedure (str, optional): 视频处理任务流名称
            timeout (int): 转码超时时间(秒)
            
        Returns:
            str: m3u8播放地址
        """
        file_id = self.upload_video(video_path, cover_path, media_name, procedure)
        return self.wait_for_transcoding(file_id, timeout)
