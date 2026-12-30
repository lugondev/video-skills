#!/usr/bin/env python3
"""One project, one contract: project.json (format) + build/edl.json (shots) shared by every engine.

    project.py init NAME [--aspect 9:16] [--fps 30] [--platform reels] [--src media/sources/NAME] [--root media/content]
                        [--profile ID|none] [--mascot ID|none] [--style ID] [--user NAME]   plugins, see studio.py
    project.py status   [DIR]                       what exists, what is next
    project.py shots    [DIR] [--only s01,s03] [--jobs 3]   EDL -> film/assets/shots/<id>.mp4 at the project format (ffmpeg-skill),
                        then the colour of all shots is matched (color_match.py; --no-match skips it)
    project.py rough    [DIR]                       shots joined in EDL order -> build/rough.mp4 (preview / ffmpeg-only route)
    project.py cues     [DIR] [--on-cuts whoosh] [--lead 0.15] [--html] [--track]
                        EDL sfx -> build/cues.json (+ build/fx.wav with --track, or HyperFrames <audio> tags with --html)

DIR defaults to the current folder. Layout (same as earlier projects):
    project.json  brief.md  build/edl.json  build/cuts/  film/ (HyperFrames)  film/assets/{shots,music,sfx,audio,photos}  out/
edl.json: {"shots": [{"id": "s01", "src": "clip.MP4" | "photo.jpg", "in": 3.2, "dur": 2.1,
                      "crop_x": 0.5, "crop_y": 0.5, "zoom": "in", "note": "hook",
                      "sfx": "whoosh" | [{"name": "pop", "at": 0.4, "gain": -6}]}]}
  src resolves against project.json "src"; images become Ken-Burns clips (insert.py); "at" is seconds from the shot's start.
"""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
V = os.path.realpath(os.path.join(HERE, "..", "vendor"))
F = os.path.join(V, "kajisho5_ffmpeg-skill", "scripts")
SIZES = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080), "4:5": (1080, 1350)}
DEFAULT_PLATFORM = {"9:16": "reels", "16:9": "youtube", "1:1": "instagram", "4:5": "instagram"}
IMG = (".jpg", ".jpeg", ".png", ".webp", ".heic", ".tif", ".tiff")
AUD = (".wav", ".mp3", ".m4a", ".ogg", ".flac", ".aiff", ".aif")

BRIEF = """# {name}

Decisions before building: references/directing.md §1. Facts go in build/facts.json (§4).

- Goal / audience:
- Platform & format: {platform}, {w}x{h}, {fps} fps, {lufs} LUFS
- Length target:
- One sentence the viewer repeats after watching:
- Flow (directing.md §2) and the shape rejected, why:
- Hook (first 2 s: moving picture + words; the film's question, not its answer):
- Design read + dials (variance / motion / density, 1-10):
- Visual language per claim (what is on screen when it is said, licence checked):
- Reference video (rea-video breakdown, references/reverse.md):
- Must show / must say:
- Brand (colours, font, logo):
- Music mood / SFX style:

## Promo only (directing.md §7)
- Objective + the one measure:
- CTA, exact words:
- Mandatories (logo, URL, legal):
- Placement (feed ad: pain by 2 s, mark by 5 s | launch film):
- Routes (2-3, one line + key frame each; chosen, rejected and why):

## Deliverables
- out/{name}-{platform}.mp4 (+ cutdowns / formats:)
- cover, caption.txt, pinned-comment.txt (handoff.py)

## Approvals
- [ ] Brief approved
- [ ] Script + facts approved (script_check.py PASS)
- [ ] Storyline / storyboard / EDL approved
- [ ] Preview approved
- [ ] Final approved

## Posted
- link, visibility, date; numbers after 24 h / 7 days (For You share per video):
"""


def load(d):
    p = os.path.join(d, "project.json")
    if not os.path.exists(p):
        sys.exit(f"no project.json in {d} — run `project.py init NAME` first")
    return json.load(open(p, encoding="utf-8"))


def edl(d):
    p = os.path.join(d, "build", "edl.json")
    if not os.path.exists(p):
        sys.exit(f"no {p}")
    e = json.load(open(p, encoding="utf-8"))
    t = 0.0
    for s in e["shots"]:
        s["start"] = round(t, 3)
        t += float(s["dur"])
    e["total"] = round(t, 3)
    return e


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    try:
        doc = json.loads(p.stdout)
    except json.JSONDecodeError:
        doc = {"error": {"message": (p.stderr or p.stdout)[-600:]}}
    return p.returncode, doc


HDR_TRC = ("smpte2084", "arib-std-b67")


