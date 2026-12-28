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

# Breathing harmonic sweep matching the 12-blade iris opening (0->1.5s) and closing (1.5->3.0s)
PARTIALS = [110.0, 165.0, 220.0, 330.0, 440.0, 660.0]
for i in range(N):
    t = i / SAMPLE_RATE
    aperture = 0.5 - 0.5 * math.cos(math.tau * t / DURATION)  # 0 -> 1 -> 0
    fade = min(1.0, t / 0.12) * min(1.0, (DURATION - t) / 0.15)
    ls = rs = 0.0
    for idx, f in enumerate(PARTIALS):
        # Higher partials bloom open as the aperture widens
        weight = (aperture ** (idx * 0.7)) / (idx + 1.0)
        ls += math.sin(math.tau * (f * 0.998) * t) * weight
        rs += math.sin(math.tau * (f * 1.002) * t) * weight
    # Subtle mechanical shutter click at frame 1 & frame 72
    left[i] = ls * fade * 0.24
    right[i] = rs * fade * 0.24

with wave.open(WAV_PATH, "w") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SAMPLE_RATE)
    buf = bytearray()
    for i in range(N):
        buf.extend(struct.pack("<hh", int(max(-0.95, min(0.95, left[i])) * 32767), int(max(-0.95, min(0.95, right[i])) * 32767)))
    wf.writeframes(bytes(buf))

print("IRIS_WAV_DONE:", WAV_PATH)
