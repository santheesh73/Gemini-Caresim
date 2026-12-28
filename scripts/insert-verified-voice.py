"""Insert a verified physical Chrome voice test into the existing 180-second demo."""
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAPTURE = ROOT / "tmp/demo-capture/physical"
DEMO = ROOT / "submission/caresim-demo.mp4"
ORIGINAL = CAPTURE / "original-demo.mp4"
OUTPUT = CAPTURE / "updated-demo.mp4"


def probe(path):
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)], text=True,
    ))


def encode(*args):
    subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-y", *map(str, args)], check=True)


evidence = json.loads((CAPTURE / "evidence.json").read_text(encoding="utf-8"))
if not evidence.get("audibleReplyVerified"):
    raise SystemExit("Verify Margaret's words in the recorded microphone audio before exporting.")

browser = CAPTURE / "browser.webm"
microphone = CAPTURE / "microphone.webm"
speaker = CAPTURE / "loopback.wav"
offer = CAPTURE.parent / "bridge-offer.wav"
memory = CAPTURE.parent / "bridge-memory.wav"
voice_start = evidence["audioStarted"] / 1000
speaker_start = evidence["speakerOffset"]
physical_seconds = min(25, float(probe(microphone)["format"]["duration"]))
if physical_seconds < 4:
    raise SystemExit("The verified recording is too short.")
if not ORIGINAL.exists():
    ORIGINAL.write_bytes(DEMO.read_bytes())

# The live turn replaces the opening of the trust-recovery chapter. Keep the
# original towel memory callback and every other chapter at its original time.
insert = 60
return_to_demo = insert + physical_seconds
base_delay = round((100 - return_to_demo) * 1000)
memory_delay = round((91 - return_to_demo) * 1000)
filters = (
    f"[0:v]trim=0:{insert},setpts=PTS-STARTPTS,fps=25[v0];"
    f"[0:a]atrim=0:{insert},asetpts=PTS-STARTPTS,aformat=channel_layouts=stereo[a0];"
    f"[1:v]trim={voice_start}:{voice_start + physical_seconds + 1},"
    f"setpts=PTS-STARTPTS,fps=25,tpad=stop_mode=clone:stop_duration=1,"
    f"trim=duration={physical_seconds},scale=1360:900,setsar=1[v1];"
    f"[2:a]atrim=start={speaker_start}:duration={physical_seconds},asetpts=PTS-STARTPTS,"
    f"highpass=f=75,loudnorm=I=-18:TP=-2:LRA=8,aresample=48000,"
    f"aformat=channel_layouts=stereo,apad=whole_dur={physical_seconds}[a1];"
    f"[0:v]trim={return_to_demo}:180,setpts=PTS-STARTPTS,fps=25[v2];"
    f"[0:a]atrim=100:180,asetpts=PTS-STARTPTS,aresample=48000,aformat=channel_layouts=stereo,"
    f"adelay={base_delay}:all=1[base];"
    "[3:a]aresample=48000,aformat=channel_layouts=stereo,adelay=650:all=1[offer];"
    f"[4:a]aresample=48000,aformat=channel_layouts=stereo,adelay={memory_delay}:all=1[memory];"
    f"[base][offer][memory]amix=inputs=3:normalize=0,atrim=duration={180 - return_to_demo}[a2];"
    "[v0][a0][v1][a1][v2][a2]concat=n=3:v=1:a=1[outv][outa]"
)
encode("-i", ORIGINAL, "-i", browser, "-i", speaker, "-i", offer, "-i", memory, "-filter_complex", filters,
       "-map", "[outv]", "-map", "[outa]", "-t", "180", "-c:v", "libx264", "-preset",
       "veryfast", "-crf", "21", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "112k",
       "-movflags", "+faststart", OUTPUT)
result = probe(OUTPUT)
duration = float(result["format"]["duration"])
assert abs(duration - 180) < 0.15, duration
assert {stream["codec_type"] for stream in result["streams"]} >= {"audio", "video"}
OUTPUT.replace(DEMO)
print(f"Replaced {DEMO.name} with the verified {duration:.2f}-second export.")
