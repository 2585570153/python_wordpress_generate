import os
from dotenv import load_dotenv
from PIL import Image, ImageDraw, ImageFont
import shutil
import logging
from datetime import datetime
import time
from api.info_api import save_file_info
from utils.aliyundrive import AliyunDriveAPI
from utils.ocr import extract_text_from_image
from utils.siliconflow_chat import SiliconFlowChatModel
from utils.desktop_util import get_desktop_path
from utils.goofish_util import XianYuAPI
from utils.pan123 import pan123openAPI
from utils.random_util import RandomCodeGenerator
from utils.text_to_image import add_text_to_image, parse_readme_md
from utils.image_util import create_long_image
from utils.mov_util import rename_video, convert_mp4_to_m3u8, watermark_compress_ffmpeg, image_to_vertical_video
from utils.tree_util import save_tree_to_txt_and_generate_image
from utils.wordpress_util import WordPressPublisher
from utils.zip_util import zip_folder_to_desktop
from utils import psd_processor
from utils.cos_util import CosUtil
from utils.unified_video_uploader import UnifiedVideoUploader


class BasePublisher:
    def __init__(self, project_type, parent_file_id, aliyun_file_id, price_int=None):
        """
        初始化发布器
        :param project_type: 项目类型 (1: Java, 2: Node.js, 4: 微信小程序, 5: PHP)
        :param parent_file_id: 123云盘父文件夹ID
        :param aliyun_file_id: 阿里云盘父文件夹ID
        :param price_int: 项目金额（单位：分）
        """
        self.goo_fish_img_list = []
        self.xian_yu_is = "1"
        self.project_type = project_type
        self.parent_file_id = parent_file_id
        self.aliyun_file_id = aliyun_file_id
        self.price_int = price_int if price_int is not None else 0
        self.price_float = round(self.price_int / 100, 2)
        self.load_env()
        logging.info(f"初始化发布器完成 - 项目类型: {project_type}, 金额: {self.price_float}")

    def load_env(self):
        """加载环境变量"""
        load_dotenv()
        self.api_key_123 = os.getenv("PAN123_API_KEY")
        self.secret_key_123 = os.getenv("PAN123_SECRET_KEY")
        self.token_123 = os.getenv("TOKEN_123")
        self.tencent_secret_id = os.getenv("TENCENT_YUN_ID")
        self.tencent_secret_key = os.getenv("TENCENT_YUN_KEY")
        self.cos_secret_id = os.getenv("COS_SECRET_ID")
        self.cos_secret_key = os.getenv("COS_SECRET_KEY")
        self.cos_region = os.getenv("COS_REGION")
        self.cos_bucket = os.getenv("COS_BUCKET")

    def process_project(self, name, number):
        """
        处理项目发布流程
        :param name: 项目名称
        """
        logging.info(f"开始处理项目: {name}")

        # 设置路径
        logging.info("开始设置项目路径...")
        self.setup_paths(name, number)
        logging.info("项目路径设置完成")

        # 处理图片和视频
        logging.info("开始处理媒体文件...")
        self.process_media()
        logging.info("媒体文件处理完成")

        # 处理文件上传
        logging.info("开始上传文件...")
        self.upload_files()
        logging.info("文件上传完成")

        # 发布到WordPress
        logging.info("开始发布到WordPress...")
        self.publish_to_wordpress()
        logging.info("WordPress发布完成")

        # 发布到闲鱼
        # logging.info("开始发布到闲鱼...")0
        # self.publish_to_xianyu()
        # logging.info("闲鱼发布完成")

        # 发布到视频平台（抖音和哔哩哔哩）
        logging.info("开始发布到视频平台...")
        self.publish_to_video_platforms()
        logging.info("视频平台发布完成")

        # 删除压缩包和exe文件
        for file_path in [getattr(self, 'zip_path', None), getattr(self, 'exe_path', None)]:
            if file_path and os.path.exists(file_path):
                try:
                    os.remove(file_path)
                    logging.info(f"已删除文件: {file_path}")
                except Exception as e:
                    logging.warning(f"删除文件失败: {file_path}, 错误: {e}")

        logging.info(f"项目 {name} 处理完成")

    def setup_paths(self, name, number):
        """设置项目相关路径"""
        logging.info(f"设置项目路径: {name}")
        self.name = name
        self.number = number
        self.desktop_path = get_desktop_path(name)
        self.desktop_path_snap = get_desktop_path(os.path.join(name, "截图"))
        self.desktop_path_poster = get_desktop_path(os.path.join(name, "海报"))
        self.watermark_text = name.split("]", 1)[-1]
        logging.info(f"项目路径设置完成 - 桌面路径: {self.desktop_path}")

    def process_media(self):
        """处理媒体文件"""
        logging.info("开始生成封面...")
        self.generate_cover()
        logging.info("封面生成完成")

        logging.info("开始处理项目信息...")
        self.process_project_info()
        logging.info("项目信息处理完成")

        logging.info("开始生成海报...")
        self.generate_posters()
        logging.info("海报生成完成")

        logging.info("开始处理视频...")
        self.process_video()
        logging.info("视频处理完成")

    def generate_cover(self):
        """生成项目封面"""
        logging.info("开始生成项目封面...")
        base_image_path = "assets/img/java.png"
        overlay_image_path = os.path.join(self.desktop_path_snap, "1.png")
        self.output_path = os.path.join(self.desktop_path, "result_image.png")
        logging.info(f"使用基础图片: {base_image_path}")
        logging.info(f"使用叠加图片: {overlay_image_path}")

        # 打开背景图片和叠加图片
        base_image = Image.open(base_image_path).convert("RGBA")
        overlay_image = Image.open(overlay_image_path).convert("RGBA")

        # 定义叠加图片的目标区域
        left = 229
        right = 912
        top = 131.8
        bottom = 500

        # 计算裁剪区域的宽度和高度
        target_width = int(right - left)
        target_height = int(bottom - top)

        # 调整叠加图片大小以匹配目标区域
        overlay_image = overlay_image.resize((target_width, target_height))

        # 将叠加图片覆盖到背景图片的指定位置
        combined_image = Image.new("RGBA", base_image.size)
        combined_image.paste(base_image, (0, 0))
        combined_image.paste(overlay_image, (int(left), int(top)), overlay_image)

        # 添加水印
        draw = ImageDraw.Draw(combined_image)
        # 获取项目根目录
        root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        font_path = os.path.join(root_dir, "assets", "font", "AlimamaFangYuanTiVF-Thin-2.ttf")

        try:
            font = ImageFont.truetype(font_path, size=40)
        except OSError:
            print(f"无法加载字体文件：{font_path}")
            font = ImageFont.load_default()

        # 使用 textbbox 获取文本边界
        bbox = draw.textbbox((0, 0), self.watermark_text, font=font)
        text_width, text_height = bbox[2] - bbox[0], bbox[3] - bbox[1]

        # 水印位置
        watermark_x = (base_image.width - text_width) // 2
        watermark_y = 645

        # 设置颜色为 #008AFF
        text_color = (0, 138, 255, 255)  # RGBA 格式
        draw.text((watermark_x, watermark_y), self.watermark_text, fill=text_color, font=font)

        # 保存结果图片
        combined_image = combined_image.convert("RGB")
        combined_image.save(self.output_path, format="PNG")
        logging.info(f"封面生成完成，保存至: {self.output_path}")

    def process_project_info(self):
        """处理项目信息"""
        logging.info("开始处理项目信息...")
        # 直接使用 self.price_int 和 self.price_float
        logging.info(f"项目价格: {self.price_float}")

        # 获取项目介绍
        # self.excerpt = parse_readme_md(self.desktop_path + "/readme.md", "项目介绍")
        # logging.info("项目介绍已获取")
        # add_text_to_image("assets/img/txt.png", self.desktop_path_poster, "项目介绍",
        #                   self.excerpt, "assets/font", 200)

        # 获取项目架构
        self.structure = parse_readme_md(self.desktop_path + "/readme.md", "项目设计架构")
        logging.info("项目架构已获取")
        add_text_to_image("assets/img/txt.png", self.desktop_path_poster, "项目设计架构",
                          self.structure, "assets/font", 200)

        # 使用OCR识别所有图片并生成项目介绍
        all_ocr_texts = []
        if os.path.exists(self.desktop_path_snap):
            # 获取目录下所有图片文件
            image_extensions = ['.png', '.jpg', '.jpeg', '.bmp', '.gif']
            image_files = []
            for filename in os.listdir(self.desktop_path_snap):
                file_path = os.path.join(self.desktop_path_snap, filename)
                if os.path.isfile(file_path):
                    ext = os.path.splitext(filename)[1].lower()
                    if ext in image_extensions:
                        image_files.append((filename, file_path))

            # 按文件名排序
            image_files.sort(key=lambda x: x[0])

            if image_files:
                logging.info(f"找到 {len(image_files)} 张图片，开始OCR识别...")
                # 对每张图片进行OCR识别
                for filename, file_path in image_files:
                    logging.info(f"正在OCR识别图片: {filename}")
                    try:
                        ocr_text = extract_text_from_image(file_path)
                        if ocr_text and ocr_text.strip():
                            all_ocr_texts.append(f"【图片 {filename}】\n{ocr_text}")
                            logging.info(f"图片 {filename} OCR识别完成，识别文字长度: {len(ocr_text)}")
                        else:
                            logging.warning(f"图片 {filename} OCR识别结果为空")
                    except Exception as e:
                        logging.error(f"图片 {filename} OCR识别失败: {e}")

                # 合并所有OCR识别结果
                if all_ocr_texts:
                    combined_ocr_text = "\n\n".join(all_ocr_texts).join(self.structure)
                    logging.info(f"所有图片OCR识别完成，总文字长度: {len(combined_ocr_text)}")
                    
                    # 截取最大为1万字
                    if len(combined_ocr_text) > 10000:
                        combined_ocr_text = combined_ocr_text[:10000]
                        logging.info(f"OCR文本超过1万字，已截取前1万字")

                    # 使用SiliconFlow生成项目介绍
                    logging.info("开始调用SiliconFlow生成项目介绍...")
                    chat_model = SiliconFlowChatModel()
                    self.excerpt = chat_model.generate_project_introduction(
                        ocr_text=combined_ocr_text,
                        project_name=self.watermark_text
                    )
                    logging.info("项目介绍生成成功")
                else:
                    logging.warning("所有图片OCR识别结果均为空，无法生成项目介绍")
                    self.excerpt = ""
            else:
                logging.warning(f"目录 {self.desktop_path_snap} 下未找到图片文件")
                self.excerpt = ""
        else:
            logging.warning(f"目录 {self.desktop_path_snap} 不存在")
            self.excerpt = ""

        # 生成项目介绍
        add_text_to_image("assets/img/txt.png", self.desktop_path_poster, "项目介绍",
                          self.excerpt, "assets/font", 200)

        logging.info("项目信息处理完成")

    def generate_posters(self):
        """生成海报"""
        logging.info("开始生成海报...")
        # 生成目录树
        ignore_list = ["海报", "截图", "源码"]
        current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        font_path = os.path.join(current_dir, "assets", "font", "ChillRoundGothic_Normal.ttf")
        logging.info("开始生成目录树...")
        self.tree_img_path = save_tree_to_txt_and_generate_image(
            self.desktop_path, self.desktop_path_poster, ignore=ignore_list, font_path=font_path
        )
        logging.info(f"目录树生成完成: {self.tree_img_path}")

        # 生成海报
        logging.info("开始转换图片...")
        self.poster_file_path_img_list = self.convert_images_in_directory(
            self.desktop_path_snap, self.desktop_path_poster
        )
        logging.info(f"图片转换完成，共处理 {len(self.poster_file_path_img_list)} 张图片")

        # 添加部署地址和售后信息
        logging.info("开始添加部署信息...")
        self.add_deployment_info()
        logging.info("部署信息添加完成")

        # 生成长图
        logging.info("开始生成长图...")
        create_long_image(self.desktop_path_poster, self.desktop_path_poster + "/long_image.jpg")
        logging.info("长图生成完成")

    def add_deployment_info(self):
        """添加部署地址和售后信息"""
        # 部署地址
        content = parse_readme_md(self.desktop_path + "/readme.md", "部署地址")
        add_text_to_image("assets/img/txt.png", self.desktop_path_poster, "部署地址",
                          content, "assets/font", 200)

        # 售后信息
        content = parse_readme_md(self.desktop_path + "/readme.md", "关于售后")
        add_text_to_image("assets/img/contact.png", self.desktop_path_poster, "关于售后",
                          content, "assets/font", 200)

    def process_video(self):
        result_image = os.path.join(self.desktop_path, "result_image.png")

        """处理视频文件"""
        # 获取当前目录下第一个mp4文件
        mp4_files = [f for f in os.listdir(self.desktop_path) if f.lower().endswith('.mp4')]
        mp4_files.sort()
        output_video_temp = os.path.join(self.desktop_path, mp4_files[0])
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        ffmpeg_path = os.path.join(base_dir, "lib", "ffmpeg", "bin", "ffmpeg.exe")
        result_image_mp4 = image_to_vertical_video(result_image,
                                                   self.desktop_path,
                                                   "result_image",
                                                   ffmpeg_path,
                                                   2,
                                                   1920,
                                                   1355)
        video_files = [result_image_mp4, output_video_temp]
        self.output_video = watermark_compress_ffmpeg(self.watermark_text,
                                                 video_files,
                                                 self.desktop_path,
                                                 ffmpeg_path,
                                                 "800k",
                                                 "1920x1354")
        # self.output_video = rename_video(output_video, self.watermark_text, self.desktop_path)
        # 清理临时文件
        os.remove(result_image_mp4)
        os.remove(output_video_temp)

    def upload_files(self):
        """上传文件到云盘"""
        logging.info("开始上传文件...")
        # 压缩文件
        logging.info("开始压缩文件...")
        zip_path, exe_path = zip_folder_to_desktop(self.name, create_exe=True, exe_type="winrar")
        self.zip_path = zip_path  # 保存为实例属性
        self.exe_path = exe_path  # 保存为实例属性
        zip_name = self.name + ".zip"
        logging.info(f"文件压缩完成: {zip_path}")
        # 生成随机数
        random_no = RandomCodeGenerator.generate_single_code()

        """上传文件到阿里云盘"""
        logging.info("开始上传文件到阿里云盘...")
        # 初始化阿里云盘客户端
        aliyun_drive = AliyunDriveAPI()
        upload_result = aliyun_drive.upload_file(exe_path, self.aliyun_file_id)
        share_info = aliyun_drive.create_share_link(upload_result['file_id'], random_no)
        logging.info(f"阿里云盘分享信息: {share_info}")
        aliyun_url = share_info['share_url']
        aliyun_pwd = share_info['share_pwd']
        logging.info(f"阿里云盘上传完成，分享链接: {aliyun_url}")

        # 初始化123云盘客户端
        logging.info("初始化123云盘客户端...")
        client123 = pan123openAPI(self.api_key_123, self.secret_key_123)
        client123.refresh_access_token(self.token_123)
        logging.info("123云盘客户端初始化完成")

        # 上传文件
        logging.info("开始上传文件到123云盘...")
        file_id = client123.file.upload(
            filename_or_io=zip_path,
            upload_name=zip_name,
            parentFileID=self.parent_file_id
        )

        if file_id == -1:
            logging.error("文件上传失败")
            raise Exception("文件上传失败")
        logging.info(f"文件上传成功，文件ID: {file_id}")

        # 创建分享链接
        logging.info("开始创建分享链接...")
        share_response = client123.file.share(
            shareName=zip_name,
            shareExpire=0,
            fileIDList=[file_id],
            sharePwd=random_no
        )

        if not share_response.success:
            logging.error(f"创建分享失败: {share_response.message}")
            raise Exception(f"创建分享失败: {share_response.message}")

        share_key = share_response.data['shareKey']
        url123 = "https://www.123pan.com/s/" + share_key
        logging.info(f"分享链接创建成功: {url123}")

        # 保存文件信息
        logging.info("开始保存文件信息...")
        response = save_file_info(str(self.number), zip_name, str(self.project_type), url123, random_no, aliyun_url,
                                  aliyun_pwd)
        self.download_url = response["data"]
        logging.info("文件信息保存完成")

    def publish_to_wordpress(self):
        """发布到WordPress"""
        logging.info("开始发布到WordPress...")
        try:
            # 获取站点数量
            site_count = int(os.getenv("WP_SITE_COUNT", "1"))
            logging.info(f"检测到 {site_count} 个WordPress站点")

            # 上传演示视频（转m3u8并上传COS）
            logging.info("开始转码并上传演示视频到COS...")
            # 构建ffmpeg路径
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            ffmpeg_path = os.path.join(base_dir, "lib", "ffmpeg", "bin", "ffmpeg.exe")
            # 转码
            m3u8_output_dir = os.path.join(self.desktop_path, f"mov_{self.number}_m3u8")
            m3u8_path = convert_mp4_to_m3u8(self.output_video, ffmpeg_path, m3u8_output_dir, self.number)
            if not m3u8_path:
                logging.error("m3u8转码失败")
                raise Exception("m3u8转码失败")
            # 上传m3u8和ts分片
            cos_util = CosUtil(
                secret_id=self.cos_secret_id,
                secret_key=self.cos_secret_key,
                region=self.cos_region,
                bucket=self.cos_bucket,
            )
            # 上传m3u8文件
            current_year = datetime.now().year
            cos_prefix = f"mov/{current_year}/{self.number}/"
            m3u8_filename = os.path.basename(m3u8_path)
            cos_util.upload_file(
                local_path=m3u8_path,
                cos_path=cos_prefix + m3u8_filename,
                content_type="application/vnd.apple.mpegurl"
            )
            # 上传ts分片
            ts_files = [os.path.join(m3u8_output_dir, f) for f in os.listdir(m3u8_output_dir) if f.endswith('.ts')]
            for ts_file in ts_files:
                ts_name = os.path.basename(ts_file)
                cos_util.upload_file(
                    local_path=ts_file,
                    cos_path=cos_prefix + ts_name,
                    content_type="video/mp2t"
                )
                logging.info(f"上传{ts_name}完成，进行下一个视频分片上传")
            # 删除本地m3u8和ts分片
            try:
                shutil.rmtree(m3u8_output_dir)
            except Exception as e:
                logging.warning(f"删除本地m3u8目录失败: {e}")
            # 设置m3u8_url
            self.m3u8_url = f"https://cos.adymw.cn/{cos_prefix}{m3u8_filename}"
            logging.info("演示视频m3u8上传完成")

            data = {
                "title": self.watermark_text,
                "content": "",
                "status": "publish",
                "excerpt": self.excerpt,
                "thumbnail_path": self.output_path,
                "content_path": self.desktop_path_poster + "/long_image.jpg",
                "custom_fields": [
                    {"key": "down_price", "value": self.price_float},
                    {"key": "down_price_type", "value": "0"},
                    {"key": "down_times", "value": "0"},
                    {"key": "erphp_down", "value": "1"},
                    {"key": "member_down", "value": "20"},
                    {"key": "down_url", "value": self.download_url},
                    {"key": "tabs_content_title", "value": "详细介绍"},
                    {"key": "sign_color", "value": "#ff9600"},
                    {"key": "title_color", "value": "#000000"},
                    {"key": "start_down", "value": "yes"},
                    {"key": "projectNo", "value": self.number},
                ]
            }

            # 遍历所有站点进行发布
            for site_index in range(site_count):
                data["content"] = ""  # 每次循环前清空content
                data["thumbnail_id"] = None  # 每次循环前清空thumbnail_id
                try:
                    logging.info(f"开始处理站点 {site_index}...")
                    publisher = WordPressPublisher(site_index)

                    logging.info(f"开始上传媒体文件到站点 {site_index}...")
                    self.upload_media_to_wordpress(publisher, data, site_index)
                    logging.info(f"站点 {site_index} 媒体文件上传完成")

                    logging.info(f"开始发布文章到站点 {site_index}...")
                    post_id = publisher.publish_post(**data)

                    if post_id:
                        logging.info(f"站点 {site_index} 文章发布成功！ID: {post_id}")
                        logging.info(f"文章链接: {publisher.wp_url}/?p={post_id}")
                    else:
                        logging.error(f"站点 {site_index} 文章发布失败")

                except Exception as e:
                    logging.error(f"站点 {site_index} 发布失败: {type(e).__name__}: {str(e)}")
                    continue

            # 上传海报（COS）
            # for file_path in self.poster_file_path_img_list:
            #     poster_url = self.upload_to_cos_temp(file_path)
            #     if poster_url:
            #         if len(self.goo_fish_img_list) < 9:
            #             self.goo_fish_img_list.append(poster_url)

            # 上传目录树（COS）
            # tree_img_url = self.upload_to_cos_temp(self.tree_img_path)
            # if tree_img_url:
            #     if len(self.goo_fish_img_list) < 9:
            #         self.goo_fish_img_list.append(tree_img_url)

        except Exception as e:
            logging.error(f"WordPress发布过程失败: {type(e).__name__}: {str(e)}")

    def upload_to_cos_temp(self, local_path):
        """上传文件到COS的temp目录并返回URL"""
        cos_util = CosUtil(
            secret_id=self.cos_secret_id,
            secret_key=self.cos_secret_key,
            region=self.cos_region,
            bucket=self.cos_bucket,
        )
        filename = os.path.basename(local_path)
        cos_path = f"temp/{filename}"
        # 简单类型判断
        ext = filename.split('.')[-1].lower()
        if ext in ["jpg", "jpeg"]:
            content_type = "image/jpeg"
        elif ext == "png":
            content_type = "image/png"
        elif ext == "gif":
            content_type = "image/gif"
        else:
            content_type = "application/octet-stream"
        cos_util.upload_file(
            local_path=local_path,
            cos_path=cos_path,
            content_type=content_type
        )
        return f"https://cos.adymw.cn/temp/{filename}"

    def upload_media_to_wordpress(self, publisher, data, site_index):
        """上传媒体文件到WordPress和COS"""
        # 上传长图（WordPress）
        media_info = publisher.upload_media(data["content_path"])
        if media_info:
            data[
                "content"] += f'<h3>项目视频</h3>[login][ckplayer]{self.m3u8_url}[/ckplayer][/login]<h3>项目详情</h3><img src="{media_info["url"]}" alt="{self.watermark_text}" style="width:100%; height:auto;">'

        # 上传特色图片（WordPress）
        thumb_info = publisher.upload_media(data["thumbnail_path"])
        if thumb_info:
            data["thumbnail_id"] = int(thumb_info["id"])
            if site_index == 0:  # 只收集第一次循环
                self.goo_fish_img_list.append(thumb_info["url"])

    def publish_to_xianyu(self):
        """发布到闲鱼"""
        logging.info("开始处理闲鱼发布...")
        if self.xian_yu_is != "1":
            logging.info("闲鱼发布未启用，跳过")
            return

        xian_yu_user_name_1 = "asd倾夏"
        xian_yu_user_name_2 = "xy769934718509"
        xian_yu_user_name_3 = "tb164231027"
        xian_yu_user_name_4 = "tb5779072422"

        xian_yu = XianYuAPI()
        logging.info("闲鱼API初始化完成")
        xian_yu_2 = XianYuAPI('1123258454754821', 'o3Jy0NDmGVBm6gyPYL2W2DfL2ZK7rsA2', 'https://open.goofish.pro')

        # 上传到第一个账号
        logging.info(f"开始上传到第一个账号: {xian_yu_user_name_1}")
        success1, result1 = self.upload_product_to_xianyu(
            xian_yu, xian_yu_user_name_1, ""
        )
        # success1, result1 = self.upload_product_to_xianyu(
        #     xian_yu, xian_yu_user_name_1, "FD_24HS"
        # )
        if success1:
            logging.info(f"第一个账号发布成功: {result1}")
        else:
            logging.error(f"第一个账号发布失败: {result1}")

        # 上传到第二个账号
        # logging.info(f"开始上传到第二个账号: {xian_yu_user_name_2}")
        # success2, result2 = self.upload_product_to_xianyu(
        #     xian_yu, xian_yu_user_name_2, ""
        # )
        # if success2:
        #     logging.info(f"第二个账号发布成功: {result2}")
        # else:
        #     logging.error(f"第二个账号发布失败: {result2}")

        # 上传到第三个账号
        logging.info(f"开始上传到第三个账号: {xian_yu_user_name_3}")
        success3, result3 = self.upload_product_to_xianyu(
            xian_yu, xian_yu_user_name_3, ""
        )
        if success3:
            logging.info(f"第三个账号发布成功: {result3}")
        else:
            logging.error(f"第三个账号发布失败: {result3}")

        # 上传到第四个账号
        logging.info(f"开始上传到第四个账号: {xian_yu_user_name_4}")
        success4, result4 = self.upload_product_to_xianyu(
            xian_yu_2, xian_yu_user_name_4, ""
        )
        if success4:
            logging.info(f"第四个账号发布成功: {result4}")
        else:
            logging.error(f"第四个账号发布失败: {result4}")

    def upload_product_to_xianyu(self, xian_yu, user_name, service_support):
        """上传商品到闲鱼"""
        payload = {
            "item_biz_type": 2,
            "sp_biz_type": 21,
            "channel_cat_id": "7ce4c988285c1c5e267e0a01017d9f44",
            "price": self.price_int,
            "original_price": 0,
            "express_fee": 0,
            "stock": 10,
            "outer_id": self.number,
            "stuff_status": 0,
            "flash_sale_type": 0,
            "publish_shop": [{
                "user_name": user_name,
                "province": 330000,
                "city": 330100,
                "district": 330106,
                "title": self.watermark_text,
                "content": f"演示视频主页签名查看丨电子商品售出不退不换[火][火][火]{self.excerpt}{self.structure}",
                "images": self.goo_fish_img_list,
                "white_images": "",
                "service_support": service_support,
            }]
        }

        create_resp = xian_yu.create_product(payload)
        if create_resp["code"] != 0:
            return False, f"创建失败: {create_resp.get('message', '未知错误')}"

        product_id = create_resp["data"]["product_id"]
        publish_resp = xian_yu.publish(product_id, user_name)

        if publish_resp["code"] != 0:
            return False, f"发布失败: {publish_resp.get('message', '未知错误')}"

        return True, product_id

    def convert_images_in_directory(self, directory_path, desktop_path_poster):
        """
        基础图片转换方法，处理横向图片
        :param directory_path: 图片目录路径
        :param desktop_path_poster: 海报输出目录
        :return: 处理后的文件路径列表
        """
        processed_files = []

        for filename in os.listdir(directory_path):
            file_path = os.path.join(directory_path, filename)

            if os.path.isfile(file_path):
                try:
                    with Image.open(file_path) as img:
                        file_extension = filename.split(".")[-1].lower()
                        if file_extension in ["png", "jpg", "jpeg", "bmp", "gif"]:
                            width, height = img.size

                            if width > height:
                                # 处理横向图片
                                file_name = psd_processor.replace_computer_convert(
                                    "assets/psd/电脑详情设计图1.psd", "4", file_path, desktop_path_poster, "海报"
                                )
                                processed_files.append(file_name)

                except Exception as e:
                    print(f"Error 处理图片--- {filename}: {e}")

        return processed_files

    def publish_to_video_platforms(self):
        """发布到视频平台（抖音和哔哩哔哩）- 只启动一次浏览器"""
        logging.info("开始处理视频平台发布...")

        try:
            # 检查视频文件是否存在
            if not hasattr(self, 'output_video') or not os.path.exists(self.output_video):
                logging.error("视频文件不存在，跳过视频平台发布")
                return

            # 准备视频信息
            video_title = self.watermark_text
            video_description = f"{self.excerpt}\n\n{self.structure}"

            # 默认标签
            tags = ["编程", "技术分享", "项目源码", "软件开发", "技术"]

            # 使用统一视频上传器（只启动一次浏览器）
            with UnifiedVideoUploader() as uploader:
                # 依次上传到所有平台
                results = uploader.upload_to_all(
                    video_path=self.output_video,
                    title=video_title,
                    description=video_description,
                    tags=tags
                )
                # 记录上传结果
                if results["douyin"]["success"]:
                    logging.info(f"抖音视频上传成功: {results['douyin']['message']}")
                else:
                    logging.error(f"抖音视频上传失败: {results['douyin']['message']}")

                if results["bilibili"]["success"]:
                    logging.info(f"哔哩哔哩视频上传成功: {results['bilibili']['message']}")
                else:
                    logging.error(f"哔哩哔哩视频上传失败: {results['bilibili']['message']}")

        except Exception as e:
            logging.error(f"视频平台发布过程失败: {type(e).__name__}: {str(e)}")
