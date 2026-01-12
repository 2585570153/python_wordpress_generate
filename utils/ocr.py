"""
OCR 工具，基于 RapidOCR（ONNXRuntime）实现文字识别
"""
from __future__ import annotations

import logging
import os
from functools import lru_cache
from typing import List

from rapidocr_onnxruntime import RapidOCR

logger = logging.getLogger(__name__)


def _resolve_providers() -> List[str]:
    """
    根据配置决定 RapidOCR 使用的 ONNXRuntime Provider 列表
    """
    # 默认优先使用 GPU，未提供或不可用时会由 ONNXRuntime 自动回退到 CPU
    prefer_gpu = os.getenv("OCR_PREFER_GPU", "1") not in {"0", "false", "False"}
    providers: List[str] = ["CUDAExecutionProvider", "CPUExecutionProvider"] if prefer_gpu else ["CPUExecutionProvider"]
    return providers


@lru_cache(maxsize=1)
def _get_ocr_runner() -> RapidOCR:
    """
    初始化并缓存 RapidOCR 实例
    """
    backend = os.getenv("OCR_BACKEND", "rapidocr").lower()
    if backend != "rapidocr":
        raise ValueError(f"当前仅支持 rapidocr 后端，收到: {backend}")

    det_size_limit = max(640, int(os.getenv("OCR_DET_SIZE_LIMIT", 1280)))
    rec_batch_num = max(1, int(os.getenv("OCR_REC_BATCH_NUM", 6)))
    providers = _resolve_providers()

    logger.info(
        "OCR 使用 RapidOCR, det_size_limit=%s, rec_batch_num=%s, providers=%s",
        det_size_limit,
        rec_batch_num,
        providers,
    )
    return RapidOCR(det_size_limit=det_size_limit, rec_batch_num=rec_batch_num, providers=providers)


def extract_text_from_image(file_path: str) -> str:
    """
    使用 OCR 识别图片中的文字

    Args:
        file_path: 图片路径

    Returns:
        str: 识别到的文本（按行拼接）
    """
    runner = _get_ocr_runner()
    try:
        results, _ = runner(file_path)
    except Exception as exc:  # pragma: no cover - 依赖底层库
        raise ValueError(f"OCR识别失败: {exc}") from exc

    if not results:
        return ""

    normalized_lines: List[str] = []
    for item in results:
        if not isinstance(item, (list, tuple)) or len(item) < 2:
            continue
        text = item[1]
        if isinstance(text, str):
            text = text.strip()
            if text:
                normalized_lines.append(text)

    return "\n".join(normalized_lines).strip()


