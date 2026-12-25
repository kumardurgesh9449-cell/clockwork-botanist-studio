import math
import os
import struct
import wave

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
WAV_PATH = os.path.join(OUT_DIR, "audio.wav")

SAMPLE_RATE = 44100
DURATION = 5.0
N = int(SAMPLE_RATE * DURATION)

# Layered stereo Dorian harmonic pad + clockwork arpeggio bell plucks
CHORD_HZ = [130.81, 196.00, 261.63, 311.13, 392.00]
ARP_HZ = [261.63, 311.13, 392.00, 466.16, 523.25, 392.00, 466.16, 587.33]

left = [0.0] * N
right = [0.0] * N

# 1. Warm stereo detuned pad bed
for i in range(N):
    t = i / SAMPLE_RATE
    fade_in = min(1.0, t / 0.6)
    fade_out = min(1.0, (DURATION - t) / 0.8)
    pad_env = fade_in * fade_out * 0.16
    l_sum = 0.0
    r_sum = 0.0
    for idx, f in enumerate(CHORD_HZ):
        w = 1.0 / (idx + 1.1)
        l_sum += math.sin(math.tau * (f * 0.997) * t) * w
        r_sum += math.sin(math.tau * (f * 1.003) * t) * w
    left[i] += l_sum * pad_env
    right[i] += r_sum * pad_env

# 2. Clockwork bell arpeggio plucks with alternating stereo pan
arp_step = 0.45
for hit_idx in range(10):
    t0 = 0.15 + hit_idx * arp_step
    if t0 >= DURATION:
        break
    freq = ARP_HZ[hit_idx % len(ARP_HZ)]
    pan = 0.25 if hit_idx % 2 == 0 else 0.75
    start_i = int(t0 * SAMPLE_RATE)
    end_i = min(N, int((t0 + 1.4) * SAMPLE_RATE))
    for i in range(start_i, end_i):
        dt = (i - start_i) / SAMPLE_RATE
        env = math.exp(-dt * 3.1) * min(1.0, dt / 0.008) * 0.22
        sig = math.sin(math.tau * freq * dt) + 0.32 * math.sin(math.tau * freq * 2.0 * dt) + 0.12 * math.sin(math.tau * freq * 3.0 * dt)
        left[i] += sig * env * (1.0 - pan)
        right[i] += sig * env * pan

# 3. Gentle stereo feedback echo
delay_l = int(0.27 * SAMPLE_RATE)
delay_r = int(0.36 * SAMPLE_RATE)
for i in range(max(delay_l, delay_r), N):
    left[i] += right[i - delay_l] * 0.28
    right[i] += left[i - delay_r] * 0.26

with wave.open(WAV_PATH, "w") as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(SAMPLE_RATE)
    buf = bytearray()
    for i in range(N):
        ls = max(-0.95, min(0.95, left[i]))
        rs = max(-0.95, min(0.95, right[i]))
        buf.extend(struct.pack("<hh", int(ls * 32767), int(rs * 32767)))
    wf.writeframes(bytes(buf))

print("STEREO_WAV_DONE:", WAV_PATH)
