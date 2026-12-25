#!/usr/bin/env python3
"""Writes examples/speech-like.wav: 4 s, 16 kHz mono, bursts of tones like syllables."""
import math, os, random, struct, wave
r = random.Random(1)
rate, n = 16000, 16000 * 4
out = []
for i in range(n):
    t = i / rate
    env = max(0.0, math.sin(t * math.pi * 2.6)) ** 2 * (0.4 + 0.6 * abs(math.sin(t * 0.9)))
    v = env * (0.6 * math.sin(2 * math.pi * 180 * t) + 0.3 * math.sin(2 * math.pi * 410 * t)) + r.uniform(-0.02, 0.02)
    out.append(int(max(-1, min(1, v)) * 32767))
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "speech-like.wav")
with wave.open(path, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    w.writeframes(struct.pack(f"<{n}h", *out))
print("wrote", path)
