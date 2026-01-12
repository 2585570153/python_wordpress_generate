import os
from datetime import datetime
import logging
from publisher.java_publisher import JavaPublisher
from publisher.nodejs_publisher import NodeJSPublisher
from publisher.php_publisher import PHPPublisher
from publisher.wxapp_publisher import WXAppPublisher
from utils.aliyundrive import AliyunDriveAPI, get_code_url, get_access_token
from utils.desktop_util import get_desktop_path
from utils.pan123 import pan123openAPI
from dotenv import load_dotenv, set_key

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)


def validate_tokens():
    """
    验证123云盘和阿里云盘的token是否有效 
    :return: (bool, str) - (是否有效, 错误信息)
    """
    load_dotenv()
    
    # 验证123云盘token
    try:
        api_key = os.getenv("PAN123_API_KEY")
        secret_key = os.getenv("PAN123_SECRET_KEY")
        token_123 = os.getenv("TOKEN_123")
        
        if not all([api_key, secret_key, token_123]):
            return False, "123云盘配置信息不完整，请检查.env文件中的PAN123_API_KEY、PAN123_SECRET_KEY和TOKEN_123"
            
        client123 = pan123openAPI(api_key, secret_key)
        client123.refresh_access_token(token_123)
        # 尝试获取用户信息来验证token
        user_info = client123.user.info()
        print("用户信息:", user_info.data)
        if user_info.data is None:
            client = pan123openAPI(api_key, secret_key)
            # 自动刷新token
            refresh_token(client)
            return False, f"123云盘token已失效 已经重新刷新token"
            
    except Exception as e:
        return False, f"123云盘token验证失败: {str(e)}"

    try:
        aliyun_token = os.getenv("ALIYUN_TOKEN")
        if not aliyun_token:
            return False, "阿里云盘配置信息不完整，请检查.env文件中的ALIYUN_TOKEN"

        # 如果 token 是 "9999"（标记为失效），尝试刷新
        if aliyun_token == "9999":
            try:
                # 重新加载环境变量，确保获取最新的ALIYUN_CODE
                load_dotenv(override=True)
                get_access_token()  # 尝试刷新 token
                # 重新加载环境变量以获取新的token
                load_dotenv(override=True)
                # 重新验证token
                aliyun_drive = AliyunDriveAPI()
                drive_info = aliyun_drive.getDriveInfo()
                print("用户信息:", drive_info)
                # 检查token是否有效
                if not drive_info or (isinstance(drive_info, dict) and drive_info.get('code') == 'AccessTokenExpired'):
                    # 如果还是无效，需要重新获取code
                    code_url = get_code_url()
                    print(f"\n请访问以下URL获取授权code: {code_url}")
                    code = input("请输入获取到的code: ").strip()
                    if code:
                        env_path = os.path.join(os.path.dirname(__file__), '.env')
                        set_key(env_path, "ALIYUN_CODE", code)
                        print("✅ 已更新.env文件中的ALIYUN_CODE")
                        get_access_token()
                        load_dotenv(override=True)
                        # 再次验证
                        aliyun_drive = AliyunDriveAPI()
                        drive_info = aliyun_drive.getDriveInfo()
                        print("用户信息:", drive_info)
                        if not drive_info or (isinstance(drive_info, dict) and drive_info.get('code') == 'AccessTokenExpired'):
                            return False, "获取access_token后验证失败，请检查配置"
                    else:
                        return False, "未输入code，无法刷新token"
                # token刷新成功，继续执行
                return True, "token验证通过"
            except Exception as e:
                print(f"token刷新失败: {e}，正在获取新的授权 URL...")
                code_url = get_code_url()  # 获取新的授权 URL
                print(f"\n请访问以下URL获取授权code: {code_url}")
                code = input("请输入获取到的code: ").strip()
                if code:
                    env_path = os.path.join(os.path.dirname(__file__), '.env')
                    set_key(env_path, "ALIYUN_CODE", code)
                    print("✅ 已更新.env文件中的ALIYUN_CODE")
                    try:
                        get_access_token()
                        load_dotenv(override=True)
                        # 验证新token
                        aliyun_drive = AliyunDriveAPI()
                        drive_info = aliyun_drive.getDriveInfo()
                        print("用户信息:", drive_info)
                        if not drive_info or (isinstance(drive_info, dict) and drive_info.get('code') == 'AccessTokenExpired'):
                            return False, "获取access_token后验证失败，请检查配置"
                        return True, "token验证通过"
                    except Exception as e2:
                        return False, f"获取access_token失败: {str(e2)}"
                return False, f"token刷新失败，已尝试获取新的授权 URL: {str(e)}"


        # 初始化阿里云盘 API
        aliyun_drive = AliyunDriveAPI()
        drive_info = aliyun_drive.getDriveInfo()
        print("用户信息:", drive_info)

        # 检查 token 是否有效
        if not drive_info or (isinstance(drive_info, dict) and drive_info.get('code') == 'AccessTokenExpired'):
            # 标记 token 失效，并引导用户重新授权
            env_path = os.path.join(os.path.dirname(__file__), '.env')  # 当前目录下的.env文件
            set_key(env_path, "ALIYUN_TOKEN", "9999")  # 设置失效标记
            code_url = get_code_url()  # 获取新的授权 URL
            print(f"\n请访问以下URL获取授权code: {code_url}")
            # 控制台输入code
            code = input("请输入获取到的code: ").strip()
            if code:
                # 将code写入.env文件
                set_key(env_path, "ALIYUN_CODE", code)
                print("✅ 已更新.env文件中的ALIYUN_CODE")
                try:
                    # 执行get_access_token()获取新的token
                    get_access_token()
                    # 重新加载环境变量
                    load_dotenv(override=True)
                    # 重新验证token
                    aliyun_drive = AliyunDriveAPI()
                    drive_info = aliyun_drive.getDriveInfo()
                    print("用户信息:", drive_info)
                    if not drive_info or (isinstance(drive_info, dict) and drive_info.get('code') == 'AccessTokenExpired'):
                        return False, "获取access_token后验证失败，请检查配置"
                    # token刷新成功，继续执行
                    return True, "token验证通过"
                except Exception as e:
                    return False, f"获取access_token失败: {str(e)}"
            return False, "阿里云盘token已失效，已尝试重新授权"

        return True, "token验证通过"

    except Exception as e:
        return False, f"阿里云盘token验证失败: {str(e)}"


def generate_project_number():
    """
    生成编号，格式为：年月日时分秒 (YYMMDDHHMMSS)
    :return: 编号字符串
    """
    # 获取当前时间
    now = datetime.now()
    # 格式化时间戳：年月日时分秒
    number = now.strftime("%y%m%d%H%M%S")
    logging.info(f"生成项目编号: {number}")
    return number


def get_project_type(name):
    """
    根据项目名称判断项目类型
    :param name: 项目名称
    :return: (project_type, publisher_class)
    """
    logging.info(f"开始判断项目类型: {name}")
    if name.startswith("[J"):
        logging.info("项目类型: Java")
        return 1, JavaPublisher
    elif name.startswith("[N"):
        logging.info("项目类型: Node.js")
        return 2, NodeJSPublisher
    elif name.startswith("[W"):
        logging.info("项目类型: 微信小程序")
        return 4, WXAppPublisher
    elif name.startswith("[P"):
        logging.info("项目类型: PHP")
        return 5, PHPPublisher
    else:
        logging.error(f"未知的项目类型: {name}")
        raise ValueError(f"未知的项目类型: {name}")


def format_project_name(project_type, title):
    """
    格式化项目名称，添加编号
    :param project_type: 项目类型 (J/N/W/P)
    :param title: 项目标题
    :return: 格式化后的项目名称
    """
    logging.info(f"开始格式化项目名称 - 类型: {project_type}, 标题: {title}")
    number = generate_project_number()
    formatted_name = f"[{project_type}{number}]{title}"
    logging.info(f"格式化后的项目名称: {formatted_name}")
    return formatted_name, project_type + number


