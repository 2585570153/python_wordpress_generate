#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一视频上传器
只启动一次浏览器，依次上传到抖音和哔哩哔哩
"""

import os
import logging
from utils.chrome_toolkit import ChromeToolkit
from utils.douyin_util import DouYinUploader
from utils.bilibili_util import BilibiliUploader


class UnifiedVideoUploader:
    """统一视频上传器 - 只启动一次浏览器，依次上传到多个平台"""

    def __init__(self, debugger_address="127.0.0.1:5003"):
        """
        初始化统一视频上传器
        :param debugger_address: Chrome调试端口地址（默认5003）
        """
        self.debugger_address = debugger_address
        self.chrome_toolkit = None
        self.douyin_uploader = None
        self.bilibili_uploader = None

        logging.info(f"统一视频上传器初始化完成，调试地址: {debugger_address}")

    def init_browser(self):
        """初始化浏览器（只启动一次）"""
        try:
            # 启动Chrome调试模式
            self.chrome_toolkit = ChromeToolkit(
                debugger_address=self.debugger_address,
                auto_cleanup=True
            )

            if not self.chrome_toolkit.start_chrome():
                raise Exception("Chrome启动失败")

            logging.info("浏览器初始化成功（统一实例）")
            return True
        except Exception as e:
            logging.error(f"浏览器初始化失败: {e}")
            return False

    def upload_to_douyin(self, video_path, title, description=""):
        """
        上传视频到抖音
        :param video_path: 视频文件路径
        :param title: 视频标题
        :param description: 视频描述
        :return: (成功标志, 结果信息)
        """
        try:
            logging.info("开始上传视频到抖音...")

            # 创建抖音上传器（不自动启动Chrome，使用已存在的浏览器）
            self.douyin_uploader = DouYinUploader(
                debugger_address=self.debugger_address,
                auto_start_chrome=False
            )

            # 注意：不需要手动初始化driver，upload_video内部会调用_reset_and_init_driver()
            # 上传视频
            success, result = self.douyin_uploader.upload_video(
                video_path=video_path,
                title=title,
                description=description
            )

            if success:
                logging.info(f"抖音视频上传成功: {result}")
            else:
                logging.error(f"抖音视频上传失败: {result}")

            # 关闭抖音上传器的driver（但不关闭Chrome进程）
            # 由于auto_start_chrome=False，close()只会关闭driver，不会关闭Chrome进程
            self.douyin_uploader.close()

            return success, result

        except Exception as e:
            logging.error(f"抖音上传过程失败: {e}")
            return False, str(e)

    def upload_to_bilibili(self, video_path, title, description="", tags=None, category=None, subcategory=None):
        """
        上传视频到哔哩哔哩
        :param video_path: 视频文件路径
        :param title: 视频标题
        :param description: 视频描述
        :param tags: 标签列表（可选）
        :param category: 视频分类（可选）
        :param subcategory: 视频子分类（可选）
        :return: (成功标志, 结果信息)
        """
        try:
            logging.info("开始上传视频到哔哩哔哩...")

            # 创建哔哩哔哩上传器（不自动启动Chrome，使用已存在的浏览器）
            self.bilibili_uploader = BilibiliUploader(
                debugger_address=self.debugger_address,
                auto_start_chrome=False
            )

            # B站的upload_video只在driver不存在时初始化，所以需要预先初始化
            if not self.bilibili_uploader.init_driver():
                return False, "哔哩哔哩上传器驱动初始化失败"

            # 上传视频
            success, result = self.bilibili_uploader.upload_video(
                video_path=video_path,
                title=title,
                description=description,
                tags=tags,
                category=category,
                subcategory=subcategory
            )

            if success:
                logging.info(f"哔哩哔哩视频上传成功: {result}")
            else:
                logging.error(f"哔哩哔哩视频上传失败: {result}")

            # 关闭哔哩哔哩上传器的driver（但不关闭Chrome进程）
            # 由于auto_start_chrome=False，close()只会关闭driver，不会关闭Chrome进程
            self.bilibili_uploader.close()

            return success, result

        except Exception as e:
            logging.error(f"哔哩哔哩上传过程失败: {e}")
            return False, str(e)

    def upload_to_all(self, video_path, title, description="", tags=None, category=None, subcategory=None):
        """
        依次上传视频到所有平台（抖音 -> 哔哩哔哩）
        :param video_path: 视频文件路径
        :param title: 视频标题
        :param description: 视频描述
        :param tags: 哔哩哔哩标签列表（可选）
        :param category: 哔哩哔哩视频分类（可选）
        :param subcategory: 哔哩哔哩视频子分类（可选）
        :return: 上传结果字典
        """
        results = {
            "douyin": {"success": False, "message": ""},
            "bilibili": {"success": False, "message": ""}
        }

        try:
            # 初始化浏览器（只启动一次）
            if not self.init_browser():
                return results

            # 上传到抖音
            douyin_success, douyin_result = self.upload_to_douyin(
                video_path=video_path,
                title=title,
                description=description
            )
            results["douyin"]["success"] = douyin_success
            results["douyin"]["message"] = douyin_result

            # 上传到哔哩哔哩
            bilibili_success, bilibili_result = self.upload_to_bilibili(
                video_path=video_path,
                title=title,
                description=description,
                tags=tags,
                category=category,
                subcategory=subcategory
            )
            results["bilibili"]["success"] = bilibili_success
            results["bilibili"]["message"] = bilibili_result

            logging.info("所有平台上传完成")
            return results

        except Exception as e:
            logging.error(f"统一上传过程失败: {e}")
            return results
        finally:
            # 关闭浏览器
            self.close()

    def close(self):
        """关闭浏览器和所有资源"""
        try:
            # 关闭各个上传器的driver（但不关闭Chrome进程）
            if self.douyin_uploader:
                try:
                    # 由于auto_start_chrome=False，close()只会关闭driver，不会关闭Chrome进程
                    self.douyin_uploader.close()
                except:
                    pass

            if self.bilibili_uploader:
                try:
                    # 由于auto_start_chrome=False，close()只会关闭driver，不会关闭Chrome进程
                    self.bilibili_uploader.close()
                except:
                    pass

            # 关闭Chrome进程（统一关闭）
            if self.chrome_toolkit:
                self.chrome_toolkit.close()
                self.chrome_toolkit = None

            logging.info("统一视频上传器已关闭")
        except Exception as e:
            logging.warning(f"关闭统一视频上传器时出错: {e}")

    def __enter__(self):
        """上下文管理器入口"""
        if self.init_browser():
            return self
        else:
            raise RuntimeError("统一视频上传器初始化失败")

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()


if __name__ == "__main__":
    # 测试统一视频上传器
    logging.basicConfig(level=logging.INFO)

    print("测试统一视频上传器...")

    try:
        video_path = "C:\\Users\\Administrator\\Desktop\\[J251221003405]基于SpringBoot和Vue的题库与考试系统\\基于SpringBoot和Vue的题库与考试系统.mp4"
        title = "基于SpringBoot和Vue的题库与考试系统"
        description = "基于Java语言 + SpringBoot和Vue框架，采用MySQL数据库存储数据的多角色在线培训考试系统。该系统集成了用户管理、角色管理、题库管理、试题管理、试卷与考试、在线考试等核心功能，提供完整的考试流程，支持学员进行在线练习、参加考试并查看成绩与解析。系统包含丰富的后台管理模块，如阅卷管理、考试统计、公告管理及直观的数据可视化看板，能够清晰展示考试通过率趋势与考试次数占比等关键指标。该平台旨在为用户提供一个体系化、便捷的学习与测评环境，帮助用户通过持续练习和考试不断提升自我，同时为管理员提供高效的系统配置与运营支持，实现了从题库建设、组卷、在线考试到成绩分析与统计的全流程闭环管理。"

        with UnifiedVideoUploader() as uploader:
            print("统一视频上传器初始化成功")

            # 依次上传到所有平台
            results = uploader.upload_to_all(
                video_path=video_path,
                title=title,
                description=description,
                tags=["编程", "技术分享", "项目源码", "软件开发", "技术"]
            )

            print(f"\n上传结果:")
            print(f"抖音: {'成功' if results['douyin']['success'] else '失败'} - {results['douyin']['message']}")
            print(
                f"哔哩哔哩: {'成功' if results['bilibili']['success'] else '失败'} - {results['bilibili']['message']}")

    except Exception as e:
        import traceback

        print(f"统一视频上传器测试失败: {e}")
        traceback.print_exc()
