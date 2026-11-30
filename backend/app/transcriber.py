from __future__ import annotations

import gc
import io
import math
import os
from pathlib import Path
import tempfile
import threading
from typing import Any, Dict, Optional

import av
import numpy as np

_MODEL_LOCK = threading.Lock()
_WHISPER_MODEL: Any = None


def get_whisper_model() -> Any:
    """Lazy-load and cache the local faster-whisper CPU model (no paid API keys required)."""
    global _WHISPER_MODEL
    if _WHISPER_MODEL is not None:
        return _WHISPER_MODEL

    with _MODEL_LOCK:
        if _WHISPER_MODEL is None:
            from faster_whisper import WhisperModel

            model_size = os.getenv("WHISPER_MODEL_SIZE", "base")
            _WHISPER_MODEL = WhisperModel(model_size, device="cpu", compute_type="int8")
    return _WHISPER_MODEL


def map_bcp47_to_whisper_lang(language: str) -> Optional[str]:
    prefix = (language or "en-IN").split("-")[0].strip().lower()
    supported = {
        "en", "hi", "kn", "ta", "te", "ml", "mr", "gu", "bn", "pa", "or", "as", "ur"
    }
    return prefix if prefix in supported else None


def _decode_audio_to_float32(file_path: str, sampling_rate: int = 16000) -> np.ndarray:
    """Decode browser audio (webm/ogg/wav) to mono 16kHz float32 numpy array safely across PyAV versions."""
    resampler = av.audio.resampler.AudioResampler(
        format="s16",
        layout="mono",
        rate=sampling_rate,
    )
    raw_buffer = io.BytesIO()
    with av.open(file_path, mode="r") as container:
        for frame in container.decode(audio=0):
            resampled_frames = resampler.resample(frame)
            if not isinstance(resampled_frames, list):
                resampled_frames = [resampled_frames]
            for res_frame in resampled_frames:
                if res_frame is not None:
                    raw_buffer.write(res_frame.to_ndarray().tobytes())
        # Flush resampler
        flushed = resampler.resample(None)
        if flushed:
            if not isinstance(flushed, list):
                flushed = [flushed]
            for res_frame in flushed:
                if res_frame is not None:
                    raw_buffer.write(res_frame.to_ndarray().tobytes())

    del resampler
    gc.collect()

    pcm = np.frombuffer(raw_buffer.getvalue(), dtype=np.int16)
    if pcm.size == 0:
        return np.zeros((0,), dtype=np.float32)
    return pcm.astype(np.float32) / 32768.0


def transcribe_audio_bytes(
    audio_bytes: bytes,
    filename: str = "recording.webm",
    language: str = "en-IN",
) -> Dict[str, Any]:
    if not audio_bytes:
        raise ValueError("Audio recording is empty.")

    suffix = Path(filename or "recording.webm").suffix or ".webm"
    lang_code = map_bcp47_to_whisper_lang(language)

    tmp_path: Optional[str] = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        audio_array = _decode_audio_to_float32(tmp_path, sampling_rate=16000)
        if audio_array.size == 0:
            raise ValueError("Audio recording contained no decodable samples.")

        model = get_whisper_model()
        segments, info = model.transcribe(
            audio_array,
            language=lang_code,
            beam_size=1,
            vad_filter=True,
        )
        segment_list = list(segments)
        text = " ".join(seg.text.strip() for seg in segment_list if seg.text.strip()).strip()

        confidence: Optional[float] = None
        if segment_list:
            avg_lp = sum(seg.avg_logprob for seg in segment_list) / len(segment_list)
            confidence = round(max(0.0, min(1.0, math.exp(avg_lp))), 3)

        return {
            "transcript": text,
            "confidence": confidence,
            "detected_language": getattr(info, "language", lang_code),
            "engine": f"faster-whisper-{os.getenv('WHISPER_MODEL_SIZE', 'base')}",
        }
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass
