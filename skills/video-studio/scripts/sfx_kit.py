#!/usr/bin/env python3
"""Signature sounds of a profile: one timbre + pitch gives a whole family of short reaction sounds.

    sfx_kit.py OUTDIR [--timbre wood|bell|robot|soft] [--pitch 1.0]     write every sound as WAV (to listen, or to edit)

Everything is synthesised here, so there is no licence and no credit line. studio.py uses kit() and mix().
"""
import argparse
import array
import io
import math
import os
import random
import subprocess
import sys
import wave

RATE = 48000
TIMBRES = ("wood", "bell", "robot", "soft")
# sound -> notes (start s, semitones from the base note, length s, glide in semitones, level); "~" = whoosh (start, length, from Hz, to Hz, level)
MOTIF = {
    "enter": [("~", 0, .34, 500, 3200, .5), (.26, 0, .16, 0, .8), (.36, 7, .3, 0, 1)],
    "exit": [(0, 7, .14, 0, .8), (.1, 0, .2, 0, .8), ("~", .12, .36, 3000, 450, .5)],
    "wave": [(0, 4, .14, 0, .8), (.12, 7, .14, 0, .9), (.24, 4, .14, 0, .7), (.36, 7, .28, 0, .9)],
    "point": [(0, 7, .1, 0, .7), (.08, 12, .24, 0, 1)],
    "pointUp": [(0, 5, .1, 0, .7), (.08, 12, .24, 0, 1)],
    "thumbsUp": [(0, 0, .1, 0, .8), (.1, 12, .3, 0, 1)],
    "success": [(0, 0, .14, 0, .8), (.1, 4, .14, 0, .8), (.2, 7, .14, 0, .9), (.3, 12, .6, 0, 1)],
    "celebrate": [(0, 0, .12, 0, .8), (.09, 4, .12, 0, .8), (.18, 7, .12, 0, .9), (.27, 12, .2, 0, 1), (.42, 7, .12, 0, .8), (.51, 12, .2, 0, 1), (.51, 16, .7, 0, .8)],
    "laugh": [(0, 12, .09, -2, .8), (.12, 11, .09, -2, .8), (.24, 9, .09, -2, .8), (.36, 7, .16, -3, .8)],
    "surprised": [(0, 0, .26, 14, .9), (.27, 16, .3, 0, 1)],
    "think": [(0, -5, .22, 2, .6), (.3, -3, .34, -2, .6)],
    "idea": [(0, 7, .1, 0, .7), (.09, 12, .1, 0, .8), (.18, 19, .7, 0, 1)],
    "fail": [(0, 3, .2, -1, .9), (.22, 2, .2, -1, .9), (.44, 1, .2, -1, .9), (.66, 0, .6, -6, 1)],
    "sad": [(0, 3, .3, 0, .7), (.28, -2, .6, -2, .7)],
    "angry": [(0, -12, .12, 1, 1), (.14, -12, .12, 1, 1), (.28, -13, .34, -2, 1)],
    "shrug": [(0, 0, .14, 3, .7), (.16, 4, .2, -5, .7)],
    "nod": [(0, 7, .08, 0, .6), (.16, 7, .1, 0, .7)],
    "shakeHead": [(0, 5, .07, 0, .6), (.1, 3, .07, 0, .6), (.2, 5, .07, 0, .6), (.3, 3, .1, 0, .6)],
    "present": [(0, 4, .1, 0, .7), (.08, 9, .26, 0, .9)],
    "jump": [("~", 0, .3, 600, 2600, .35), (0, 0, .3, 12, .8), (.5, 0, .1, 0, .7)],
    "dance": [(0, 0, .1, 0, .7), (.12, 4, .1, 0, .7), (.24, 7, .1, 0, .7), (.36, 4, .1, 0, .7), (.48, 9, .2, 0, .8)],
    "scared": [(0, 6, .5, 0, .5), (0, 7, .5, 0, .5), (.05, 13, .3, -1, .6)],
    "sleepy": [(0, 4, .35, -3, .6), (.38, 0, .6, -4, .5)],
    "love": [(0, 7, .14, 0, .7), (.14, 12, .14, 0, .8), (.28, 16, .45, 0, .8)],
    "facepalm": [(0, -2, .1, 0, .9), (.12, -5, .45, -2, .7)],
    "bow": [(0, 0, .5, 0, .6), (0, 4, .5, 0, .5), (0, 7, .5, 0, .5)],
    "title": [("~", 0, .2, 900, 3800, .35), (.14, 0, .18, 0, .8)],
    "cut": [("~", 0, .3, 400, 3600, .7)],
}


