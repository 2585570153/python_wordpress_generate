from psd_tools import PSDImage
from PIL import Image, ImageDraw, ImageFont
import os
import uuid


def crop_to_rounded_rectangle(image, radius):
    """
    将图片裁剪为圆角矩形
    :param image: PIL.Image 对象
    :param radius: 圆角半径
    :return: 裁剪后的 PIL.Image 对象
    """
    # 确保图片为 RGBA 模式（支持透明度）
    image = image.convert("RGBA")

    # 创建一个全黑的掩码
    mask = Image.new("L", image.size, 0)
    draw = ImageDraw.Draw(mask)

    # 绘制圆角矩形在掩码上
    draw.rounded_rectangle((0, 0, image.width, image.height), radius=radius, fill=255)

    # 裁剪图片到圆角区域
    result = Image.new("RGBA", image.size, (255, 255, 255, 0))  # 创建透明背景
    result.paste(image, (0, 0), mask)  # 使用掩码进行裁剪

    # 返回裁剪结果
    return result


def replace_computer_convert(psd_file_path, layer_name, new_layer_content_path, output_directory, name):
    """
    替换指定图层的内容，并生成最终 JPG 文件。

    参数:
        psd_file_path (str): PSD 文件路径。
        layer_name (str): 要替换内容的图层名称。
        new_layer_content_path (str): 新图层内容路径。
        output_directory (str): 输出目录。
    """
    if not os.path.exists(psd_file_path):
        raise FileNotFoundError(f"PSD 文件不存在: {psd_file_path}")

    if not os.path.exists(new_layer_content_path):
        raise FileNotFoundError(f"新图层内容文件不存在: {new_layer_content_path}")

    if not os.path.exists(output_directory):
        os.makedirs(output_directory, exist_ok=True)

    # 加载 PSD 文件
    psd = PSDImage.open(psd_file_path)

    # 找到指定名称的图层
    target_layer = None
    for layer in psd:
        if layer.name == layer_name:
            target_layer = layer
            break

    if target_layer is None:
        raise ValueError(f"未找到名为 '{layer_name}' 的图层")

    # 获取该图层的大小
    target_layer_width = target_layer.width
    target_layer_height = target_layer.height

    # 加载新图层内容
    with Image.open(new_layer_content_path) as new_content:
        new_content = new_content.convert("RGBA")  # 确保格式为 RGBA
        if new_content.size != (target_layer_width, target_layer_height):
            new_content = new_content.resize((target_layer_width, target_layer_height))  # 调整大小

        # 创建合成图像，替换图层内容
        composite_image = psd.composite()
        composite_image.paste(new_content, (target_layer.left, target_layer.top), new_content)  # 使用图层位置

    # 使用 uuid 生成唯一的文件名
    unique_filename = f"{name}_{uuid.uuid4().hex[:4]}.jpg"
    composite_output_file = os.path.join(output_directory, unique_filename)

    # 保存最终合成图像
    composite_image.convert("RGB").save(composite_output_file, "JPEG")
    return composite_output_file


def replace_two_layers(psd_file_path, layer_name1, layer_name2, new_layer_content_path1, new_layer_content_path2,
                       output_directory, name):
    """
    替换两个指定图层的内容，并生成最终 JPG 文件。

    参数:
        psd_file_path (str): PSD 文件路径。
        layer_name1 (str): 要替换内容的第一个图层名称。
        layer_name2 (str): 要替换内容的第二个图层名称。
        new_layer_content_path1 (str): 新图层内容路径1。
        new_layer_content_path2 (str): 新图层内容路径2。
        output_directory (str): 输出目录。
    """
    if not os.path.exists(psd_file_path):
        raise FileNotFoundError(f"PSD 文件不存在: {psd_file_path}")

    if not os.path.exists(new_layer_content_path1):
        raise FileNotFoundError(f"新图层内容文件1不存在: {new_layer_content_path1}")

    if not os.path.exists(new_layer_content_path2):
        raise FileNotFoundError(f"新图层内容文件2不存在: {new_layer_content_path2}")

    if not os.path.exists(output_directory):
        os.makedirs(output_directory, exist_ok=True)

    # 加载 PSD 文件
    psd = PSDImage.open(psd_file_path)

    # 找到指定名称的两个图层
    target_layer1 = None
    target_layer2 = None

    for layer in psd:
        if layer.name == layer_name1:
            target_layer1 = layer
        if layer.name == layer_name2:
            target_layer2 = layer

    if target_layer1 is None:
        raise ValueError(f"未找到名为 '{layer_name1}' 的图层")

    if target_layer2 is None:
        raise ValueError(f"未找到名为 '{layer_name2}' 的图层")

    # 替换第一个图层的内容
    with Image.open(new_layer_content_path1) as new_content1:
        new_content1 = new_content1.convert("RGBA")
        if new_content1.size != (target_layer1.width, target_layer1.height):
            new_content1 = new_content1.resize((target_layer1.width, target_layer1.height))
            # 应用圆角效果
            content1 = crop_to_rounded_rectangle(new_content1, 50)

    # 替换第二个图层的内容
    with Image.open(new_layer_content_path2) as new_content2:
        new_content2 = new_content2.convert("RGBA")
        if new_content2.size != (target_layer2.width, target_layer2.height):
            new_content2 = new_content2.resize((target_layer2.width, target_layer2.height))
            content2 = crop_to_rounded_rectangle(new_content2, 50)

    # 创建合成图像，替换图层内容
    composite_image = psd.composite()

    # 替换第一个图层内容
    composite_image.paste(content1, (target_layer1.left, target_layer1.top), content1)

    # 替换第二个图层内容
    composite_image.paste(content2, (target_layer2.left, target_layer2.top), content2)

    # 使用 uuid 生成唯一的文件名
    unique_filename = f"{name}_{uuid.uuid4().hex[:4]}.jpg"
    composite_output_file = os.path.join(output_directory, unique_filename)

    # 保存最终合成图像
    composite_image.convert("RGB").save(composite_output_file, "JPEG")
    return composite_output_file
