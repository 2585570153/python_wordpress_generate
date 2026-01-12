from publisher.base_publisher import BasePublisher
from PIL import Image, ImageDraw, ImageFont
import os

from utils import psd_processor


class WXAppPublisher(BasePublisher):
    def __init__(self, price_int=None):
        super().__init__(project_type=4, parent_file_id=11434281, aliyun_file_id='683c7f1b3835a83a799f46c9acd8e7ec2fca1cf5', price_int=price_int)
        
    def apply_rounded_corners(self, image, radius):
        """
        为图片设置圆角
        :param image: PIL.Image 对象
        :param radius: 圆角半径
        :return: 添加圆角后的 PIL.Image 对象
        """
        # 创建与图片大小相同的透明掩码
        mask = Image.new("L", image.size, 0)
        draw = ImageDraw.Draw(mask)
        # 在掩码上绘制圆角矩形
        draw.rounded_rectangle((0, 0, image.width, image.height), radius=radius, fill=255)
        # 应用掩码到原图
        image.putalpha(mask)
        return image
        
    def generate_cover(self):
        """生成微信小程序项目封面"""
        base_image_path = "assets/img/wxapp.png"
        border_image_path = "assets/img/phone.png"  # 边框图片
        overlay_image_path = os.path.join(self.desktop_path_snap, "1.png")  # pc端宣传图片
        vertical_image_path = os.path.join(self.desktop_path_snap, "2.png")  # 手机端宣传图片
        self.output_path = os.path.join(self.desktop_path, "result_image.png")
        
        # 打开所有图片
        base_image = Image.open(base_image_path).convert("RGBA")
        overlay_image = Image.open(overlay_image_path).convert("RGBA")
        vertical_image = Image.open(vertical_image_path).convert("RGBA")
        border_image = Image.open(border_image_path).convert("RGBA")
        
        # 定义叠加图片的目标区域
        left = 423
        right = 977
        top = 174
        bottom = 473
        
        # 计算裁剪区域的宽度和高度
        target_width = int(right - left)
        target_height = int(bottom - top)
        
        # 调整叠加图片大小以匹配目标区域
        overlay_image = overlay_image.resize((target_width, target_height))
        
        # 将竖着的图片调整大小并放置到左侧
        vertical_image_width = 210  # 自定义宽度
        vertical_image_height = 420  # 自定义高度
        vertical_image = vertical_image.resize((vertical_image_width, vertical_image_height))
        vertical_image = self.apply_rounded_corners(vertical_image, radius=50)  # 设置圆角半径为 50
        
        # 定义竖着图片的位置（左侧）
        vertical_x = 150  # 左侧的 x 坐标
        vertical_y = 150  # 左侧的 y 坐标
        
        # 调整边框图片大小以完全匹配竖着图片的大小
        border_image = border_image.resize((vertical_image_width, vertical_image_height))
        
        # 将叠加图片覆盖到背景图片的指定位置
        combined_image = Image.new("RGBA", base_image.size)
        combined_image.paste(base_image, (0, 0))
        
        # 将竖着的图片放置到左侧
        combined_image.paste(vertical_image, (vertical_x, vertical_y), vertical_image)
        # 在竖着图片上叠加边框，确保位置对齐
        combined_image.paste(border_image, (vertical_x, vertical_y), border_image)
        
        combined_image.paste(overlay_image, (int(left), int(top)), overlay_image)
        
        # 添加水印
        draw = ImageDraw.Draw(combined_image)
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
        watermark_y = 625
        
        # 设置颜色为 #22AC38
        text_color = (34, 172, 56, 1)  # RGBA 格式
        draw.text((watermark_x, watermark_y), self.watermark_text, fill=text_color, font=font)
        
        # 保存结果图片
        combined_image = combined_image.convert("RGB")
        combined_image.save(self.output_path, format="PNG")
        print(f"图片处理完成，结果已保存为 {self.output_path}")
        
    def convert_images_in_directory(self, directory_path, desktop_path_poster):
        """
        处理微信小程序项目的图片转换，支持横向和竖向图片
        :param directory_path: 图片目录路径
        :param desktop_path_poster: 海报输出目录
        :return: 处理后的文件路径列表
        """
        processed_files = []
        vertical_images = []
        
        # 首先处理所有图片，分类为横向和竖向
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
                            else:
                                # 收集竖向图片
                                vertical_images.append(file_path)
                                
                                # 每两张竖向图片处理一次
                                if len(vertical_images) == 2:
                                    file_name = psd_processor.replace_two_layers(
                                        "assets/psd/手机详情设计图.psd", "1", "2", 
                                        vertical_images[0], vertical_images[1],
                                        desktop_path_poster, "海报"
                                    )
                                    processed_files.append(file_name)
                                    vertical_images.clear()
                                    
                except Exception as e:
                    print(f"Error 处理图片--- {filename}: {e}")
        
        # 如果还有未处理的竖向图片，给出警告
        if vertical_images:
            print("警告: 竖向图片总数不是偶数，存在未处理的图片:", vertical_images)
            
        return processed_files 