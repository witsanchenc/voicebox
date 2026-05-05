"""
Chunked STT — workaround for Whisper's 30-second limit (issue #609).

Splits long audio into overlapping 28-second chunks, transcribes each,
and deduplicates overlapping text at boundaries.
"""

import logging
import os
import tempfile
from pathlib import Path
from typing import Callable, Awaitable

import numpy as np
import soundfile as sf

logger = logging.getLogger(__name__)

CHUNK_SECONDS = 28  # Safe margin under Whisper's 30s limit
OVERLAP_SECONDS = 4  # Overlap between chunks for deduplication


def _load_audio_samples(path: str, sr: int = 16000) -> tuple[np.ndarray, int]:
    """Load audio as mono float32 at given sample rate."""
    import librosa
    audio, _ = librosa.load(path, sr=sr, mono=True)
    return audio, sr


def _split_chunks(
    audio: np.ndarray,
    sr: int,
    chunk_sec: int = CHUNK_SECONDS,
    overlap_sec: int = OVERLAP_SECONDS,
) -> list[tuple[np.ndarray, float]]:
    """
    Split audio into overlapping chunks.
    Returns list of (chunk_audio, start_time_seconds).
    """
    chunk_samples = chunk_sec * sr
    overlap_samples = overlap_sec * sr
    step_samples = chunk_samples - overlap_samples
    total_samples = len(audio)

    chunks = []
    start = 0
    while start < total_samples:
        end = min(start + chunk_samples, total_samples)
        chunk = audio[start:end]
        start_time = start / sr
        chunks.append((chunk, start_time))
        start += step_samples

    return chunks


def _save_chunk(audio: np.ndarray, sr: int, path: str) -> None:
    """Save audio chunk to a temp WAV file."""
    sf.write(path, audio, sr, format="WAV")


def _deduplicate_text(prev_text: str, curr_text: str, overlap_ratio: float) -> str:
    """
    Remove duplicated text at the boundary between two chunks.

    The overlap region is roughly `overlap_ratio` of the previous chunk.
    We look for repeated words/phrases at the end of prev_text and
    start of curr_text, and remove the duplicate.
    """
    if not prev_text or not curr_text:
        return curr_text

    prev_words = prev_text.split()
    curr_words = curr_text.split()

    if not prev_words or not curr_words:
        return curr_text

    # Check for overlap by trying different overlap lengths
    # The overlap is roughly overlap_ratio * len(prev_words)
    max_overlap = min(len(prev_words), len(curr_words),
                      int(len(prev_words) * overlap_ratio) + 5)

    best_overlap = 0
    for overlap_len in range(1, max_overlap + 1):
        prev_suffix = prev_words[-overlap_len:]
        curr_prefix = curr_words[:overlap_len]
        if prev_suffix == curr_prefix:
            best_overlap = overlap_len

    if best_overlap > 0:
        logger.debug("Dedup: removed %d overlapping words", best_overlap)
        return " ".join(curr_words[best_overlap:])

    return curr_text


async def chunked_transcribe(
    audio_path: str,
    transcribe_fn: Callable[[str], Awaitable[str]],
    language: str | None = None,
) -> str:
    """
    Transcribe long audio by splitting into overlapping chunks.

    Args:
        audio_path: Path to the audio file.
        transcribe_fn: Async function that transcribes a single audio file.
            Signature: async (path: str) -> str
        language: Optional language hint (for logging only; passed to transcribe_fn
            if it accepts a language parameter — but here we assume the caller
            handles language via the underlying model).

    Returns:
        Full transcribed text with overlapping duplicates removed.
    """
    audio, sr = _load_audio_samples(audio_path)
    duration = len(audio) / sr

    if duration <= CHUNK_SECONDS + 2:
        # Short audio — no chunking needed
        return await transcribe_fn(audio_path)

    chunks = _split_chunks(audio, sr)
    logger.info("[chunked_stt] Split %.1fs audio into %d chunks (overlap=%ds)",
                duration, len(chunks), OVERLAP_SECONDS)

    all_texts = []
    prev_text = ""

    with tempfile.TemporaryDirectory(prefix="chunked_stt_") as tmp_dir:
        for i, (chunk_audio, start_time) in enumerate(chunks):
            chunk_path = os.path.join(tmp_dir, f"chunk_{i:03d}.wav")
            _save_chunk(chunk_audio, sr, chunk_path)

            text = await transcribe_fn(chunk_path)
            text = text.strip()

            if not text:
                continue

            # Deduplicate overlapping text
            if prev_text and i > 0:
                overlap_ratio = OVERLAP_SECONDS / CHUNK_SECONDS
                deduped = _deduplicate_text(prev_text, text, overlap_ratio)
                if deduped:
                    all_texts.append(deduped)
                    prev_text = text  # Keep original for next dedup
                else:
                    # Entirely duplicate — skip
                    logger.debug("[chunked_stt] Chunk %d was entirely duplicate", i)
            else:
                all_texts.append(text)
                prev_text = text

            logger.info("[chunked_stt] Chunk %d (%.1fs): %s",
                        i, start_time, text[:100])

    return " ".join(all_texts)
