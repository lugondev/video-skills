#!/usr/bin/env python3
"""Voice file -> mascot mouth track. Reads the sound itself (loudness + vowel colour), so any language works, Vietnamese included.

    mouth.py VOICE.wav -o film/assets/plugins/mouth-voice.js [--name voice] [--at 0]

Film: <script src="assets/plugins/mouth-voice.js"></script> … VideoMascot.mount(el, { cues, mouth: VS_MOUTH.voice })
--at = second, on the mascot's own clock, where the voice starts. Use the voice alone, not a mix with music.
"""
import argparse
import array
import json
import os
import subprocess
import sys

RATE, FPS = 16000, 30


def band(path, flt):
    """RMS per video frame after an ffmpeg filter."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-af", flt, "-ac", "1", "-ar", str(RATE), "-f", "s16le", "-"], capture_output=True)
    if p.returncode or not p.stdout:
        sys.exit(f"ffmpeg could not read {path}: {p.stderr.decode()[-300:] or 'no audio'}")
    s = array.array("h", p.stdout[:len(p.stdout) // 2 * 2])
    if sys.byteorder == "big":
        s.byteswap()
    step = RATE / FPS
    out = []
    for i in range(int(len(s) / step)):
        f = s[int(i * step):int((i + 1) * step)]
        out.append((sum(x * x for x in f) / max(1, len(f))) ** .5)
    return out


def blur(v):
    return [(v[max(0, i - 1)] + 2 * x + v[min(len(v) - 1, i + 1)]) / 4 for i, x in enumerate(v)]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("voice")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--name", default="voice")
    ap.add_argument("--at", type=float, default=0)
    a = ap.parse_args()
    body = band(a.voice, "highpass=f=120,lowpass=f=3500")
    low, high = band(a.voice, "highpass=f=250,lowpass=f=900"), band(a.voice, "highpass=f=1400,lowpass=f=3200")
    if not body:
        sys.exit("voice is shorter than one frame")
    loud = sorted(body)[int(len(body) * .92)] or 1
    gate = .07 * loud
    opened = blur([min(1.0, max(0, (x - gate) / (loud - gate))) ** .7 for x in body])
    ratio = [h / (l + h + 1) for l, h in zip(low, high)]
    voiced = sorted(r for r, x in zip(ratio, body) if x > gate) or [0, 1]
    lo, hi = voiced[int(len(voiced) * .1)], voiced[int(len(voiced) * .85)]
    wide = blur(blur([min(1, max(0, (r - lo) / (hi - lo or 1))) for r in ratio]))
    # "on" = speaking: short gaps between words stay on, so the mouth closes instead of jumping back to the pose's smile
    talk = [x > gate for x in body]
    on = [1.0 if any(talk[max(0, i - 7):i + 5]) else 0.0 for i in range(len(talk))]
    on = blur(blur(on)) + [0.0]
    doc = {"fps": FPS, "at": a.at, "open": [round(x, 2) for x in opened] + [0], "wide": [round(x, 2) for x in wide] + [0], "on": [round(x, 2) for x in on]}
    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    with open(a.output, "w", encoding="utf-8") as f:
        f.write(f"(window.VS_MOUTH = window.VS_MOUTH || {{}})[{json.dumps(a.name)}] = {json.dumps(doc, separators=(',', ':'))};\n")
    print(f"ok {a.output}: {len(body) / FPS:.2f} s, speaking {sum(talk) / len(talk):.0%}")


if __name__ == "__main__":
    main()