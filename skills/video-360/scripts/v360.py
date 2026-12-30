#!/usr/bin/env python3
"""Find the moments in a 360 video, compare angles, and film it again with a virtual camera (tiny planet, whip, freeze-orbit...).

    v360.py log     FILE -o DIR [--lang vi] [--prompt "names"]   what is said and seen, with times: log.md + picture pages (also flat video)
    v360.py look    FILE --from 3 --to 6 [--yaw 20 --pitch -10]   12 pictures of one stretch (flat video: --crop x,y,w,h as 0-1)
    v360.py hear    FILE --from 40 --to 52 --lang vi    listen to one stretch again, with voice pitch
    v360.py check   plan.json                     cuts through sentences, repeats, look-alike cuts, too many effects
    v360.py moments FILE [--count 8] [-o DIR]     ranked moments (sound, movement, faces): moments.json + moments.jpg
    v360.py angles  FILE --at 3.5 [-o DIR]        12 best framings at one instant, numbered: angles.jpg + yaw,pitch,fov
    v360.py plan    FILE [-o DIR] [--count 5]     moments -> a draft plan.json to edit
    v360.py render  plan.json -o film.mp4 [--draft] [--only 2]   film the plan (--draft: third size, quick look)
    v360.py moves                                 the camera moves
    v360.py install | doctor

FILE: .insv (stitched through video-studio's insv.py, cached in DIR) or a stitched 2:1 mp4. Sources are only read.
yaw + is right, pitch + is up, fov is the width of the picture in degrees; above about 160 it becomes a tiny planet.
plan.json: {"src", "size": "1080x1920", "fps": 30, "shots": [{"at": source second, "dur": film seconds, "move", "yaw", "pitch",
"fov", "track": "face" | [yaw, pitch, degrees] | null, "speed": 1, "amount": degrees, "join": "cut" | "whip", "sound": source second | false, "why": "..."}], "story": "one sentence"}
"join" is how a shot goes into the next one. "keys": [[0..1, yaw, pitch, fov, roll], ...] replaces "move".
"""
import argparse, hashlib, json, math, os, re, shutil, subprocess, sys, wave
from collections import deque
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.realpath(__file__))
REPO = os.path.realpath(os.path.join(HERE, "..", "..", ".."))
VENV = os.path.expanduser("~/.local/share/video-studio/video360/venv")
PY = os.path.join(VENV, "bin", "python")
INSV = os.path.join(REPO, "skills", "video-studio", "scripts", "insv.py")
YUNET = os.path.join(REPO, "vendor", "Vibha-Ramprakash_claude-video-effects", "models", "yunet.onnx")
MOVES = {
    "hold": "almost still, a very slow push: for faces, talking, reactions",
    "push": "slow push in: attention, tension", "pull": "slow pull out: shows the place",
    "pan": "turns `amount` degrees (50) and lands on the subject: a reveal",
    "orbit": "a full turn that ends on the subject: a place worth seeing all round",
    "crash": "holds, then a fast zoom on the subject: surprise, punchline",
    "roll": "the horizon turns over once: energy, only on fast action",
    "planet-in": "tiny planet that dives to the subject: opening", "planet-out": "leaves the subject for a tiny planet: ending",
    "planet": "tiny planet turning slowly: a bridge between places", "tunnel": "inside-out planet (sky in the middle) that lands on the subject",
    "freeze": "time stops in the middle while the camera turns all the way round, then runs again: the one big moment"}


def die(m): sys.exit("v360: " + m)
def sh(*c, **k): return subprocess.run([str(x) for x in c], check=True, **k)


def install():
    uv = shutil.which("uv") or die("needs uv: brew install uv")
    sh(uv, "venv", "-q", "--clear", "--python", "3.12", VENV)
    sh(uv, "pip", "install", "-q", "--python", PY, "--only-binary", ":all:", "numpy>=2,<3", "opencv-contrib-python-headless>=4.10,<5")
    doctor()


def doctor():
    if not os.path.exists(PY): die(f"not installed: python3 {os.path.join(HERE, 'v360.py')} install")
    sh(PY, "-I", "-c", "import cv2,numpy;print('ok opencv',cv2.__version__,'numpy',numpy.__version__)")
    print("faces:", "ok" if os.path.exists(YUNET) else "no model (run the repo's scripts/update-repos.sh)")
    print(".insv:", "ok" if not subprocess.run([sys.executable, INSV, "doctor"], capture_output=True).returncode else f"not installed: python3 {INSV} install")


# ---------- source ----------
def probe(f):
    if not os.path.isfile(f): die(f"no such file: {f}")
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f], capture_output=True, text=True)
    if r.returncode: die(f"cannot read {f}: {r.stderr.strip()[-200:]}")
    j = json.loads(r.stdout); v = [s for s in j["streams"] if s["codec_type"] == "video"]
    if not v: die(f"no video in {f}")
    a, b = map(int, v[0]["r_frame_rate"].split("/"))
    return dict(w=v[0]["width"], h=v[0]["height"], fps=a / b, dur=float(v[0].get("duration") or j["format"]["duration"]), audio=any(s["codec_type"] == "audio" for s in j["streams"]))


def raw(f): return f.lower().endswith(".insv")


def stitched(f, work, start=None, dur=None, width=None):
    """A 2:1 mp4 for FILE, or for a part of it. Only .insv needs work, and each part is made once."""
    if not raw(f):
        m = probe(f)
        if m["w"] != 2 * m["h"]: die(f"{os.path.basename(f)} is {m['w']}x{m['h']}: not a stitched 360 video (2:1). Flat footage belongs to video-studio")
        return f
    st = os.stat(f); key = hashlib.sha1(f"{os.path.abspath(f)}{st.st_size}{st.st_mtime_ns}{start}{dur}{width}".encode()).hexdigest()[:12]
    os.makedirs(os.path.join(work, "cache"), exist_ok=True); out = os.path.join(work, "cache", key + ".mp4")
    if not os.path.exists(out):
        c = [sys.executable, INSV, "stitch", f, "-o", out + ".tmp.mp4", "--force"]
        if start is not None: c += ["--start", f"{start:.4f}", "--duration", f"{dur:.4f}"]
        if width: c += ["--width", width]
        try: sh(*c, stdout=subprocess.DEVNULL)
        except subprocess.CalledProcessError: die("stitching failed (see above)")
        os.replace(out + ".tmp.mp4", out)
    return out


