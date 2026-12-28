"""Record actual speaker output during the opt-in physical Chrome regression."""
import json
import subprocess
import time
import wave
from pathlib import Path

import numpy as np
import soundcard as sc

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "tmp/demo-capture/physical"
CAPTURE.mkdir(parents=True, exist_ok=True)
original = np.fromstring


def binary_compatible_fromstring(data, dtype=float, count=-1, sep="", **options):
    if not sep:
        return np.frombuffer(data, dtype=dtype, count=count)
    return original(data, dtype=dtype, count=count, sep=sep, **options)


# SoundCard 0.4's WASAPI bridge calls the NumPy 1.x binary API.
np.fromstring = binary_compatible_fromstring
speaker = sc.default_speaker()
source = sc.get_microphone(id=str(speaker.id), include_loopback=True)
frames = []
rate = 48000
test = None
started = time.time()
with source.recorder(samplerate=rate) as recorder:
    test = subprocess.Popen(["node", "tests/physical-voice.mjs"], cwd=ROOT / "frontend")
    started = time.time()
    while test.poll() is None and time.time() - started < 46:
        frames.append(recorder.record(numframes=rate // 5))
    if test.poll() is None:
        test.terminate()
    result = test.wait(timeout=10)
if frames:
    recording = np.concatenate(frames)
    pcm = (np.clip(recording, -1, 1) * 32767).astype("<i2")
    with wave.open(str(CAPTURE / "loopback.wav"), "wb") as wav:
        wav.setnchannels(pcm.shape[1])
        wav.setsampwidth(2)
        wav.setframerate(rate)
        wav.writeframes(pcm.tobytes())
    (CAPTURE / "loopback-timing.json").write_text(
        json.dumps({"speaker": speaker.name, "startedMs": round(started * 1000)}, indent=2), encoding="utf-8",
    )
raise SystemExit(result)
