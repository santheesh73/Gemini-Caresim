import asyncio
import io
import os
from functools import lru_cache
from pathlib import Path

from .sessions import Problem

MAX_AUDIO_BYTES = 512_000
ALLOWED_MEDIA = frozenset({"audio/webm", "audio/ogg", "audio/mp4"})


def enabled() -> bool:
    return bool(os.getenv("CARESIM_LOCAL_ASR_MODEL", "").strip())


@lru_cache(maxsize=1)
def engine(model_path: str):
    from faster_whisper import WhisperModel

    return WhisperModel(model_path, device="cpu", compute_type="int8", local_files_only=True)


def transcribe(audio: bytes) -> str:
    import av
    import numpy as np

    model_path = Path(os.environ["CARESIM_LOCAL_ASR_MODEL"])
    if not model_path.is_dir():
        raise ValueError("Configure a local model directory")
    frames = []
    samples = 0
    resampler = av.AudioResampler(format="fltp", layout="mono", rate=16_000)
    with av.open(io.BytesIO(audio)) as container:
        for frame in container.decode(audio=0):
            for normalized in resampler.resample(frame):
                frames.append(normalized.to_ndarray().ravel())
                samples += normalized.samples
            if samples > 16_000 * 15:
                raise Problem(422, "speech_too_long", "Record a microphone turn of 14 seconds or less.")
    if not frames:
        return ""
    segments, _ = engine(str(model_path)).transcribe(
        np.concatenate(frames),
        language="en",
        beam_size=1,
        condition_on_previous_text=False,
        vad_filter=True,
    )
    return " ".join(segment.text.strip() for segment in segments).strip()[:600]


class LocalSpeech:
    def __init__(self):
        self.pending: asyncio.Task | None = None

    async def recognize(self, audio: bytes) -> str:
        if self.pending is not None and not self.pending.done():
            raise Problem(429, "speech_busy", "Another local transcription is running. Try again shortly.")
        self.pending = asyncio.create_task(asyncio.to_thread(transcribe, audio))
        try:
            text = await asyncio.wait_for(asyncio.shield(self.pending), 22)
        except (ValueError, RuntimeError, ImportError, OSError, TimeoutError):
            raise Problem(
                503, "speech_failed", "Local transcription was unavailable. Try again or type your reply."
            ) from None
        if not text:
            raise Problem(422, "no_speech", "No clear speech was captured. Try again or type your reply.")
        return text
