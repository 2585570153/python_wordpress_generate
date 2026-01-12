import os
import time
from typing import Optional, Dict, List, Union
from dotenv import load_dotenv
import logging

from wordpress_xmlrpc import Client, WordPressPost, ServerConnectionError
from wordpress_xmlrpc.methods.media import UploadFile
from wordpress_xmlrpc.methods.posts import NewPost
from wordpress_xmlrpc.methods import taxonomies
from wordpress_xmlrpc.compat import xmlrpc_client


class WordPressPublisher:
    """
    增强版WordPress发布工具，支持多站点发布：
    - 支持多个WordPress站点配置
    - 自定义字段序列化问题
    - 分类/标签自动创建
    - 图片上传优化
    """

    def __init__(self, site_index: int = 0):
        """
        初始化WordPress发布器
        :param site_index: 站点索引，用于选择要发布的WordPress站点
        """
        load_dotenv()
        self.site_index = site_index
        self._load_site_config()
        self._init_client()

    def _load_site_config(self):
        """加载WordPress站点配置"""
        # 获取站点数量
        site_count = int(os.getenv("WP_SITE_COUNT"))
        if self.site_index >= site_count:
            raise ValueError(f"站点索引 {self.site_index} 超出范围 (0-{site_count-1})")

        # 加载对应站点的配置
        self.wp_url = os.getenv(f"WP_URL_{self.site_index}")
        self.wp_username = os.getenv(f"WP_USERNAME_{self.site_index}")
        self.wp_password = os.getenv(f"WP_PASSWORD_{self.site_index}")

        if not all([self.wp_url, self.wp_username, self.wp_password]):
            raise ValueError(f"请在.env文件中配置WP_URL_{self.site_index}, WP_USERNAME_{self.site_index}和WP_PASSWORD_{self.site_index}")

    def _init_client(self):
        """初始化WordPress客户端"""
        try:
            self.client = Client(self.wp_url, self.wp_username, self.wp_password)
        except ServerConnectionError as e:
            raise ConnectionError(f"WordPress连接失败 (站点 {self.site_index}): {e}")

    def _get_mime_type(self, file_path: str) -> str:
        ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        return {
            # Image formats
            'png': 'image/png',
            'jpg': 'image/jpeg',
            'jpeg': 'image/jpeg',
            'gif': 'image/gif',
            'webp': 'image/webp',
            # Video formats
            'mp4': 'video/mp4',
            'webm': 'video/webm',
            'mov': 'video/quicktime',
            'avi': 'video/x-msvideo',
            'wmv': 'video/x-ms-wmv',
            'flv': 'video/x-flv',
            'mkv': 'video/x-matroska'
        }.get(ext, 'application/octet-stream')

    def upload_media(self, file_path: str, max_retries: int = 3, retry_delay: int = 5) -> Optional[Dict[str, Union[int, str]]]:
        """上传媒体文件（图片或视频）并返回ID和URL
        
        Args:
            file_path: 文件路径
            max_retries: 最大重试次数
            retry_delay: 重试间隔（秒）
        """
        if not os.path.exists(file_path):
            logging.info(f"[错误] 文件不存在: {file_path}")
            return None

        retries = 0
        last_error = None

        while retries < max_retries:
            try:
                with open(file_path, 'rb') as f:
                    file_data = f.read()
                    file_size = len(file_data)
                    
                    # 检查文件大小
                    if file_size > 100 * 1024 * 1024:  # 100MB限制
                        logging.info(f"[错误] 文件大小超过限制: {file_size / (1024*1024):.2f}MB")
                        return None

                    data = self.client.call(UploadFile({
                        'name': os.path.basename(file_path),
                        'type': self._get_mime_type(file_path),
                        'bits': xmlrpc_client.Binary(file_data),
                        'overwrite': True
                    }))
                    return {"id": data["id"], "url": data["url"]}

            except Exception as e:
                last_error = e
                retries += 1
                if retries < max_retries:
                    logging.info(f"[警告] 上传失败，正在进行第{retries}次重试... (错误: {str(e)})")
                    time.sleep(retry_delay)
                else:
                    logging.info(f"[错误] 上传媒体失败 (已重试{retries}次): {str(e)}")
                    return None

        return None

    def _process_terms(self, terms: List[Union[str, int]], taxonomy: str) -> List[Dict]:
        """处理分类/标签术语"""
        result = []
        for term in terms:
            try:
                if isinstance(term, int):
                    result.append({'term_id': term, 'taxonomy': taxonomy})
                    continue

                # 查找现有术语
                existing = self.client.call(taxonomies.GetTerms(taxonomy, {
                    'search': term,
                    'number': 1
                }))

                if existing and existing[0].name.lower() == term.lower():
                    result.append({
                        'term_id': existing[0].id,
                        'taxonomy': taxonomy
                    })
                    continue

                # 创建新术语
                new_term = {'name': term, 'taxonomy': taxonomy}
                term_id = self.client.call(taxonomies.NewTerm(new_term))
                if isinstance(term_id, int):
                    result.append({
                        'term_id': term_id,
                        'taxonomy': taxonomy
                    })

            except Exception as e:
                logging.info(f"[警告] 跳过术语处理 {term}: {str(e)}")
        return result

    def _sanitize_custom_fields(self, fields: List[Dict]) -> List[Dict]:
        """确保自定义字段可序列化"""
        sanitized = []
        for field in fields:
            try:
                sanitized.append({
                    'key': str(field.get('key', '')),
                    'value': str(field.get('value', ''))
                })
            except Exception as e:
                logging.info(f"[警告] 跳过无效字段 {field}: {str(e)}")
        return sanitized

    def publish_post(self, **kwargs):
        """终极安全发布方法"""
        try:
            # 创建基本文章对象
            post = WordPressPost()

            # 过滤掉无法序列化的属性
            post.__dict__ = {k: v for k, v in post.__dict__.items() if not isinstance(v, property)}

            # 处理核心字段（确保可序列化）
            safe_data = {
                'title': str(kwargs.get('title', '')),
                'content': str(kwargs.get('content', '')),
                'post_status': str(kwargs.get('status', 'publish')),
                'excerpt': str(kwargs.get('excerpt', ''))
            }

            # 使用安全方式设置属性
            for key, value in safe_data.items():
                setattr(post, key, value)

            # 处理分类和标签
            post.terms = []
            for taxo, terms in [('category', kwargs.get('categories', [])),
                                ('post_tag', kwargs.get('tags', []))]:
                if terms:
                    post.terms.extend(self._process_terms(terms, taxo))

            # 处理特色图片
            if kwargs.get('thumbnail_id'):
                post.thumbnail = int(kwargs['thumbnail_id'])

            # 处理自定义字段
            if kwargs.get('custom_fields'):
                post.custom_fields = []
                for field in kwargs['custom_fields']:
                    try:
                        post.custom_fields.append({
                            'key': str(field.get('key', '')),
                            'value': str(field.get('value', ''))
                        })
                    except Exception as e:
                        logging.info(f"[警告] 跳过字段 {field}: {str(e)}")

            # 进行安全 XML-RPC 调用
            return self._safe_xmlrpc_call(NewPost(post))

        except Exception as e:
            logging.info(f"[致命错误] 发布过程失败: {str(e)}")
            return None

    def _safe_xmlrpc_call(self, method):
        """处理XML-RPC序列化问题的安全调用"""
        try:
            # 第一次尝试
            return self.client.call(method)
        except xmlrpc_client.Fault as e:
            if 'cannot marshal' in str(e):
                # 特殊处理序列化问题
                logging.info("[调试] 遇到序列化问题，尝试修复...")
                try:
                    # 创建全新的简单客户端
                    from wordpress_xmlrpc import Client
                    temp_client = Client(self.wp_url, self.wp_username, self.wp_password)
                    return temp_client.call(method)
                except Exception as retry_e:
                    logging.info(f"[重试失败] {str(retry_e)}")
            raise


