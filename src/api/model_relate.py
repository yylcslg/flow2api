"""生成图片模型名称的通用方法。

根据基础模型名 + 尺寸比例 + 画质，组合出内部使用的完整模型名称。

示例:
    build_image_model_name("gemini-3.0-pro-image", "16:9", "high")
    → "gemini-3.0-pro-image-landscape-4k"
"""

from typing import List, Optional

# size（宽高比）→ 模型名后缀
SIZE_NAME_MAP = {
    "3:4": "three-four",
    "4:3": "four-three",
    "1:1": "square",
    "16:9": "landscape",
    "9:16": "portrait",
}

# quality（画质）→ 模型名后缀，low 为空表示不拼接
QUALITY_NAME_MAP = {
    "low": "",
    "medium": "2k",
    "high": "4k",
}

# size / quality 未命中 map 时的默认值
DEFAULT_SIZE_SUFFIX = "square"
DEFAULT_QUALITY_SUFFIX = "2k"

# 所有已映射的后缀（忽略空字符串），用于判断模型名是否已经包含
KNOWN_SUFFIXES = tuple(
    suffix
    for suffix in (*SIZE_NAME_MAP.values(), *QUALITY_NAME_MAP.values())
    if suffix
)


def build_image_model_name(
    modelname: str,
    size: Optional[str] = None,
    quality: Optional[str] = None,
) -> str:
    """组合生成图片模型的完整名称。

    Args:
        modelname: 基础模型名，如 "gemini-3.0-pro-image"
        size: 尺寸比例，如 "3:4"、"4:3"、"1:1"、"16:9"、"9:16"
        quality: 画质，取值 low / medium / high

    Returns:
        用 "-" 连接后的模型名；quality 为 low 时不拼接画质后缀。
        若 modelname 已包含 size / quality 对应后缀，则原样返回。
    """
    if any(suffix in modelname for suffix in KNOWN_SUFFIXES):
        return modelname

    parts = [modelname]

    size_suffix = SIZE_NAME_MAP.get((size or "").strip(), DEFAULT_SIZE_SUFFIX)
    if size_suffix:
        parts.append(size_suffix)

    quality_suffix = QUALITY_NAME_MAP.get(
        (quality or "").strip().lower(), DEFAULT_QUALITY_SUFFIX
    )
    if quality_suffix:
        parts.append(quality_suffix)

    return "-".join(parts)


# videosize（视频时长）→ 模型名后缀
VIDEO_SIZE_MAP = {
    "4s": "4s",
    "6s": "6s",
    "8s": "8s",
}

# aspect_ratio（分辨率）→ 模型名后缀
VIDEO_ASPECT_RATIO_MAP = {
    "1280x720": "landscape",
    "720x1280": "portrait",
}

# videosize / aspect_ratio 未命中 map 时的默认值
DEFAULT_VIDEO_SIZE_SUFFIX = "8s"
DEFAULT_VIDEO_ASPECT_SUFFIX = "landscape"

# 所有已映射的视频后缀（忽略空字符串），用于判断模型名是否已经包含
VIDEO_KNOWN_SUFFIXES = tuple(
    suffix
    for suffix in (*VIDEO_SIZE_MAP.values(), *VIDEO_ASPECT_RATIO_MAP.values())
    if suffix
)


def build_video_model_name(
    modelname: str,
    videosize: Optional[str] = None,
    aspect_ratio: Optional[str] = None,
    images: Optional[List[str]] = None,
) -> str:
    """组合生成视频模型的完整名称。

    Args:
        modelname: 基础模型名，如 "veo_3_1_t2v_fast"
        videosize: 视频时长，取值 4s / 6s / 8s，默认 8s
        aspect_ratio: 分辨率，如 "1280x720"、"720x1280"，默认 landscape
        images: 参考图列表，最多 3 张；数量大于 1 时在模型名后拼接 r2v

    Returns:
        用 "-" 连接后的模型名；若 modelname 已包含 videosize / aspect_ratio
        对应后缀，则原样返回。

    Raises:
        ValueError: images 数量超过 3 张
    """
    if any(suffix in modelname for suffix in VIDEO_KNOWN_SUFFIXES):
        return modelname

    parts = [modelname]

    if images:
        if len(images) > 3:
            raise ValueError("images 最多支持 3 张")
        if len(images) >= 1:
            parts.append("r2v")

    size_suffix = VIDEO_SIZE_MAP.get(
        (videosize or "").strip().lower(), DEFAULT_VIDEO_SIZE_SUFFIX
    )
    parts.append(size_suffix)

    aspect_suffix = VIDEO_ASPECT_RATIO_MAP.get(
        (aspect_ratio or "").strip().lower(), DEFAULT_VIDEO_ASPECT_SUFFIX
    )
    parts.append(aspect_suffix)

    return "-".join(parts)
