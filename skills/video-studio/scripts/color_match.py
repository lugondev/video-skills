#!/usr/bin/env python3
"""Match the colour of every shot in a film: same white balance, close brightness and contrast. Runs by itself after
`project.py shots`; run it by hand after any other script that writes film/assets/shots/<id>.mp4.

    color_match.py [DIR] [--strength 1.0] [--jobs 4] [--dry] [--sheet] [--undo]

How: each shot is measured (median colour of its near-grey pixels, dark/mid/bright levels), the film's own middle is the
target (kept neutral to slightly warm), and each shot gets one 3D LUT that moves it part of the way. Shifts are capped, so a dark scene stays dark and a
coloured object keeps its colour. The ungraded shot is kept in build/cuts/raw/, so running again never grades twice.
EDL keys per shot: "grade": false (leave alone), "wb": false (levels only: neon, sunset, a scene that is one colour),
"wb_shift": [a, b] (extra Lab shift by hand, + is magenta / yellow).
Writes build/color.json, and out/color-sheet.jpg (before on top, after below) with --sheet. Standard library + ffmpeg.
"""
import argparse, json, math, os, shutil, statistics as st, subprocess, sys
from concurrent.futures import ProcessPoolExecutor

VERSION = 2
WP = (0.9505, 1.0, 1.089)
RGB_IN = "scale=in_color_matrix=bt709:in_range=tv"


def lin(c): return c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4
def enc(c):
    c = min(1.0, max(0.0, c))
    return c * 12.92 if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055


def lin2lab(r, g, b):
    x = (.4124 * r + .3576 * g + .1805 * b) / WP[0]
    y = .2126 * r + .7152 * g + .0722 * b
    z = (.0193 * r + .1192 * g + .9505 * b) / WP[2]
    x, y, z = (v ** (1 / 3) if v > .008856 else 7.787 * v + 16 / 116 for v in (x, y, z))
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def lab2lin(L, a, b):
    y = (L + 16) / 116
    x, y, z = (v ** 3 if v ** 3 > .008856 else (v - 16 / 116) / 7.787 for v in (y + a / 500, y, y - b / 200))
    x *= WP[0]; z *= WP[2]
    return (3.2406 * x - 1.5372 * y - .4986 * z, -.9689 * x + 1.8758 * y + .0415 * z, .0557 * x - .2040 * y + 1.0570 * z)


def length(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True)
    return float(r.stdout.strip() or 1)


def measure(p):
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", p, "-vf",
                        f"fps={min(30, 8 / length(p)):.4f},{RGB_IN}:w=54:h=96:flags=area,format=rgb24", "-f", "rawvideo", "-"],
                       capture_output=True).stdout
    if not r:
        raise RuntimeError("no frames in " + p)
    T = [lin(i / 255) for i in range(256)]
    px = [lin2lab(T[r[i]], T[r[i + 1]], T[r[i + 2]]) for i in range(0, len(r) - 2, 3)]
    Ls = sorted(x[0] for x in px); q = lambda f: Ls[int(f * (len(Ls) - 1))]
    n = [x for x in px if 25 < x[0] < 97 and math.hypot(x[1], x[2]) < 14]
    m = {"L": [round(q(.1), 1), round(q(.5), 1), round(q(.9), 1)], "grey": round(len(n) / len(px), 2)}
    m["ab"] = [round(st.median(x[k] for x in n), 1) for k in (1, 2)] if n else [0, 0]
    return m


clamp = lambda v, lo, hi: max(lo, min(hi, v))


def plan(m, t, s, k):
    """Shift for one shot: Lab move of its greys, and new values for its dark / mid / bright levels."""
    conf = min(1.0, m["grey"] / .25)                      # few grey pixels: trust the reading less
    ab = [0, 0] if s.get("wb") is False else [clamp((t["ab"][i] - m["ab"][i]) * .9 * conf * k, -5, 5) for i in (0, 1)]
    ab = [round(ab[i] + s.get("wb_shift", [0, 0])[i], 1) for i in (0, 1)]
    up, down = (4, 8, 7), (3, 2, 1.5)                     # lift dull shots, hardly darken bright ones: white walls stay white
    new = [clamp((t["L"][i] - m["L"][i]) * .6 * k, -down[i], up[i]) + m["L"][i] for i in range(3)]
    return {"ab": ab, "from": m["L"], "to": [round(v, 1) for v in new]}


