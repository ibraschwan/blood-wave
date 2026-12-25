#!/usr/bin/env python3
"""Black-box tests for blood-wave, independent of the Blood code.

* A pure-Python model decodes every supported WAV layout and computes the min/max per pixel.
  Random files (8/16/24/32-bit PCM, 32/64-bit float, 1-3 channels, WAVE_FORMAT_EXTENSIBLE,
  odd-sized extra chunks, unfinished data sizes, trailing partial frames) with random zoom and
  width settings must give the model's JSON exactly, for mixed and split channels and 8/16 bits.
* The binary .dat output is parsed and compared with the JSON.
* The standard library's `wave` module cross-checks header parsing; `audioop.minmax` (C)
  cross-checks the 16-bit peaks on a larger file.
* Thread counts 1, 3 and 10 give byte-identical output on a file spanning many read chunks.
* SVG output has one path per channel and one segment per pixel.
* Error cases exit with status 2.

Usage: python3 tests/test_wave.py [./blood-wave]
"""
import json
import math
import os
import random
import shutil
import struct
import subprocess
import sys
import tempfile
import wave

try:
    import audioop  # removed in Python 3.13
except ImportError:  # pragma: no cover
    audioop = None

BIN = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "blood-wave"))
failures = 0
checks = 0

KINDS = {  # name: (format tag, bits)
    "u8": (1, 8), "s16": (1, 16), "s24": (1, 24), "s32": (1, 32), "f32": (3, 32), "f64": (3, 64),
}


def check(cond, what):
    global failures, checks
    checks += 1
    if not cond:
        failures += 1
        print("FAIL:", what)


def tdiv(a, b):
    q = abs(a) // b
    return q if a >= 0 else -q


def to16(kind, raw):
    if kind == "u8":
        return (raw - 128) * 256
    if kind == "s16":
        return raw
    if kind == "s24":
        return raw >> 8
    if kind == "s32":
        return raw >> 16
    x = raw
    if math.isnan(x):
        return 0
    y = x * 32767.0
    if math.isinf(y):
        return 32767 if y > 0 else -32768
    r = math.floor(abs(y) + 0.5) * (1 if y >= 0 else -1)
    return max(-32768, min(32767, r))


def encode(kind, v):
    if kind == "u8":
        return struct.pack("<B", v)
    if kind == "s16":
        return struct.pack("<h", v)
    if kind == "s24":
        return struct.pack("<i", v)[:3]
    if kind == "s32":
        return struct.pack("<i", v)
    if kind == "f32":
        return struct.pack("<f", v)
    return struct.pack("<d", v)


def random_sample(kind, rng):
    edge = rng.random() < 0.05
    if kind == "u8":
        return rng.choice([0, 255, 128]) if edge else rng.randrange(256)
    if kind == "s16":
        return rng.choice([-32768, 32767, 0]) if edge else rng.randrange(-32768, 32768)
    if kind == "s24":
        return rng.choice([-8388608, 8388607, -1]) if edge else rng.randrange(-8388608, 8388608)
    if kind == "s32":
        return rng.choice([-2**31, 2**31 - 1, -1]) if edge else rng.randrange(-2**31, 2**31)
    v = rng.choice([1.0, -1.0, 1.5, -2.0, 0.0, 0.5 / 32767, -0.5 / 32767, 1.5 / 32767, float("inf"), float("-inf")]) \
        if edge else rng.uniform(-1.0, 1.0)
    # the file holds f32: the model must see the same rounded value
    return struct.unpack("<f", struct.pack("<f", v))[0] if kind == "f32" else v


def make_wav(kind, channels, rate, samples, ext=False, extra_chunk=False, size_mode="exact", partial=0):
    tag, bits = KINDS[kind]
    align = channels * bits // 8
    data = b"".join(encode(kind, s) for s in samples) + b"\x01" * partial
    if ext:
        fmt = struct.pack("<HHIIHHHHIH14s", 0xFFFE, channels, rate, rate * align, align, bits, 22, bits, 0, tag,
                          b"\x00\x00\x00\x00\x10\x00\x80\x00\x00\xaa\x00\x38\x9b\x71")
    else:
        fmt = struct.pack("<HHIIHH", tag, channels, rate, rate * align, align, bits)
    chunks = b"fmt " + struct.pack("<I", len(fmt)) + fmt
    if extra_chunk:
        body = b"INFOxyz"  # odd size: padded with one byte
        chunks += b"LIST" + struct.pack("<I", len(body)) + body + b"\x00"
    dsize = {"exact": len(data), "ffff": 0xFFFFFFFF, "zero": 0, "big": len(data) + 1000}[size_mode]
    chunks += b"data" + struct.pack("<I", dsize) + data
    return b"RIFF" + struct.pack("<I", 4 + len(chunks)) + b"WAVE" + chunks


