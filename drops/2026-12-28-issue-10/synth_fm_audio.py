import math
import os
import struct
import wave

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
WAV_PATH = os.path.join(OUT_DIR, "audio.wav")

SAMPLE_RATE = 44100
DURATION = 4.0
N = int(SAMPLE_RATE * DURATION)

left = [0.0] * N
right = [0.0] * N

# Pure 2-operator stereo FM synthesis (carrier + sweeping modulator index)
NOTES = [(0.0, 220.0, 2.0), (1.0, 261.63, 3.0), (2.0, 329.63, 1.5), (3.0, 293.66, 2.5)]
for t0, carrier_hz, ratio in NOTES:
    s0 = int(t0 * SAMPLE_RATE)
    s1 = min(N, int((t0 + 1.8) * SAMPLE_RATE))
    mod_hz = carrier_hz * ratio
    for i in range(s0, s1):
        dt = (i - s0) / SAMPLE_RATE
        env = math.exp(-dt * 2.2) * min(1.0, dt / 0.012) * 0.32
        index = 4.5 * math.exp(-dt * 1.6)
        phase_l = math.tau * carrier_hz * dt + index * math.sin(math.tau * mod_hz * dt)
        phase_r = math.tau * (carrier_hz * 1.003) * dt + index * math.sin(math.tau * (mod_hz * 0.998) * dt)
        left[i] += math.sin(phase_l) * env
        right[i] += math.sin(phase_r) * env

# Soft stereo echo tail
dl = int(0.24 * SAMPLE_RATE)
dr = int(0.32 * SAMPLE_RATE)
for i in range(max(dl, dr), N):
    left[i] += right[i - dl] * 0.28
    right[i] += left[i - dr] * 0.25

with wave.open(WAV_PATH, "w") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SAMPLE_RATE)
    buf = bytearray()
    for i in range(N):
        buf.extend(struct.pack("<hh", int(max(-0.95, min(0.95, left[i])) * 32767), int(max(-0.95, min(0.95, right[i])) * 32767)))
    wf.writeframes(bytes(buf))

print("FM_WAV_DONE:", WAV_PATH)
