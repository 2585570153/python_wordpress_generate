#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Chrome工具包
整合Chrome浏览器管理和WebDriver创建功能
仅使用项目根目录lib中的浏览器和驱动
"""

import os
import time
import logging
import subprocess
import platform
import psutil
from typing import List
from pathlib import Path


class ChromeToolkit:
    """Chrome工具包 - 整合所有Chrome相关功能"""
    
    def __init__(self, debugger_address="127.0.0.1:5003", auto_cleanup=True):
        """
        初始化Chrome工具包
        :param debugger_address: Chrome调试端口地址
        :param auto_cleanup: 是否自动清理Chrome进程
        """
        self.debugger_address = debugger_address
        self.auto_cleanup = auto_cleanup
        
        # 项目根目录
        self.project_root = Path(__file__).parent.parent
        
        # Chrome相关属性
        self.chrome_path = None
        self.chrome_process = None
        self.driver_path = None
        self.driver = None
        self.wait = None
        
        logging.info(f"Chrome工具包初始化完成")
        logging.info(f"调试地址: {debugger_address}")
    
    def _find_chrome_executable(self) -> str:
        """查找项目本地Chrome可执行文件路径"""
        # 只查找项目本地的Chrome
        local_chrome_paths = [
            os.path.join(self.project_root, "lib", "chrome-win64", "chrome.exe"),
            os.path.join(self.project_root, "lib", "chrome-headless-shell-win64", "chrome-headless-shell.exe"),
        ]
        
        for path in local_chrome_paths:
            if os.path.exists(path):
                logging.info(f"找到项目本地Chrome: {path}")
                return path
        
        raise FileNotFoundError(f"未找到项目本地Chrome浏览器，请确保Chrome已放置在 {os.path.join(self.project_root, 'lib')} 目录下")
    
    def get_chrome_version(self):
        """从项目本地Chrome获取版本"""
        try:
            local_chrome_path = os.path.join(self.project_root, "lib", "chrome-win64", "chrome.exe")
            
            if os.path.exists(local_chrome_path):
                result = subprocess.run([local_chrome_path, "--version"], 
                                      capture_output=True, text=True, timeout=10)
                if result.returncode == 0 and result.stdout:
                    version = result.stdout.split()[2]
                    logging.info(f"从项目本地Chrome获取版本: {version}")
                    return version.split('.')[0]  # 返回主版本号
            
            return None
            
        except Exception as e:
            logging.warning(f"获取Chrome版本失败: {e}")
            return None

    def _validate_chromedriver_compatibility(self, driver_path):
        """验证ChromeDriver兼容性"""
        try:
            # 尝试运行ChromeDriver来检查兼容性
            result = subprocess.run([driver_path, "--version"], 
                                 capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                logging.info(f"ChromeDriver兼容性验证成功: {result.stdout.strip()}")
                return True
            else:
                logging.warning(f"ChromeDriver兼容性验证失败: {result.stderr}")
                return False
        except subprocess.TimeoutExpired:
            logging.warning("ChromeDriver兼容性验证超时")
            return False
        except Exception as e:
            logging.warning(f"ChromeDriver兼容性验证出错: {e}")
            return False

    def get_driver_path(self):
        """获取项目本地ChromeDriver路径"""
        if self.driver_path and os.path.exists(self.driver_path):
            # 验证现有驱动的兼容性
            if self._validate_chromedriver_compatibility(self.driver_path):
                return self.driver_path
            else:
                logging.warning("现有ChromeDriver不兼容")
                self.driver_path = None
        
        # 只查找项目本地的ChromeDriver
        system = platform.system().lower()
        if system == "windows":
            driver_name = "chromedriver.exe"
        else:
            driver_name = "chromedriver"
        
        driver_path = os.path.join(self.project_root, "lib", "chromedriver-win64", driver_name)
        
        if os.path.exists(driver_path):
            logging.info(f"找到项目本地ChromeDriver: {driver_path}")
            if self._validate_chromedriver_compatibility(driver_path):
                self.driver_path = driver_path
                return driver_path
            else:
                logging.warning(f"ChromeDriver不兼容: {driver_path}")
        else:
            logging.error(f"未找到项目本地ChromeDriver: {driver_path}")
            logging.info(f"请确保ChromeDriver已放置在 {os.path.join(self.project_root, 'lib', 'chromedriver-win64')} 目录下")
        
        return None
    
    def _is_chrome_running_on_port(self) -> bool:
        """检查指定端口是否有Chrome进程在运行"""
        try:
            host, port = self.debugger_address.split(':')
            port = int(port)
            
            for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
                try:
                    if 'chrome' in proc.info['name'].lower():
                        cmdline = ' '.join(proc.info['cmdline'] or [])
                        if f'--remote-debugging-port={port}' in cmdline:
                            return True
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            return False
        except Exception as e:
            logging.warning(f"检查Chrome进程时出错: {e}")
            return False
    
    def _get_chrome_startup_args(self) -> List[str]:
        """获取Chrome启动参数"""
        host, port = self.debugger_address.split(':')
        
        return [
            f"--remote-debugging-port={port}",
            f"--user-data-dir={os.path.join(os.path.expanduser('~'), '.chrome_debug_profile')}",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-default-apps",
            "--disable-popup-blocking",
            "--disable-translate",
            "--disable-background-timer-throttling",
            "--disable-renderer-backgrounding",
            "--disable-backgrounding-occluded-windows",
            "--disable-features=TranslateUI",
            "--disable-ipc-flooding-protection",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-web-security",  # 禁用同源策略，便于自动化
            "--disable-features=VizDisplayCompositor",  # 提高稳定性
            "--disable-blink-features=AutomationControlled",  # 隐藏自动化标识
            "--disable-extensions",  # 禁用扩展
            "--disable-plugins",  # 禁用插件
            "--window-size=1920,1080",  # 设置窗口大小
            "--start-maximized",  # 最大化窗口
        ]
    
    def start_chrome(self, wait_timeout: int = 30) -> bool:
        """启动Chrome调试模式"""
        try:
            # 检查是否已有Chrome在运行
            if self._is_chrome_running_on_port():
                logging.info(f"端口 {self.debugger_address} 已有Chrome在运行，跳过启动")
                return True
            
            # 查找Chrome可执行文件
            self.chrome_path = self._find_chrome_executable()
            logging.info(f"找到Chrome路径: {self.chrome_path}")
            
            # 构建启动命令
            cmd = [self.chrome_path] + self._get_chrome_startup_args()
            
            logging.info(f"启动Chrome调试模式: {' '.join(cmd)}")
            
            # 启动Chrome进程
            self.chrome_process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if os.name == 'nt' else 0
            )
            
            # 等待Chrome启动
            for i in range(wait_timeout):
                if self._is_chrome_running_on_port():
                    logging.info("Chrome调试模式启动成功")
                    return True
                time.sleep(1)
            
            logging.error("Chrome启动超时")
            return False
            
        except Exception as e:
            logging.error(f"启动Chrome调试模式失败: {e}")
            return False
    
    def stop_chrome(self, force: bool = False) -> bool:
        """停止Chrome进程"""
        try:
            if self.chrome_process:
                if force:
                    self.chrome_process.kill()
                else:
                    self.chrome_process.terminate()
                
                try:
                    self.chrome_process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    if force:
                        self.chrome_process.kill()
                    else:
                        logging.warning("Chrome进程未在10秒内正常退出，尝试强制终止")
                        self.chrome_process.kill()
                        self.chrome_process.wait()
                
                logging.info("Chrome进程已停止")
                self.chrome_process = None
                return True
            else:
                logging.info("没有Chrome进程需要停止")
                return True
                
        except Exception as e:
            logging.warning(f"停止Chrome进程时出错: {e}")
            return False
    
    def create_webdriver(self, implicit_wait: int = 10, page_load_timeout: int = 120):
        """创建Chrome WebDriver"""
        try:
            from selenium import webdriver
            from selenium.webdriver.chrome.options import Options
            from selenium.webdriver.chrome.service import Service
            from selenium.webdriver.support.ui import WebDriverWait
            
            options = Options()
            options.add_experimental_option("debuggerAddress", self.debugger_address)
            
            # 添加更多稳定性选项
            options.add_argument("--disable-gpu")
            options.add_argument("--no-sandbox")
            options.add_argument("--disable-dev-shm-usage")
            
            # 使用项目本地的ChromeDriver
            driver_path = self.get_driver_path()
            if not driver_path:
                raise FileNotFoundError("未找到项目本地ChromeDriver")
            
            logging.info(f"使用ChromeDriver: {driver_path}")
            service = Service(driver_path)
            self.driver = webdriver.Chrome(service=service, options=options)
            
            self.driver.implicitly_wait(implicit_wait)
            self.driver.set_page_load_timeout(page_load_timeout)
            
            self.wait = WebDriverWait(self.driver, 30)  # wait使用30秒超时
            
            logging.info("Chrome WebDriver创建成功")
            logging.info(f"页面加载超时设置: {page_load_timeout}秒")
            return self.driver
            
        except Exception as e:
            logging.error(f"创建Chrome WebDriver失败: {e}")
            raise
    
    def close_webdriver(self):
        """关闭WebDriver"""
        if self.driver:
            try:
                self.driver.quit()
                logging.info("Chrome WebDriver已关闭")
            except Exception as e:
                logging.warning(f"关闭Chrome WebDriver时出错: {e}")
            finally:
                self.driver = None
                self.wait = None
    
    def close(self):
        """关闭所有资源"""
        # 关闭WebDriver
        self.close_webdriver()
        
        # 停止Chrome进程
        if self.auto_cleanup:
            self.stop_chrome()
        
        logging.info("Chrome工具包已关闭")
    
    def __enter__(self):
        """上下文管理器入口"""
        if self.start_chrome():
            return self
        else:
            raise RuntimeError("Chrome启动失败")
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()
    
    def __del__(self):
        """析构函数"""
        if self.auto_cleanup and self.chrome_process:
            try:
                self.stop_chrome()
            except:
                pass


# 便捷函数
def create_chrome_toolkit(debugger_address="127.0.0.1:5003", auto_cleanup=True):
    """创建Chrome工具包实例"""
    return ChromeToolkit(debugger_address, auto_cleanup)


if __name__ == "__main__":
    # 测试Chrome工具包
    print("测试Chrome工具包...")
    
    try:
        with ChromeToolkit() as toolkit:
            print("Chrome工具包测试成功")
            
            # 测试WebDriver创建
            driver = toolkit.create_webdriver()
            driver.get("https://www.baidu.com")
            print(f"页面标题: {driver.title}")
            
    except Exception as e:
        print(f"Chrome工具包测试失败: {e}")
