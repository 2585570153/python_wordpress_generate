from PIL import Image
import os


def create_long_image(folder_path, output_path):
    # 获取文件夹中的所有图片文件路径
    images = [os.path.join(folder_path, f) for f in os.listdir(folder_path) if
              f.lower().endswith(('png', 'jpg', 'jpeg'))]

    # 按文件的修改时间排序
    images.sort(key=lambda x: os.path.getmtime(x))

    # 打开所有图片并计算总高度和最大宽度
    image_objects = [Image.open(img) for img in images]
    widths, heights = zip(*(img.size for img in image_objects))
    total_height = sum(heights)
    max_width = max(widths)

    # 创建一张空白图片用于拼接
    long_image = Image.new('RGB', (max_width, total_height), (255, 255, 255))

    # 将所有图片依次粘贴到长图中
    y_offset = 0
    for img in image_objects:
        long_image.paste(img, (0, y_offset))
        y_offset += img.size[1]

    # 保存长图
    long_image.save(output_path)