def curve(p):
    """Monotone cubic (Fritsch-Carlson) through black, the three levels and white."""
    X, Y = [0.0], [0.0]
    for x, y in zip(p["from"], p["to"]):
        if x > X[-1] + 3 and x < 97:
            X.append(x); Y.append(clamp(y, Y[-1] + .5 * (x - X[-2]), 99))
    X.append(100.0); Y.append(100.0)
    h = [X[i + 1] - X[i] for i in range(len(X) - 1)]; d = [(Y[i + 1] - Y[i]) / h[i] for i in range(len(h))]
    m = [d[0]] + [0 if d[i - 1] * d[i] <= 0 else 2 * d[i - 1] * d[i] / (d[i - 1] + d[i]) for i in range(1, len(d))] + [d[-1]]

    def f(x):
        x = clamp(x, 0, 100); i = 0
        while i < len(h) - 1 and x > X[i + 1]: i += 1
        t = (x - X[i]) / h[i]
        return ((2*t**3 - 3*t*t + 1) * Y[i] + (t**3 - 2*t*t + t) * h[i] * m[i] + (3*t*t - 2*t**3) * Y[i+1] + (t**3 - t*t) * h[i] * m[i+1])
    return f


def cube(p, ab0, path, n=33):
    f = curve(p); L0 = p["from"][1]
    a = lab2lin(L0, *ab0); b = lab2lin(L0, ab0[0] + p["ab"][0], ab0[1] + p["ab"][1])
    g = [max(b[i], 1e-4) / max(a[i], 1e-4) for i in range(3)]
    T = [lin(i / (n - 1)) for i in range(n)]
    with open(path, "w") as o:
        o.write(f"LUT_3D_SIZE {n}\n")
        for bl in T:
            for gr in T:
                for rd in T:
                    L = lin2lab(rd, gr, bl)[0]
                    w = clamp((100 - L) / 10, 0, 1)       # clipped whites stay white
                    c = [v * (1 + (g[i] - 1) * w) for i, v in enumerate((rd, gr, bl))]
                    y0 = .2126 * rd + .7152 * gr + .0722 * bl; y1 = .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
                    L2 = f(L); y2 = ((L2 + 16) / 116) ** 3 if L2 > 8 else L2 / 903.3
                    s = y2 / y1 if y1 > 1e-6 else 1
                    c = [v * s for v in c]; top = max(c)
                    if top > 1 and y2 < 1:                # out of range: fade towards grey, not towards another hue
                        q = (1 - y2) / (top - y2); c = [y2 + (v - y2) * q for v in c]
                    o.write("%.5f %.5f %.5f\n" % tuple(enc(v) for v in c))


def sig(p):
    s = os.stat(p); return [s.st_size, int(s.st_mtime)]


def grade(job):
    raw, out, lut, p, ab0 = job
    cube(p, ab0, lut)
    tmp = out[:-4] + ".tmp.mp4"
    vf = (f"{RGB_IN},format=gbrp10le,lut3d=file='{lut}':interp=tetrahedral,"
          "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p")
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", raw, "-vf", vf, "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                        "-g", "30", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-color_range", "tv", "-c:a", "copy", "-movflags", "+faststart", tmp], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{out}: {r.stderr[-300:]}")
    os.replace(tmp, out)
    return measure(out)


def spread(ms):
    sd = lambda v: st.pstdev(v) if len(v) > 1 else 0
    g = [m for m in ms if m["grey"] >= .15] or ms
    return {"tint": round(math.hypot(sd([m["ab"][0] for m in g]), sd([m["ab"][1] for m in g])), 1), "bright": round(sd([m["L"][1] for m in ms]), 1)}


