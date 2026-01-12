import re
from xml.etree import ElementTree as ET
import os
import logging
from utils.desktop_util import get_desktop_path


def add_text_to_image(image_path, output_path, title_text, content_text, font_dir, max_characters_per_line):
    import os
    from PIL import Image, ImageDraw, ImageFont
    import uuid

    # 加载图片
    base_image = Image.open(image_path).convert("RGBA")
    draw = ImageDraw.Draw(base_image)

    # 字体路径
    title_font_path = os.path.join(font_dir, "AlimamaFangYuanTiVF-Thin-2.ttf")  # 替换为你的标题字体文件
    content_font_path = os.path.join(font_dir, "AlimamaFangYuanTiVF-Thin-2.ttf")  # 替换为你的内容字体文件

    # 加载字体
    try:
        title_font = ImageFont.truetype(title_font_path, size=60)  # 标题字体大小
    except OSError:
        logging.info(f"无法加载标题字体文件：{title_font_path}")
        title_font = ImageFont.load_default()

    try:
        content_font = ImageFont.truetype(content_font_path, size=40)  # 内容字体大小
    except OSError:
        logging.info(f"无法加载内容字体文件：{content_font_path}")
        content_font = ImageFont.load_default()

    # 标题文本边界
    title_bbox = draw.textbbox((0, 0), title_text, font=title_font)
    title_width, title_height = title_bbox[2] - title_bbox[0], title_bbox[3] - title_bbox[1]

    # 标题位置
    title_x = (base_image.width - title_width) // 2
    title_y = 100  # 距顶部像素

    # 设置标题颜色
    title_color = (255, 255, 255, 255)

    # 处理内容文本
    content_y = title_y + title_height + 100  # 标题和内容间距
    content_color = (0, 0, 0, 255)  # 内容文本颜色
    content_x = 100  # 左侧起始位置
    max_width = base_image.width - 200  # 最大宽度（左右各留100px边距）

    # 按段落换行处理内容
    paragraphs = content_text.split('\n')
    lines = []
    
    # 处理每个段落
    for paragraph in paragraphs:
        if not paragraph.strip():  # 跳过空行
            lines.append("")  # 添加空行
            continue
            
        words = paragraph
        current_line = ""
        
        # 逐字处理，实现自动换行
        for char in words:
            test_line = current_line + char
            bbox = draw.textbbox((content_x, content_y), test_line, font=content_font)
            line_width = bbox[2] - bbox[0]
            
            if line_width <= max_width:
                current_line = test_line
            else:
                if current_line:
                    lines.append(current_line)
                current_line = char
        
        if current_line:
            lines.append(current_line)

    # 计算所需的总高度
    line_height = content_font.size + 10  # 行高从20减小到10
    total_content_height = len(lines) * line_height
    required_height = content_y + total_content_height + 100  # 额外添加100像素的底部边距

    # 如果所需高度大于原图高度，创建新的更高图片
    if required_height > base_image.height:
        # 创建新的更高图片，保持原始宽度，背景色设置为 #f4f4f4
        new_image = Image.new("RGBA", (base_image.width, required_height), (244, 244, 244, 255))
        
        # 复制原始图片的标题部分（从顶部到content_y位置）
        title_section = base_image.crop((0, 0, base_image.width, content_y))
        new_image.paste(title_section, (0, 0))
        
        # 创建新的draw对象
        draw = ImageDraw.Draw(new_image)
        base_image = new_image

    # 绘制标题
    draw.text((title_x, title_y), title_text, fill=title_color, font=title_font)

    # 绘制每一行内容
    for line in lines:
        if line.strip():  # 只绘制非空行
            draw.text((content_x, content_y), line, fill=content_color, font=content_font)
        content_y += line_height

    # 使用 uuid 生成唯一的文件名
    unique_filename = f"{title_text}_{uuid.uuid4().hex[:4]}.jpg"
    composite_output_file = os.path.join(output_path, unique_filename)

    # 保存结果图片
    base_image.convert("RGB").save(composite_output_file, "JPEG")

    # 返回保存的图片路径
    return composite_output_file

