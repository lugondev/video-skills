#!/usr/bin/env python3
"""Render a HyperFrames film with seek2mp4 (about 2x faster on Apple Silicon), and make a sheet to compare with HyperFrames.

    fast_render.py --install                                  once: npm package + Electron, about 400 MB, in ~/.local/share/video-studio/seek2mp4
    fast_render.py FILM_DIR -o out.mp4 [--audio mix.wav | --silent] [--preset fast|balanced|quality] [--blur 8] [--no-check]

seek2mp4 knows GSAP timelines and .clip windows only. This script adds the missing "hf-seek" event (mascots, three.js, canvas)
and refuses films that use what seek2mp4 would drop WITHOUT an error (sub-compositions, <video>, Lottie, variables...).
Exit: 0 rendered (still open the -check.png), 2 not suitable (use `hyperframes render`), 1 other errors.
Pages run without a browser sandbox: only films you made. See references/fast-render.md.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

VERSION = "0.2.9"
HOME = os.environ.get("VIDEO_STUDIO_SEEK2MP4") or os.path.expanduser("~/.local/share/video-studio/seek2mp4")
BIN = os.path.join(HOME, "node_modules", ".bin", "seek2mp4")
BRIDGE = """<script>(window.__timelines=window.__timelines||{}).__hfSeek={pause(){},totalTime(t){window.dispatchEvent(new CustomEvent("hf-seek",{detail:{time:t}}))}};</script>"""
UNSUPPORTED = [
    (r"data-composition-src", "sub-compositions (they vanish)"),
    (r"<video\b", "<video> clips"),
    (r"data-composition-variables|getVariables\(", "HyperFrames variables"),
    (r"\blottie\b", "Lottie"),
    (r"\.waitUntil\(|\bbuildReady\b", "async seeks (waitUntil / buildReady)"),
    (r"data-color-grad", "colour grading"),
]


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def install():
    os.makedirs(HOME, exist_ok=True)
    subprocess.run(["npm", "install", "--prefix", HOME, f"seek2mp4@{VERSION}", "--no-audit", "--no-fund", "--loglevel=error"], check=True)
    sys.exit(subprocess.run([BIN, "setup"]).returncode)


def sources(film, html):
    """The page and its own local scripts (minified libraries included: cheap to scan)."""
    out = [("index.html", re.sub(r"<!--.*?-->", "", html, flags=re.S))]
    for src in re.findall(r"<script[^>]+src=[\"']([^\"']+)", html):
        p = os.path.join(film, src.split("?")[0])
        if "://" not in src and os.path.isfile(p) and not re.search(r"gsap|three", os.path.basename(p), re.I):
            out.append((src, open(p, encoding="utf-8", errors="replace").read()))
    return out


def root(html):
    tag = next((t for t in re.findall(r"<[a-zA-Z][^>]*>", html) if "data-composition-id" in t), None) or sys.exit("no data-composition-id in index.html")
    get = lambda k, d=None: (re.search(rf"\b{k}=[\"']([\d.]+)", tag) or [None, d])[1]
    v = {k: get("data-" + k) for k in ("width", "height", "duration")}
    if not all(v.values()):
        print(f"not suitable: root needs data-width, data-height, data-duration (found {v})", file=sys.stderr)
        sys.exit(2)
    return int(float(v["width"])), int(float(v["height"])), float(v["duration"]), get("data-fps", "30")


def check(film, video, dur, fps, w, h):
    """A sheet of the same instants: top HyperFrames, bottom this render. For eyes only: a PSNR limit was tried and does not work
    (a right film with a system font 21.8 dB, the same film with a frozen canvas 21.9 dB)."""
    n = [round(dur * k * fps) for k in (0.12, 0.37, 0.62, 0.87)]
    sheet = os.path.splitext(video)[0] + "-check.png"
    size = f"scale=270:{round(270 * h / w / 2) * 2}"
    pairs = []
    with tempfile.TemporaryDirectory() as tmp:
        for f in n:
            t, d = f / fps, os.path.join(tmp, str(f))
            r = sh(["npx", "--yes", "hyperframes", "snapshot", film, "--at", f"{t:.4f}", "--no-end", "--output", d])
            ref = sorted(os.path.join(a, x) for a, _, fs in os.walk(d) for x in fs if x.endswith(".png") and "sheet" not in x)
            got = os.path.join(tmp, f"{f}.png")
            sh(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", f"select=eq(n\\,{f}),{size}", "-frames:v", "1", got])
            if not ref or not os.path.exists(got):
                sys.exit(f"check failed at {t:.2f} s (compare by eye):\n{(r.stderr or r.stdout)[-600:]}")
            one = os.path.join(tmp, f"{f}-ref.png")
            sh(["ffmpeg", "-v", "error", "-y", "-i", ref[0], "-vf", size, one])
            pairs += [one, got]
        k = len(n)
        order = "".join(f"[{2 * i}]" for i in range(k)) + f"hstack={k}[a];" + "".join(f"[{2 * i + 1}]" for i in range(k)) + f"hstack={k}[b];[a][b]vstack"
        sh(["ffmpeg", "-v", "error", "-y", *[x for p in pairs for x in ("-i", p)], "-filter_complex", order, sheet])
    print(f"LOOK at {sheet} before using the file (top: HyperFrames, bottom: this file; " + ", ".join(f"{f / fps:.1f}" for f in n) + " s)")


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("film", nargs="?")
    a.add_argument("-o", "--output")
    a.add_argument("--audio", help="finished mix, starting at 0 s")
    a.add_argument("--silent", action="store_true", help="the film has <audio>, render the picture only")
    a.add_argument("--preset", default="balanced", choices=["fast", "balanced", "quality"])
    a.add_argument("--blur", type=int, default=1, help="motion blur: subframes per frame, 8 looks like a camera")
    a.add_argument("--workers")
    a.add_argument("--no-check", action="store_true")
    a.add_argument("--install", action="store_true")
    a = a.parse_args()
    if a.install:
        install()
    if not a.film or not a.output:
        sys.exit("usage: fast_render.py FILM_DIR -o out.mp4   (--help)")
    if not os.path.exists(BIN):
        sys.exit("seek2mp4 is not installed (about 400 MB): fast_render.py --install")
    film, out = os.path.abspath(a.film), os.path.abspath(a.output)
    html = open(os.path.join(film, "index.html"), encoding="utf-8").read()
    src = sources(film, html)
    why = [f"{what} in {name}" for rx, what in UNSUPPORTED for name, s in src if re.search(rx, s, re.I)]
    if re.search(r"<audio\b", src[0][1]) and not (a.audio or a.silent):
        why.append("<audio> in the film: pass --audio with the finished mix, or --silent")
    if a.audio and not os.path.isfile(a.audio):
        sys.exit(f"no such file: {a.audio}")
    if why:
        print("not suitable, use `hyperframes render`:\n  " + "\n  ".join(why), file=sys.stderr)
        sys.exit(2)
    w, h, dur, fps = root(html)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    page = os.path.join(film, ".fast-render.html")  # next to index.html so relative paths work
    pic = os.path.splitext(out)[0] + ".picture.mp4" if a.audio else out
    try:
        with open(page, "w", encoding="utf-8") as f:
            i = html.lower().rfind("</body>")
            f.write(html[:i] + BRIDGE + html[i:] if i >= 0 else html + BRIDGE)
        cmd = [BIN, "render", page, "-o", pic, "--width", str(w), "--height", str(h), "--fps", fps, "--duration", str(dur), "--preset", a.preset, "--seek", "hyperframes"]
        cmd += ["--subframes", str(a.blur)] if a.blur > 1 else []
        cmd += ["--workers", a.workers] if a.workers else []
        code = subprocess.run(cmd).returncode
    finally:
        if os.path.exists(page):
            os.remove(page)
    if code:
        sys.exit("seek2mp4 failed: use `hyperframes render`")
    if a.audio:
        r = sh(["ffmpeg", "-v", "error", "-y", "-i", pic, "-i", a.audio, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "apad", "-c:a", "aac", "-b:a", "256k", "-t", str(dur), "-movflags", "+faststart", out])
        if r.returncode:
            sys.exit(r.stderr)
        os.remove(pic)
    if not a.no_check:
        if not shutil.which("npx"):
            sys.exit("npx is needed for the check")
        check(film, out, dur, float(fps), w, h)
    print(f"ok {out}")


if __name__ == "__main__":
    main()