def model_peaks(kind, channels, samples, spp, split):
    frames = len(samples) // channels
    vals = [to16(kind, s) for s in samples[:frames * channels]]
    oc = channels if split else 1
    out = []
    for p in range((frames + spp - 1) // spp):
        f0, f1 = p * spp, min((p + 1) * spp, frames)
        if split:
            for c in range(channels):
                seg = [vals[f * channels + c] for f in range(f0, f1)]
                out += [min(seg), max(seg)]
        else:
            seg = [tdiv(sum(vals[f * channels:(f + 1) * channels]), channels) for f in range(f0, f1)]
            out += [min(seg), max(seg)]
    return out, oc, frames


def run(args, env=None):
    e = dict(os.environ)
    if env:
        e.update(env)
    return subprocess.run([BIN] + args, capture_output=True, env=e)


def main():
    tmp = tempfile.mkdtemp(prefix="blood-wave-test-")
    path = os.path.join(tmp, "a.wav")
    rng = random.Random(20261225)
    for case in range(240):
        kind = rng.choice(list(KINDS))
        ch = rng.choice([1, 1, 2, 2, 3])
        frames = rng.choice([1, 2, 5, 100, 1000, rng.randrange(1, 20000)])
        samples = [random_sample(kind, rng) for _ in range(frames * ch)]
        ext = rng.random() < 0.3
        size_mode = rng.choice(["exact", "exact", "exact", "ffff", "zero", "big"])
        partial = rng.choice([0, 0, 0, 1]) if ch * KINDS[kind][1] // 8 > 1 else 0
        if size_mode != "exact" and partial:
            partial = 0  # the data runs to the end of the file; keep frames whole
        blob = make_wav(kind, ch, rng.choice([8000, 44100, 48000]), samples, ext, rng.random() < 0.3, size_mode, partial)
        open(path, "wb").write(blob)
        split = rng.random() < 0.4
        bits = rng.choice([8, 16])
        mode = rng.choice(["zoom", "width", "default"])
        args = [path, "--bits", str(bits)] + (["--split-channels"] if split else [])
        if mode == "zoom":
            spp = rng.choice([1, 3, 64, 256, 1000, frames, frames + 5])
            args += ["--zoom", str(spp)]
        elif mode == "width":
            w = rng.choice([1, 7, 100, 2000, frames, frames * 2])
            args += ["--width", str(w)]
            spp = max((frames + w - 1) // w, 1)
        else:
            spp = 256
        p = run(args)
        want, oc, nfr = model_peaks(kind, ch, samples, spp, split)
        if bits == 8:
            want = [tdiv(v, 256) for v in want]
        ok = p.returncode == 0
        got = json.loads(p.stdout) if ok else {}
        ok = ok and got.get("data") == want and got.get("length") == (nfr + spp - 1) // spp and got.get("channels") == oc \
            and got.get("samples_per_pixel") == spp and got.get("bits") == bits and got.get("version") == 2
        check(ok, f"json case {case}: {kind} ch={ch} frames={frames} spp={spp} split={split} bits={bits} ext={ext} size={size_mode} "
                  f"rc={p.returncode} err={p.stderr[:150]!r}")
        if not ok and failures < 3 and got.get("data"):
            d = got["data"]
            i = next((i for i, (x, y) in enumerate(zip(d, want)) if x != y), None)
            print("   first diff at", i, d[i - 2:i + 3] if i is not None else None, want[i - 2:i + 3] if i is not None else None)
        # .dat equals the JSON
        if case % 4 == 0 and ok:
            dat = os.path.join(tmp, "a.dat")
            p2 = run(args + ["-o", dat])
            raw = open(dat, "rb").read()
            ver, flags, rate, spp2, length, chans = struct.unpack("<IIIIII", raw[:24])
            vals = list(struct.unpack(f"<{len(raw) - 24}b", raw[24:])) if flags & 1 else list(struct.unpack(f"<{(len(raw) - 24) // 2}h", raw[24:]))
            check(p2.returncode == 0 and ver == 2 and (flags & 1) == (bits == 8) and spp2 == spp and length == got["length"]
                  and chans == oc and vals == want, f"dat case {case}")
        # header against Python's wave module (plain PCM only)
        if case % 5 == 0 and KINDS[kind][0] == 1 and not ext and size_mode == "exact":
            with wave.open(path, "rb") as wf:
                info = run([path, "--info"]).stdout.decode()
                check(f"channels:     {wf.getnchannels()}\n" in info and f"frames:       {wf.getnframes()}\n" in info
                      and f"sample rate:  {wf.getframerate()} Hz\n" in info, f"--info vs wave module, case {case}")
    # larger file: many read chunks and jobs; audioop as a second implementation; thread counts
    r = random.Random(5)
    n = 44100 * 40
    sig = [int(32767 * math.sin(i * 0.0021) * (0.3 + 0.7 * ((i // 9000) % 7) / 6)) + r.randrange(-200, 200) for i in range(n)]
    sig = [max(-32768, min(32767, v)) for v in sig]
    big = os.path.join(tmp, "big.wav")
    with wave.open(big, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(44100)
        wf.writeframes(struct.pack(f"<{n}h", *sig))
    outs = [run([big, "--zoom", "300"], env={"BLOOD_THREADS": str(t)}).stdout for t in (1, 3, 10)]
    check(outs[0] == outs[1] == outs[2] and len(outs[0]) > 1000, "same output with 1, 3 and 10 threads")
    got = json.loads(outs[0])["data"]
    if audioop:
        frames = struct.pack(f"<{n}h", *sig)
        want = []
        for p in range((n + 299) // 300):
            lo, hi = audioop.minmax(frames[p * 600:(p + 1) * 600], 2)
            want += [lo, hi]
        check(got == want, "40 s file: peaks equal audioop.minmax")
    else:
        print("note: audioop unavailable, skipped")
    # stereo 16-bit through wave, mixed: model check on a large file
    st = os.path.join(tmp, "st.wav")
    samples = [r.randrange(-32768, 32768) for _ in range(2 * 300000)]
    with wave.open(st, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(48000)
        wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    want, _, _ = model_peaks("s16", 2, samples, 777, False)
    check(json.loads(run([st, "--zoom", "777"], env={"BLOOD_THREADS": "4"}).stdout)["data"] == want, "stereo 600k samples, mixed")
    want, _, _ = model_peaks("s16", 2, samples, 777, True)
    check(json.loads(run([st, "--zoom", "777", "--split-channels"]).stdout)["data"] == want, "stereo 600k samples, split")
    # SVG
    svg_path = os.path.join(tmp, "w.svg")
    p = run([st, "--width", "500", "--split-channels", "-o", svg_path])
    svg = open(svg_path).read()
    check(p.returncode == 0 and svg.startswith("<svg") and svg.count("<path") == 2 and svg.count("M") == 2 * 500
          and 'width="500"' in svg, "svg: two lanes, 500 segments each")
    # errors
    open(path, "wb").write(b"RIFF\x00\x00\x00\x00WAVEjunk")
    check(run([path]).returncode == 2, "no data chunk -> 2")
    open(path, "wb").write(b"not a wav file at all")
    p = run([path])
    check(p.returncode == 2 and b"not a RIFF/WAVE" in p.stderr, "not a wav -> 2")
    adpcm = make_wav("s16", 1, 8000, [0] * 10)
    adpcm = adpcm[:20] + struct.pack("<H", 2) + adpcm[22:]
    open(path, "wb").write(adpcm)
    p = run([path])
    check(p.returncode == 2 and b"unsupported" in p.stderr, "ADPCM -> 2")
    check(run([os.path.join(tmp, "missing.wav")]).returncode == 2, "missing file -> 2")
    check(run([st, "--bits", "12"]).returncode == 2, "bad --bits -> 2")
    check(run([st, "--zoom", "5", "--width", "5"]).returncode == 2, "--zoom with --width -> 2")
    shutil.rmtree(tmp)
    print(f"{checks - failures}/{checks} checks passed")
    if failures:
        sys.exit(1)
    print("ok: all black-box checks passed")


if __name__ == "__main__":
    main()
