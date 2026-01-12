import os
import ffmpeg
from PIL import Image
from utils.desktop_util import get_desktop_path


def watermark_compress_ffmpeg(
    watermark_text,
    videos,
    output_file,
    ffmpeg_path,
    bitrate="500k",
    target_resolution="1920x1080",
):
    # 创建临时文件来存储视频路径列表
    concat_file = "temp_concat.txt"

    # 解析目标分辨率，固定为指定值（默认 1920x1080），并确保为偶数，避免编码问题
    try:
        target_width_str, target_height_str = str(target_resolution).lower().split("x")
        target_width = int(target_width_str)
        target_height = int(target_height_str)
    except Exception:
        target_width, target_height = 1920, 1080

    if target_width % 2 != 0:
        target_width -= 1
    if target_height % 2 != 0:
        target_height -= 1

    # 临时存储 TS 文件路径（放在 try 外，方便 finally 中清理）
    ts_files = []

    try:

        # 遍历视频，处理水印和 TS 转换
        for idx, video in enumerate(videos):
            video_path = os.path.abspath(video).replace('\\', '/')
            ts_file = video_path.rsplit('.', 1)[0] + ".ts"

            # 先等比缩放，再填充留白边到统一分辨率，避免画面拉伸
            vf_filter = (
                f"scale={target_width}:{target_height}:force_original_aspect_ratio=decrease,"
                f"pad={target_width}:{target_height}:({target_width}-iw)/2:({target_height}-ih)/2:white"
            )

            # 转为 TS，无水印
            ffmpeg.input(video_path).output(
                ts_file,
                vcodec='libx264',
                acodec='aac',
                vf=vf_filter,
                format='mpegts'
            ).run(cmd=ffmpeg_path, capture_stdout=True, capture_stderr=True)

            ts_files.append(ts_file)

        # 创建 concat 文件
        with open(concat_file, 'w', encoding='utf-8') as f:
            for ts_file in ts_files:
                ts_file_path = os.path.abspath(ts_file).replace('\\', '/')
                f.write(f"file '{ts_file_path}'\n")

        # 拼接 TS 文件为 MP4
        output_path = os.path.join(output_file, watermark_text + ".mp4")
        ffmpeg.input(concat_file, format='concat', safe=0).output(output_path, c='copy', bitrate=bitrate).run(
            cmd=ffmpeg_path, capture_stdout=True, capture_stderr=True)

        return output_path
    except ffmpeg.Error as e:
        if e.stderr:
            print(f"操作失败: {e.stderr.decode()}")
        else:
            print("操作失败，未收到标准错误输出")
        return
    finally:
        # 删除中间产生的 TS 文件
        for ts_file in ts_files:
            try:
                if os.path.exists(ts_file):
                    os.remove(ts_file)
            except Exception:
                # 中间文件清理失败不影响主流程
                pass

        # 删除 concat 中间文件
        try:
            if os.path.exists(concat_file):
                os.remove(concat_file)
        except Exception:
            pass


def convert_mp4_to_m3u8(mp4_path, ffmpeg_path, output_dir, number):
    """
    将MP4视频文件转换为M3U8格式
    :param mp4_path: MP4文件路径
    :param ffmpeg_path: ffmpeg路径
    :param output_dir: 输出目录路径
    :param number: 视频编号
    :return: m3u8文件路径
    """
    try:
        # 确保输出目录存在
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        # 生成输出文件名
        m3u8_path = os.path.join(output_dir, f"{number}.m3u8")

        # 使用ffmpeg将MP4转换为M3U8
        # -hls_time 5: 每个分片的时长为5秒
        # -hls_list_size 0: 保留所有分片
        # -hls_segment_filename: 指定分片文件的命名格式
        ffmpeg.input(mp4_path).output(
            m3u8_path,
            format='hls',
            hls_time=5,
            hls_list_size=0,
            hls_segment_filename=os.path.join(output_dir, f"{number}_%03d.ts")
        ).run(cmd=ffmpeg_path, capture_stdout=True, capture_stderr=True)

        print(f"转换完成，M3U8文件保存在: {m3u8_path}")
        print(f"视频分片文件保存在: {output_dir}")
        return m3u8_path

    except ffmpeg.Error as e:
        if e.stderr:
            print(f"转换失败: {e.stderr.decode()}")
        else:
            print("转换失败，未收到标准错误输出")
        return None
    except Exception as e:
        print(f"转换过程中发生错误: {str(e)}")
        return None


def rename_video(video_path, watermark_text, output_file):
    """
    重命名视频文件
    :param video_path: 视频路径
    :param watermark_text: 水印文本（用于输出文件名）
    :param output_file: 输出文件夹路径
    :return: 新视频路径
    """
    try:
        # 规范化输入路径
        video_path = os.path.normpath(video_path)
        output_file = os.path.normpath(output_file)
        
        # 构建新的输出路径
        output_path = os.path.join(output_file, watermark_text + ".mp4")
        # 规范化输出路径
        output_path = os.path.normpath(output_path)

        # 直接重命名文件
        os.rename(video_path, output_path)

        print("视频重命名完成，输出文件：" + output_path)
        return output_path
    except Exception as e:
        print(f"重命名失败: {str(e)}")
        return None