def match(d, strength=1.0, jobs=4, dry=False, undo=False, say=print):
    d = os.path.abspath(d); SH = os.path.join(d, "film", "assets", "shots"); RAW = os.path.join(d, "build", "cuts", "raw")
    J = os.path.join(d, "build", "color.json")
    old = json.load(open(J)) if os.path.exists(J) else {"shots": {}}
    E = [s for s in json.load(open(os.path.join(d, "build", "edl.json")))["shots"]
         if "color" not in s and os.path.exists(os.path.join(SH, s["id"] + ".mp4"))]
    if not E:
        say("colour match: no footage shots, nothing to do"); return None
    os.makedirs(RAW, exist_ok=True)
    f = lambda s: os.path.join(SH, s["id"] + ".mp4"); raw = lambda s: os.path.join(RAW, s["id"] + ".mp4")
    fresh = {s["id"] for s in E if not (os.path.exists(raw(s)) and old["shots"].get(s["id"], {}).get("sig") == sig(f(s)))}
    if undo:
        for s in E:
            if s["id"] not in fresh: shutil.copy2(raw(s), f(s))
        if os.path.exists(J): os.remove(J)
        say("colour match: ungraded shots put back"); return None
    if not dry:
        for s in E:
            if s["id"] in fresh: shutil.copy2(f(s), raw(s))
    with ProcessPoolExecutor(jobs) as ex:
        src = [f(s) if s["id"] in fresh else raw(s) for s in E]
        M = dict(zip([s["id"] for s in E], ex.map(measure, src)))
        use = [M[s["id"]] for s in E if s.get("grade") is not False] or list(M.values())
        g = [m for m in use if m["grey"] >= .15] or use
        top = lambda i, q: sorted(m["L"][i] for m in use)[int(q * (len(use) - 1))]
        T = {"L": [top(0, .5), top(1, .6), top(2, .75)],       # a little brighter than the middle shot
             "ab": [round(clamp(st.median(m["ab"][0] for m in g), -.5, .5), 1), round(clamp(st.median(m["ab"][1] for m in g), 1, 3), 1)]}   # neutral to slightly warm: skin looks alive
        P = {s["id"]: {"ab": [0, 0], "from": M[s["id"]]["L"], "to": M[s["id"]]["L"]} if s.get("grade") is False else plan(M[s["id"]], T, s, strength) for s in E}
        if dry:
            for s in E: say(s["id"], M[s["id"]], "->", P[s["id"]])
            return None
        todo = [s for s in E if s.get("grade") is not False and
                (s["id"] in fresh or old.get("v") != VERSION or old["shots"][s["id"]].get("plan") != P[s["id"]])]
        res = ex.map(grade, [(raw(s), f(s), os.path.join(RAW, s["id"] + ".cube"), P[s["id"]], M[s["id"]]["ab"]) for s in todo])
        A = {s["id"]: old["shots"].get(s["id"], {}).get("after", M[s["id"]]) for s in E}
        for s in E:
            if s.get("grade") is False: shutil.copy2(raw(s), f(s)); A[s["id"]] = M[s["id"]]
        A.update(zip([s["id"] for s in todo], res))
    b, c = spread(list(M.values())), spread(list(A.values()))
    json.dump({"v": VERSION, "target": T, "spread_before": b, "spread_after": c,
               "shots": {i: {"before": M[i], "plan": P[i], "after": A[i], "sig": sig(os.path.join(SH, i + ".mp4"))} for i in M}}, open(J, "w"), indent=1)
    say(f"colour match: {len(E)} shots, {len(todo)} graded; tint spread {b['tint']} -> {c['tint']}, brightness spread {b['bright']} -> {c['bright']}")
    for i, m in A.items():
        if m["grey"] >= .25 and math.hypot(m["ab"][0] - T["ab"][0], m["ab"][1] - T["ab"][1]) > 4:
            say(f"  WARN {i}: still off the film's white balance {m['ab']}: look at it; \"wb_shift\" or \"wb\": false in the EDL")
    return c


def pending(d):
    """Footage shots that were never matched, or were re-cut after the match (for project.py status, handoff.py)."""
    J = os.path.join(d, "build", "color.json"); e = os.path.join(d, "build", "edl.json")
    if not os.path.exists(e): return []
    old = json.load(open(J))["shots"] if os.path.exists(J) else {}
    out = []
    for s in json.load(open(e)).get("shots", []):
        p = os.path.join(d, "film", "assets", "shots", str(s.get("id")) + ".mp4")
        if "color" not in s and os.path.exists(p) and old.get(s["id"], {}).get("sig") != sig(p): out.append(s["id"])
    return out


def sheet(d):
    d = os.path.abspath(d); ids = list(json.load(open(os.path.join(d, "build", "color.json")))["shots"]); n = len(ids)
    cols = min(n, 14); inp, fl = [], []
    for k, sub in enumerate(("build/cuts/raw", "film/assets/shots")):
        for i in ids:
            p = os.path.join(d, sub, i + ".mp4"); inp += ["-ss", f"{length(p) / 2:.2f}", "-i", p]
    rows = [ids[i:i + cols] for i in range(0, n, cols)]
    lay = []; x = 0
    for k in range(2):
        for j in range(n):
            fl.append(f"[{x}:v]trim=end_frame=1,scale=136:240:force_original_aspect_ratio=decrease,pad=136:240:-1:-1[v{x}]")
            lay.append(f"{j % cols * 138}_{(j // cols) * 494 + k * 242}"); x += 1
    out = os.path.join(d, "out", "color-sheet.jpg"); os.makedirs(os.path.dirname(out), exist_ok=True)
    fl.append("".join(f"[v{i}]" for i in range(x)) + f"xstack=inputs={x}:layout={'|'.join(lay)}:fill=black")
    r = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", *inp, "-filter_complex", ";".join(fl), "-frames:v", "1", "-q:v", "3", out], capture_output=True, text=True)
    print("ok " + out if not r.returncode else "sheet failed: " + r.stderr[-300:])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir", nargs="?", default="."); ap.add_argument("--strength", type=float, default=1.0)
    ap.add_argument("--jobs", type=int, default=4); ap.add_argument("--dry", action="store_true")
    ap.add_argument("--undo", action="store_true"); ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args()
    match(a.dir, a.strength, a.jobs, a.dry, a.undo)
    if a.sheet and not a.dry and not a.undo: sheet(a.dir)