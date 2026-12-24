import math
import os
import struct
import wave

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
WAV_PATH = os.path.join(OUT_DIR, "audio.wav")

SAMPLE_RATE = 44100
DURATION = 2.0
FREQS = [261.63, 392.00, 523.25, 659.25]

n_samples = int(SAMPLE_RATE * DURATION)
with wave.open(WAV_PATH, "w") as wf:
    wf.setnchannels(1)
    wf.setsampwidth(2)
    wf.setframerate(SAMPLE_RATE)
    frames = bytearray()
    for i in range(n_samples):
        t = i / SAMPLE_RATE
        env = math.exp(-t * 1.8) * min(1.0, t / 0.02)
        val = sum(math.sin(math.tau * f * t) / (idx + 1) for idx, f in enumerate(FREQS))
        sample = max(-0.95, min(0.95, val * env * 0.45))
        frames.extend(struct.pack("<h", int(sample * 32767)))
    wf.writeframes(bytes(frames))

print("WAV_DONE:", WAV_PATH)