def is_hdr(p):
    """PQ/HLG transfer or BT.2020 primaries (phone HDR footage)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=color_transfer,color_primaries", "-of", "json", p], capture_output=True, text=True)
    try:
        st = json.loads(r.stdout)["streams"][0]
    except (json.JSONDecodeError, KeyError, IndexError):
        return False
    return st.get("color_transfer") in HDR_TRC or st.get("color_primaries") == "bt2020"


def media_len(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


# ---------- commands ----------

def cmd_init(a):
    if a.aspect not in SIZES:
        sys.exit(f"--aspect one of {list(SIZES)}")
    d = os.path.join(a.root, a.name)
    if os.path.exists(os.path.join(d, "project.json")):
        sys.exit(f"{d}/project.json exists — not overwriting")
    w, h = SIZES[a.aspect]
    platform = a.platform or DEFAULT_PLATFORM[a.aspect]
    src = a.src or os.path.join(os.path.dirname(os.path.abspath(a.root)), "sources", a.name)
    for sub in ("build/cuts", "film/assets/shots", "film/assets/music", "film/assets/sfx",
                "film/assets/audio", "film/assets/photos", "out"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    os.makedirs(src, exist_ok=True)
    pj = {"name": a.name, "aspect": a.aspect, "width": w, "height": h, "fps": a.fps, "platform": platform,
          "lufs": -14, "true_peak": -1, "src": os.path.relpath(src, d)}
    json.dump(pj, open(os.path.join(d, "project.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    bp = os.path.join(d, "brief.md")
    if not os.path.exists(bp):
        open(bp, "w", encoding="utf-8").write(BRIEF.format(name=a.name, platform=platform, w=w, h=h, fps=a.fps, lufs=-14))
    ep = os.path.join(d, "build", "edl.json")
    if not os.path.exists(ep):
        json.dump({"shots": []}, open(ep, "w"), indent=1)
    cmd = [sys.executable, os.path.join(HERE, "studio.py"), "apply", d, "--user", a.user]
    for k in ("profile", "mascot", "style"):
        if getattr(a, k):
            cmd += ["--" + k, getattr(a, k)]
    print(json.dumps({"project": d, **pj}, ensure_ascii=False), flush=True)
    if subprocess.run(cmd).returncode:
        sys.exit("project made, plugins not applied: fix the choice, then run studio.py apply " + d)


def cmd_status(a):
    import color_match
    d = a.dir
    pj = load(d)
    print(f"{pj['name']}: {pj['width']}x{pj['height']} {pj['fps']} fps → {pj['platform']} ({pj['lufs']} LUFS)")
    print(f"  profile {pj.get('profile', '-')}, mascot {pj.get('mascot', '-')}, style {pj.get('style', '-')}  (switch: studio.py apply)")
    src = os.path.normpath(os.path.join(d, pj["src"]))
    n_src = len([f for f in os.listdir(src) if not f.startswith(".")]) if os.path.isdir(src) else 0
    e = edl(d) if os.path.exists(os.path.join(d, "build", "edl.json")) else {"shots": [], "total": 0}
    made = [s for s in e["shots"] if os.path.exists(os.path.join(d, "film", "assets", "shots", s["id"] + ".mp4"))]
    sfx = [f for f in os.listdir(os.path.join(d, "film", "assets", "sfx")) if f.endswith(AUD)]
    mus = [f for f in os.listdir(os.path.join(d, "film", "assets", "music")) if f.endswith(AUD)]
    outs = sorted(os.listdir(os.path.join(d, "out")))
    b = lambda *x: os.path.join(d, "build", *x)
    has_voice = os.path.exists(b("voice.json"))
    rows = [
        ("brief", os.path.exists(os.path.join(d, "brief.md")), "fill brief.md, agree it with the user (directing.md §1)"),
        ("facts", os.path.exists(b("facts.json")) or not has_voice, "numbers and claims in build/facts.json, sourced (directing.md §4)"),
        ("script", not has_voice or os.path.exists(b("voice.timing.json")), "script_check.py, then tts.py script"),
        ("sources", n_src > 0, f"put footage in {src} (fetch.sh / user files)"),
        ("edl", len(e["shots"]) > 0, "write build/edl.json from transcript + probe (user approves)"),
        ("shots", e["shots"] and len(made) == len(e["shots"]), f"project.py shots  ({len(made)}/{len(e['shots'])})"),
        ("colour", bool(made) and not color_match.pending(d), "color_match.py (project.py shots runs it)"),
        ("music/sfx", bool(sfx or mus), "find-audio.py search/get → film/assets/{music,sfx}"),
        ("film", os.path.exists(os.path.join(d, "film", "index.html")), "HyperFrames composition in film/ (or project.py rough)"),
        ("out", bool(outs), "render → out/, then finish.py"),
        ("report", any(o.endswith("-report.md") for o in outs), "finish.py out/<file>.mp4"),
        ("handoff", "caption.txt" in outs and any("cover" in o for o in outs), "cover + caption.txt + pinned-comment.txt, handoff.py"),
    ]
    for k, ok, nxt in rows:
        print(f"  {'ok  ' if ok else 'todo'} {k:<10} " + ("" if ok else nxt))
    print(f"  edl total {e['total']} s, {len(e['shots'])} shots; sfx {len(sfx)}, music {len(mus)}; out: {', '.join(outs) or '-'}")


def make_shot(d, pj, s):
    sid = s["id"]
    key = {k: s.get(k) for k in ("src", "in", "dur", "crop_x", "crop_y", "zoom")}
    key.update(fmt=[pj["width"], pj["height"], pj["fps"]], v=3)
    cuts = os.path.join(d, "build", "cuts")
    stamp = os.path.join(cuts, sid + ".json")
    out = os.path.join(d, "film", "assets", "shots", sid + ".mp4")
    if os.path.exists(out) and os.path.exists(stamp) and json.load(open(stamp)) == key:
        return f"{sid}: up to date"
    src = s["src"] if os.path.isabs(s["src"]) else os.path.normpath(os.path.join(d, pj["src"], s["src"]))
    if not os.path.exists(src):
        return f"{sid}: FAIL missing source {src}"
    W, H, fps = str(pj["width"]), str(pj["height"]), str(pj["fps"])
    note = ""
    if src.lower().endswith(IMG):
        cmd = ["python3", F + "/insert.py", src, "--duration", str(s["dur"]), "--width", W, "--height", H, "--fps", fps,
               "--zoom", s.get("zoom", "in"), "-o", out, "--overwrite", "--json-brief"]
        code, doc = run(cmd)
        if code:
            return f"{sid}: FAIL insert: {doc.get('error', {}).get('message')}"
    else:
        cut = os.path.join(cuts, sid + "_cut.mp4")
        code, doc = run(["python3", F + "/cut.py", src, "--start", str(s["in"]), "--end", str(round(float(s["in"]) + float(s["dur"]), 3)),
                         "--accurate", "-o", cut, "--overwrite", "--json-brief"])
        if code:
            return f"{sid}: FAIL cut: {doc.get('error', {}).get('message')}"
        fit = ["python3", F + "/fit.py", cut, "--aspect", pj["aspect"], "--fit", "crop", "--width", W, "--fps", fps,
               "--crop-x", str(s.get("crop_x", 0.5)), "-o", out, "--overwrite", "--json-brief"]
        if "crop_y" in s:
            fit += ["--crop-y", str(s["crop_y"])]
        if s.get("zoom"):
            fit += ["--zoom", s["zoom"]]
        code, doc = run(fit)
        if code:
            return f"{sid}: FAIL fit: {doc.get('error', {}).get('message')}"
        os.remove(cut)
        # Phone HDR (HLG/PQ, 10-bit BT.2020) would make HyperFrames render HDR HEVC: tone-map to SDR BT.709 H.264.
        if is_hdr(out):
            sdr = os.path.join(cuts, sid + "_sdr.mp4")
            p = subprocess.run(["python3", F + "/color.py", out, "--to-sdr", "-o", sdr], capture_output=True, text=True)
            if p.returncode or not os.path.exists(sdr):
                return f"{sid}: FAIL to-sdr: {(p.stderr or p.stdout)[-300:]}"
            os.replace(sdr, out)
            note = "  (HDR → SDR)"
    json.dump(key, open(stamp, "w"))
    got = media_len(out) or 0
    off = "" if abs(got - float(s["dur"])) <= 1.0 / pj["fps"] + 0.01 else f"  WARN length {got:.3f}s ≠ EDL {s['dur']}s"
    return f"{sid}: ok {os.path.relpath(out, d)} ({got:.2f}s){note}{off}"


def cmd_shots(a):
    d, pj, e = a.dir, load(a.dir), edl(a.dir)
    os.makedirs(os.path.join(d, "build", "cuts"), exist_ok=True)
    shots = e["shots"]
    if a.only:
        want = set(a.only.split(","))
        shots = [s for s in shots if s["id"] in want]
    bad = 0
    with ThreadPoolExecutor(a.jobs) as ex:
        for line in ex.map(lambda s: make_shot(d, pj, s), shots):
            print(line, flush=True)
            bad += "FAIL" in line
    if not bad and not a.no_match:
        import color_match
        color_match.match(d)
    sys.exit(1 if bad else 0)


def cmd_rough(a):
    d, e = a.dir, edl(a.dir)
    files = [os.path.join(d, "film", "assets", "shots", s["id"] + ".mp4") for s in e["shots"]]
    miss = [f for f in files if not os.path.exists(f)]
    if miss:
        sys.exit(f"{len(miss)} shots not made — run `project.py shots` ({os.path.basename(miss[0])}…)")
    out = os.path.join(d, "build", "rough.mp4")
    code, doc = run(["python3", F + "/join.py", *files, "-o", out, "--overwrite", "--on-silent", "warn", "--json-brief"])
    if code:
        sys.exit(f"join failed: {doc.get('error', {}).get('message')}")
    print(f"ok {out} ({media_len(out) or 0:.2f}s, EDL {e['total']}s)")


def find_sfx(d, name):
    sd = os.path.join(d, "film", "assets", "sfx")
    if os.path.exists(os.path.join(sd, name)):
        return os.path.join(sd, name)
    for f in sorted(os.listdir(sd)):
        if os.path.splitext(f)[0] == name and f.endswith(AUD):
            return os.path.join(sd, f)
    have = sorted({os.path.splitext(f)[0] for f in os.listdir(sd) if f.endswith(AUD)})
    sys.exit(f"sfx '{name}' not in film/assets/sfx (have: {', '.join(have) or 'none'}) — "
             f"find-audio.py search \"{name}\" then get <ID>={name} --out {sd}")


def cmd_cues(a):
    d, e = a.dir, edl(a.dir)
    cues = []
    for i, s in enumerate(e["shots"]):
        if a.on_cuts and i > 0:
            cues.append({"name": a.on_cuts, "at": max(0, s["start"] - a.lead), "gain": a.cut_gain, "shot": s["id"]})
        sx = s.get("sfx")
        for c in ([{"name": sx}] if isinstance(sx, str) else (sx or [])):
            cues.append({"name": c["name"], "at": round(s["start"] + float(c.get("at", 0)), 3), "gain": c.get("gain", 0),
                         "shot": s["id"], **({"trim": c["trim"]} if "trim" in c else {})})
    if not cues:
        sys.exit("no cues: add \"sfx\" to EDL shots or pass --on-cuts whoosh")
    build = os.path.join(d, "build")
    out = []
    for c in sorted(cues, key=lambda c: c["at"]):
        p = find_sfx(d, c["name"])
        out.append({"file": os.path.relpath(p, build), **{k: v for k, v in c.items() if k != "name"}, "name": c["name"]})
    cp = os.path.join(build, "cues.json")
    json.dump(out, open(cp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print(f"ok {cp}: {len(out)} cues over {e['total']} s")
    if a.html:
        film = os.path.join(d, "film")
        for i, c in enumerate(out):
            p = os.path.normpath(os.path.join(build, c["file"]))
            ln = media_len(p) or 1
            vol = round(0.35 * 10 ** (float(c.get("gain", 0)) / 20), 3)
            print(f'<audio id="fx-{i:02d}" class="clip" src="{os.path.relpath(p, film)}" data-start="{c["at"]}" '
                  f'data-duration="{round(min(ln, c.get("trim") or ln), 3)}" data-volume="{vol}" data-track-index="{4 + i % 2}"></audio>')
    if a.track:
        r = subprocess.run(["python3", os.path.join(HERE, "sfx-track.py"), cp, "-o", os.path.join(build, "fx.wav"),
                            "--duration", str(e["total"]), "--overwrite"])
        sys.exit(r.returncode)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    i = sp.add_parser("init")
    i.add_argument("name")
    i.add_argument("--aspect", default="9:16")
    i.add_argument("--fps", type=int, default=30)
    i.add_argument("--platform")
    i.add_argument("--src")
    i.add_argument("--root", default="media/content")
    i.add_argument("--profile", help="character profile id or none (studio.py list)")
    i.add_argument("--mascot", help="mascot plugin id or none (studio.py list)")
    i.add_argument("--style", help="style plugin id (studio.py list)")
    i.add_argument("--user", default="me", help="whose remembered plugin choices")
    for n in ("status", "shots", "rough", "cues"):
        p = sp.add_parser(n)
        p.add_argument("dir", nargs="?", default=".")
        if n == "shots":
            p.add_argument("--only")
            p.add_argument("--jobs", type=int, default=3)
            p.add_argument("--no-match", action="store_true", help="keep each shot's own colour")
        if n == "cues":
            p.add_argument("--on-cuts", help="sfx name placed at every cut")
            p.add_argument("--lead", type=float, default=0.15, help="seconds before the cut (whoosh peaks on it)")
            p.add_argument("--cut-gain", type=float, default=-4)
            p.add_argument("--html", action="store_true", help="print HyperFrames <audio> clips")
            p.add_argument("--track", action="store_true", help="also render build/fx.wav with sfx-track.py")
    a = ap.parse_args()
    {"init": cmd_init, "status": cmd_status, "shots": cmd_shots, "rough": cmd_rough, "cues": cmd_cues}[a.cmd](a)


if __name__ == "__main__":
    main()