def rename_project_folder(old_name, new_name):
    """
    重命名项目文件夹
    :param old_name: 原文件夹名称
    :param new_name: 新文件夹名称
    """
    logging.info(f"开始重命名项目文件夹: {old_name} -> {new_name}")
    try:
        old_path = get_desktop_path(old_name)
        new_path = get_desktop_path(new_name)
        if os.path.exists(old_path):
            os.rename(old_path, new_path)
            logging.info(f"文件夹重命名成功: {old_name} -> {new_name}")
        else:
            logging.warning(f"文件夹不存在: {old_path}")
    except Exception as e:
        logging.error(f"文件夹重命名失败: {str(e)}")
        raise


def get_folder_size(folder_path):
    """
    递归获取文件夹大小
    :param folder_path: 文件夹路径
    :return: 文件夹大小（字节）
    """
    total_size = 0
    for dirpath, dirnames, filenames in os.walk(folder_path):
        for f in filenames:
            fp = os.path.join(dirpath, f)
            if os.path.isfile(fp):
                total_size += os.path.getsize(fp)
    return total_size


def check_folder_size(title):
    """
    检查项目文件夹大小是否超过限制
    :param title: 项目标题
    :return: (bool, str) - (是否通过检查, 错误信息)
    """
    folder_path = get_desktop_path(title)
    if not os.path.exists(folder_path):
        return False, f"项目文件夹不存在: {folder_path}"
    size_bytes = get_folder_size(folder_path)
    size_mb = size_bytes / (1024 * 1024)  # 转换为MB
    if size_mb > 300:
        return False, f"项目文件夹大小({size_mb:.2f}MB)超过300MB限制"
    return True, f"项目文件夹大小检查通过: {size_mb:.2f}MB"


def main():
    logging.info("开始执行主程序")
    
    # 验证token
    is_valid, error_msg = validate_tokens()
    if not is_valid:
        logging.error(error_msg)
        return
        
    # 项目类型和标题
    project_type = input("请输入项目类型 (J: Java, N: Node.js, W: 微信小程序, P: PHP): ").strip().upper()
    price_int = None
    while True:
        try:
            price_input = input("请输入项目金额（单位：分）: ")
            price_int = int(price_input)
            if price_int <= 0:
                print("金额必须大于0，请重新输入")
                continue
            break
        except ValueError:
            print("请输入有效的数字")

    titles_input = input("请输入项目标题(支持多个，用英文逗号分隔): ").strip()
    titles = [t.strip() for t in titles_input.split(',') if t.strip()]

    for title in titles:
        # 检查文件夹大小
        is_valid, error_msg = check_folder_size(title)
        if not is_valid:
            logging.error(error_msg)
            continue  # 跳过该标题，处理下一个

        try:
            # 生成带编号的项目名称
            name, number = format_project_name(project_type, title)
            logging.info(f"生成项目名称: {name}")
            logging.info(f"生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

            # 重命名项目文件夹
            rename_project_folder(title, name)

            # 获取项目类型和对应的发布器类
            _, publisher_class = get_project_type(name)

            # 创建发布器实例，传递金额参数
            logging.info("创建发布器实例")
            publisher = publisher_class(price_int=price_int)

            # 处理项目
            logging.info("开始处理项目")
            publisher.process_project(name, number)

            logging.info("=====项目处理完成=====")

        except Exception as e:
            logging.error(f"处理失败: {str(e)}")
            continue  # 处理下一个标题

def refresh_token(client):
    """测试刷新access_token功能，并自动更新.env文件中的TOKEN_123"""
    print("\n=== 测试刷新access_token ===")
    token_response = client.refresh_access_token()

    if token_response.success:
        print("✅ 访问令牌已成功刷新")
        print("响应数据:", token_response.data)

        # 获取新的access_token
        new_token = token_response.data['accessToken']

        # 更新.env文件中的TOKEN_123
        env_path = os.path.join(os.path.dirname(__file__), '.env')
        set_key(env_path, "TOKEN_123", new_token)
        print(f"✅ 已更新.env文件中的TOKEN_123")

        return True
    else:
        print("❌ 刷新访问令牌失败")
        print(f"错误信息: {token_response.message}")
        print("错误详情:", token_response.data)
        return False

if __name__ == "__main__":
    main()
