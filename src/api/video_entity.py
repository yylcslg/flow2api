"""视频生成任务的内存数据结构与存储。"""

import base64
import json
import mimetypes
import re
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any, Dict, Optional

from fastapi.responses import StreamingResponse

from .routes import retrieve_image_data

# 视频任务状态：queued / in_progress / completed / failed
VIDEO_JOB_IN_PROGRESS = "in_progress"
VIDEO_JOB_COMPLETED = "completed"
VIDEO_JOB_FAILED = "failed"


@dataclass
class VideoJob:
    """视频生成任务（对应 Go 侧 VideoJob 结构）。"""

    id: str
    status: str
    model: str
    prompt: str
    aspect: str
    created_at: datetime
    content_url: str = ""
    completed_at: Optional[datetime] = None
    conversation_id: str = ""
    file_path: str = ""
    bytes: int = 0
    message: str = ""
    remaining: str = ""


_video_tasks: Dict[str, VideoJob] = {}


@dataclass
class ResponseBody:
    """通用响应体（对应 Go 侧 ResponseBody 结构）。"""

    request_id: Optional[str] = None
    status: int = 0
    code: int = 0
    message: Optional[str] = None
    data: Any = None

    def to_dict(self) -> Dict[str, Any]:
        """转为 dict，等价于 Go 的 json omitempty 行为。"""
        result: Dict[str, Any] = {"status": self.status, "code": self.code}
        if self.request_id:
            result["request_id"] = self.request_id
        if self.message:
            result["message"] = self.message
        if self.data is not None:
            result["data"] = self.data
        return result

def _video_job_to_dict(job: VideoJob) -> Dict[str, Any]:
    """将 VideoJob 转为可 JSON 序列化的 dict。"""
    data = asdict(job)
    for key, value in data.items():
        if isinstance(value, datetime):
            data[key] = value.isoformat()
    return data

    
_VIDEO_SRC_RE = re.compile(r"<video[^>]*\bsrc=['\"]([^'\"]+)['\"]")




async def _to_image_data_uri(image: str) -> str:
    """图片地址若是 http(s) URL，则下载并转为 data URI；否则原样返回。"""
    if not image.startswith(("http://", "https://")):
        return image

    image_bytes = await retrieve_image_data(image)
    if not image_bytes:
        return image

    mime_type = mimetypes.guess_type(image.split("?")[0])[0] or "image/jpeg"
    encoded = base64.b64encode(image_bytes).decode()
    return f"data:{mime_type};base64,{encoded}"


async def _extract_video_url(response: StreamingResponse) -> str:
    """消费流式响应，提取最终视频地址。"""
    content_url = ""
    async for raw_chunk in response.body_iterator:
        chunk = raw_chunk.decode() if isinstance(raw_chunk, bytes) else raw_chunk
        for line in chunk.splitlines():
            if not line.startswith("data: "):
                continue
            data = line[len("data: "):].strip()
            if not data or data == "[DONE]":
                continue
            choices = json.loads(data).get("choices") or []
            if not choices:
                continue
            text = (choices[0].get("delta") or {}).get("content") or ""
            match = _VIDEO_SRC_RE.search(text)
            if match:
                content_url = match.group(1)
    return content_url
