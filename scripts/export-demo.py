"""Combine local browser capture and eight chapter-aligned narration tracks."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "tmp" / "demo-capture"
STARTS = [0, 15, 30, 60, 100, 125, 150, 170, 180]
video = CAPTURE / "live.webm"
output = ROOT / "submission" / "caresim-demo.mp4"


def duration(path):
    result = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_format", "-of", "json", str(path)], text=True,
    )
    return float(json.loads(result)["format"]["duration"])


command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(video)]
filters = []
for i, start in enumerate(STARTS[:-1]):
    audio = CAPTURE / f"narration-{i}.wav"
    command += ["-i", str(audio)]
    speed = max(1, duration(audio) / (STARTS[i + 1] - start - 0.7))
    filters.append(f"[{i + 1}:a]atempo={speed:.6f},adelay={1000 * start + 250}:all=1[a{i}]")
inputs = "".join(f"[a{i}]" for i in range(8))
filters.append(f"{inputs}amix=inputs=8:normalize=0,apad,atrim=duration=180[audio]")
command += ["-filter_complex", ";".join(filters), "-map", "0:v", "-map", "[audio]",
            "-t", "180", "-vf", "fps=25,tpad=stop_mode=clone:stop_duration=2",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(output)]
subprocess.run(command, check=True)
actual = duration(output)
assert abs(actual - 180) < 0.1, actual
print(f"{output.name}: {actual:.2f} seconds")
