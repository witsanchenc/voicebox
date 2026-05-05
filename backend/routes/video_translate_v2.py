"""Video translation v2 — multi-step REST endpoints."""

import asyncio
import json
import logging
import os
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from ..services import video_translate_pipeline as pipeline

logger = logging.getLogger(__name__)

router = APIRouter()

ALLOWED_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".wmv"}
UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1 MB


# ── Request / Response models ────────────────────────────────────────────

class UploadResponse(BaseModel):
    work_id: str
    duration: float
    filename: str


class SegmentResponse(BaseModel):
    start: float
    end: float
    text: str


class SegmentsResponse(BaseModel):
    segments: list[SegmentResponse]


class TranslationSegmentResponse(BaseModel):
    start: float
    end: float
    original: str
    translated: str


class TranslationsResponse(BaseModel):
    translations: list[TranslationSegmentResponse]


class UpdateTranslationRequest(BaseModel):
    index: int
    text: str


class GenerateResponse(BaseModel):
    output_video: str
    transcript: str
    translation: str
    original_duration: float
    translated_duration: float


# ── Endpoints ────────────────────────────────────────────────────────────

@router.post("/v2/video-translate/upload", response_model=UploadResponse)
async def upload_video(
    file: UploadFile = File(...),
):
    """Upload a video file and extract audio for STT."""
    suffix = Path(file.filename or "video.mp4").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported video format '{suffix}'. Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    chunks = []
    while chunk := await file.read(UPLOAD_CHUNK_SIZE):
        chunks.append(chunk)
    video_bytes = b"".join(chunks)

    if not video_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    try:
        result = await pipeline.step_upload(video_bytes, file.filename or "video.mp4")
        return UploadResponse(**result)
    except Exception as e:
        logger.exception("Video upload failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/v2/video-translate/{work_id}/segments", response_model=SegmentsResponse)
async def get_segments(
    work_id: str,
    source_language: str = "en",
):
    """Run STT transcription on the uploaded video. Returns segments with timestamps."""
    work_dir = pipeline._work_dir(work_id)
    if not work_dir.exists():
        raise HTTPException(status_code=404, detail=f"Work {work_id} not found")

    try:
        result = await pipeline.step_transcribe(work_id, source_language)
        return SegmentsResponse(
            segments=[SegmentResponse(**s) for s in result["segments"]]
        )
    except Exception as e:
        logger.exception("Transcription failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/v2/video-translate/{work_id}/translate", response_model=TranslationsResponse)
async def translate_segments(
    work_id: str,
    source_language: str = "en",
    target_language: str = "zh",
):
    """Translate all segments via LLM. Returns translations."""
    work_dir = pipeline._work_dir(work_id)
    if not work_dir.exists():
        raise HTTPException(status_code=404, detail=f"Work {work_id} not found")

    try:
        result = await pipeline.step_translate(work_id, source_language, target_language)
        return TranslationsResponse(
            translations=[TranslationSegmentResponse(**t) for t in result["translations"]]
        )
    except Exception as e:
        logger.exception("Translation failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.patch("/v2/video-translate/{work_id}/translation", response_model=TranslationsResponse)
async def update_translation(
    work_id: str,
    body: UpdateTranslationRequest,
):
    """Update a single segment's translated text."""
    work_dir = pipeline._work_dir(work_id)
    if not work_dir.exists():
        raise HTTPException(status_code=404, detail=f"Work {work_id} not found")

    try:
        result = pipeline.update_translation(work_id, body.index, body.text)
        return TranslationsResponse(
            translations=[TranslationSegmentResponse(**t) for t in result["translations"]]
        )
    except FileNotFoundError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except IndexError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Update translation failed")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/v2/video-translate/{work_id}/generate")
