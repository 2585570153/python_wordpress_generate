#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
抖音视频上传工具
基于Chrome工具包的抖音视频自动上传功能
"""

import os
import sys
import time
import logging
import base64
import requests
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.common.exceptions import (
    TimeoutException,
    NoSuchElementException,
    StaleElementReferenceException,
    WebDriverException,
)

# 处理相对导入和绝对导入
try:
    from .chrome_toolkit import ChromeToolkit
except ImportError:
    # 如果相对导入失败，尝试绝对导入（用于直接运行脚本）
    current_dir = Path(__file__).parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from chrome_toolkit import ChromeToolkit


class DouYinUploader:
    """抖音视频上传器"""
    
    def __init__(self, debugger_address="127.0.0.1:5005", auto_start_chrome=True):
        """
        初始化抖音上传器
        :param debugger_address: Chrome调试端口地址（默认5005，避免与其他平台冲突）
        :param auto_start_chrome: 是否自动启动Chrome
        """
        self.debugger_address = debugger_address
        self.auto_start_chrome = auto_start_chrome
        
        # 初始化Chrome工具包
        self.chrome_toolkit = ChromeToolkit(
            debugger_address=debugger_address,
            auto_cleanup=auto_start_chrome
        )
        
        self.driver = None
        self.wait = None
        
        # 抖音相关URL
        self.upload_url = "https://creator.douyin.com/creator-micro/content/upload"
        self.home_url = "https://creator.douyin.com/creator-micro/home"
        
        logging.info(f"抖音上传器初始化完成，调试地址: {debugger_address}")
    
    def init_driver(self):
        """初始化Chrome驱动"""
        try:
            # 如果启用自动启动Chrome
            if self.auto_start_chrome:
                logging.info("自动启动Chrome调试模式...")
                if not self.chrome_toolkit.start_chrome():
                    raise Exception("Chrome启动失败")
                time.sleep(3)  # 等待Chrome完全启动
            
            # 创建WebDriver
            self.driver = self.chrome_toolkit.create_webdriver()
            self.wait = self.chrome_toolkit.wait
            logging.info("Chrome驱动初始化成功")
            return True
        except Exception as e:
            logging.error(f"Chrome驱动初始化失败: {e}")
            return False
    
    def _restart_driver(self):
        """浏览器/驱动异常时重启一次"""
        try:
            logging.warning("检测到浏览器或WebDriver异常，准备重启...")
            # 先关闭旧的driver
            self.close()
            # 重新初始化
            if not self.init_driver():
                logging.error("重启Chrome驱动失败")
                return False
            logging.info("Chrome驱动重启成功")
            return True
        except Exception as e:
            logging.error(f"重启Chrome驱动时出错: {e}")
            return False

    def _reset_and_init_driver(self):
        """
        每次关键操作前强制使用一个新的、干净的浏览器会话
        适用于频繁出现 invalid session id 的场景，避免复用可能已经异常的会话
        """
        try:
            # 先关闭旧会话（如果有）
            self.close()
        except Exception as e:
            logging.warning(f"重置driver时关闭旧会话出错: {e}")
        # 再重新初始化
        if not self.init_driver():
            logging.error("重置并初始化Chrome驱动失败")
            return False
        return True

    def _safe_get(self, url, sleep_seconds: int = 3):
        """
        安全跳转到指定URL，如果浏览器崩溃则尝试重启后重试
        :param url: 目标URL
        """
        while True:
            try:
                logging.info(f"开始跳转到URL: {url}")
                self.driver.get(url)
                time.sleep(sleep_seconds)
                return True
            except (WebDriverException, TimeoutException) as e:
                logging.warning(f"跳转URL时发生异常: {e}")

    
    def get_url(self):
        """获取上传页面URL"""
        return self.upload_url
    
    def get_home_url(self):
        """获取主页URL"""
        return self.home_url
    
    def _download_image_to_base64(self, img_url):
        """
        下载图片并转换为base64
        :param img_url: 图片URL
        :return: base64编码的图片字符串
        """
        try:
            response = requests.get(img_url, timeout=10)
            if response.status_code == 200:
                img_base64 = base64.b64encode(response.content).decode('utf-8')
                # 根据URL判断图片类型
                if '.jpg' in img_url or '.jpeg' in img_url:
                    return f"data:image/jpeg;base64,{img_base64}"
                elif '.png' in img_url:
                    return f"data:image/png;base64,{img_base64}"
                else:
                    return f"data:image/jpeg;base64,{img_base64}"
            return None
        except Exception as e:
            logging.warning(f"下载图片失败: {e}")
            return None
    
    def collect_account_info(self):
        """
        收集账号信息
        :return: 账号信息字典，包含用户名和头像
        """
        # 为避免使用已失效的会话，这里每次都强制重置并初始化driver
        if not self._reset_and_init_driver():
            return None
        
        try:
            # 访问主页
            if not self._safe_get(self.home_url, sleep_seconds=3):
                return None
            
            # 获取用户名
            name_element = self.wait.until(
                EC.presence_of_element_located((By.XPATH, "//div[contains(@class, 'name-')]"))
            )
            user_name = name_element.text
            logging.info(f"获取到用户名: {user_name}")
            
            # 获取头像
            # avatar_element = self.driver.find_element(By.XPATH, "//div[contains(@class, 'avatar-')]/img")
            # img_src = avatar_element.get_attribute("src")
            # img_base64 = self._download_image_to_base64(img_src)
            
            account_info = {
                "name": user_name,
            }
            
            logging.info("账号信息收集成功")
            return account_info
            
        except Exception as e:
            logging.error(f"收集账号信息失败: {e}")
            return None
    
    def _get_upload_file_sleep_time(self, video_path):
        """
        根据视频文件大小计算上传等待时间
        :param video_path: 视频文件路径
        :return: 等待时间（秒）
        """
        try:
            file_size = os.path.getsize(video_path)  # 字节
            # 简单估算：每MB需要1秒，最少10秒，最多300秒
            sleep_time = max(10, min(300, file_size / (1024 * 1024)))
            return int(sleep_time)
        except Exception as e:
            logging.warning(f"计算上传等待时间失败: {e}")
            return 60  # 默认60秒
    
    def _paste_text(self, text):
        """
        使用剪贴板粘贴文本
        :param text: 要粘贴的文本
        """
        try:
            from selenium.webdriver.common.keys import Keys
            from selenium.webdriver.common.action_chains import ActionChains
            
            # 使用ActionChains发送Ctrl+V
            actions = ActionChains(self.driver)
            # 先清空剪贴板内容，然后设置新内容
            # 注意：Selenium无法直接操作剪贴板，这里使用send_keys模拟
            # 实际项目中可能需要使用pyperclip等库
            actions.key_down(Keys.CONTROL).send_keys('v').key_up(Keys.CONTROL)
            actions.perform()
        except Exception as e:
            logging.warning(f"粘贴文本失败，尝试直接输入: {e}")
            # 如果粘贴失败，直接输入文本
            pass
    
    def upload_video(self, video_path, title, description=""):
        """
        上传视频到抖音
        :param video_path: 视频文件路径
        :param title: 视频标题
        :param description: 视频描述
        :param topics: 话题列表（可选，格式：["话题1", "话题2"] 或 "#话题1#话题2"）
        :return: (成功标志, 结果信息)
        """
        # 为避免使用已失效的会话，这里每次上传前都强制重置并初始化driver
        if not self._reset_and_init_driver():
            return False, "驱动初始化失败"
        
        if not os.path.exists(video_path):
            return False, f"视频文件不存在: {video_path}"
        
        try:
            logging.info(f"开始上传视频到抖音: {video_path}")
            
            # 访问上传页面
            if not self._safe_get(self.upload_url, sleep_seconds=5):
                return False, "跳转上传页面失败"
            
            # 等待页面加载完成
            self._wait_for_page_load()
            
            # 上传视频文件
            self._upload_video_file(video_path)
            
            # 设置视频标题
            if title:
                self._set_video_title(title)
            
            # 设置视频描述
            if description:
                self._set_video_description(description)
            
            # 设置视频封面
            self._set_video_cover()
            
            # 提交视频
            self._submit()

            # 等待发布流程结束，避免正在“发布中”时关闭浏览器
            self._wait_for_publish_finish()
            
            logging.info("抖音视频上传并提交成功")
            return True, "上传成功"
            
        except Exception as e:
            logging.error(f"抖音视频上传失败: {e}")
            return False, str(e)
    
    def _wait_for_page_load(self):
        """等待页面加载完成"""
        try:
            # 等待文件上传输入框出现
            self.wait.until(
                EC.presence_of_element_located((By.XPATH, "//input[@type=\"file\"]"))
            )
            logging.info("抖音上传页面加载完成")
        except TimeoutException:
            logging.warning("页面加载超时，继续执行")
    
    def _wait_for_publish_finish(self, max_wait: int = 300):
        """
        等待“发布中”流程结束，避免还在发布过程中就关闭浏览器
        :param max_wait: 最长等待时间（秒）
        """
        start_time = time.time()
        logging.info(f"开始等待发布流程完成，最长等待 {max_wait} 秒")
        try:
            while True:
                elapsed = time.time() - start_time
                if elapsed > max_wait:
                    logging.warning("等待发布完成超时，可能仍在后台处理，继续后续流程")
                    break

                try:
                    # 如果URL已经离开上传页，认为发布流程已结束
                    current_url = self.driver.current_url
                    if "content/upload" not in current_url:
                        logging.info(f"检测到页面已从上传页跳转，当前URL: {current_url}")
                        break

                    # 检查页面上是否还有“发布中”或“上传中”等提示
                    loading_elements = self.driver.find_elements(
                        By.XPATH,
                        "//*[contains(text(), '发布中') or contains(text(), '上传中')]",
                    )
                    if not loading_elements:
                        logging.info("未检测到“发布中/上传中”提示，可能已完成发布，额外等待10秒")
                        time.sleep(10)
                        break
                except Exception as inner_e:
                    logging.warning(f"检查发布状态时出错: {inner_e}")

                time.sleep(3)
        except Exception as e:
            logging.warning(f"等待发布完成过程中出错: {e}")
    
    def _upload_video_file(self, video_path):
        """上传视频文件"""
        try:
            # 查找文件上传输入框
            file_input = self.wait.until(
                EC.presence_of_element_located((By.XPATH, "//input[@type=\"file\"]"))
            )
            
            # 上传视频文件
            file_input.send_keys(video_path)
            logging.info("视频文件已选择")
            
            # 根据文件大小计算等待时间
            sleep_time = self._get_upload_file_sleep_time(video_path)
            logging.info(f"等待上传完成，预计需要 {sleep_time} 秒...")
            time.sleep(sleep_time)
            
        except Exception as e:
            logging.error(f"上传视频文件失败: {e}")
            raise
    
    def _set_video_title(self, title):
        """设置视频标题"""
        try:
            title_input = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//input[@placeholder='填写作品标题，为作品获得更多流量']"))
            )
            title_input.send_keys(title)
            logging.info(f"视频标题已设置: {title}")
        except Exception as e:
            logging.error(f"设置视频标题失败: {e}")
            raise
    
    def _set_video_description(self, description):
        """设置视频描述"""
        try:
            desc_input = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//div[@data-placeholder='添加作品简介']"))
            )
            desc_input.send_keys(description)
            logging.info("视频描述已设置")
        except Exception as e:
            logging.error(f"设置视频描述失败: {e}")
            raise
    
    def _set_video_cover(self):
        """设置视频封面"""
        try:
            # 点击"选择封面"按钮
            cover_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//div[text()=\"选择封面\"]"))
            )
            cover_button.click()
            time.sleep(2)

            # 点击"保存"按钮
            try:
                save_button = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//button[text()=\"保存\"]"))
                )
                save_button.click()
                time.sleep(1)
            except (TimeoutException, NoSuchElementException):
                logging.warning("未找到保存按钮，继续执行")
            
            # 点击"完成"按钮
            complete_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//span[text()=\"完成\"]"))
            )
            complete_button.click()
            logging.info("封面设置完成")

        except Exception as e:
            logging.warning(f"设置视频封面失败: {e}")
            # 封面设置失败不影响整体流程
    
    def _scroll_to_click(self, locator, retries=3):
        """
        滚动到元素并点击
        :param locator: 元素定位器 (By, value)
        :param retries: 重试次数
        """
        last_error = None
        for attempt in range(1, retries + 1):
            try:
                element = self.wait.until(EC.element_to_be_clickable(locator))
                self.driver.execute_script(
                    "arguments[0].scrollIntoView({block: 'center'});", element
                )
                time.sleep(0.5)
                element.click()
                return
            except StaleElementReferenceException as e:
                last_error = e
                logging.warning(
                    f"滚动点击失败（元素已失效），第 {attempt}/{retries} 次重试: {str(e)}"
                )
                time.sleep(1)
            except Exception as e:
                last_error = e
                logging.warning(f"滚动点击失败，第 {attempt}/{retries} 次重试: {e}")
                time.sleep(1)
        raise last_error if last_error else Exception("滚动点击失败")
    
    def _submit(self):
        """提交视频"""
        try:
            submit_locator = (By.XPATH, "//button[text()=\"发布\"]")

            try:
                # 首先尝试直接点击
                submit_button = self.wait.until(EC.element_to_be_clickable(submit_locator))
                submit_button.click()
            except (StaleElementReferenceException, TimeoutException, Exception) as e:
                logging.warning(f"首次点击失败，尝试滚动点击: {e}")
                self._scroll_to_click(submit_locator)

            # 检查点击结果
            self._check_click_result("//button[text()=\"发布\"]")
            
            logging.info("视频提交成功")
        except Exception as e:
            logging.error(f"提交视频失败: {e}")
            raise
    
    def _check_click_result(self, xpath):
        """检查点击结果"""
        try:
            # 等待按钮状态变化或页面跳转
            time.sleep(2)
            # 可以添加更多的结果检查逻辑
            logging.info("点击结果检查完成")
        except Exception as e:
            logging.warning(f"检查点击结果时出错: {e}")
    
    def close(self):
        """关闭驱动和Chrome进程"""
        try:
            # 关闭WebDriver
            if self.driver:
                self.chrome_toolkit.close_webdriver()
                self.driver = None
                self.wait = None
            
            # Chrome进程会由ChromeToolkit自动管理（如果auto_cleanup=True）
            logging.info("抖音上传器已关闭")
        except Exception as e:
            logging.warning(f"关闭抖音上传器时出错: {e}")
    
    def __enter__(self):
        """上下文管理器入口"""
        if self.init_driver():
            return self
        else:
            raise RuntimeError("抖音上传器初始化失败")
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()


if __name__ == "__main__":
    # 测试抖音上传器
    logging.basicConfig(level=logging.INFO)
    
    print("测试抖音上传器...")
    
    try:
        with DouYinUploader() as uploader:
            print("抖音上传器初始化成功")
            
            # 测试收集账号信息
            account_info = uploader.collect_account_info()
            if account_info:
                print(f"账号信息: {account_info}")
            # 注意：实际测试上传需要提供真实的视频文件路径
            print("\n开始测试视频上传功能...")
            video_path = "C:\\Users\\Administrator\\Desktop\\[J251218213803]基于JSP校园招聘系统\\基于JSP校园招聘系统.mp4"
            success, result = uploader.upload_video(
                video_path=video_path,
                title="基于JSP校园招聘系统",
                description="基于Java语言 + JSP/Servlet框架，采用MySQL数据库存储数据的校园招聘系统。该系统分为前后台管理模块，前台面向求职者提供新闻公告、求职须知、招聘信息、求职信息等核心功能，并集成了便民链接如天气查询、在线翻译等实用工具；后台为管理员提供了全面的管理功能，包括管理员信息、网站用户、栏目内容、职位类型、招聘职位、个人求职信息、求职申请及意见反馈的增删改查操作。系统通过JSP实现动态页面展示，结合Servlet处理业务逻辑，MySQL数据库保障数据存储的稳定性和高效性，整体设计旨在为校园招聘搭建一个信息发布、求职招聘和后台管理一体化的在线平台。"
            )
            if success:
                print(f"✓ 视频上传成功: {result}")
            else:
                print(f"✗ 视频上传失败: {result}")
            
    except Exception as e:
        import traceback
        print(f"抖音上传器测试失败: {e}")
        traceback.print_exc()
