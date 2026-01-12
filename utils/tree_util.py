import os
from PIL import Image, ImageDraw, ImageFont
import logging

from utils import psd_processor


def print_tree(base_path, ignore=None, prefix="", is_root=True, output_list=None):
    """
    打印目录树，并将结果存储到列表中

    :param base_path: 根目录路径
    :param ignore: 忽略的目录或文件名列表
    :param prefix: 前缀，用于格式化树形结构
    :param is_root: 是否为根目录，决定是否打印根目录名称
    :param output_list: 用于存储树结构的列表
    """
    if ignore is None:
        ignore = []
    if output_list is None:
        output_list = []

    # 如果是根目录，添加根目录名
    if is_root:
        root_name = os.path.basename(base_path)
        output_list.append(root_name)

    # 获取目录内容
    entries = sorted(os.listdir(base_path))
    entries = [entry for entry in entries if entry not in ignore]

    for i, entry in enumerate(entries):
        entry_path = os.path.join(base_path, entry)

        # 判断文件夹或文件的连接符
        connector = "└─ " if i == len(entries) - 1 else "├─ "

        # 添加文件或文件夹的名称到输出列表
        output_list.append(prefix + connector + entry)

        # 如果是文件夹，递归调用函数来处理子目录
        if os.path.isdir(entry_path):
            new_prefix = prefix + ("    " if i == len(entries) - 1 else "│   ")
            print_tree(entry_path, ignore, new_prefix, is_root=False, output_list=output_list)

    return output_list


def save_tree_to_txt_and_generate_image(base_path, output_file, ignore=None, font_path=None):
    """
    将目录树保存到文本文件，并生成对应的目录树图片，完成后删除文本文件。

    :param base_path: 根目录路径
    :param output_file: 输出的文件夹路径
    :param ignore: 忽略的目录或文件名列表
    :param font_path: 字体文件路径
    """
    # 保存目录树到文本文件
    tree_lines = print_tree(base_path, ignore)
    tree_txt_path = os.path.join(output_file, "tree.txt")

    with open(tree_txt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(tree_lines))

    # 调用生成图片的函数
    txt_to_image_path = txt_to_image(
        txt_file=tree_txt_path,
        output_image=output_file,
        font_path=font_path,
        font_size=20,
        image_size=(750, 550),
        bg_color=(255, 255, 255),
        text_color=(0, 0, 0)
    )

    # 删除生成的 tree.txt 文件
    if os.path.exists(tree_txt_path):
        os.remove(tree_txt_path)
    else:
        logging.info(f"文件不存在，无法删除: {tree_txt_path}")

    return txt_to_image_path

def txt_to_image(txt_file, output_image, font_path, image_size, font_size=20, bg_color=(255, 255, 255),
                 text_color=(0, 0, 0)):
    """
    将文本文件内容保存为图片，支持中文字符和符号，文本左对齐并设置上下左右边距。

    :param txt_file: 输入的文本文件路径
    :param output_image: 输出的图片文件路径
    :param font_path: 字体文件名（需位于 ./font/ 目录）
    :param font_size: 字体大小
    :param image_size: 图片大小 (宽, 高)
    :param bg_color: 图片背景颜色 (R, G, B)
    :param text_color: 文本颜色 (R, G, B)
    """

    # 读取文本文件内容
    with open(txt_file, "r", encoding="utf-8") as file:
        text = file.read()

    # 创建图像
    image = Image.new("RGB", image_size, bg_color)
    draw = ImageDraw.Draw(image)

    # 加载字体
    try:
        font = ImageFont.truetype(font_path, font_size)
    except Exception as e:
        raise ValueError(f"字体加载失败，请检查字体路径是否正确: {font_path}") from e

    # 设置边距
    left_margin = 50
    top_margin = 5
    right_margin = 50
    bottom_margin = 50

    # 图片实际可用区域
    available_width = image_size[0] - left_margin - right_margin
    available_height = image_size[1] - top_margin - bottom_margin

    # 将文本逐行写入图片
    lines = text.split("\n")
    line_heights = []

    for line in lines:
        # 使用 textbbox() 计算每行文本的边界框
        bbox = draw.textbbox((0, 0), line, font=font)
        line_height = bbox[3] - bbox[1]  # 每行的高度
        line_heights.append(line_height)

    # 计算文本总高度
    total_text_height = sum(line_heights) + 5 * (len(lines) - 1)  # 5是行间距

    # 如果总高度大于可用高度，提前返回提示
    if total_text_height > available_height:
        logging.info("文本内容高度超出图片范围，部分内容未绘制。")
        return

    # 计算文本起始的垂直位置，确保文本在可用区域内垂直居中
    y = top_margin + (available_height - total_text_height) // 2

    for i, line in enumerate(lines):
        # 使用 textbbox() 计算每行文本的边界框
        bbox = draw.textbbox((0, 0), line, font=font)
        text_width = bbox[2] - bbox[0]  # 获取每行文本的宽度

        # 设置左对齐，x从左边距开始
        x = left_margin  # 直接从左边距开始，不需要计算居中

        # 绘制文本
        draw.text((x, y), line, fill=text_color, font=font)
        y += line_heights[i] + 7  # 每行间距

    # 保存图片
    tree_image = os.path.join(output_image, "tree.png")
    image.save(tree_image)
    composite_output_file = psd_processor.replace_computer_convert("assets/psd/电脑详情设计图2.psd", "4", tree_image, output_image, "目录树")

    # 删除生成的 tree.png 文件
    if os.path.exists(tree_image):
        os.remove(tree_image)
    else:
        logging.info(f"文件不存在，无法删除: {tree_image}")

    return composite_output_file