"""Video translation endpoint."""

import logging
import os
import shutil
import tempfile
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from ..services import video_translate as vt_service

logger = logging.getLogger(__name__)

router = APIRouter()

UPLOAD_CHUNK_SIZE = 1024 * 1024  # 1 MB

# Video file extensions we accept
ALLOWED_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".wmv"}


@router.post("/video-translate")
async def translate_video_endpoint(
    file: UploadFile = File(...),
    source_language: str = Form("en"),
    target_language: str = Form("zh"),
    tts_engine: str = Form("kokoro"),
):
    """
    Translate a video from one language to another.

    - Uploads a video file
    - Extracts and transcribes the audio (STT)
    - Translates the text to the target language (LLM)
    - Generates new speech in the target language (TTS)
    - Merges the translated audio with the original video

    Returns the translated video file.
    """
    # Validate file extension
    suffix = Path(file.filename or "video.mp4").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported video format '{suffix}'. "
            f"Allowed: {sorted(ALLOWED_EXTENSIONS)}",
        )

    # Read uploaded file
    chunks = []
    while chunk := await file.read(UPLOAD_CHUNK_SIZE):
        chunks.append(chunk)
    video_bytes = b"".join(chunks)

    if not video_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    # Save to temp file
    tmp_dir = tempfile.mkdtemp(prefix="vtranslate_")
    input_path = os.path.join(tmp_dir, f"input{suffix}")
    try:
        with open(input_path, "wb") as f:
            f.write(video_bytes)

        # Run translation pipeline
        result = await vt_service.translate_video(
            video_path=input_path,
            source_language=source_language,
            target_language=target_language,
            tts_engine=tts_engine,
        )

        output_path = result["output_video"]
        output_name = f"translated_{file.filename or 'video'}{suffix}"

        return FileResponse(
            path=output_path,
            media_type="video/mp4",
            filename=output_name,
            headers={
                "X-Transcript": result["transcript"][:500],
                "X-Translation": result["translation"][:500],
                "X-Original-Duration": str(result["original_duration"]),
                "X-Translated-Duration": str(result["translated_duration"]),
            },
        )

    except Exception as e:
        logger.exception("Video translation failed")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup input temp file (output is cleaned by FileResponse)
        shutil.rmtree(tmp_dir, ignore_errors=True)
