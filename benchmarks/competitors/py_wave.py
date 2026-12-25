#!/usr/bin/env python3
"""Waveform peaks with the Python standard library: `wave` to read, `audioop` (C) for min/max.
Writes the same JSON as blood-wave (16-bit). numpy isn't installed, so this is the fast Python
route available here. `--pure` uses plain Python loops instead of audioop.

Usage: py_wave.py IN.wav --width W [--pure] -o OUT.json
"""
import audioop
import json
import struct
import sys
import wave


def main():
    a = sys.argv[1:]
    src, width = a[0], int(a[a.index("--width") + 1])
    out = a[a.index("-o") + 1]
    pure = "--pure" in a
    with wave.open(src, "rb") as w:
        ch, sw, rate, frames = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        if sw != 2:
            sys.exit("only 16-bit PCM")
        spp = max((frames + width - 1) // width, 1)
        data = []
        while True:
            buf = w.readframes(spp)
            if not buf:
                break
            if pure:
                vals = struct.unpack(f"<{len(buf) // 2}h", buf)
                if ch > 1:
                    mixed = []
                    for i in range(0, len(vals), ch):
                        s = sum(vals[i:i + ch])
                        q = abs(s) // ch
                        mixed.append(q if s >= 0 else -q)
                    vals = mixed
                data += [min(vals), max(vals)]
            else:
                if ch == 2:
                    buf = audioop.tomono(buf, 2, 0.5, 0.5)
                elif ch > 2:
                    sys.exit("audioop path: 1 or 2 channels")
                lo, hi = audioop.minmax(buf, 2)
                data += [lo, hi]
    doc = {"version": 2, "channels": 1, "sample_rate": rate, "samples_per_pixel": spp, "bits": 16,
           "length": len(data) // 2, "data": data}
    with open(out, "w") as f:
        json.dump(doc, f, separators=(",", ":"))


if __name__ == "__main__":
    main()
