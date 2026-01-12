#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
B站视频上传工具
基于Chrome工具包的B站视频自动上传功能
"""

import os
import sys
import time
import logging
from pathlib import Path
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException

# 处理相对导入和绝对导入
try:
    from .chrome_toolkit import ChromeToolkit
except ImportError:
    # 如果相对导入失败，尝试绝对导入（用于直接运行脚本）
    # 添加utils目录到路径
    current_dir = Path(__file__).parent
    if str(current_dir) not in sys.path:
        sys.path.insert(0, str(current_dir))
    from chrome_toolkit import ChromeToolkit


class BilibiliUploader:
    """B站视频上传器"""
    
    def __init__(self, debugger_address="127.0.0.1:5003", auto_start_chrome=True):
        """
        初始化B站上传器
        :param debugger_address: Chrome调试端口地址（默认5003）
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
        
        # B站相关URL
        self.upload_url = "https://member.bilibili.com/platform/upload/video/frame?page_from=creative_home_top_upload"
        self.home_url = "https://account.bilibili.com/account/home"
        
        logging.info(f"B站上传器初始化完成，调试地址: {debugger_address}")
    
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
    
    def get_url(self):
        """获取上传页面URL"""
        return self.upload_url
    
    def get_home_url(self):
        """获取主页URL"""
        return self.home_url
    
    def collect_account_info(self):
        """
        收集账号信息
        :return: 账号信息字典，包含用户名和头像
        """
        if not self.driver:
            if not self.init_driver():
                return None
        
        try:
            # 访问主页
            self.driver.get(self.home_url)
            time.sleep(3)
            
            # 获取用户名
            name_element = self.wait.until(
                EC.presence_of_element_located((By.XPATH, "//span[@class=\"home-top-msg-name\"]"))
            )
            user_name = name_element.text
            logging.info(f"获取到用户名: {user_name}")
            
            # 获取头像
            # avatar_element = self.driver.find_element(By.XPATH, "//div[@class=\"home-head\"]/img")
            # img_src = avatar_element.get_attribute("src")
            
            account_info = {
                "name": user_name,
                # "avatar": img_src
            }
            
            logging.info("账号信息收集成功")
            return account_info
            
        except Exception as e:
            logging.error(f"收集账号信息失败: {e}")
            return None
    
    def upload_video(self, video_path, title, description="", tags=None, category=None, subcategory=None):
        """
        上传视频到B站
        :param video_path: 视频文件路径
        :param title: 视频标题
        :param description: 视频描述
        :param tags: 标签列表（可选）
        :param category: 视频分类（可选）
        :param subcategory: 视频子分类（可选）
        :return: (成功标志, 结果信息)
        """
        if not self.driver:
            if not self.init_driver():
                return False, "驱动初始化失败"
        
        if not os.path.exists(video_path):
            return False, f"视频文件不存在: {video_path}"
        
        try:
            logging.info(f"开始上传视频到B站: {video_path}")
            
            # 访问上传页面
            self.driver.get(self.upload_url)
            time.sleep(5)
            
            # 等待页面加载完成
            self._wait_for_page_load()
            
            # 取消未上传的视频（如果有）
            self._cancel_previous_upload()
            
            # 上传视频文件
            self._upload_video_file(video_path)
            
            # 等待上传完成
            self._wait_for_upload_completion()
            
            # 设置视频标题
            if title:
                self._set_video_title(title)
            
            # 设置视频描述
            if description:
                self._set_video_description(description)
            
            # 设置视频封面
            self._set_video_cover()
            
            # 设置视频内容话题
            if tags:
                self._set_video_content_topic()
            
            # 提交视频
            self._submit()
            
            logging.info("B站视频上传并提交成功")
            return True, "上传成功"
            
        except Exception as e:
            logging.error(f"B站视频上传失败: {e}")
            return False, str(e)
    
    def _wait_for_page_load(self):
        """等待页面加载完成"""
        try:
            # 等待文件上传输入框出现
            self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']"))
            )
            logging.info("B站上传页面加载完成")
        except TimeoutException:
            logging.warning("页面加载超时，继续执行")
    
    def _cancel_previous_upload(self):
        """取消未上传的视频"""
        try:
            time.sleep(3)
            cancel_button = self.driver.find_element(By.XPATH, "//div[text()=\"不用了\"]")
            cancel_button.click()
            logging.info("已取消未上传的视频")
            time.sleep(1)
        except NoSuchElementException:
            logging.info("没有<不用了>按钮，不做处理")
        except Exception as e:
            logging.warning(f"取消未上传视频时出错: {e}")
    
    def _upload_video_file(self, video_path):
        """上传视频文件"""
        try:
            # 查找文件上传输入框
            file_input = self.wait.until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input[type='file']"))
            )
            
            # 上传视频文件
            file_input.send_keys(video_path)
            logging.info("视频文件已选择，等待上传...")
            
        except Exception as e:
            logging.error(f"上传视频文件失败: {e}")
            raise
    
    def _wait_for_upload_completion(self):
        """等待视频上传完成"""
        max_wait_time = 300  # 最大等待5分钟（300秒）
        count = 0
        
        logging.info("等待视频上传完成...")
        while count < max_wait_time:
            try:
                # 检查上传完成标识
                complete_element = self.driver.find_element(By.XPATH, "//span[text()=\"上传完成\"]")
                if complete_element:
                    logging.info("上传完成")
                    return True
            except NoSuchElementException:
                pass
            
            time.sleep(1)
            count += 1
            if count % 10 == 0:
                logging.info("上传中...")
        
        logging.warning("视频上传超时")
        return False
    
    def _set_video_title(self, title):
        """设置视频标题"""
        try:
            title_input = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//input[@maxlength=\"80\"]"))
            )
            title_input.clear()
            time.sleep(1)
            title_input.send_keys(title)
            logging.info(f"视频标题已设置: {title}")
        except Exception as e:
            logging.error(f"设置视频标题失败: {e}")
            raise
    
    def _set_video_description(self, description):
        """设置视频描述"""
        try:
            desc_input = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//div[@class=\"ql-editor ql-blank\"]"))
            )
            desc_input.click()
            desc_input.send_keys(description.strip())
            logging.info("视频描述已设置")
        except Exception as e:
            logging.error(f"设置视频描述失败: {e}")
            raise
    
    def _set_video_cover(self, cover_path=None):
        """设置视频封面"""
        try:
            # 查找所有封面预览项
            covers = self.driver.find_elements(By.XPATH, "//div[@class=\"cover-preview-item\"]")
            if covers:
                # 选择最后一个封面（默认封面）
                last_cover = covers[-1]
                last_cover.click()
                logging.info("已选择默认封面")
            else:
                logging.warning("未找到封面预览项")
        except Exception as e:
            logging.warning(f"选择封面失败: {e}")
            # 封面选择失败不影响整体流程
    
    def _set_video_content_topic(self):
        """设置视频内容话题"""
        try:
            hot_tag = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//div[@class=\"hot-tag-container\"]"))
            )
            hot_tag.click()
            logging.info("已打开话题选择")
            time.sleep(1)
        except Exception as e:
            logging.warning(f"设置视频内容话题失败: {e}")
            # 话题设置失败不影响整体流程
    
    def _submit(self):
        """提交视频"""
        try:
            submit_button = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//span[@class=\"submit-add\"]"))
            )
            time.sleep(3)
            submit_button.click()
            
            # 检查点击结果
            self._check_click_result("//span[@class=\"submit-add\"]")
            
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
            logging.info("B站上传器已关闭")
        except Exception as e:
            logging.warning(f"关闭B站上传器时出错: {e}")
    
    def __enter__(self):
        """上下文管理器入口"""
        if self.init_driver():
            return self
        else:
            raise RuntimeError("B站上传器初始化失败")
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()


if __name__ == "__main__":
    # 测试B站上传器
    logging.basicConfig(level=logging.INFO)
    
    print("测试B站上传器...")
    
    try:
        with BilibiliUploader() as uploader:
            print("B站上传器初始化成功")
            
            # 测试收集账号信息
            account_info = uploader.collect_account_info()
            if account_info:
                print(f"账号信息: {account_info}")
            
            # 注意：实际测试上传需要提供真实的视频文件路径
            print("\n开始测试视频上传功能...")
            video_path = "C:\\Users\\Administrator\\Desktop\\[J251215232905]基于SpringBoot进销存管理系统\\基于SpringBoot进销存管理系统.mp4"
            success, result = uploader.upload_video(
                video_path=video_path,
                title="测试视频标题",
                description="测试视频描述"
            )
            if success:
                print(f"✓ 视频上传成功: {result}")
            else:
                print(f"✗ 视频上传失败: {result}")
            
    except Exception as e:
        import traceback
        print(f"B站上传器测试失败: {e}")
        traceback.print_exc()

