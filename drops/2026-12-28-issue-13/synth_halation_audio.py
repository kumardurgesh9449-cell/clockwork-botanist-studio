import math
import os
import random
import struct
import wave

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
WAV_PATH = os.path.join(OUT_DIR, "audio.wav")

SAMPLE_RATE = 44100
DURATION = 3.0
N = int(SAMPLE_RATE * DURATION)

left = [0.0] * N
right = [0.0] * N

rng = random.Random(800)

# Warm CineStill 800T tungsten chord pad with soft tanh "halation" saturation
CHORD = [(110.0, 0.28, 0.42), (164.81, 0.22, 0.58), (246.94, 0.16, 0.36), (277.18, 0.14, 0.64)]
for i in range(N):
    t = i / SAMPLE_RATE
    fade = min(1.0, t / 0.28) * min(1.0, (DURATION - t) / 0.32)
    # Slow breathing projector shutter swell
    swell = 0.72 + 0.28 * math.sin(math.tau * t / DURATION - 0.8)
    s_l = 0.0
    s_r = 0.0
    for hz, amp, pan in CHORD:
        drift = 1.0 + 0.0025 * math.sin(math.tau * 0.65 * t + hz * 0.03)
        raw = math.sin(math.tau * hz * drift * t) + 0.25 * math.sin(math.tau * hz * 2.0 * drift * t)
        sat = math.tanh(raw * (1.2 + swell * 1.1)) * amp * fade * swell
        s_l += sat * (1.0 - pan)
        s_r += sat * pan
    # Subtle analog film grain hiss
    hiss = (rng.random() * 2.0 - 1.0) * 0.012 * fade
    left[i] += s_l + hiss
    right[i] += s_r + hiss

# Soft 24fps mechanical projector gate clicks (every 1/6s accented softly so it breathes, not harsh)
for k in range(18):
    t0 = k * (1.0 / 6.0)
    s0 = int(t0 * SAMPLE_RATE)
    accent = 0.14 if k % 3 == 0 else 0.075
    pan = 0.32 if k % 2 == 0 else 0.68
    for j in range(int(0.025 * SAMPLE_RATE)):
        idx = s0 + j
        if idx >= N:
            break
        dt = j / SAMPLE_RATE
        env = math.exp(-dt * 190.0)
        tick = (math.sin(math.tau * 185.0 * dt) * 0.7 + (rng.random() * 2.0 - 1.0) * 0.3) * env * accent
        left[idx] += tick * (1.0 - pan)
        right[idx] += tick * pan

# Delicate optical-track harmonic pings echoing red halation flares
PINGS = [(0.15, 440.0, 0.25), (0.65, 554.37, 0.72), (1.18, 659.25, 0.38), (1.72, 493.88, 0.66), (2.25, 824.06, 0.45)]
for t0, hz, pan in PINGS:
    s0 = int(t0 * SAMPLE_RATE)
    for j in range(int(0.62 * SAMPLE_RATE)):
        idx = s0 + j
        if idx >= N:
            break
        dt = j / SAMPLE_RATE
        env = math.exp(-dt * 5.6) * min(1.0, dt / 0.012)
        tone = math.tanh(math.sin(math.tau * hz * dt) * 1.45) * env * 0.18
        left[idx] += tone * (1.0 - pan)
        right[idx] += tone * pan

# Stereo ping-pong tape echo
dl = int(0.22 * SAMPLE_RATE)
dr = int(0.31 * SAMPLE_RATE)
for i in range(max(dl, dr), N):
    left[i] += right[i - dl] * 0.24
    right[i] += left[i - dr] * 0.22

with wave.open(WAV_PATH, "w") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SAMPLE_RATE)
    buf = bytearray()
    for i in range(N):
        buf.extend(
            struct.pack(
                "<hh",
                int(max(-0.95, min(0.95, left[i])) * 32767),
                int(max(-0.95, min(0.95, right[i])) * 32767),
            )
        )
    wf.writeframes(bytes(buf))

print("HALATION_WAV_DONE:", WAV_PATH)
