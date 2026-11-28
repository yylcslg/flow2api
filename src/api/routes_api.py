"""OpenAI 兼容的视频生成接口 (/v1/videos)。"""

import asyncio
import uuid
from datetime import datetime
from typing import List

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from ..core.auth import verify_api_key_flexible
from ..core.logger import debug_logger
from ..core.models import ChatCompletionRequest, ChatMessage, VideoRequest
from .model_relate import build_video_model_name
from .routes import create_chat_completion
from .video_entity import (
    VIDEO_JOB_COMPLETED,
    VIDEO_JOB_FAILED,
    VIDEO_JOB_IN_PROGRESS,
    ResponseBody,
    VideoJob,
    _video_tasks,
    _video_job_to_dict,
    _to_image_data_uri,
    _extract_video_url,
)

router = APIRouter()


@router.post("/v1/videos")
async def create_video(
    payload: VideoRequest,
    raw_request: Request,
    api_key: str = Depends(verify_api_key_flexible),
):
    job_id =str(uuid.uuid4())
    model_name = build_video_model_name(payload.model, payload.size, payload.aspect_ratio, payload.images)
    debug_logger.log_info(f"[VIDEO] 转换后模型名: {model_name}")
    print(f"[VIDEO] 转换后模型名: {model_name}", flush=True)

    asyncio.create_task(adapt_chat_completion(job_id, model_name, payload, raw_request))

    job = VideoJob(
        id=job_id,
        status=VIDEO_JOB_IN_PROGRESS,
        model=model_name or "",
        prompt=payload.prompt,
        aspect=payload.aspect_ratio or "",
        created_at=datetime.now(),
    )
    _video_tasks[job_id] = job

    body = ResponseBody(status=200, code=0, data=_video_job_to_dict(job))
    return JSONResponse(content=body.to_dict())
   


async def adapt_chat_completion(
    job_id: str,
    model_name: str,
    videoRequest: VideoRequest,
    raw_request: Request,
):
    content: List[dict] = [{"type": "text", "text": videoRequest.prompt}]
    for image in videoRequest.images or []:
        content.append(
            {"type": "image_url", "image_url": {"url": await _to_image_data_uri(image)}}
        )

    chat_request = ChatCompletionRequest(
        model=model_name,
        messages=[ChatMessage(role="user", content=content)],
        stream=True,
    )

    response = await create_chat_completion(chat_request, raw_request, "")

    content_url = await _extract_video_url(response)

    job = _video_tasks.get(job_id)
    if job is not None:
        job.content_url = content_url
        job.file_path  = content_url
        job.status = VIDEO_JOB_COMPLETED if content_url else VIDEO_JOB_FAILED
        job.completed_at = datetime.now()


@router.get("/v1/videos/{task_id}")
async def get_video(
    task_id: str,
    api_key: str = Depends(verify_api_key_flexible),
):
    """查询视频生成任务状态与结果。"""
    if not task_id:
        body = ResponseBody(
            status=400,
            code=400,
            message="task_id 不能为空",
        )
        return JSONResponse(content=body.to_dict(), status_code=400)

    job = _video_tasks.get(task_id)
    if job is None:
        body = ResponseBody(
            status=404,
            code=404,
            message=f"视频任务不存在: {task_id}",
        )
        return JSONResponse(content=body.to_dict(), status_code=404)

    body = ResponseBody(status=200, code=0, data=_video_job_to_dict(job))
    return JSONResponse(content=body.to_dict())
