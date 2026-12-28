import math
import os
import struct
import wave

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
WAV_PATH = os.path.join(OUT_DIR, "audio.wav")

SAMPLE_RATE = 44100
DURATION = 3.0
N = int(SAMPLE_RATE * DURATION)

left = [0.0] * N
right = [0.0] * N

# West Coast sine wavefolder + plucky Low-Pass Gate (LPG) stereo sequence
NOTES = [(0.0, 146.83), (0.38, 220.0), (0.76, 261.63), (1.14, 196.0), (1.52, 293.66), (1.90, 220.0), (2.28, 329.63), (2.66, 261.63)]
for idx, (t0, f) in enumerate(NOTES):
    s0 = int(t0 * SAMPLE_RATE)
    s1 = min(N, int((t0 + 0.55) * SAMPLE_RATE))
    pan = 0.25 if idx % 2 == 0 else 0.75
    for i in range(s0, s1):
        dt = (i - s0) / SAMPLE_RATE
        # LPG envelope: sharp strike, organic decay modulating both gain AND fold drive
        env = math.exp(-dt * 5.2) * min(1.0, dt / 0.006)
        fold_drive = 1.2 + env * 5.0
        sig = math.sin(fold_drive * math.sin(math.tau * f * dt)) * env * 0.42
        left[i] += sig * (1.0 - pan)
        right[i] += sig * pan

dl = int(0.19 * SAMPLE_RATE)
dr = int(0.28 * SAMPLE_RATE)
for i in range(max(dl, dr), N):
    left[i] += right[i - dl] * 0.26
    right[i] += left[i - dr] * 0.24

with wave.open(WAV_PATH, "w") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SAMPLE_RATE)
    buf = bytearray()
    for i in range(N):
        buf.extend(struct.pack("<hh", int(max(-0.95, min(0.95, left[i])) * 32767), int(max(-0.95, min(0.95, right[i])) * 32767)))
    wf.writeframes(bytes(buf))

print("FOLD_WAV_DONE:", WAV_PATH)