def image_to_vertical_video(image_path, output_dir, watermark_text, ffmpeg_path, duration=2, width=1920, height=1080):
    """
    将单张图片转换指定时长的MP4视频，支持自定义输出分辨率（默认 1920x1080）
    :param image_path: 图片路径
    :param output_dir: 输出目录
    :param watermark_text: 用于输出文件名的水印文本
    :param ffmpeg_path: ffmpeg可执行文件路径
    :param duration: 视频时长（秒），默认3秒
    :param width: 输出视频宽度，默认1920（自动调整为偶数，避免编码问题）
    :param height: 输出视频高度，默认1080（自动调整为偶数，避免编码问题）
    :return: 输出视频路径
    """
    output_path = os.path.join(output_dir, watermark_text + ".mp4")

    # 保证宽高为偶数值，避免 yuv420p 编码时出现问题，也降低缩放后略大于目标导致 pad 失败的概率
    if width % 2 != 0:
        width -= 1
    if height % 2 != 0:
        height -= 1

    try:
        # 使用ffmpeg将单张图片转换为指定分辨率视频，等比缩放优先保留完整画面，空白区域填充白色
        ffmpeg.input(image_path, loop=1, t=duration).output(
            output_path,
            vcodec='libx264',
            vf=(
                f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:({width}-iw)/2:({height}-ih)/2:white"
            ),
            pix_fmt='yuv420p',
            r=30
        ).run(cmd=ffmpeg_path, capture_stdout=True, capture_stderr=True)

        print("图片已转换为视频，输出文件：" + output_path)
        return output_path
    except ffmpeg.Error as e:
        if e.stderr:
            print(f"图片转视频失败: {e.stderr.decode()}")
        else:
            print("图片转视频失败，未收到标准错误输出")
    except Exception as e:
        print(f"图片转视频过程中发生错误: {str(e)}")

    return None


def test_image_to_vertical_video():
    """
    简单测试函数：将项目内的一张示例图片转换为竖屏视频。
    手动运行该函数前，请确保本地 ffmpeg 可用。
    """
    # 项目根目录
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    # ffmpeg 可执行文件路径（按当前项目结构）
    ffmpeg_path = os.path.join(base_dir, "lib", "ffmpeg", "bin", "ffmpeg.exe")

    # 使用项目自带的一张示例图片
    image_path = os.path.join(base_dir, "assets", "img", "封面(Java).png")

    # 输出目录（桌面上的测试目录）
    output_dir = get_desktop_path("image_to_vertical_video_test")
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    watermark_text = "image_to_vertical_video_demo"

    try:
        result = image_to_vertical_video(
            image_path,
            output_dir,
            watermark_text,
            ffmpeg_path,
            duration=2,
            width=1920,
            height=1355
        )
        print(f"测试完成，输出视频路径: {result}")
        return result
    except Exception as e:
        print(f"测试 image_to_vertical_video 时发生错误: {str(e)}")


def test_watermark_compress_ffmpeg():
    """
    简单测试：将两段视频（示例使用同一个源视频）拼接，第二段叠加水印，分辨率以首个视频为准。
    运行前请确认示例视频、图片及 ffmpeg 路径有效。
    """
    # 项目根目录
    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    # ffmpeg 可执行文件路径
    ffmpeg_path = os.path.join(base_dir, "lib", "ffmpeg", "bin", "ffmpeg.exe")

    # 示例视频：先生成一段图片转视频，再拼接示例视频
    sample_video = os.path.join(base_dir, "assets", "img", "基于SpringBoot和Vue的高校竞赛管理系统.mp4")
    image_video = test_image_to_vertical_video()

    # 若图片转视频失败，直接终止测试，避免将 None 传入后续流程
    if not image_video:
        print("图片转视频失败，终止 watermark_compress_ffmpeg 测试。")
        return

    videos = [image_video, sample_video]

    # 输出目录
    output_dir = get_desktop_path("watermark_compress_test")
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    watermark_text = "watermark_compress_demo"

    try:
        result = watermark_compress_ffmpeg(
            watermark_text=watermark_text,
            videos=videos,
            output_file=output_dir,
            ffmpeg_path=ffmpeg_path,
            bitrate="800k",
            # 固定输出分辨率（可根据需要调整）
            target_resolution="1920x1354",
        )
        print(f"测试完成，输出文件路径: {result}")
    except Exception as e:
        print(f"测试 watermark_compress_ffmpeg 时发生错误: {str(e)}")


if __name__ == "__main__":
    test_watermark_compress_ffmpeg()
