import os
import zipfile
import subprocess
from utils.desktop_util import get_desktop_path


def create_7zip_sfx(zip_path, output_name):
    """
    使用7-Zip SFX模块创建自解压exe文件

    参数:
        zip_path (str): ZIP文件的路径
        output_name (str): 输出的EXE文件名（不含扩展名）

    返回:
        str|None: 成功返回EXE文件完整路径，失败返回None
    """
    try:
        # 检查7-Zip是否安装
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        seven_zip_path = os.path.join(base_dir, "lib", "7-Zip", "7z.exe")
        # seven_zip_path = r"C:\Program Files\7-Zip\7z.exe"
        if not os.path.exists(seven_zip_path):
            print("Error: 7-Zip not found. Please install 7-Zip first.")
            return None

        # 创建自解压exe
        exe_path = os.path.join(os.path.dirname(zip_path), f"{output_name}.exe")
        
        # 使用7z命令创建自解压文件
        subprocess.run([
            seven_zip_path,
            "a",
            exe_path,
            zip_path,
            "-t7z",
            "-mx=9",
            "-sfx"
        ], check=True)

        return exe_path if os.path.exists(exe_path) else None

    except Exception as e:
        print(f"Error creating 7-Zip SFX: {str(e)}")
        return None


def create_winrar_sfx(zip_path, output_name):
    """
    使用WinRAR创建自解压exe文件

    参数:
        zip_path (str): ZIP文件的路径
        output_name (str): 输出的EXE文件名（不含扩展名）

    返回:
        str|None: 成功返回EXE文件完整路径，失败返回None
    """
    try:
        # 检查WinRAR是否安装
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        winrar_path = os.path.join(base_dir, "lib", "WinRAR", "WinRAR.exe")
        # winrar_path = r"C:\Program Files\WinRAR\WinRAR.exe"
        if not os.path.exists(winrar_path):
            print("Error: WinRAR not found. Please install WinRAR first.")
            return None

        # 创建自解压exe
        exe_path = os.path.join(os.path.dirname(zip_path), f"{output_name}.exe")
        
        # 使用WinRAR创建自解压文件
        subprocess.run([
            winrar_path,
            "a",
            "-sfx",
            "-r",
            "-ep1",
            "-m5",  # 使用最大压缩率
            "-y",   # 自动确认所有操作
            exe_path,
            zip_path
        ], check=True)

        return exe_path if os.path.exists(exe_path) else None

    except Exception as e:
        print(f"Error creating WinRAR SFX: {str(e)}")
        return None


def zip_folder_to_desktop(folder_name, create_exe=False, exe_type="winrar"):
    """
    将指定名称的文件夹压缩为ZIP包并保存到桌面，可选择创建自解压EXE

    参数:
        folder_name (str): 要压缩的文件夹名称（需位于桌面）
        create_exe (bool): 是否创建自解压EXE文件
        exe_type (str): 创建exe的方式，可选值：'7zip', 'winrar'

    返回:
        tuple: (zip_path, exe_path) 成功返回文件完整路径，失败返回None
    """
    try:
        # 获取桌面路径
        desktop_path = get_desktop_path()
        folder_path = os.path.join(desktop_path, folder_name)
        zip_path = os.path.join(desktop_path, f"{folder_name}.zip")

        # 检查文件夹是否存在
        if not os.path.exists(folder_path):
            print(f"Error: Folder '{folder_name}' not found on desktop")
            return None, None

        # 创建ZIP文件
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
            for root, dirs, files in os.walk(folder_path):
                for file in files:
                    file_path = os.path.join(root, file)
                    # 在ZIP中保持相对路径结构
                    relative_path = os.path.relpath(file_path, folder_path)
                    zipf.write(file_path, relative_path)

        # 验证ZIP文件是否创建成功
        if not os.path.exists(zip_path):
            return None, None

        # 如果需要创建自解压EXE
        exe_path = None
        if create_exe:
            if exe_type == "7zip":
                exe_path = create_7zip_sfx(zip_path, folder_name)
            elif exe_type == "winrar":
                exe_path = create_winrar_sfx(zip_path, folder_name)

        return zip_path, exe_path

    except Exception as e:
        print(f"Error during compression: {str(e)}")
        return None, None


# 使用示例
if __name__ == "__main__":
    project_name = "[J250629001322]基于SpringBoot和Vue的人力资源管理系统"
    # 使用winrar创建自解压exe
    zip_path, exe_path = zip_folder_to_desktop(project_name, create_exe=True, exe_type="winrar")

    if zip_path:
        print(f"Successfully created zip at: {zip_path}")
    else:
        print("Failed to create zip file")

    if exe_path:
        print(f"Successfully created self-extracting exe at: {exe_path}")
    else:
        print("Failed to create self-extracting exe")