def frames(f, start=0.0, dur=None, fps=None, width=None):
    m = probe(f); w = width or m["w"]; h = w // 2
    c = ["ffmpeg", "-v", "error", "-ss", f"{max(0, start):.5f}", "-i", f] + (["-t", f"{dur:.5f}"] if dur else [])
    vf = ([f"fps={fps}"] if fps else []) + [f"scale={w}:{h}:flags=area:in_color_matrix=bt709:in_range=tv", "format=bgr24"]
    p = subprocess.Popen(c + ["-map", "0:v:0", "-vf", ",".join(vf), "-fps_mode", "passthrough", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, bufsize=w * h * 3)
    try:
        while len(b := p.stdout.read(w * h * 3)) == w * h * 3: yield np.frombuffer(b, np.uint8).reshape(h, w, 3)
    finally: p.kill(); p.stdout.close(); p.wait()


# ---------- virtual camera ----------
def lens(fov, w, h):
    """0 = normal lens, 1 = stereographic (tiny planet). Follows the longer side, so wide views never stretch at the edges."""
    big = math.degrees(2 * math.atan(math.tan(math.radians(min(fov, 170)) / 2) * max(1, h / w)))
    return min(1.0, max(0.0, (big - 90) / 70))


def rays(cam, w, h):
    yaw, pitch, fov, roll = cam; d = lens(fov, w, h); t = math.radians(min(fov, 330) / 2)
    s = (d + 1) * math.sin(t) / (d + math.cos(t)) / (w / 2)
    x = (np.arange(w, dtype=np.float32) - (w - 1) / 2)[None] * s; y = ((h - 1) / 2 - np.arange(h, dtype=np.float32))[:, None] * s
    k = (x * x + y * y) / (d + 1) ** 2
    c = (np.sqrt(np.maximum(0, 1 + k * (1 - d * d))) - k * d) / (k + 1)
    g = (d + c) / (d + 1); X, Y, Z = x * g, y * g, c
    a, p, q = math.radians(roll), math.radians(pitch), math.radians(yaw)
    X, Y = X * math.cos(a) - Y * math.sin(a), X * math.sin(a) + Y * math.cos(a)
    Y, Z = Y * math.cos(p) + Z * math.sin(p), Z * math.cos(p) - Y * math.sin(p)
    return X * math.cos(q) + Z * math.sin(q), Y, Z * math.cos(q) - X * math.sin(q)


PAD = 4
def pyramid(img, levels=3):
    out = []
    for n in range(levels):
        out.append(cv2.copyMakeBorder(cv2.copyMakeBorder(img, 0, 0, PAD, PAD, cv2.BORDER_WRAP), PAD, PAD, 0, 0, cv2.BORDER_REPLICATE))
        if n < levels - 1: img = cv2.resize(img, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
    return out


def shoot(pyr, cam, w, h):
    X, Y, Z = rays(cam, w, h)
    srcpx = (pyr[0].shape[1] - 2 * PAD) / 360; outpx = w / min(cam[2], 330)     # pixels per degree: shrinking needs a smaller source
    lv = min(len(pyr) - 1, max(0, int(round(math.log2(max(1e-6, srcpx / outpx)) - .2)))); im = pyr[lv]
    H, W = im.shape[0] - 2 * PAD, im.shape[1] - 2 * PAD
    u = (np.arctan2(X, Z) / (2 * math.pi) + .5) * W - .5 + PAD; v = (.5 - np.arcsin(np.clip(Y, -1, 1)) / math.pi) * H - .5 + PAD
    return cv2.remap(im, u.astype(np.float32), v.astype(np.float32), cv2.INTER_CUBIC if lv == 0 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def direction(cam, px, py, w, h):
    X, Y, Z = rays(cam, w, h); i, j = min(h - 1, max(0, int(py))), min(w - 1, max(0, int(px)))
    return math.degrees(math.atan2(X[i, j], Z[i, j])), math.degrees(math.asin(max(-1, min(1, float(Y[i, j])))))


def wrap(a): return (a + 180) % 360 - 180
def apart(a, b): return math.hypot(wrap(a[0] - b[0]) * math.cos(math.radians((a[1] + b[1]) / 2)), a[1] - b[1])


# ---------- faces, moments, angles ----------
def detector(size):
    if not os.path.exists(YUNET): return None
    return cv2.FaceDetectorYN.create(YUNET, "", (size, size), .75, .3, 50)


def faces_in(det, pyr, cam, n=640):
    if det is None: return []
    r = det.detect(shoot(pyr, cam, n, n))[1]; out = []
    for f in (r if r is not None else []):
        y, p = direction(cam, f[0] + f[2] / 2, f[1] + f[3] / 2, n, n); out.append((y, p, float(f[3]) * cam[2] / n, float(f[-1])))
    return out


def faces_all(det, pyr):
    out = []
    for f in sorted((f for y in range(-180, 180, 60) for f in faces_in(det, pyr, (y, 0, 90, 0))), key=lambda f: -f[3]):
        if all(apart(f, g) > max(6, g[2] * .7) for g in out): out.append(f)
    return out


def audio(f, rate=16000):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-map", "0:a:0?", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.int16).astype(np.float32) / 32768


def rz(x):
    x = np.asarray(x, np.float32); m = np.median(x); s = 1.4826 * np.median(np.abs(x - m))
    return np.clip((x - m) / max(s, .25 * x.std(), 1e-6), 0, 6) if x.std() > 1e-6 else np.zeros_like(x)


def label(im, text):
    cv2.rectangle(im, (0, 0), (im.shape[1], 24), (0, 0, 0), -1); cv2.putText(im, text, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, .46, (255, 255, 255), 1, cv2.LINE_AA); return im


def grid(ims, cols):
    ims = ims + [np.zeros_like(ims[0])] * (-len(ims) % cols)
    return np.vstack([np.hstack(ims[i:i + cols]) for i in range(0, len(ims), cols)])


def scan(src, count, out):
    """Half-second steps. Movement is per direction, minus the median direction, so a moving camera does not count as an event."""
    f = stitched(src, out, width=1920 if raw(src) else None); m = probe(f); step = .5; sub = 4; det = detector(640)
    prev = None; mot = []; fc = []; acc = np.zeros(24)
    for n, im in enumerate(frames(f, fps=sub / step, width=1920)):
        g = cv2.GaussianBlur(cv2.cvtColor(cv2.resize(im, (480, 240), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), (5, 5), 0).astype(np.float32)
        if prev is not None:
            d = np.abs(g - prev - np.median(g - prev))[40:200]; acc += np.maximum(0, d - 4).reshape(160, 24, 20).mean((0, 2))
        prev = g
        if n % sub == 0: fc.append(faces_all(det, pyramid(im, 1)))
        if n % sub == sub - 1: mot.append(acc / sub); acc = np.zeros(24)
    N = min(len(mot), len(fc))
    if not N: die("video is too short to scan")
    fc = fc[:N]; mot = np.array(mot[:N]); mot = np.maximum(0, mot - np.median(mot, 1, keepdims=True)); a = audio(f) if m["audio"] else np.zeros(0)
    L = int(16000 * step); rms = np.array([20 * math.log10(1e-4 + float(np.sqrt(np.mean(a[i * L:(i + 1) * L] ** 2)))) if len(a) > i * L else -80 for i in range(N)])
    loud = rz(rms); rise = rz(np.maximum(0, np.diff(rms, prepend=rms[0]))); move = rz(mot.max(1))
    face = np.array([min(6, max((x[2] for x in q), default=0) / 4 + .5 * len(q)) for q in fc])
    score = 1.0 * loud + .7 * rise + 1.0 * move + .6 * face; pick = []
    gap = min(2.0, max(1.0, N * step / count / 2))
    for i in np.argsort(-score):
        if all(abs(i - j) * step >= gap for j in pick): pick.append(int(i))
        if len(pick) == count: break
    res = []
    for i in pick:
        s = int(mot[i].argmax()); my = s * 15 - 172.5
        if fc[i]: q = max(fc[i], key=lambda q: q[2] + (4 if abs(wrap(q[0] - my)) < 30 else 0)); y, p, tr = q[0], q[1], "face"
        else: y, p, tr = my, 0.0, None
        why = [n for n, v in (("sound", loud[i] + rise[i]), ("movement", move[i]), ("face", face[i])) if v >= 1.5] or ["quiet"]
        res.append(dict(at=round(i * step, 2), score=round(float(score[i]), 1), why=why, yaw=round(y), pitch=round(p), track=tr, faces=len(fc[i])))
    return f, m, res


def grab(f, t, width=1920): return next(frames(f, t, .5, width=width), None)


def moments(a):
    f, m, res = scan(a.file, a.count, a.out); ims = []
    for n, r in enumerate(res):
        im = grab(f, min(r["at"], m["dur"] - .1))
        if im is not None: ims.append(label(shoot(pyramid(im, 2), (r["yaw"], r["pitch"] - 6, 80, 0), 480, 360), f"#{n + 1} {r['at']}s {'+'.join(r['why'])} yaw{r['yaw']}"))
    json.dump(res, open(os.path.join(a.out, "moments.json"), "w"), indent=1); cv2.imwrite(os.path.join(a.out, "moments.jpg"), grid(ims, 4))
    for n, r in enumerate(res): print(f"#{n + 1}", json.dumps(r))
    print(os.path.join(a.out, "moments.jpg"))


def angles(a):
    part = raw(a.file); t = a.at
    if not 0 <= t < probe(a.file)["dur"] - .05: die("--at is outside the video")
    f = stitched(a.file, a.out, t, .3, 3840) if part else stitched(a.file, a.out)
    im = grab(f, 0 if part else t, 3840)
    if im is None: die("no picture there")
    pyr = pyramid(im); fs = faces_all(detector(640), pyr); W, H = map(int, a.size.split("x")); w = 300; h = int(300 * H / W) // 2 * 2; tall = H > W; c = []
    base = (55, 80) if tall else (75, 100)
    cand = [(y, p, v) for y in range(-180, 180, 30) for p in (-12, 5) for v in base]
    for q in fs:
        for v, dx in ((max(22, q[2] * 3.5), 0), (base[0], 0), (base[0], base[0] / 6), (base[0], -base[0] / 6), (base[1], 0)):
            cand.append((q[0] + dx, q[1] - v * .16 * (h / w), v))
    for y, p, v in cand:
        g = shoot(pyr, (y, p, v, 0), w, h); gray = cv2.cvtColor(g, cv2.COLOR_BGR2GRAY).astype(np.float32); s = 0; why = []
        det = np.log1p(cv2.Laplacian(gray, cv2.CV_32F).std()); s += .5 * det; s -= 3 * float((gray > 250).mean() + (gray < 6).mean())
        lab = cv2.cvtColor(g, cv2.COLOR_BGR2LAB).astype(np.float32); s += .04 * float(lab[..., 1].std() + lab[..., 2].std())
        near = [q for q in fs if abs(wrap(q[0] - y)) < v * .38 and abs(q[1] - p) < v * h / w * .4]
        if near:
            b = max(near, key=lambda q: q[2]); size = b[2] / v; s += 1.5 + 4 * min(size, .3); why.append(f"{len(near)} face")
            off = abs(wrap(b[0] - y)) / v; s += .6 * (1 - min(abs(off), abs(off - 1 / 6)) * 6); s += .6 if b[1] > p else 0
        c.append((s, wrap(y), p, v, g, why))
    c.sort(key=lambda x: -x[0]); top = []
    for x in c:
        if all(apart(x[1:3], z[1:3]) > .45 * min(x[3], z[3]) or (abs(x[3] - z[3]) > 15 and apart(x[1:3], z[1:3]) < 8) for z in top): top.append(x)
        if len(top) == 12: break
    cv2.imwrite(os.path.join(a.out, "angles.jpg"), grid([label(x[4], f"#{n + 1} y{x[1]:.0f} p{x[2]:.0f} fov{x[3]:.0f}") for n, x in enumerate(top)], 6 if tall else 4))
    for n, x in enumerate(top): print(f'#{n + 1} "yaw": {x[1]:.0f}, "pitch": {x[2]:.0f}, "fov": {x[3]:.0f}  {" ".join(x[5])}')
    print(os.path.join(a.out, "angles.jpg"))


def plan(a):
    f, m, res = scan(a.file, a.count, a.out); res.sort(key=lambda r: r["at"]); best = max(range(len(res)), key=lambda i: res[i]["score"]); shots = []
    calm = ["hold", "push", "pan", "pull"]; tall = int(a.size.split("x")[1]) > int(a.size.split("x")[0])
    for i, r in enumerate(res):
        mv = "planet-in" if i == 0 else "planet-out" if i == len(res) - 1 else "freeze" if i == best else calm[i % 4]
        d = 3.5 if mv in ("planet-in", "planet-out", "freeze") else 2.5; used = d * (.6 if mv == "freeze" else 1)
        shots.append(dict(at=round(max(0, min(r["at"] - used * .35, m["dur"] - used - .1)), 2), dur=min(d, round(m["dur"] - .1, 2)), move=mv, yaw=r["yaw"], pitch=r["pitch"] if r["track"] else -5,
                          fov=58 if tall else 85, track=r["track"], speed=1, join="cut", why="+".join(r["why"])))
    p = os.path.join(a.out, "plan.json")
    if os.path.exists(p) and not a.force: die(f"{p} exists (--force replaces it)")
    json.dump(dict(src=os.path.abspath(a.file), size=a.size, fps=30, shots=shots), open(p, "w"), indent=1); print(open(p).read()); print(p)


# ---------- story: the log, a closer look, the check ----------
def flat(f): return not raw(f) and (lambda m: m["w"] != 2 * m["h"])(probe(f))


def tc(t): return f"{int(t // 60)}:{t % 60:04.1f}"


def whisper_model(name=None):
    d = [os.path.expanduser(x) for x in ("~/.cache/whisper", "~/.cache/hyperframes/whisper/models", "~/.local/share/video-studio/whisper")]
    for n in [name] if name else ["large-v3-turbo", "large-v3-turbo-q5_0", "large-v3", "medium", "small"]:
        for x in d:
            if os.path.exists(p := os.path.join(x, f"ggml-{n}.bin")): return p


INVENTED = re.compile(r"subscribe|đăng ký kênh|đăng kí kênh|ghiền mì gõ|lalaschool|theo dõi và hẹn gặp|thanks for watching|thank you for watching|amara\.org|like and share", re.I)


def pitches(a):
    """Pitch in Hz every 50 ms; 0 = no clear voice. Simple autocorrelation: a hint, not a measurement."""
    n = 640; hop = 800; out = []
    if len(a) < 4 * n: return np.zeros(0)
    lv = np.array([np.sqrt(np.mean(a[i:i + 2 * n] ** 2)) for i in range(0, len(a) - 2 * n, hop)]); gate = max(2e-3, float(np.percentile(lv, 20)) * 2)
    for k, i in enumerate(range(0, len(a) - 2 * n, hop)):
        if lv[k] < gate: out.append(0); continue
        x = a[i:i + 2 * n] - a[i:i + 2 * n].mean(); s = np.fft.rfft(x, 4 * n); s[:15] = 0; r = np.fft.irfft(np.abs(s) ** 2)[:n]; r = r / (r[0] + 1e-9) * (2 * n) / (2 * n - np.arange(n))
        w = r[38:214]; j = int(np.argmax(w)); near = np.nonzero(w > .9 * w[j])[0]
        # the shortest lag that is almost as good avoids reading one octave too low
        pk = next((q for q in near if 0 < q < len(w) - 1 and w[q] >= w[q - 1] and w[q] >= w[q + 1]), j); out.append(16000 / (pk + 38) if w[j] > .5 else 0)
    return np.array(out)


def voices(a):
    """Voiced stretches [(start, end, Hz)]: split at pauses over 0.3 s and where the pitch moves to another level and stays there."""
    p = pitches(a); v = np.nonzero(p)[0]; S = []; cur = []
    for i in v:
        if cur and (i - cur[-1] > 6): S.append(cur); cur = []
        cur.append(int(i))
    if cur: S.append(cur)
    out = []
    def cutup(c):
        best = None
        for k in range(8, len(c) - 8):
            l, r = np.median(p[c[max(0, k - 16):k]]), np.median(p[c[k:k + 16]]); d = abs(math.log2(l / r))
            if d > .5 and (best is None or d > best[0]): best = (d, k)
        if best: cutup(c[:best[1]]); cutup(c[best[1]:])
        elif len(c) >= 4: out.append((c[0] * .05, c[-1] * .05 + .08, float(np.median(p[c]))))
    for c in S: cutup(c)
    return out


def hear(a):
    """Listen again to one stretch; short pieces are often heard better. Changes no file."""
    D = probe(a.file)["dur"]; b, e = a.start, a.end
    if not 0 <= b < e <= D + .05: die(f"--from/--to must be within 0-{D:.1f} s")
    x = audio(a.file)[int(b * 16000):int(e * 16000)]; ph, how = recognise(x, a.lang, a.prompt, a.model, os.path.join(a.out, "cache", "hear"))
    print(how); [print(f"{tc(b + q['start'])}–{tc(b + q['end'])}{' ?' if q['sure'] < .55 else ''} {q['text']}") for q in ph or []]
    print("voice: " + (" · ".join(f"{tc(b + s)}–{tc(b + t)} ~{h:.0f}Hz" for s, t, h in voices(x)) or "none clear"))

def transcript(f, out, lang, prompt, model):
    """Phrases [{start, end, text, sure}]. Kept in transcript.json, so your corrections there survive the next run."""
    p = os.path.join(out, "transcript.json"); st = os.stat(f); key = [os.path.abspath(f), st.st_size, lang, prompt, model]
    if os.path.exists(p) and (o := json.load(open(p)))["key"] == key: return o["phrases"], "kept from the last run"
    ph, how = recognise(audio(f), lang, prompt, model, os.path.join(out, "cache", "speech"))
    if ph: json.dump(dict(key=key, phrases=ph), open(p, "w"), ensure_ascii=False, indent=1)
    return ph, how


def recognise(a, lang, prompt, model, w):
    mp = whisper_model(model)
    if not len(a): return [], "the clip has no sound"
    if not shutil.which("whisper-cli") or not mp: return None, "NOT TRANSCRIBED: needs whisper-cli (brew install whisper-cpp) and a ggml model in ~/.cache/whisper"
    os.makedirs(os.path.dirname(w), exist_ok=True)
    with wave.open(w + ".wav", "wb") as x: x.setnchannels(1); x.setsampwidth(2); x.setframerate(16000); x.writeframes((a * 32767).astype(np.int16).tobytes())
    r = subprocess.run(["whisper-cli", "-m", mp, "-l", lang, "-f", w + ".wav", "-ojf", "-of", w, "-np", "-mc", "0", "-sow", "-ml", "80"] + (["--prompt", prompt] if prompt else []), capture_output=True, text=True, errors="replace")
    if r.returncode: return None, "NOT TRANSCRIBED: whisper-cli failed: " + r.stderr[-300:]
    doc = json.loads(open(w + ".json", encoding="utf-8", errors="replace").read()); ph = []
    for s in doc["transcription"]:
        b, e = s["offsets"]["from"] / 1000, s["offsets"]["to"] / 1000; q = [t["p"] for t in s.get("tokens", []) if not t["text"].startswith("[_")]
        t = s["text"].strip(); seg = a[int(b * 16000):int(e * 16000)]
        if not t or t[0] in "*[(♪" or not len(seg) or float(np.sqrt(np.mean(seg ** 2))) < 1e-3: continue          # words over silence are invented; *wind* and [music] are not speech
        ph.append(dict(start=round(b, 2), end=round(min(e, len(a) / 16000), 2), text=t, sure=round(float(np.mean(q)) if q else 0, 2)))
    for x in range(2, len(ph)):
        if ph[x]["text"] == ph[x - 1]["text"] == ph[x - 2]["text"]: ph[x]["sure"] = 0.0
    for x in ph:
        if INVENTED.search(x["text"]): x["sure"] = 0.0
    return ph, f"whisper {os.path.basename(mp)[5:-4]}, language {doc.get('result', {}).get('language')}"


def still(f, t, w):
    m = probe(f); h = round(w * m["h"] / m["w"] / 2) * 2
    b = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", f, "-map", "0:v:0", "-frames:v", "1", "-vf", f"scale={w}:{h}", "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(h, w, 3).copy() if len(b) == w * h * 3 else None


def log(a):
    isflat = flat(a.file); f = a.file if isflat else stitched(a.file, a.out, width=1920 if raw(a.file) else None); m = probe(f); D = m["dur"]
    os.makedirs(os.path.join(a.out, "cache"), exist_ok=True); ph, how = transcript(f, a.out, a.lang, a.prompt, a.model)
    ev = a.every or min(20, max(1, D / 90)); ts = [round(min(D - .1, ev * (i + .5)), 2) for i in range(max(1, int(D / ev)))]
    snd = audio(f); det = None if isflat else detector(640); rows = []; ims = []
    level = lambda b, e: 20 * math.log10(1e-4 + float(np.sqrt(np.mean(s ** 2)))) if len(s := snd[int(b * 16000):int(e * 16000)]) else -80.0
    base = float(np.median([level(i * .5, i * .5 + .5) for i in range(int(D * 2))])) if len(snd) else -80
    for t in ts:
        im = still(f, t, 640 if isflat else 1920)
        if im is None: continue
        fc = [] if isflat else faces_all(det, pyramid(im, 1)); pk = max(level(t - ev / 2 + k * .25, t - ev / 2 + k * .25 + .25) for k in range(max(1, int(ev * 4))))
        if not isflat:
            im = cv2.resize(im, (960, 480), interpolation=cv2.INTER_AREA)[96:400]
            for y in (-90, 0, 90):
                x = int((y / 360 + .5) * 960); cv2.line(im, (x, 24), (x, 34), (0, 255, 255), 2); cv2.putText(im, str(y), (x + 4, 38), cv2.FONT_HERSHEY_SIMPLEX, .4, (0, 255, 255), 1, cv2.LINE_AA)
        ims.append(label(im, tc(t))); rows.append((t, fc, pk - base))
    if not ims: die("no pictures could be read")
    vo = voices(snd) if ph else []
    cols = (3 if m["w"] > m["h"] else 5) if isflat else 2; per = cols * (4 if isflat and m["w"] > m["h"] else 2 if isflat else 6); pages = []
    for o in os.listdir(a.out):
        if o.startswith("log-") and o.endswith(".jpg"): os.remove(os.path.join(a.out, o))
    for i in range(0, len(ims), per): pages.append(f"log-{i // per + 1:02}.jpg"); cv2.imwrite(os.path.join(a.out, pages[-1]), grid(ims[i:i + per], cols))
    L = [f"# Log: {os.path.basename(a.file)}", "", f"{tc(D)} long, {'flat video' if isflat else '360 (each picture is the whole circle; yellow numbers = yaw)'}. Speech: {how}.",
         "`?` = the recogniser was unsure, or a line it often invents. `voice` = measured voiced stretches with pitch: better cut points than the phrase times, and a hint who speaks (children and most women higher, most men lower). `!` = clearly louder than usual. Faces are yaw,pitch. It lists what was measured, not what it means.", ""]
    for i, (t, fc, up) in enumerate(rows):
        if i % per == 0: L += ["", f"## {pages[i // per]}", ""]
        L.append(f"- **{tc(t)}**" + (" !" if up > 9 else "") + ("  faces " + " · ".join(f"{q[0]:.0f},{q[1]:.0f}" for q in fc) if fc else ""))
        for x in ph or []:
            if t - ev / 2 <= x["start"] < t + ev / 2 or (i == 0 and x["start"] < t) or (i == len(rows) - 1 and x["start"] >= t): L.append(f"  - {tc(x['start'])}–{tc(x['end'])}{' ?' if x['sure'] < .55 else ''} {x['text']}")
        now = [q for q in vo if t - ev / 2 <= q[0] < t + ev / 2]
        if now: L.append("  - voice " + " · ".join(f"{tc(s)}–{tc(e)} {h:.0f}Hz" for s, e, h in now))
    open(os.path.join(a.out, "log.md"), "w").write("\n".join(L) + "\n")
    print(os.path.join(a.out, "log.md")); print(f"{len(pages)} picture pages: {pages[0]} to {pages[-1]}, one picture every {ev:.1f} s; {len(ph or [])} phrases; {how}")
    if ph and sum(x["sure"] < .55 for x in ph) > len(ph) / 3: print("note: over a third of the speech is unsure: try --lang and --prompt with names, and ask the user about lines that matter")


def look(a):
    """Twelve pictures of one stretch in one direction: what is the person doing?"""
    b, e = a.start, a.end; isflat = flat(a.file); D = probe(a.file)["dur"]
    if not 0 <= b < e <= D + .05: die(f"--from/--to must be within 0-{D:.1f} s")
    if a.crop and (len(a.crop) != 4 or not all(0 <= v <= 1 for v in a.crop) or min(a.crop[2:]) < .02 or a.crop[0] + a.crop[2] > 1.001 or a.crop[1] + a.crop[3] > 1.001): die("--crop is x,y,w,h as parts of the picture, e.g. 0.3,0,0.32,1")
    f = a.file if isflat else stitched(a.file, a.out, b, min(e - b + .2, D - b), 3840) if raw(a.file) else a.file; o = b if raw(a.file) else 0; ims = []
    for i in range(12):
        t = b + (e - b) * (i + .5) / 12; im = still(f, min(t, D - .1) - o, (1920 if a.crop else 640) if isflat else 3840)
        if im is not None and isflat and a.crop:
            H, WW = im.shape[:2]; x, y, w, h = a.crop; im = im[int(y * H):int((y + h) * H), int(x * WW):int((x + w) * WW)]; im = cv2.resize(im, None, fx=640 / im.shape[1], fy=640 / im.shape[1])
        if im is not None: ims.append(label(im if isflat else shoot(pyramid(im), (a.yaw, a.pitch, a.fov, 0), 480, 480), tc(t)))
    if not ims: die("no pictures there")
    p = os.path.join(a.out, f"look-{b:g}-{e:g}" + ("-" + "-".join(f"{v:g}" for v in a.crop) if isflat and a.crop else "" if isflat else f"-yaw{a.yaw:g}") + ".jpg"); cv2.imwrite(p, grid(ims, 4)); print(p)


BIG = {"planet-in", "planet-out", "planet", "tunnel", "freeze", "roll", "orbit", "crash"}
def lint(a):
    """What a machine can check about the story edit. Whether it moves anyone is for eyes and ears."""
    p = json.load(open(a.plan)); base = os.path.dirname(os.path.abspath(a.plan)); p["src"] = os.path.join(base, os.path.expanduser(p["src"])); check(p); S = p["shots"]; W = []
    tp = os.path.join(base, "transcript.json"); ph = json.load(open(tp))["phrases"] if os.path.exists(tp) else None; a16 = audio(p["src"]); t0 = 0; big = 0
    if ph is None: W.append("no transcript.json beside the plan: run `log` first, cuts through words were not checked")
    if not p.get("story"): W.append('no "story": the one sentence this film tells')
    lv = lambda t: 20 * math.log10(1e-4 + float(np.sqrt(np.mean(s ** 2)))) if len(s := a16[max(0, int((t - .04) * 16000)):int((t + .04) * 16000)]) else -80
    floor = np.percentile([lv(i * .1) for i in range(1, max(2, int(len(a16) / 1600)))], 15) if len(a16) else -80; spans = []
    for n, s in enumerate(S, 1):
        b = sound_from(s); spans.append(None if b is None else (b, b + clock(s, 1)))
        if not s.get("why"): W.append(f'shot {n}: no "why" (what it does for the story). If there is no answer, drop it')
        if s["move"] in BIG and not s.get("keys"): big += 1
    for n, s in enumerate(S, 1):
        sp = spans[n - 1]
        for side, t, other in (() if sp is None or ph is None else (("starts", sp[0], spans[n - 2][1] if n > 1 and spans[n - 2] else None), ("ends", sp[1], spans[n][0] if n < len(S) and spans[n] else None))):
            if other is not None and abs(t - other) < .05: continue
            x = next((x for x in ph if x["start"] + .15 < t < x["end"] - .15), None)
            if x and lv(t) > floor + 8: W.append(f"shot {n} {side} at {t:.2f} s inside a sentence ({x['start']}-{x['end']}): \"{x['text'][:70]}\"")
        if n > 1:
            q = S[n - 2]; e = q["at"] + clock(q, 1); same = apart((s["yaw"], s["pitch"]), (q["yaw"], q["pitch"])) < 30 and max(s["fov"], q["fov"]) / min(s["fov"], q["fov"]) < 1.4
            if same and s["move"] not in BIG and q["move"] not in BIG and not s.get("keys") and not q.get("keys"): W.append(f"shots {n - 1} and {n} look alike (under 30 degrees apart, similar fov): the cut reads as a glitch")
        for k in range(n - 1):
            q = S[k]; o = min(s["at"] + clock(s, 1), q["at"] + clock(q, 1)) - max(s["at"], q["at"])
            if o > .3 and apart((s["yaw"], s["pitch"]), (q["yaw"], q["pitch"])) < 40: W.append(f"shots {k + 1} and {n} show the same {o:.1f} s from the same side")
        t0 += s["dur"]
    if big > max(1, math.ceil(len(S) / 3)): W.append(f"{big} big effects in {len(S)} shots: they stop working as accents")
    print(f"{len(S)} shots, {t0:.1f} s" + (f': "{p["story"]}"' if p.get("story") else "")); print("\n".join("- " + w for w in W) if W else "nothing found by the machine check; now watch it")

# ---------- render ----------
def ease(u): u = min(1, max(0, u)); return u * u * u * (u * (6 * u - 15) + 10)
def mix(a, b, u): return tuple(x + (y - x) * u for x, y in zip(a, b))


def camera(s, u, Y, P):
    """(yaw, pitch, fov, roll) at u = 0..1 of the shot, for a subject at Y, P."""
    F, mv = s["fov"], s["move"]; here = (Y, P, F, 0)
    if s.get("keys"):
        ks = s["keys"]
        if u <= ks[0][0]: return tuple(ks[0][1:])
        for a, b in zip(ks, ks[1:]):
            if u < b[0]: return mix(a[1:], b[1:], ease((u - a[0]) / (b[0] - a[0])))
        return tuple(ks[-1][1:])
    if mv == "hold": return Y, P, F * (1.03 - .06 * u), 0
    if mv == "push": return Y, P, F * (1.15 - .35 * ease(u)), 0
    if mv == "pull": return Y, P, F * (.8 + .4 * ease(u)), 0
    if mv == "pan": return Y - s.get("amount", 50) * (1 - ease(u / .8)), P, F, 0
    if mv == "orbit": return Y - s.get("amount", 360) * (1 - ease(u / .9)), P, F * (1 + .25 * math.sin(math.pi * min(1, u / .9))), 0
    if mv == "crash": return Y, P, F * (1.3 - .75 * ease((u - .45) / .14)), 0
    if mv == "roll": return Y, P, F * (1 + .3 * math.sin(math.pi * u)), 360 * ease((u - .15) / .7)
    if mv == "planet": return Y + s.get("amount", 120) * (u - .5), -90, 205, 0
    if mv in ("planet-in", "planet-out", "tunnel"):
        v = 1 - u if mv == "planet-out" else u
        far = (Y - 100 + 60 * v, 90 if mv == "tunnel" else -90, 205, 0); return mix(far, here, ease((v - .12) / .63))
    if mv == "freeze": return Y + s.get("amount", 360) * ease((u - .25) / .5), P, F * (1 + .25 * math.sin(math.pi * ease((u - .25) / .5))), 0


def clock(s, u):
    """Source seconds of picture used after the part u of the shot."""
    if s["move"] == "freeze" and not s.get("keys"): return s["dur"] * s["speed"] * (min(u, .3) + max(0, u - .7))
    return s["dur"] * s["speed"] * u


def follow(f, off, s, length):
    """Direction of the subject over the shot, smoothed: list of (source second, yaw, pitch)."""
    face = s["track"] == "face"; fps = 6 if face else 15; pts = []; lost = 0
    cur = (s["yaw"], s["pitch"]) if face else tuple(s["track"][:2]); det = detector(640) if face else None; trk = None; n = 480
    if face and det is None: die("face tracking needs the YuNet model: run the repo's scripts/update-repos.sh")
    for i, im in enumerate(frames(f, off, length + .2, fps=fps, width=1920)):
        pyr = pyramid(im, 1)
        if face:
            q = [x for x in faces_in(det, pyr, (cur[0], cur[1], 90, 0)) if apart(x, cur) < (40 if not pts else 22 + 3 * min(lost, 5))]
            if q: cur = min(q, key=lambda x: apart(x, cur))[:2]; lost = 0; pts.append((i / fps, *cur))
            else: lost += 1
        else:
            if trk is None:
                size = s["track"][2]; view = (cur[0], cur[1], min(110, max(40, size * 4)), 0); b = max(16, int(n * size / view[2]))
                trk = cv2.TrackerCSRT_create(); trk.init(shoot(pyr, view, n, n), (n // 2 - b // 2, n // 2 - b // 2, b, b)); pts.append((i / fps, *cur)); continue
            ok, b = trk.update(shoot(pyr, view, n, n))
            if not ok: lost += 1; continue
            cx, cy = b[0] + b[2] / 2, b[1] + b[3] / 2; cur = direction(view, cx, cy, n, n); pts.append((i / fps, *cur))
            if max(abs(cx - n / 2), abs(cy - n / 2)) > n * .27: trk = None
    if len(pts) < 2: return None, lost
    t = np.array([p[0] for p in pts]); y = np.degrees(np.unwrap(np.radians([p[1] for p in pts]))); p = np.array([p[2] for p in pts])
    g = np.arange(0, max(t[-1], length, 1.5) + .05, .05); k = np.exp(-.5 * (np.arange(-24, 25) * .05 / .4) ** 2); k /= k.sum()
    sm = lambda v: np.convolve(np.pad(np.interp(g, t, v), 24, mode="reflect", reflect_type="odd"), k, "valid")
    return (g, sm(y), sm(p)), lost


def check(p):
    try: W, H = map(int, p.get("size", "1080x1920").split("x"))
    except ValueError: die("size is WIDTHxHEIGHT")
    if W % 2 or H % 2: die("size must be even")
    if not p.get("shots"): die("the plan has no shots")
    m = probe(p["src"])
    for n, s in enumerate(p["shots"], 1):
        for k, v in dict(move="hold", yaw=0, pitch=0, fov=58 if H > W else 85, track=None, speed=1, join="cut").items(): s.setdefault(k, v)
        if s["move"] not in MOVES: die(f"shot {n}: no move '{s['move']}' (see: v360.py moves)")
        if s["join"] not in ("cut", "whip"): die(f"shot {n}: join is cut or whip")
        if "at" not in s or s.get("dur", 0) < .3: die(f"shot {n}: needs at, and dur of 0.3 or more")
        if not 10 <= s["fov"] <= 150: die(f"shot {n}: fov must be 10-150")
        if not 0 < s["speed"] <= 16: die(f"shot {n}: speed must be above 0, up to 16 (use the freeze move to stop time)")
        if s.get("keys") and (any(len(k) != 5 for k in s["keys"]) or any(b[0] <= a[0] for a, b in zip(s["keys"], s["keys"][1:]))): die(f"shot {n}: keys are [0..1, yaw, pitch, fov, roll] with rising times")
        end = s["at"] + clock(s, 1)
        if s["at"] < 0 or end > m["dur"] + .05: die(f"shot {n}: uses {s['at']}-{end:.2f} s, the source has {m['dur']:.2f} s")
        if s.get("sound") not in (None, False) and not 0 <= s["sound"] < m["dur"]: die(f"shot {n}: sound is outside the source")
        if s["speed"] < .95 * p.get("fps", 30) / m["fps"]: print(f"note: shot {n}: speed {s['speed']} on a {m['fps']:.0f} fps source repeats pictures (stutters); film at 60-100 fps for slow motion", file=sys.stderr)
    return W, H, m


def render(a):
    p = json.load(open(a.plan)); base = os.path.dirname(os.path.abspath(a.plan)); p["src"] = os.path.join(base, os.path.expanduser(p["src"]))
    W, H, m = check(p); fps = p.get("fps", 30); shots = p["shots"]
    if os.path.exists(a.out):
        if os.path.samefile(a.out, p["src"]): die("output is the source file")
        if not a.force: die(f"{a.out} exists (--force replaces it)")
    if a.draft: W, H = W // 3 // 2 * 2, H // 3 // 2 * 2
    if a.only and not 1 <= a.only <= len(shots): die(f"--only is 1-{len(shots)}")
    todo = [(n, s) for n, s in enumerate(shots) if not a.only or n == a.only - 1]
    if not raw(p["src"]): stitched(p["src"], base)
    tmp = a.out + ".part.mp4"; wav = a.out + ".part.wav"; pcm = []
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
                            "-c:v", "libx264", "-crf", "23" if a.draft else "16", "-preset", "veryfast" if a.draft else "medium", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", tmp], stdin=subprocess.PIPE)
    try:
        with ThreadPoolExecutor(max(2, (os.cpu_count() or 4) - 4)) as pool:
            for n, s in todo:
                length = clock(s, 1); f, off = p["src"], s["at"]
                if raw(f): f, off = stitched(f, base, s["at"], min(length + .3, m["dur"] - s["at"]), 1920 if a.draft else None), 0.0
                path = None
                if s["track"]:
                    path, lost = follow(f, off, s, length)
                    if path is None: print(f"note: shot {n + 1}: nothing to track there, the camera uses yaw/pitch", file=sys.stderr)
                    elif lost: print(f"note: shot {n + 1}: subject not seen at the end of the shot", file=sys.stderr)
                N = round(s["dur"] * fps); whip_in = n > 0 and shots[n - 1]["join"] == "whip" and not a.only; whip_out = s["join"] == "whip" and n < len(shots) - 1 and not a.only; wd = .28
                def cam(k):
                    u = min(1, max(0, k / max(1, N - 1))); t = clock(s, u); Y, P = s["yaw"], s["pitch"]
                    if path: Y, P = float(np.interp(t, path[0], path[1])), float(np.interp(t, path[0], path[2])) - s["fov"] * H / W * .10     # face above the middle
                    c = list(camera(s, u, Y, P)); sec = k / fps
                    if whip_out: c[0] += 110 * max(0, 1 - (s["dur"] - sec) / wd) ** 3
                    if whip_in: c[0] -= 110 * max(0, 1 - sec / wd) ** 3
                    return tuple(c)
                def one(pyr, k):
                    A, B = cam(k), cam(k + .5); px = W / min(A[2], 330)          # half-frame shutter, camera movement only
                    move = max(abs(A[0] - B[0]) * max(.15, math.cos(math.radians(A[1]))) * px, abs(A[1] - B[1]) * px, abs(A[2] - B[2]) * px / 2, abs(A[3] - B[3]) * math.pi / 180 * H / 2)
                    q = min(48, max(1, int(move / 5)))
                    if q == 1: return shoot(pyr, A, W, H)
                    acc = np.zeros((H, W, 3), np.float32)
                    for j in range(q): cv2.accumulate(shoot(pyr, mix(A, B, j / q), W, H), acc)
                    return cv2.convertScaleAbs(acc, alpha=1 / q)
                fm = probe(f)["fps"]; src = frames(f, off, length + .3); idx = -1; pyr = None; q = deque(); done = False
                for k in range(N):
                    want = int(clock(s, k / N) * fm + .01)
                    while idx < want and not done:
                        im = next(src, None)
                        if im is None: done = True
                        else: idx += 1; cur = im
                        if idx == want or done: pyr = pyramid(cur) if idx >= 0 else None
                    if pyr is None: die(f"shot {n + 1}: no pictures at {s['at']} s")
                    q.append(pool.submit(one, pyr, k))
                    if len(q) > 12: enc.stdin.write(q.popleft().result().tobytes())
                while q: enc.stdin.write(q.popleft().result().tobytes())
                src.close(); near = lambda x, y: x is not None and y is not None and abs(x - y) < .02
                ends = lambda s: None if sound_from(s) is None else sound_from(s) + clock(s, 1)
                pcm.append(sound(p["src"], s, m["audio"], N / fps, not (n > 0 and not a.only and near(ends(shots[n - 1]), sound_from(s))), not (n < len(shots) - 1 and not a.only and near(ends(s), sound_from(shots[n + 1]))))); print(f"  shot {n + 1}/{len(shots)} {s['move']} {s['dur']}s", file=sys.stderr, flush=True)
        enc.stdin.close()
        if enc.wait(): die("encoding failed")
        with wave.open(wav, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(48000); w.writeframes((np.clip(np.concatenate(pcm), -1, 1) * 32767).astype(np.int16).tobytes())
        sh("ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", a.out)
    finally:
        if enc.poll() is None: enc.kill()
        for x in (tmp, wav):
            if os.path.exists(x): os.remove(x)
    print(a.out)


def sound_from(s):
    """Source second where the shot's sound starts; None = silent. "sound" lets a voice run on over another picture."""
    v = s.get("sound", s["at"]); return None if v is False or v is None else float(v)


def sound(f, s, has, dur, fade_in, fade_out):
    """Frozen time is silent (unless "sound" is given); speeds outside 0.5-2 are silent (music covers them)."""
    n = round(dur * 48000); out = np.zeros((n, 2), np.float32); own = "sound" in s; sp = 1.0 if own else s["speed"]; b = sound_from(s); froze = s["move"] == "freeze" and not s.get("keys") and not own
    if not has or b is None or not .5 <= sp <= 2: return out
    def part(t, d, fi, fo):
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{b + t:.4f}", "-t", f"{d * sp:.4f}", "-i", f, "-map", "0:a:0", "-af", f"atempo={sp}", "-ac", "2", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout
        x = np.frombuffer(r, np.float32).reshape(-1, 2)[:round(d * 48000)].copy(); k = min(1440, len(x) // 2); g = np.linspace(0, 1, k, dtype=np.float32)[:, None]
        if k and fi: x[:k] *= g
        if k and fo: x[-k:] *= g[::-1]
        return x
    for at, t, d, fi, fo in ([(0, 0, .3 * dur, fade_in, True), (.7 * dur, .3 * dur * sp, .3 * dur, True, fade_out)] if froze else [(0, 0, dur, fade_in, fade_out)]):
        x = part(t, d, fi, fo); i = round(at * 48000); x = x[:n - i]; out[i:i + len(x)] = x
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = p.add_subparsers(dest="cmd", required=True)
    for n in ("install", "doctor", "moves"): s.add_parser(n)
    for n in ("moments", "angles", "plan"):
        q = s.add_parser(n); q.add_argument("file"); q.add_argument("-o", "--out", default="."); q.add_argument("--size", default="1080x1920")
        if n == "angles": q.add_argument("--at", type=float, required=True)
        else: q.add_argument("--count", type=int, default=8 if n == "moments" else 5)
        if n == "plan": q.add_argument("--force", action="store_true")
    q = s.add_parser("log"); q.add_argument("file"); q.add_argument("-o", "--out", default="."); q.add_argument("--lang", default="auto"); q.add_argument("--prompt", default=""); q.add_argument("--model"); q.add_argument("--every", type=float)
    q = s.add_parser("look"); q.add_argument("file"); q.add_argument("-o", "--out", default="."); q.add_argument("--from", dest="start", type=float, required=True); q.add_argument("--to", dest="end", type=float, required=True)
    for k, d in (("yaw", 0), ("pitch", -10), ("fov", 80)): q.add_argument("--" + k, type=float, default=d)
    q.add_argument("--crop", type=lambda v: [float(x) for x in v.split(",")])
    q = s.add_parser("hear"); q.add_argument("file"); q.add_argument("-o", "--out", default="."); q.add_argument("--from", dest="start", type=float, required=True); q.add_argument("--to", dest="end", type=float, required=True); q.add_argument("--lang", default="auto"); q.add_argument("--prompt", default=""); q.add_argument("--model")
    s.add_parser("check").add_argument("plan")
    q = s.add_parser("render"); q.add_argument("plan"); q.add_argument("-o", "--out", required=True); q.add_argument("--draft", action="store_true"); q.add_argument("--only", type=int); q.add_argument("--force", action="store_true")
    a = p.parse_args()
    if a.cmd == "install": return install()
    if a.cmd == "doctor": return doctor()
    if a.cmd == "moves": return print("\n".join(f"{k:11} {v}" for k, v in MOVES.items()))
    if sys.prefix != VENV:
        if not os.path.exists(PY): die(f"first run: python3 {os.path.join(HERE, 'v360.py')} install")
        os.execv(PY, [PY, "-I", os.path.realpath(__file__), *sys.argv[1:]])
    global np, cv2
    import numpy as np, cv2
    if a.cmd not in ("render", "check"): os.makedirs(a.out, exist_ok=True)
    if getattr(a, "count", 1) < 1: die("--count must be 1 or more")
    {"moments": moments, "angles": angles, "plan": plan, "render": render, "log": log, "look": look, "hear": hear, "check": lint}[a.cmd](a)


if __name__ == "__main__": main()