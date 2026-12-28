"""Play a synthetic test WAV through an explicitly selected physical speaker."""
import sys
import wave

import numpy as np
import soundcard as sc

with wave.open(sys.argv[1], "rb") as source:
    assert source.getsampwidth() == 2
    rate = source.getframerate()
    samples = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2")
    audio = samples.reshape(-1, source.getnchannels()).astype(np.float32) / 32768

speaker = sc.get_speaker(sys.argv[2])
speaker.play(np.repeat(audio, 2, axis=1) if audio.shape[1] == 1 else audio, samplerate=rate)
