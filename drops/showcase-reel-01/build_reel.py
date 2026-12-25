import math
import os
import struct
import subprocess
import wave

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
WAV_PATH = os.path.join(OUT_DIR, "reel_audio.wav")
MP4_PATH = os.path.join(OUT_DIR, "clockwork_botanist_reel.mp4")
FFMPEG = r"C:\Users\kumar\AppData\Local\Microsoft\WinGet\Links\ffmpeg.exe"

SAMPLE_RATE = 44100
DURATION = 18.0
N = int(SAMPLE_RATE * DURATION)

# 18s stereo ambient progression (3 chords x 6s) + gentle clockwork plucks
PROGRESSION = [
    [130.81, 196.00, 261.63, 311.13],  # C minor / Dorian
    [110.00, 164.81, 220.00, 261.63],  # A minor
    [146.83, 220.00, 293.66, 349.23],  # D minor
]
PLUCKS = [261.63, 311.13, 392.00, 466.16, 523.25, 392.00, 329.63, 440.00, 293.66, 349.23, 440.00, 523.25]

left = [0.0] * N
right = [0.0] * N

for i in range(N):
    t = i / SAMPLE_RATE
    chord = PROGRESSION[min(2, int(t // 6.0))]
    fade_in = min(1.0, t / 1.0)
    fade_out = min(1.0, (DURATION - t) / 1.5)
    env = fade_in * fade_out * 0.14
    ls = rs = 0.0
    for idx, f in enumerate(chord):
        w = 1.0 / (idx + 1.1)
        ls += math.sin(math.tau * (f * 0.997) * t) * w
        rs += math.sin(math.tau * (f * 1.003) * t) * w
    left[i] += ls * env
    right[i] += rs * env

for hit in range(34):
    t0 = 0.25 + hit * 0.50
    if t0 >= DURATION - 0.5:
        break
    freq = PLUCKS[hit % len(PLUCKS)]
    pan = 0.25 if hit % 2 == 0 else 0.75
    s0 = int(t0 * SAMPLE_RATE)
    s1 = min(N, int((t0 + 1.3) * SAMPLE_RATE))
    for i in range(s0, s1):
        dt = (i - s0) / SAMPLE_RATE
        e = math.exp(-dt * 3.0) * min(1.0, dt / 0.008) * 0.19
        sig = math.sin(math.tau * freq * dt) + 0.3 * math.sin(math.tau * freq * 2.0 * dt)
        left[i] += sig * e * (1.0 - pan)
        right[i] += sig * e * pan

d_l = int(0.28 * SAMPLE_RATE)
d_r = int(0.37 * SAMPLE_RATE)
for i in range(max(d_l, d_r), N):
    left[i] += right[i - d_l] * 0.25
    right[i] += left[i - d_r] * 0.23

with wave.open(WAV_PATH, "w") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SAMPLE_RATE)
    buf = bytearray()
    for i in range(N):
        buf.extend(struct.pack("<hh", int(max(-0.95, min(0.95, left[i])) * 32767), int(max(-0.95, min(0.95, right[i])) * 32767)))
    wf.writeframes(bytes(buf))

# Build 6 segments x 3s = 18s (1280x720 24fps)
inputs = [
    ("image", os.path.join(ROOT, "drops", "2026-12-24-issue-03", "cover.png")),
    ("video", os.path.join(ROOT, "drops", "2026-12-24-issue-04", "turntable.mp4")),
    ("image", os.path.join(ROOT, "drops", "2026-12-25-issue-05", "cover.png")),
    ("video", os.path.join(ROOT, "drops", "2026-12-25-issue-06", "turntable.mp4")),
    ("image", os.path.join(ROOT, "drops", "2026-12-25-issue-07", "cover.png")),
    ("image", os.path.join(ROOT, "drops", "2026-12-25-issue-08", "cover.png")),
]

cmd = [FFMPEG, "-y"]
filter_parts = []
for idx, (kind, path) in enumerate(inputs):
    if kind == "image":
        cmd += ["-loop", "1", "-t", "3", "-i", path]
        filter_parts.append(f"[{idx}:v]scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p[v{idx}]")
    else:
        cmd += ["-stream_loop", "2", "-t", "3", "-i", path]
        filter_parts.append(f"[{idx}:v]scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=24,format=yuv420p[v{idx}]")

cmd += ["-i", WAV_PATH]
concat_in = "".join(f"[v{i}]" for i in range(len(inputs)))
filter_parts.append(f"{concat_in}concat=n={len(inputs)}:v=1:a=0[vout]")

cmd += [
    "-filter_complex", ";".join(filter_parts),
    "-map", "[vout]",
    "-map", f"{len(inputs)}:a",
    "-c:v", "libx264", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-b:a", "192k",
    "-t", "18",
    MP4_PATH,
]

subprocess.run(cmd, check=True)
print("REEL_DONE:", MP4_PATH, os.path.getsize(MP4_PATH))
