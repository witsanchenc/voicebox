"""
Video translation pipeline — multi-step with intermediate state.

Unlike the monolithic video_translate service, this breaks the pipeline
into discrete steps so the UI can:
  1. Upload a video
  2. Transcribe (STT) → show transcript
  3. Translate → show translation (user can edit)
  4. Generate TTS + merge → produce final video

Each step stores intermediate results in a work directory under captures/.
"""

import asyncio
import json
import logging
import os
import re
import shutil
import uuid
from pathlib import Path
from typing import Optional

import numpy as np
import soundfile as sf

from .. import config
from ..backends import get_llm_backend, get_stt_backend, get_tts_backend_for_engine

logger = logging.getLogger(__name__)

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
CHUNK_SECONDS = 28  # Whisper's reliable window (safety margin under 30s)
MAX_SPEEDUP = 1.5
MAX_SLOWDOWN = 0.7

# ── In-memory progress tracking ──────────────────────────────────────────
# Maps work_id -> list of progress event dicts
_progress_store: dict[str, list[dict]] = {}
_progress_subscribers: dict[str, list[asyncio.Queue]] = {}


def _get_captures_dir() -> Path:
    return config.get_captures_dir()


def _work_dir(work_id: str) -> Path:
    return _get_captures_dir() / f"vtranslate_{work_id}"


def _emit_progress(work_id: str, event: dict) -> None:
    """Push a progress event to all subscribers for this work_id."""
    event.setdefault("timestamp", __import__("time").time())
    if work_id not in _progress_store:
        _progress_store[work_id] = []
    _progress_store[work_id].append(event)

    for q in _progress_subscribers.get(work_id, []):
        try:
            q.put_nowait(event)
        except asyncio.QueueFull:
            pass


async def subscribe_progress(work_id: str) -> asyncio.Queue:
    """Subscribe to progress events for a work_id. Returns an asyncio.Queue."""
    q: asyncio.Queue = asyncio.Queue(maxsize=100)
    if work_id not in _progress_subscribers:
        _progress_subscribers[work_id] = []
    _progress_subscribers[work_id].append(q)
    return q


def unsubscribe_progress(work_id: str, q: asyncio.Queue) -> None:
    """Unsubscribe from progress events."""
    subs = _progress_subscribers.get(work_id, [])
    if q in subs:
        subs.remove(q)


def get_progress_history(work_id: str) -> list[dict]:
    """Get all progress events for a work_id."""
    return _progress_store.get(work_id, [])


# ── FFmpeg helpers (reused from video_translate) ──────────────────────────

async def _run_ffmpeg(cmd: list[str]) -> None:
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    _, stderr = await proc.communicate()
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg failed (rc={proc.returncode}): {stderr.decode()[-500:]}")


async def _get_duration(path: str) -> float:
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", path]
    proc = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await proc.communicate()
    return float(json.loads(stdout.decode())["format"]["duration"])


async def _extract_audio(video_path: str, output_wav: str, sr: int = 16000) -> None:
    try:
        await _run_ffmpeg([
            FFMPEG, "-y", "-i", video_path,
            "-vn", "-acodec", "pcm_s16le", "-ar", str(sr), "-ac", "1",
            output_wav,
        ])
    except RuntimeError:
        logger.warning("[vtranslate-pipeline] Direct extraction failed, using resample fallback")
        await _run_ffmpeg([
            FFMPEG, "-y", "-i", video_path,
            "-vn", "-af", f"aresample={sr}",
            "-acodec", "pcm_s16le", "-ac", "1",
            output_wav,
        ])


async def _split_audio_chunks(audio_path: str, tmp_dir: str, chunk_sec: int = CHUNK_SECONDS) -> list[dict]:
    duration = await _get_duration(audio_path)
    chunks = []
    start = 0.0
    idx = 0
    while start < duration:
        chunk_dur = min(chunk_sec, duration - start)
        chunk_path = os.path.join(tmp_dir, f"chunk_{idx:03d}.wav")
        await _run_ffmpeg([
            FFMPEG, "-y", "-i", audio_path,
            "-ss", str(start), "-t", str(chunk_dur),
            "-acodec", "pcm_s16le", chunk_path,
        ])
        chunks.append({"path": chunk_path, "start": start, "duration": chunk_dur})
        start += chunk_sec
        idx += 1
    logger.info("[vtranslate-pipeline] Split audio into %d chunks", len(chunks))
    return chunks


def _split_into_sentences(text: str) -> list[str]:
    parts = re.split(r'(?<=[.!?。！？])\s+', text.strip())
    return [p.strip() for p in parts if p.strip()]


async def _change_audio_speed(input_wav: str, output_wav: str, target_duration: float) -> None:
    current_duration = await _get_duration(input_wav)
    if current_duration <= 0 or target_duration <= 0:
        shutil.copy(input_wav, output_wav)
        return
    tempo = current_duration / target_duration
    tempo = max(MAX_SLOWDOWN, min(MAX_SPEEDUP, tempo))
    filters = []
    t = tempo
    while t > 100.0:
        filters.append("atempo=100.0")
        t /= 100.0
    while t < 0.5:
        filters.append("atempo=0.5")
        t /= 0.5
    filters.append(f"atempo={t:.6f}")
    await _run_ffmpeg([FFMPEG, "-y", "-i", input_wav, "-filter:a", ",".join(filters), output_wav])


