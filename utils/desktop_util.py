import os
from dotenv import load_dotenv

def get_desktop_path(sub_path=None):
    """
    获取桌面路径，支持自定义盘符（通过.env中的DESKTOP_DRIVE设置，如E:、C:等），默认C盘。
    :param sub_path: 桌面下的子路径（如项目名）
    :return: 完整桌面路径
    """
    load_dotenv()
    drive = os.getenv("DESKTOP_DRIVE", "C:")
    # 确保盘符有反斜杠（Windows路径要求）
    if not drive.endswith(os.sep) and not drive.endswith("\\"):
        drive = drive + os.sep
    # 兼容Windows路径
    base = os.path.join(drive, "Users", os.getlogin(), "Desktop")
    # 规范化路径，确保路径格式正确
    base = os.path.normpath(base)
    # base = "E:/Desktop/"
    if sub_path:
        result = os.path.join(base, sub_path)
        return os.path.normpath(result)
    return base
