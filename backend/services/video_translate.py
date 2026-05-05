"""
Video translation service — sentence-aware chunking with chunked STT.

Approach:
1. Split audio into 30-second chunks for Whisper (workaround for #609)
2. Transcribe each chunk, collect segments with timestamps
3. Split full transcript at sentence boundaries
4. Translate each sentence → TTS → speed-adjust (0.7x~1.5x)
5. Assemble translated audio and merge with video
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


def _get_captures_dir() -> Path:
    return config.get_captures_dir()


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
        logger.warning("[vtranslate] Direct extraction failed, using resample fallback")
        await _run_ffmpeg([
            FFMPEG, "-y", "-i", video_path,
            "-vn", "-af", f"aresample={sr}",
            "-acodec", "pcm_s16le", "-ac", "1",
            output_wav,
        ])


async def _split_audio_chunks(audio_path: str, tmp_dir: str, chunk_sec: int = CHUNK_SECONDS) -> list[dict]:
    """
    Split audio into fixed-duration chunks for Whisper processing.
    Returns list of {"path": str, "start": float, "duration": float}.
    """
    duration = await _get_duration(audio_path)
    chunks = []
    start = 0.0
    idx = 0

    while start < duration:
        chunk_dur = min(chunk_sec, duration - start)
        chunk_path = os.path.join(tmp_dir, f"chunk_{idx:03d}.wav")

        await _run_ffmpeg([
            FFMPEG, "-y",
            "-i", audio_path,
            "-ss", str(start),
            "-t", str(chunk_dur),
            "-acodec", "pcm_s16le",
            chunk_path,
        ])

        chunks.append({"path": chunk_path, "start": start, "duration": chunk_dur})
        start += chunk_sec
        idx += 1

    logger.info("[vtranslate] Split audio into %d chunks", len(chunks))
    return chunks


async def _transcribe_chunked(audio_path: str, language: str, tmp_dir: str) -> list[dict]:
    """
    Transcribe audio by splitting into 30-second chunks.
    Returns list of {"start": float, "end": float, "text": str}.
    """
    stt = get_stt_backend()
    chunks = await _split_audio_chunks(audio_path, tmp_dir)
    all_segments = []

    for i, chunk in enumerate(chunks):
        transcript = await stt.transcribe(chunk["path"], language)
        if transcript.strip():
            all_segments.append({
                "start": chunk["start"],
                "end": chunk["start"] + chunk["duration"],
                "text": transcript.strip(),
            })
            logger.info("[vtranslate] Chunk %d (%.1fs): %s",
                        i, chunk["start"], transcript[:80])

    return all_segments


def _split_into_sentences(text: str) -> list[str]:
    """Split text into sentences at natural boundaries."""
    parts = re.split(r'(?<=[.!?。！？])\s+', text.strip())
    return [p.strip() for p in parts if p.strip()]


async def _translate_text(text: str, source_lang: str, target_lang: str) -> str:
    llm = get_llm_backend()
    if not llm.is_loaded():
        await llm.load_model("0.6B")
    system_prompt = (
        f"You are a professional translator. "
        f"Translate the following text from {source_lang} to {target_lang}. "
        f"Preserve the original meaning, tone, and style. "
        f"Output ONLY the translated text, nothing else."
    )
    return (await llm.generate(
        prompt=text, system=system_prompt, max_tokens=2048, temperature=0.3,
    )).strip()


async def _generate_speech(text: str, output_wav: str, engine: str, language: str) -> None:
    tts_backend = get_tts_backend_for_engine(engine)
    audio_array, sample_rate = await tts_backend.generate(
        text=text, voice_prompt={}, language=language,
    )
    sf.write(output_wav, audio_array, sample_rate)


async def _change_audio_speed(input_wav: str, output_wav: str, target_duration: float) -> None:
    """Adjust audio speed within natural limits (0.7x ~ 1.5x)."""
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

    await _run_ffmpeg([
        FFMPEG, "-y", "-i", input_wav,
        "-filter:a", ",".join(filters),
        output_wav,
    ])


async def translate_video(
    *,
    video_path: str,
    source_language: str,
    target_language: str,
    tts_engine: str = "kokoro",
    voice_profile_id: Optional[str] = None,
) -> dict:
    """
    End-to-end video translation with chunked STT and sentence-aware TTS.
    """
    work_id = str(uuid.uuid4())
    tmp_dir = str(_get_captures_dir() / f"vtranslate_{work_id}")
    os.makedirs(tmp_dir, exist_ok=True)

    try:
        total_duration = await _get_duration(video_path)
        logger.info("[vtranslate] Video duration: %.1fs", total_duration)

        # Step 1: Extract audio for STT
        stt_wav = os.path.join(tmp_dir, "full_audio_16k.wav")
        await _extract_audio(video_path, stt_wav, sr=16000)

        # Step 2: Transcribe in 30s chunks (workaround for Whisper #609)
        logger.info("[vtranslate] Step 1/4: Transcribing in chunks")
        segments = await _transcribe_chunked(stt_wav, source_language, tmp_dir)
        full_transcript = " ".join(s["text"] for s in segments)
        logger.info("[vtranslate] Got %d segments, total %d chars",
                     len(segments), len(full_transcript))

        # Step 3: Translate each segment
        logger.info("[vtranslate] Step 2/4: Translating %d segments", len(segments))
        translations = []
        for i, seg in enumerate(segments):
            if not seg["text"].strip():
                translations.append("")
                continue
            t = await _translate_text(seg["text"], source_language, target_language)
            translations.append(t)
            logger.info("[vtranslate]   [%d] %s -> %s", i, seg["text"][:60], t[:60])

        full_translation = " ".join(translations)

        # Step 4: Generate TTS for each segment
        logger.info("[vtranslate] Step 3/4: Generating TTS for %d segments", len(segments))
        tts_chunks = []
        tts_sr = 24000

        for i, (seg, trans) in enumerate(zip(segments, translations)):
            seg_duration = seg["end"] - seg["start"]

            if not trans.strip() or seg_duration <= 0:
                n_samples = int(seg_duration * tts_sr)
                tts_chunks.append(np.zeros(n_samples, dtype=np.float32))
                continue

            # Generate TTS
            tts_wav = os.path.join(tmp_dir, f"tts_{i:03d}.wav")
            await _generate_speech(trans, tts_wav, tts_engine, target_language)

            # Speed-adjust within limits
            adj_wav = os.path.join(tmp_dir, f"adj_{i:03d}.wav")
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
            logger.info("[vtranslate]   [%d] TTS done (%.1fs)", i, len(audio) / tts_sr)

        # Step 5: Concatenate and merge
        logger.info("[vtranslate] Step 4/4: Assembling")
        full_audio = np.concatenate(tts_chunks) if tts_chunks else np.array([], dtype=np.float32)
        translated_wav = os.path.join(tmp_dir, "translated_full.wav")
        sf.write(translated_wav, full_audio, tts_sr)

        output_name = f"translated_{Path(video_path).name}"
        output_path = os.path.join(tmp_dir, output_name)
        await _run_ffmpeg([
            FFMPEG, "-y",
            "-i", video_path,
            "-i", translated_wav,
            "-c:v", "copy",
            "-map", "0:v:0", "-map", "1:a:0",
            "-shortest",
            output_path,
        ])

        return {
            "output_video": output_path,
            "transcript": full_transcript,
            "translation": full_translation,
            "original_duration": total_duration,
            "translated_duration": await _get_duration(output_path),
        }

    except Exception:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        raise
