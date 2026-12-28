"""Check that the captured speaker stream contains Margaret's actual reply."""
import json
import os
import re
import wave
from pathlib import Path

import numpy as np
from faster_whisper import WhisperModel

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "tmp/demo-capture/physical"
audio_path = CAPTURE / "loopback.wav"
evidence_path = CAPTURE / "evidence.json"
evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
timing = json.loads((CAPTURE / "loopback-timing.json").read_text(encoding="utf-8"))
offset = (evidence["videoStarted"] + evidence["audioStarted"] - timing["startedMs"]) / 1000
assert offset >= 0
with wave.open(str(audio_path), "rb") as wav:
    channels = wav.getnchannels()
    rate = wav.getframerate()
    assert rate == 48000
    wav.setpos(min(wav.getnframes(), round(offset * rate)))
    take = wav.readframes(min(wav.getnframes() - wav.tell(), rate * 25))
    audio = np.frombuffer(take, dtype="<i2").reshape(-1, channels).mean(axis=1)[::3].astype(np.float32)
    audio /= 32768

model_path = os.getenv("CARESIM_LOCAL_ASR_MODEL") or str(ROOT / "tmp/whisper-tiny.en")
model = WhisperModel(model_path, device="cpu", compute_type="int8", local_files_only=True)
segments, _ = model.transcribe(audio, language="en", beam_size=5, condition_on_previous_text=False)
heard = " ".join(segment.text.strip() for segment in segments)
print(heard)
normalized = re.sub(r"[^a-z ]", "", heard.lower())
assert "letting me decide" in normalized and "leave the shower for today" in normalized, heard
evidence["audibleReplyVerified"] = True
evidence["speakerTranscript"] = heard
evidence["speakerOffset"] = offset
evidence_path.write_text(json.dumps(evidence, indent=2), encoding="utf-8")
