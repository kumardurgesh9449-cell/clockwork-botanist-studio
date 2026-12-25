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

# Stereo Euclidean 3 : 5 : 7 polyrhythm matching Triangle (mint), Pentagon (amber), Heptagon (sky)
LAYERS = [
    (3, 196.00, 0.50, 0.28, 3.8),  # G3 center
    (5, 293.66, 0.22, 0.22, 4.6),  # D4 left
    (7, 392.00, 0.78, 0.17, 5.4),  # G4 right
]

for pulses, freq, pan, amp, decay in LAYERS:
    step = DURATION / pulses
    for k in range(pulses):
        s0 = int(k * step * SAMPLE_RATE)
        s1 = min(N, int((k * step + 0.8) * SAMPLE_RATE))
        for i in range(s0, s1):
            dt = (i - s0) / SAMPLE_RATE
            env = math.exp(-dt * decay) * min(1.0, dt / 0.008) * amp
            sig = math.sin(math.tau * freq * dt) + 0.25 * math.sin(math.tau * freq * 2.0 * dt)
            left[i] += sig * env * (1.0 - pan)
            right[i] += sig * env * pan

# Subtle pad bed
for i in range(N):
    t = i / SAMPLE_RATE
    env = min(1.0, t / 0.3) * min(1.0, (DURATION - t) / 0.4) * 0.08
    left[i] += math.sin(math.tau * 98.0 * t) * env
    right[i] += math.sin(math.tau * 98.4 * t) * env

with wave.open(WAV_PATH, "w") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SAMPLE_RATE)
    buf = bytearray()
    for i in range(N):
        buf.extend(struct.pack("<hh", int(max(-0.95, min(0.95, left[i])) * 32767), int(max(-0.95, min(0.95, right[i])) * 32767)))
    wf.writeframes(bytes(buf))

print("XRONO_WAV_DONE:", WAV_PATH)