def parse_readme_md(md_path, section_name):
    """
    解析 README.md 文件，提取指定部分的内容
    :param md_path: Markdown 文件路径
    :param section_name: 要提取的部分名称
    :return: 提取的内容
    """
    try:
        with open(md_path, 'r', encoding='utf-8') as md_file:
            content = md_file.read()
            
            # 定义标题映射
            title_mapping = {
                "金额": r"##\s*金额\s*\n(.*?)(?=\n##|\Z)",
                "闲鱼": r"##\s*闲鱼\s*\n(.*?)(?=\n##|\Z)",
                "项目介绍": r"##\s*项目介绍\s*\n(.*?)(?=\n##|\Z)",
                "项目设计架构": r"##\s*项目设计架构\s*\n(.*?)(?=\n##|\Z)",
                "部署地址": r"##\s*部署地址\s*\n(.*?)(?=\n##|\Z)",
                "关于售后": r"##\s*关于售后\s*\n(.*?)(?=\n##|\Z)"
            }
            
            if section_name in title_mapping:
                pattern = title_mapping[section_name]
                match = re.search(pattern, content, re.DOTALL)
                if match:
                    return match.group(1).strip()
            
            return "未找到 " + section_name + " 内容"
    except Exception as e:
        logging.info(f"解析 Markdown 文件时出错: {str(e)}")
        return "解析文件出错"

def parse_readme_xml(xml_path, xml_name):
    """
    解析 README.xml 或 README.md 文件
    :param xml_path: 文件路径
    :param xml_name: 要提取的部分名称
    :return: 提取的内容
    """

    try:
        with open(xml_path, 'r', encoding='utf-8') as xml_file:
            tree = ET.parse(xml_file)
            root = tree.getroot()
            design_arch = root.find(xml_name)
            if design_arch is not None:
                return design_arch.text.strip()
            return "未找到 " + xml_name + " 内容"
    except Exception as e:
        logging.info(f"解析 XML 文件时出错: {str(e)}")
        return "解析文件出错"

def test_parse_readme_md():
    """
    测试 parse_readme_md 函数和 add_text_to_image 的组合功能
    """
    # 使用实际的项目路径
    name = "基于SpringBoot和Vue的中医养生系统"
    desktop_path = get_desktop_path(name)
    readme_path = os.path.join(desktop_path, "readme.md")
    desktop_path_poster = os.path.join(desktop_path, "poster")

    # 获取当前文件所在目录
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # 构建资源文件的完整路径
    img_path = os.path.join(current_dir, "..", "assets", "img", "txt.png")
    font_dir = os.path.join(current_dir, "..", "assets", "font")

    # 确保目录存在
    if not os.path.exists(desktop_path_poster):
        os.makedirs(desktop_path_poster)

    # 确保文件存在
    if not os.path.exists(readme_path):
        logging.info(f"错误：找不到文件 {readme_path}")
        return

    # 检查资源文件是否存在
    if not os.path.exists(img_path):
        logging.info(f"错误：找不到背景图片 {img_path}")
        return
    if not os.path.exists(font_dir):
        logging.info(f"错误：找不到字体目录 {font_dir}")
        return

    # 测试各个部分的内容提取并生成图片
    sections = ["项目介绍", "金额", "闲鱼", "项目设计架构", "部署地址", "关于售后"]
    for section in sections:
        content = parse_readme_md(readme_path, section)
        logging.info(f"\n测试 {section} 部分:")
        logging.info(f"提取内容: {content}")
        
        # 生成对应的图片
        try:
            output_path = add_text_to_image(
                img_path,
                desktop_path_poster,
                section,
                content,
                font_dir,
                200
            )
            logging.info(f"图片已生成: {output_path}")
        except Exception as e:
            logging.info(f"生成图片时出错: {str(e)}")

if __name__ == "__main__":
    test_parse_readme_md()

