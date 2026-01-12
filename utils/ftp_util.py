import os
import ftplib
import logging


class FTPImageUploader:
    """
    FTP图片批量上传工具类
    """

    def __init__(self, host, username, password, port=21, timeout=10):
        self.host = host
        self.username = username
        self.password = password
        self.port = port
        self.timeout = timeout
        self.ftp = None
        self._connect()

    def _connect(self):
        """建立FTP连接"""
        try:
            self.ftp = ftplib.FTP()
            self.ftp.connect(self.host, self.port, self.timeout)
            self.ftp.login(self.username, self.password)
            self.ftp.set_pasv(True)  # 使用被动模式
            logging.info(f"成功连接到FTP服务器 {self.host}")
        except Exception as e:
            logging.info(f"连接FTP服务器失败: {str(e)}")
            raise

    def _ensure_remote_dir(self, remote_dir):
        """确保远程目录存在，不存在则创建"""
        try:
            self.ftp.cwd(remote_dir)
        except ftplib.error_perm:
            dirs = remote_dir.strip('/').split('/')
            current_dir = ""
            for dir in dirs:
                current_dir += f"/{dir}"
                try:
                    self.ftp.cwd(current_dir)
                except ftplib.error_perm:
                    self.ftp.mkd(current_dir)
                    logging.info(f"已创建远程目录: {current_dir}")

    def _generate_new_filename(self, filename):
        """生成新文件名，避免重名"""
        name, ext = os.path.splitext(filename)
        new_name = f"{name}_uploaded{ext}"
        return new_name

    def upload_file(self, local_path, remote_path):
        """上传单个文件"""
        try:
            file_size = os.path.getsize(local_path)
            uploaded_size = 0

            def _progress(data):
                nonlocal uploaded_size
                uploaded_size += len(data)
                progress = (uploaded_size / file_size) * 100
                logging.info(f"上传进度: {progress:.1f}% ({uploaded_size}/{file_size} bytes)")

            with open(local_path, 'rb') as file:
                logging.info(f"开始上传: {os.path.basename(local_path)} ({file_size / 1024:.2f} KB)")
                self.ftp.storbinary(f'STOR {remote_path}', file, blocksize=8192, callback=_progress)

            logging.info(f"上传完成: {os.path.basename(local_path)}")
            return True
        except Exception as e:
            logging.info(f"上传失败: {str(e)}")
            return False

    def upload_images_with_rename(self, local_dir, remote_dir, prefix="",
                                  extensions=('.jpg', '.jpeg', '.png', '.gif', '.bmp')):
        """批量上传并重命名"""
        if not os.path.isdir(local_dir):
            logging.info(f"本地目录不存在: {local_dir}")
            return 0, []

        self._ensure_remote_dir(remote_dir)

        files = [f for f in os.listdir(local_dir)
                 if os.path.isfile(os.path.join(local_dir, f))
                 and f.lower().endswith(extensions)
                 and (not prefix or f.startswith(prefix))]

        if not files:
            logging.info(f"没有找到符合条件的图片文件 (前缀: '{prefix}', 扩展名: {', '.join(extensions)})")
            return 0, []

        logging.info(f"找到 {len(files)} 个符合条件的图片文件，开始上传...")

        success_count = 0
        renamed_files = []

        for filename in files:
            local_path = os.path.join(local_dir, filename)
            new_filename = self._generate_new_filename(filename)
            remote_path = f"{remote_dir}/{new_filename}"

            if self.upload_file(local_path, remote_path):
                success_count += 1
                renamed_files.append(new_filename)

        logging.info(f"上传完成! 成功: {success_count}/{len(files)}")
        return success_count, renamed_files

    def close(self):
        """关闭FTP连接"""
        if self.ftp:
            try:
                self.ftp.quit()
            except:
                self.ftp.close()
            finally:
                self.ftp = None
                logging.info("已断开FTP连接")

    def __del__(self):
        """析构函数，确保连接关闭"""
        self.close()


# 使用示例
if __name__ == "__main__":
    FTP_HOST = 'ftp.example.com'
    FTP_USER = 'your_username'
    FTP_PASS = 'your_password'
    LOCAL_IMAGE_DIR = './海报'
    REMOTE_DIR = '/images'
    FILE_PREFIX = "海报"

    uploader = None
    try:
        uploader = FTPImageUploader(FTP_HOST, FTP_USER, FTP_PASS)
        success_count, renamed_files = uploader.upload_images_with_rename(
            LOCAL_IMAGE_DIR,
            REMOTE_DIR,
            prefix=FILE_PREFIX
        )

        logging.info("重命名后的文件列表:")
        for i, filename in enumerate(renamed_files, 1):
            logging.info(f"{i}. {filename}")

    except Exception as e:
        logging.info(f"发生错误: {str(e)}")
    finally:
        if uploader is not None:
            uploader.close()
