"""Record the browser speaker output during the opt-in Windows Chrome regression."""
import json
import os
import subprocess
import threading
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
extra_frames = []
done = threading.Event()
fixture_speaker = os.getenv("CARESIM_TEST_SPEAKER")


def record_fixture_speaker():
    fixture = sc.get_speaker(fixture_speaker)
    loopback = sc.get_microphone(id=str(fixture.id), include_loopback=True)
    with loopback.recorder(samplerate=rate) as recorder:
        extra_started = time.time()
        while not done.is_set():
            extra_frames.append((extra_started, recorder.record(numframes=rate // 5)))


extra = None
if fixture_speaker and sc.get_speaker(fixture_speaker).id != speaker.id:
    extra = threading.Thread(target=record_fixture_speaker, daemon=True)
    extra.start()
with source.recorder(samplerate=rate) as recorder:
    test = subprocess.Popen(["node", "tests/physical-voice.mjs"], cwd=ROOT / "frontend")
    started = time.time()
    try:
        while test.poll() is None and time.time() - started < 46:
            frames.append(recorder.record(numframes=rate // 5))
    finally:
        if test.poll() is None:
            test.terminate()
        done.set()
    result = test.wait(timeout=10)
if extra is not None:
    extra.join(timeout=2)
if frames:
    recording = np.concatenate(frames)
    if extra_frames and (extra is None or not extra.is_alive()):
        secondary = np.concatenate([frame for _, frame in extra_frames])
        displacement = round((extra_frames[0][0] - started) * rate)
        first = max(0, displacement)
        skip = max(0, -displacement)
        length = min(len(recording) - first, len(secondary) - skip)
        if length > 0 and secondary.shape[1] == recording.shape[1]:
            recording[first:first + length] += secondary[skip:skip + length]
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