async def generate_video(
    work_id: str,
    target_language: str = "zh",
    tts_engine: str = "kokoro",
):
    """Generate TTS and merge with video. Returns SSE progress stream.

    On completion, the final event contains the output video metadata.
    The actual video file is served via /v2/video-translate/{work_id}/download.
    """
    work_dir = pipeline._work_dir(work_id)
    if not work_dir.exists():
        raise HTTPException(status_code=404, detail=f"Work {work_id} not found")

    queue = await pipeline.subscribe_progress(work_id)

    async def event_stream():
        try:
            # Start generation in background
            gen_task = asyncio.create_task(
                pipeline.step_generate(work_id, target_language, tts_engine)
            )

            # Stream progress events
            while not gen_task.done():
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=30.0)
                    yield {
                        "event": "progress",
                        "data": json.dumps(event, default=str),
                    }
                except asyncio.TimeoutError:
                    yield {"event": "ping", "data": "{}"}

            # Get result (or raise)
            try:
                result = gen_task.result()
                yield {
                    "event": "complete",
                    "data": json.dumps({
                        "output_video": result["output_video"],
                        "transcript": result["transcript"],
                        "translation": result["translation"],
                        "original_duration": result["original_duration"],
                        "translated_duration": result["translated_duration"],
                    }),
                }
            except Exception as e:
                yield {
                    "event": "error",
                    "data": json.dumps({"error": str(e)}),
                }
        finally:
            pipeline.unsubscribe_progress(work_id, queue)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/v2/video-translate/{work_id}/preview")
async def preview_audio(
    work_id: str,
    type: str = "original",
):
    """Stream audio for preview. type=original|translated."""
    work_dir = pipeline._work_dir(work_id)
    if not work_dir.exists():
        raise HTTPException(status_code=404, detail=f"Work {work_id} not found")

    if type == "original":
        audio_path = str(work_dir / "audio_16k.wav")
    elif type == "translated":
        audio_path = str(work_dir / "translated_full.wav")
    else:
        raise HTTPException(status_code=400, detail=f"Invalid type: {type}. Use 'original' or 'translated'")

    if not os.path.exists(audio_path):
        raise HTTPException(status_code=404, detail=f"{type} audio not available yet")

    return FileResponse(
        path=audio_path,
        media_type="audio/wav",
        filename=f"{type}_audio.wav",
    )


@router.get("/v2/video-translate/{work_id}/download")
async def download_video(work_id: str):
    """Download the translated video."""
    work_dir = pipeline._work_dir(work_id)
    if not work_dir.exists():
        raise HTTPException(status_code=404, detail=f"Work {work_id} not found")

    result_path = work_dir / "result.json"
    if not result_path.exists():
        raise HTTPException(status_code=404, detail="Translation not complete yet")

    with open(result_path) as f:
        result = json.load(f)

    output_video = result.get("output_video", "")
    if not output_video or not os.path.exists(output_video):
        raise HTTPException(status_code=404, detail="Output video not found")

    return FileResponse(
        path=output_video,
        media_type="video/mp4",
        filename=f"translated_{Path(output_video).name}",
    )


@router.get("/v2/video-translate/{work_id}/status")
async def get_status(work_id: str):
    """Get the current status of a video translation work."""
    work_dir = pipeline._work_dir(work_id)
    if not work_dir.exists():
        raise HTTPException(status_code=404, detail=f"Work {work_id} not found")

    segments_path = work_dir / "segments.json"
    translations_path = work_dir / "translations.json"
    result_path = work_dir / "result.json"

    has_segments = segments_path.exists()
    has_translations = translations_path.exists()
    has_result = result_path.exists()

    # Determine step
    if has_result:
        step = "complete"
    elif has_translations:
        step = "translated"
    elif has_segments:
        step = "transcribed"
    else:
        step = "uploaded"

    # Load segments/translations if available
    segments = None
    translations = None
    if has_segments:
        with open(segments_path) as f:
            segments = json.load(f)
    if has_translations:
        with open(translations_path) as f:
            translations = json.load(f)

    result = None
    if has_result:
        with open(result_path) as f:
            result = json.load(f)

    return {
        "work_id": work_id,
        "step": step,
        "segments": segments,
        "translations": translations,
        "result": result,
    }


@router.delete("/v2/video-translate/{work_id}")
async def delete_work(work_id: str):
    """Clean up all files for a work."""
    work_dir = pipeline._work_dir(work_id)
    if not work_dir.exists():
        raise HTTPException(status_code=404, detail=f"Work {work_id} not found")

    pipeline.cleanup_work(work_id)
    return {"message": f"Work {work_id} cleaned up"}


@router.get("/v2/video-translate/works")
async def list_works():
    """List all active video translation works."""
    return {"works": pipeline.list_works()}