if __name__ == "__main__":
    logging.info("=== 多站点WordPress发布测试 ===")

    # 测试数据
    test_data = {
        "title": "带分类和标签的测试文章",
        "content": "",
        "status": "draft",
        "excerpt": "这是文章的摘要内容，会显示在文章列表中",
        "thumbnail_path": "wxapp.png",
        "content_path": "content_path.jpg",
        "custom_fields": [
            {"key": "demo_title", "value": "视频演示"},
            {"key": "down_price", "value": "16.9"},
            {"key": "down_price_type", "value": "0"},
            {"key": "down_times", "value": "0"},
            {"key": "erphp_down", "value": "1"},
            {"key": "member_down", "value": "20"},
            {"key": "down_url", "value": "本地下载,http://download.adymw.cn/go.html?random=4384668c6622"},
            {"key": "tabs_content_title", "value": "详细介绍"},
            {"key": "sign_color", "value": "#ff9600"},
            {"key": "title_color", "value": "#000000"},
            {"key": "start_down", "value": "yes"}
        ]
    }

    # 获取站点数量
    load_dotenv()
    site_count = int(os.getenv("WP_SITE_COUNT"))
    
    # 测试每个站点
    for site_index in range(site_count):
        try:
            logging.info(f"\n正在测试站点 {site_index}...")
            publisher = WordPressPublisher(site_index)
            
            logging.info("正在上传长图...")
            # 上传长图
            media_info = publisher.upload_media(test_data["content_path"])
            if media_info:
                logging.info(f"文章图片上传成功，URL: {media_info['url']}")
                # 在内容中插入长图
                test_data["content"] += f'<p><img src="{media_info["url"]}" alt="长图" style="width:100%; height:auto;"></p>'

            # 上传特色图片
            logging.info("正在上传特色图片...")
            thumb_info = publisher.upload_media(test_data["thumbnail_path"])
            if thumb_info:
                logging.info(f"特色图片上传成功，ID: {thumb_info['id']}")
                test_data["thumbnail_id"] = int(thumb_info["id"])

            logging.info("正在发布文章...")
            post_id = publisher.publish_post(**test_data)

            if post_id:
                logging.info(f"🎉 站点 {site_index} 发布成功！文章ID: {post_id}")
                logging.info(f"- 文章链接: {publisher.wp_url}/?p={post_id}")
            else:
                logging.info(f"❌ 站点 {site_index} 发布失败")

        except Exception as e:
            logging.info(f"💥 站点 {site_index} 测试崩溃: {type(e).__name__}: {str(e)}")