# ── Pipeline Steps ───────────────────────────────────────────────────────

async def step_upload(video_bytes: bytes, filename: str) -> dict:
    """Step 1: Save uploaded video, extract audio for STT.
    Returns {work_id, duration, filename}.
    """
    work_id = str(uuid.uuid4())
    work = _work_dir(work_id)
    os.makedirs(work, exist_ok=True)

    suffix = Path(filename).suffix or ".mp4"
    video_path = str(work / f"input{suffix}")
    with open(video_path, "wb") as f:
        f.write(video_bytes)

    duration = await _get_duration(video_path)

    # Extract audio for STT
    stt_wav = str(work / "audio_16k.wav")
    await _extract_audio(video_path, stt_wav, sr=16000)

    _emit_progress(work_id, {"step": "upload", "status": "complete", "duration": duration})

    return {
        "work_id": work_id,
        "duration": duration,
        "filename": filename,
    }


async def step_transcribe(work_id: str, source_language: str = "en") -> dict:
    """Step 2: Run chunked STT on extracted audio.
    Returns {segments: [{start, end, text}]}.
    """
    work = _work_dir(work_id)
    stt_wav = str(work / "audio_16k.wav")
    if not os.path.exists(stt_wav):
        raise FileNotFoundError(f"No extracted audio for work {work_id}")

    stt = get_stt_backend()
    chunks_dir = str(work / "stt_chunks")
    os.makedirs(chunks_dir, exist_ok=True)
    chunks = await _split_audio_chunks(stt_wav, chunks_dir)

    segments = []
    for i, chunk in enumerate(chunks):
        _emit_progress(work_id, {
            "step": "transcribe",
            "current": i + 1,
            "total": len(chunks),
            "message": f"Transcribing chunk {i + 1}/{len(chunks)}",
        })
        transcript = await stt.transcribe(chunk["path"], source_language)
        if transcript.strip():
            segments.append({
                "start": chunk["start"],
                "end": chunk["start"] + chunk["duration"],
                "text": transcript.strip(),
            })

    # Save segments
    segments_path = str(work / "segments.json")
    with open(segments_path, "w") as f:
        json.dump(segments, f, indent=2, ensure_ascii=False)

    _emit_progress(work_id, {"step": "transcribe", "status": "complete", "count": len(segments)})
    return {"segments": segments}


async def step_translate(
    work_id: str,
    source_language: str = "en",
    target_language: str = "zh",
) -> dict:
    """Step 3: Translate each segment via LLM.
    Returns {translations: [{start, end, original, translated}]}.
    """
    work = _work_dir(work_id)
    segments_path = str(work / "segments.json")
    if not os.path.exists(segments_path):
        raise FileNotFoundError(f"No segments for work {work_id}. Run transcribe first.")

    with open(segments_path) as f:
        segments = json.load(f)

    llm = get_llm_backend()
    if not llm.is_loaded():
        await llm.load_model("0.6B")

    system_prompt = (
        f"You are a professional translator. "
        f"Translate the following text from {source_language} to {target_language}. "
        f"Preserve the original meaning, tone, and style. "
        f"Output ONLY the translated text, nothing else."
    )

    translations = []
    for i, seg in enumerate(segments):
        _emit_progress(work_id, {
            "step": "translate",
            "current": i + 1,
            "total": len(segments),
            "message": f"Translating segment {i + 1}/{len(segments)}",
        })
        text = seg["text"].strip()
        if not text:
            translations.append({
                "start": seg["start"],
                "end": seg["end"],
                "original": "",
                "translated": "",
            })
            continue

        translated = (await llm.generate(
            prompt=text, system=system_prompt, max_tokens=2048, temperature=0.3,
        )).strip()

        translations.append({
            "start": seg["start"],
            "end": seg["end"],
            "original": text,
            "translated": translated,
        })

    # Save translations
    translations_path = str(work / "translations.json")
    with open(translations_path, "w") as f:
        json.dump(translations, f, indent=2, ensure_ascii=False)

    _emit_progress(work_id, {"step": "translate", "status": "complete", "count": len(translations)})
    return {"translations": translations}


def update_translation(work_id: str, index: int, translated_text: str) -> dict:
    """Step 3.5: Edit a single segment's translated text.
    Returns the updated translations list.
    """
    work = _work_dir(work_id)
    translations_path = str(work / "translations.json")
    if not os.path.exists(translations_path):
        raise FileNotFoundError(f"No translations for work {work_id}. Run translate first.")

    with open(translations_path) as f:
        translations = json.load(f)

    if index < 0 or index >= len(translations):
        raise IndexError(f"Segment index {index} out of range (0-{len(translations) - 1})")

    translations[index]["translated"] = translated_text

    with open(translations_path, "w") as f:
        json.dump(translations, f, indent=2, ensure_ascii=False)

    return {"translations": translations}


