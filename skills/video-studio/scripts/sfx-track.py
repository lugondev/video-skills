#!/usr/bin/env python3
"""Lay many sound effects on one timeline -> a single effects track for ffmpeg-skill audio.py --effects.

    sfx-track.py cues.json -o build/fx.wav [--duration 42.0 | --like out/edit.mp4] [--gain -6]
    sfx-track.py --cue assets/sfx/whoosh.mp3@1.20 --cue assets/sfx/pop.mp3@3.5:-8 -o build/fx.wav --like edit.mp4

cues.json: [{"file": "assets/sfx/whoosh.mp3", "at": 1.2, "gain": -6, "trim": 0.8, "fade": 0.05}, ...]
  at    seconds on the video timeline where the sound starts (put a riser at hit - its duration)
  gain  dB for this cue (default 0; the whole track gets --gain on top)
  trim  keep only the first N seconds (optional), fade = fade-out seconds at the end (default 0.03)
Relative file paths resolve against the cues file's folder.
Then: audio.py edit.mp4 --music bed.mp3 --duck --effects build/fx.wav --effects-volume -10
"""
import argparse
import json
import os
import subprocess
import sys


def dur_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        sys.exit(f"ffprobe cannot read {p}")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("cues", nargs="?", help="cues.json")
    ap.add_argument("--cue", action="append", default=[], help="FILE@SECONDS[:GAIN_DB]")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--duration", type=float, help="track length (default: last cue end)")
    ap.add_argument("--like", help="take the length from this video/audio")
    ap.add_argument("--gain", type=float, default=0.0, help="dB on the whole track")
    ap.add_argument("--rate", type=int, default=48000)
    ap.add_argument("--overwrite", action="store_true")
    a = ap.parse_args()

    cues, base = [], os.getcwd()
    if a.cues:
        base = os.path.dirname(os.path.abspath(a.cues))
        cues = json.load(open(a.cues, encoding="utf-8"))
    for c in a.cue:
        f, _, rest = c.rpartition("@")
        at, _, g = rest.partition(":")
        cues.append({"file": f, "at": float(at), "gain": float(g) if g else 0})
    if not cues:
        sys.exit("no cues")
    if os.path.exists(a.output) and not a.overwrite:
        sys.exit(f"{a.output} exists (use --overwrite)")

    inputs, chains, ends = [], [], []
    for i, c in enumerate(cues):
        p = c["file"] if os.path.isabs(c["file"]) else os.path.join(base, c["file"])
        if not os.path.exists(p):
            sys.exit(f"cue {i}: missing {p}")
        d = dur_of(p)
        trim = min(float(c.get("trim") or d), d)
        fade = min(float(c.get("fade", 0.03)), trim / 2)
        at = max(0.0, float(c["at"]))
        ms = int(round(at * 1000))
        inputs += ["-i", p]
        chains.append(
            f"[{i}:a]aformat=sample_rates={a.rate}:channel_layouts=stereo,atrim=0:{trim:.3f},asetpts=PTS-STARTPTS,"
            f"afade=t=out:st={max(0, trim - fade):.3f}:d={fade:.3f},volume={float(c.get('gain', 0)):.2f}dB,"
            f"adelay={ms}|{ms}[c{i}]")
        ends.append(at + trim)
    total = a.duration or (dur_of(a.like) if a.like else max(ends))
    late = [i for i, e in enumerate(ends) if cues[i]["at"] >= total]
    if late:
        print(f"warn: cues {late} start after the track ends ({total:.2f}s) and are silent", file=sys.stderr)
    n = len(cues)
    mix = "".join(f"[c{i}]" for i in range(n)) + \
        f"amix=inputs={n}:duration=longest:normalize=0,volume={a.gain:.2f}dB,apad,atrim=0:{total:.3f},alimiter=limit=0.95[out]"
    os.makedirs(os.path.dirname(os.path.abspath(a.output)), exist_ok=True)
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inputs,
           "-filter_complex", ";".join(chains + [mix]), "-map", "[out]", "-ar", str(a.rate), a.output]
    r = subprocess.run(cmd)
    if r.returncode:
        sys.exit(r.returncode)
    print(json.dumps({"output": a.output, "duration": round(dur_of(a.output), 3), "cues": n}))


if __name__ == "__main__":
    main()
