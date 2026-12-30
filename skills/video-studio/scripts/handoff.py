#!/usr/bin/env python3
"""Hand-off check: is out/ ready for the user to post? (references/directing.md §9)

    handoff.py [P] [--cover FILE] [--draft]

Checks P/out/ for: the upload file (a finish.py report next to it), a cover image, caption.txt, pinned-comment.txt.
  cover    makes <cover>-grid.png: the 1:1.29 crop the profile grid shows, at 200 px wide (what viewers see) and
           at 2x for you to read. OPEN IT: the number and ~3 words must read at 200 px; nothing important outside the crop.
  caption  first line ≤ 100 characters (it is the YouTube title and the only line before "more"), no long dashes,
           ≤ 4000 characters with hashtags, ≤ 5 hashtags.
  pinned   every "Credit:" line of film/assets/*/CREDITS.md appears verbatim (CC BY is a licence condition, as text).
--draft writes caption.txt / pinned-comment.txt templates when missing (never overwrites). The user posts; never upload.
Exit 1 when something required is missing or wrong.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys

IMG = (".png", ".jpg", ".jpeg", ".webp")
CAPTION_TEMPLATE = """<một câu khẳng định gây bàn luận, ≤ 100 ký tự, không chào hỏi>

<cơ chế: vì sao nó xảy ra>
<bằng chứng: một con số và nguồn/ngày>

#kenh #chude #chude
"""


def probe_size(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                        "-of", "json", p], capture_output=True, text=True)
    try:
        s = json.loads(r.stdout)["streams"][0]
        return int(s["width"]), int(s["height"])
    except (KeyError, IndexError, ValueError, json.JSONDecodeError):
        return None


def credits(P):
    out = []
    for cp in sorted(glob.glob(os.path.join(P, "film", "assets", "*", "CREDITS.md"))):
        for line in open(cp, encoding="utf-8"):
            if "Credit:" in line:
                out.append(line.split("Credit:", 1)[1].strip())
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir", nargs="?", default=".")
    ap.add_argument("--cover")
    ap.add_argument("--draft", action="store_true")
    a = ap.parse_args()
    P = os.path.abspath(a.dir)
    out = os.path.join(P, "out")
    if not os.path.isdir(out):
        sys.exit(f"no {out}")
    fails, warns, notes = [], [], []
    files = sorted(os.listdir(out))

    # colour: every footage shot matched (project.py shots does it; other shot scripts must call color_match.py)
    import color_match
    left = color_match.pending(P)
    if left:
        fails.append(f"colour not matched: {', '.join(left[:8])}{'…' if len(left) > 8 else ''}: color_match.py P, then render again")

    # upload file
    reports = [f for f in files if f.endswith("-report.md")]
    vids = [f for f in files if f.endswith(".mp4")]
    if not vids:
        fails.append("no .mp4 in out/: render, then finish.py")
    elif not reports:
        fails.append("no finish.py report in out/: run finish.py on the final file")
    else:
        for r in reports:
            txt = open(os.path.join(out, r), encoding="utf-8").read()
            m = re.search(r"Done: (\S+)", txt)
            st = re.search(r"Check: .*? — (\w[\w ]*)", txt)
            notes.append(f"{r}: {m.group(1) if m else '?'} ({st.group(1) if st else '?'})")
            if st and st.group(1).startswith("FAIL"):
                fails.append(f"{r} says FAIL")

    # cover
    cover = a.cover
    if not cover:
        cands = [f for f in files if f.lower().endswith(IMG) and re.search(r"cover|thumb|bia", f, re.I)
                 and "-grid" not in f]
        cover = os.path.join(out, cands[0]) if cands else None
    if not cover or not os.path.exists(cover):
        fails.append("no cover in out/ (name it *cover*.png): its own composition, never a frame with a running caption")
    else:
        wh = probe_size(cover)
        if not wh:
            fails.append(f"cannot read {cover}")
        else:
            w, h = wh
            grid = os.path.splitext(cover)[0] + "-grid.png"
            if h / w > 1.3:      # vertical cover: the grid shows the middle 1:1.29
                ch = round(w * 1.29)
                y = (h - ch) // 2
                crop = f"crop={w}:{ch}:0:{y}"
                notes.append(f"grid crop: rows {y}–{y + ch} of {h} kept, {y} px lost top and bottom")
            else:
                crop = "null"
            small = os.path.splitext(cover)[0] + "-grid200.png"
            r1 = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", cover, "-vf", f"{crop},scale=200:-2:flags=area", small])
            r2 = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", small, "-vf", "scale=iw*2:-2:flags=neighbor", grid])
            if r1.returncode or r2.returncode:
                warns.append("cover grid preview failed")
            else:
                notes.append(f"cover test: {os.path.relpath(small)} (true size) and {os.path.relpath(grid)} (2x, same pixels): "
                             "open it; the number and ~3 words must read, bottom-left kept free for the view count")

    # caption
    cp = os.path.join(out, "caption.txt")
    if not os.path.exists(cp) and a.draft:
        open(cp, "w", encoding="utf-8").write(CAPTION_TEMPLATE)
        notes.append("caption.txt drafted from the template")
    if not os.path.exists(cp):
        fails.append("no caption.txt (title line + mechanism + evidence + hashtags); --draft writes a template")
    else:
        txt = open(cp, encoding="utf-8").read()
        first = txt.strip().splitlines()[0] if txt.strip() else ""
        if "<" in txt and ">" in txt:
            fails.append("caption.txt still has template placeholders")
        if len(first) > 100:
            fails.append(f"caption first line {len(first)} characters (≤ 100: it becomes the YouTube title)")
        if re.search(r"^(xin chào|chào|hello)", first, re.I):
            warns.append("caption opens with a greeting; open with the claim")
        if re.search(r"[—–]", txt):
            warns.append("long dash in caption.txt (reads as machine-typed to many viewers)")
        if len(txt) > 4000:
            fails.append(f"caption {len(txt)} characters (> 4000 with hashtags)")
        tags = re.findall(r"#\w+", txt)
        if len(tags) > 5:
            warns.append(f"{len(tags)} hashtags; keep 3–5, channel tag first")

    # pinned comment
    need = credits(P)
    pp = os.path.join(out, "pinned-comment.txt")
    if not os.path.exists(pp):
        if a.draft:
            body = ("Nguồn và ghi công:\n" + "\n".join(need) + "\n") if need else "Thông tin thêm:\n"
            open(pp, "w", encoding="utf-8").write(body)
            warns.append("pinned-comment.txt drafted" + (" with the credits" if need else ""))
        elif need:
            fails.append(f"no pinned-comment.txt but {len(need)} credit line(s) are required; --draft writes it from CREDITS.md")
        else:
            warns.append("no pinned-comment.txt (optional when nothing needs attribution)")
    else:
        txt = open(pp, encoding="utf-8").read()
        for c in need:
            if c not in txt:
                fails.append(f"pinned-comment.txt is missing the credit, verbatim: {c}")

    status = "FAIL" if fails else ("PASS with warnings" if warns else "PASS")
    for x in fails:
        print("FAIL ", x)
    for x in warns:
        print("WARN ", x)
    for x in notes:
        print("info ", x)
    print(f"Hand-off: {status}. The user uploads (web, public directly), pastes the pinned comment at once, sets the cover.")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()