async def step_generate(
    work_id: str,
    target_language: str = "zh",
    tts_engine: str = "kokoro",
) -> dict:
    """Step 4: Generate TTS for each segment, speed-adjust, merge with video.
    Returns {output_video, transcript, translation, original_duration, translated_duration}.
    """
    work = _work_dir(work_id)
    translations_path = str(work / "translations.json")
    if not os.path.exists(translations_path):
        raise FileNotFoundError(f"No translations for work {work_id}. Run translate first.")

    with open(translations_path) as f:
        translations = json.load(f)

    # Find the input video
    input_video = None
    for p in work.iterdir():
        if p.name.startswith("input") and p.suffix in {".mp4", ".mkv", ".avi", ".mov", ".webm"}:
            input_video = str(p)
            break
    if not input_video:
        raise FileNotFoundError(f"No input video found for work {work_id}")

    total_duration = await _get_duration(input_video)
    tts_chunks = []
    tts_sr = 24000

    from ..backends import get_tts_backend_for_engine as _get_tts

    for i, trans in enumerate(translations):
        seg_duration = trans["end"] - trans["start"]
        _emit_progress(work_id, {
            "step": "generate_tts",
            "current": i + 1,
            "total": len(translations),
            "message": f"Generating TTS for segment {i + 1}/{len(translations)}",
        })

        text = trans.get("translated", "").strip()
        if not text or seg_duration <= 0:
            n_samples = int(seg_duration * tts_sr)
            tts_chunks.append(np.zeros(n_samples, dtype=np.float32))
            continue

        tts_backend = _get_tts(tts_engine)
        tts_wav = str(work / f"tts_{i:03d}.wav")
        audio_array, sample_rate = await tts_backend.generate(
            text=text, voice_prompt={}, language=target_language,
        )
        sf.write(tts_wav, audio_array, sample_rate)

        # Speed-adjust
        adj_wav = str(work / f"adj_{i:03d}.wav")
        tts_dur = await _get_duration(tts_wav)
        if tts_dur > 0:
            await _change_audio_speed(tts_wav, adj_wav, seg_duration)
        else:
            shutil.copy(tts_wav, adj_wav)

        # Load and pad
        audio, sr = sf.read(adj_wav)
        if sr != tts_sr:
            import librosa
            audio = librosa.resample(audio, orig_sr=sr, target_sr=tts_sr)
        audio = audio.astype(np.float32)

        target_samples = int(seg_duration * tts_sr)
        if len(audio) < target_samples:
            pad = np.zeros(target_samples - len(audio), dtype=np.float32)
            audio = np.concatenate([audio, pad])

        tts_chunks.append(audio)

    _emit_progress(work_id, {"step": "merge", "message": "Assembling final video"})

    # Concatenate TTS
    full_audio = np.concatenate(tts_chunks) if tts_chunks else np.array([], dtype=np.float32)
    translated_wav = str(work / "translated_full.wav")
    sf.write(translated_wav, full_audio, tts_sr)

    # Merge with video
    output_name = f"translated_{Path(input_video).name}"
    output_path = str(work / output_name)
    await _run_ffmpeg([
        FFMPEG, "-y",
        "-i", input_video, "-i", translated_wav,
        "-c:v", "copy",
        "-map", "0:v:0", "-map", "1:a:0",
        "-shortest", output_path,
    ])

    # Build full transcript/translation strings
    full_transcript = " ".join(t["original"] for t in translations)
    full_translation = " ".join(t["translated"] for t in translations)

    translated_duration = await _get_duration(output_path)

    result = {
        "output_video": output_path,
        "transcript": full_transcript,
        "translation": full_translation,
        "original_duration": total_duration,
        "translated_duration": translated_duration,
    }

    # Save result metadata
    result_path = str(work / "result.json")
    with open(result_path, "w") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)

    _emit_progress(work_id, {
        "step": "complete",
        "status": "complete",
        "output_video": output_path,
    })

    return result


def cleanup_work(work_id: str) -> None:
    """Remove all files for a work_id."""
    work = _work_dir(work_id)
    if work.exists():
        shutil.rmtree(work, ignore_errors=True)
    _progress_store.pop(work_id, None)
    _progress_subscribers.pop(work_id, None)


def list_works() -> list[dict]:
    """List all active work directories with metadata."""
    captures_dir = _get_captures_dir()
    works = []
    for p in sorted(captures_dir.iterdir(), key=os.path.getmtime, reverse=True):
        if p.name.startswith("vtranslate_") and p.is_dir():
            work_id = p.name[len("vtranslate_"):]
            result_path = p / "result.json"
            segments_path = p / "segments.json"
            translations_path = p / "translations.json"
            has_result = result_path.exists()
            has_segments = segments_path.exists()
            has_translations = translations_path.exists()
            works.append({
                "work_id": work_id,
                "has_result": has_result,
                "has_segments": has_segments,
                "has_translations": has_translations,
            })
    return works
