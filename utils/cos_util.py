import os
import logging
from qcloud_cos import CosConfig, CosS3Client, CosServiceError, CosClientError
from dotenv import load_dotenv
from utils.desktop_util import get_desktop_path

class CosUtil:
    """
    腾讯云COS工具类
    用于处理文件上传和获取下载链接
    """
    def __init__(self, secret_id: str, secret_key: str, region: str, bucket: str, token: str = None, domain: str = None):
        """
        初始化COS工具类
        Args:
            secret_id (str): 腾讯云API密钥ID
            secret_key (str): 腾讯云API密钥Key
            region (str): 地域信息
            bucket (str): 存储桶名称（带appid）
            token (str, optional): 临时密钥token
            domain (str, optional): 自定义域名
        """
        self.secret_id = secret_id
        self.secret_key = secret_key
        self.region = region
        self.bucket = bucket
        self.token = token
        self.domain = domain
        self.config = CosConfig(Region=region, SecretId=secret_id, SecretKey=secret_key, Token=token, Domain=domain)
        self.client = CosS3Client(self.config)

    def upload_file(self, local_path: str, cos_path: str = None, content_type: str = None) -> str:
        """
        上传本地文件到COS
        Args:
            local_path (str): 本地文件路径
            cos_path (str, optional): COS上的Key（路径+文件名），默认为本地文件名
            content_type (str, optional): Content-Type
        Returns:
            str: 下载链接
        """
        if not os.path.exists(local_path):
            logging.info(f"文件不存在: {local_path}")
            raise FileNotFoundError(f"文件不存在: {local_path}")
        if cos_path is None:
            cos_path = os.path.basename(local_path)
        try:
            logging.info(f"开始上传文件到COS: {local_path} -> {cos_path}")
            response = self.client.upload_file(
                Bucket=self.bucket,
                LocalFilePath=local_path,
                Key=cos_path,
                PartSize=10,
                MAXThread=10,
                progress_callback=self._progress
            )
            logging.info(f"上传完成: {response['ETag']}")
            # return self.get_download_url(cos_path)
        except (CosServiceError, CosClientError) as e:
            logging.error(f"COS上传失败: {str(e)}")
            raise

    def get_download_url(self, cos_path: str, expire: int = 3600) -> str:
        """
        获取COS文件的下载链接（带签名，默认1小时有效）
        Args:
            cos_path (str): COS上的Key
            expire (int): 链接有效期（秒）
        Returns:
            str: 下载链接
        """
        try:
            url = self.client.get_presigned_download_url(
                Bucket=self.bucket,
                Key=cos_path,
                Expired=expire
            )
            logging.info(f"获取下载链接: {url}")
            return url
        except (CosServiceError, CosClientError) as e:
            logging.error(f"获取下载链接失败: {str(e)}")
            raise

    @staticmethod
    def _progress(consumed_bytes, total_bytes):
        if total_bytes:
            rate = int(100 * (float(consumed_bytes) / float(total_bytes)))
            logging.info(f'上传进度: {rate}%')


if __name__ == "__main__":
    load_dotenv()
    # 默认上传桌面 demo.mp4
    desktop = get_desktop_path()
    file_path = os.path.join(desktop, "demo.mp4")
    if not os.path.exists(file_path):
        logging.info(f"桌面未找到 demo.mp4: {file_path}")
        print(f"桌面未找到 demo.mp4: {file_path}")
        exit(1)
    cos_secret_id = os.getenv("COS_SECRET_ID")
    cos_secret_key = os.getenv("COS_SECRET_KEY")
    cos_region = os.getenv("COS_REGION")
    cos_bucket = os.getenv("COS_BUCKET")
    cos_domain = os.getenv("COS_DOMAIN", None)

    util = CosUtil(
        secret_id=cos_secret_id,
        secret_key=cos_secret_key,
        region=cos_region,
        bucket=cos_bucket,
        domain=cos_domain
    )
    url = util.upload_file(
        local_path=file_path,
        cos_path="test/2312312.mp4",
        content_type="video/mp4"
    )
    print(f"\n下载链接: {url}")
    logging.info(f"下载链接: {url}") 