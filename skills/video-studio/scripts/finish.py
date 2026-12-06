#!/usr/bin/env python3
"""Final gate before saying "done": format, loudness (fixed if off), platform + content checks, contact sheet, credits, report.

    finish.py out/film.mp4 [--project DIR] [--platform reels] [--lufs -14] [--tp -1] [--no-fix]

Steps (each delegated to ffmpeg-skill; never overwrites the input):
 1 probe     size / fps / duration vs project.json (mismatch = FAIL: re-render, don't upscale)
 2 loudness  measured; off target by > 1 LU or TP over ceiling -> loudness.py -> <name>-final.mp4 (unless --no-fix)
 3 check     check.py --platform P --content (black, frozen, silence, dropouts, flashes, safe sizes, codec…)
 4 look      look.py --tiles 3x2 --safe P -> out/<name>-sheet.png   (open it and LOOK before reporting)
 5 credits   every film/assets/*/CREDITS.md line with "Credit:" -> report
 6 report    out/<name>-report.md in the SKILL.md report format; JSON summary on stdout; exit 1 on any FAIL
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
F = os.path.join(os.path.realpath(os.path.join(HERE, "..", "vendor")), "kajisho5_ffmpeg-skill", "scripts")


def run(script, *args):
    p = subprocess.run(["python3", os.path.join(F, script), *args, "--json-brief"], capture_output=True, text=True)
    try:
        doc = json.loads(p.stdout[p.stdout.find("{"):]) if "{" in p.stdout else {}
    except json.JSONDecodeError:
        doc = {}
    doc["_code"] = p.returncode
    doc["_err"] = (p.stderr or "")[-400:]
    return doc


def probe(p):
    d = run("probe.py", p)
    v = d.get("video") or {}
    a = d.get("audio") or {}
    return {"duration": d.get("duration"), "width": v.get("width"), "height": v.get("height"), "fps": v.get("fps"),
            "vcodec": v.get("codec"), "acodec": (a or {}).get("codec"), "has_audio": bool(a)}


def find_project(path):
    d = os.path.dirname(os.path.abspath(path))
    for _ in range(4):
        if os.path.exists(os.path.join(d, "project.json")):
            return d
        d = os.path.dirname(d)
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("video")
    ap.add_argument("--project")
    ap.add_argument("--platform")
    ap.add_argument("--lufs", type=float)
    ap.add_argument("--tp", type=float)
    ap.add_argument("--no-fix", action="store_true")
    a = ap.parse_args()
    if not os.path.exists(a.video):
        sys.exit(f"missing {a.video}")
    proj = a.project or find_project(a.video)
    pj = json.load(open(os.path.join(proj, "project.json"))) if proj else {}
    platform = a.platform or pj.get("platform") or "youtube"
    lufs = a.lufs if a.lufs is not None else pj.get("lufs", -14)
    tp = a.tp if a.tp is not None else pj.get("true_peak", -1)
    outdir = os.path.join(proj, "out") if proj else os.path.dirname(os.path.abspath(a.video))
    base = re.sub(r"-final$", "", os.path.splitext(os.path.basename(a.video))[0])
    fails, warns, notes = [], [], []
    video = a.video

    # 1 probe
    m = probe(video)
    if not m["duration"]:
        sys.exit(f"probe failed: cannot read {video}")
    if pj:
        if (m["width"], m["height"]) != (pj["width"], pj["height"]):
            fails.append(f"size {m['width']}x{m['height']} ≠ project {pj['width']}x{pj['height']} (re-render at the project size)")
        if m["fps"] and abs(float(m["fps"]) - pj["fps"]) > 0.05:
            fails.append(f"fps {m['fps']} ≠ project {pj['fps']}")
    if not m["has_audio"]:
        warns.append("no audio track")

    # 2 loudness
    if m["has_audio"]:
        L = run("loudness.py", video, "--measure-only")
        mi = L.get("measured", {})
        try:
            li, ltp = float(mi.get("input_i")), float(mi.get("input_tp"))
        except (TypeError, ValueError):
            li = ltp = None
        if li is None:
            warns.append("loudness not measured: " + L.get("_err", "")[-120:])
        elif abs(li - lufs) > 1 or ltp > tp + 0.1:
            if a.no_fix:
                fails.append(f"loudness {li} LUFS / TP {ltp} (target {lufs} / {tp}); rerun without --no-fix")
            else:
                fixed = os.path.join(outdir, base + "-final.mp4")
                if os.path.abspath(fixed) == os.path.abspath(video):
                    fixed = os.path.join(outdir, base + "-final2.mp4")
                R = run("loudness.py", video, "-I", str(lufs), "--tp", str(tp), "-o", fixed, "--overwrite")
                if R["_code"]:
                    fails.append("loudness fix failed: " + (R.get("error") or {}).get("message", R["_err"][-160:]))
                else:
                    notes.append(f"loudness {li} → {lufs} LUFS: wrote {os.path.relpath(fixed)} (input kept)")
                    video = fixed
                    m = probe(video)

    # 3 check
    C = run("check.py", video, "--platform", platform, "--content", "--lufs", str(lufs), "--tp", str(tp))
    rows = C.get("checks", [])
    for r in rows:
        if r.get("status") == "FAIL":
            fails.append(f"check {r['check']}: {r.get('value')} (expected {r.get('expected')}) → {r.get('fix', '')}")
        elif r.get("status") == "WARN":
            warns.append(f"check {r['check']}: {r.get('value')} (expected {r.get('expected')})")
    if not rows:
        fails.append("check.py gave no rows: " + C.get("_err", "")[-160:])
    n_pass = sum(r.get("status") == "PASS" for r in rows)

    # 4 look
    sheet = os.path.join(outdir, base + "-sheet.png")
    safe = platform if platform in ("reels", "shorts", "tiktok", "youtube", "instagram", "ig", "youtube-shorts", "x", "facebook", "linkedin") else None
    Lk = run("look.py", video, "--tiles", "3x2", "-o", sheet, "--overwrite", *(["--safe", safe] if safe else []))
    if Lk["_code"] or not os.path.exists(sheet):
        warns.append("contact sheet failed: " + Lk.get("_err", "")[-120:])

    # 5 credits
    credits = []
    if proj:
        for cp in sorted(glob.glob(os.path.join(proj, "film", "assets", "*", "CREDITS.md"))):
            for line in open(cp, encoding="utf-8"):
                if "Credit:" in line:
                    credits.append(line.split("Credit:", 1)[1].strip())

    # 6 report
    fin = probe(video)
    lufs_now = None
    if fin["has_audio"]:
        L2 = run("loudness.py", video, "--measure-only")
        lufs_now = (L2.get("measured") or {}).get("input_i")
    done = (f"{os.path.relpath(video)} — {float(fin['duration']):.1f} s, {fin['width']}x{fin['height']}, {fin['fps']} fps, "
            f"{(fin['vcodec'] or '?').upper()}/{(fin['acodec'] or '-').upper()}, {lufs_now or '?'} LUFS")
    status = "FAIL" if fails else ("PASS with warnings" if warns else "PASS")
    md = [f"# {base} — finish report", "", "```",
          f"Done: {done}",
          f"Check: {platform} — {status} ({n_pass}/{len(rows)} checks pass)",
          f"Look: {os.path.relpath(sheet)} (open it: text in safe zones, faces clear, no blank frames)",
          "Credits: " + (" | ".join(credits) if credits else "none required"),
          "Notes: " + ("; ".join(notes) if notes else "-"), "```", ""]
    if fails:
        md += ["## FAIL", *[f"- {x}" for x in fails], ""]
    if warns:
        md += ["## WARN", *[f"- {x}" for x in warns], ""]
    rp = os.path.join(outdir, base + "-report.md")
    open(rp, "w", encoding="utf-8").write("\n".join(md))
    print("\n".join(md))
    print(json.dumps({"status": status, "final": video, "report": rp, "sheet": sheet, "fails": len(fails),
                      "warns": len(warns)}, ensure_ascii=False))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