def note(buf, timbre, at, freq, length, glide, level):
    i0, ph, vib = int(at * RATE), 0.0, timbre == "robot"
    ring = {"wood": .10 + length * .25, "bell": .25 + length * .6, "robot": length, "soft": .12 + length * .45}[timbre]
    n = int((length if vib else ring * 4.5) * RATE)
    rng = random.Random(int(freq))
    for i in range(n):
        t = i / RATE
        f = freq * 2 ** (glide * min(1, t / length) / 12)
        if vib:
            f *= 1 + .012 * math.sin(2 * math.pi * 27 * t)
        ph += 2 * math.pi * f / RATE
        if timbre == "wood":
            v = math.sin(ph) * math.exp(-t / ring) + .35 * math.sin(3.93 * ph) * math.exp(-t / .028) + (.3 * rng.uniform(-1, 1) * math.exp(-t / .0025))
        elif timbre == "bell":
            v = .8 * math.sin(ph) * math.exp(-t / ring) + .4 * math.sin(2.76 * ph) * math.exp(-t / (ring * .45)) + .2 * math.sin(5.4 * ph) * math.exp(-t / (ring * .2))
        elif timbre == "robot":
            v = (math.sin(ph) + math.sin(3 * ph) / 3.4 + math.sin(5 * ph) / 7) * .75 * min(1, (length - t) / .03)
        else:
            v = (math.sin(ph) + .22 * math.sin(2 * ph)) * math.exp(-t / ring)
        k = i0 + i
        if k >= len(buf):
            buf.extend([0.0] * (k - len(buf) + RATE // 4))
        buf[k] += v * level * min(1, t / (.02 if timbre == "soft" else .003))


def whoosh(buf, at, length, f0, f1, level):
    i0, rng, lo, band = int(at * RATE), random.Random(7), 0.0, 0.0
    n = int(length * RATE)
    buf.extend([0.0] * max(0, i0 + n - len(buf)))
    for i in range(n):
        x = i / n
        g = 2 * math.sin(math.pi * f0 * (f1 / f0) ** x / RATE)
        lo += g * band
        band += g * (rng.uniform(-1, 1) - lo - .9 * band)
        buf[i0 + i] += band * level * math.sin(math.pi * x) ** 1.5


def sound(name, timbre="wood", pitch=1.0):
    buf, base = [], {"wood": 523.25, "bell": 783.99, "robot": 392.0, "soft": 440.0}[timbre] * pitch
    for m in MOTIF[name]:
        if m[0] == "~":
            whoosh(buf, *m[1:])
        else:
            note(buf, timbre, m[0], base * 2 ** (m[1] / 12), m[2], m[3], m[4])
    top = max(map(abs, buf)) or 1
    while buf and abs(buf[-1]) < top * .001:
        buf.pop()
    fade = min(len(buf), int(.01 * RATE))
    for i in range(fade):
        buf[-1 - i] *= i / fade
    return [v * .5 / top for v in buf]


def load(path, gain=.5):
    """Any audio file -> mono samples with the same peak as the synthesised ones."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"], capture_output=True)
    s = array.array("h", p.stdout[:len(p.stdout) // 2 * 2])
    if p.returncode or not s:
        sys.exit(f"ffmpeg could not read {path}")
    if sys.byteorder == "big":
        s.byteswap()
    top = max(map(abs, s)) or 1
    return [v * gain / top for v in s]


def wav(samples, rate=RATE):
    step = RATE // rate
    pcm = array.array("h", (int(max(-1, min(1, v)) * 32767) for v in samples[::step]))
    if sys.byteorder == "big":
        pcm.byteswap()
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm.tobytes())
    return out.getvalue()


def mix(events, length):
    """[(seconds, samples)] -> one track of exactly `length` seconds."""
    track = [0.0] * int(length * RATE)
    for at, s in events:
        i0 = int(at * RATE)
        for i in range(max(0, min(len(s), len(track) - i0))):
            track[i0 + i] += s[i]
    return track


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("outdir")
    ap.add_argument("--timbre", choices=TIMBRES, default="wood")
    ap.add_argument("--pitch", type=float, default=1.0)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    for name in MOTIF:
        with open(os.path.join(a.outdir, name + ".wav"), "wb") as f:
            f.write(wav(sound(name, a.timbre, a.pitch)))
    print(f"ok {len(MOTIF)} sounds in {a.outdir}")


if __name__ == "__main__":
    main()