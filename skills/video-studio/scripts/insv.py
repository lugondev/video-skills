#!/usr/bin/env python3
"""Read 360° video straight from an Insta360 camera (.insv: X6, X5, X4 Air, X4), without Insta360 Studio.

    insv.py info    FILE                      camera, lenses, length, motion data; says if a file is not 360
    insv.py sheet   FILE [-o sheet.jpg] [--count 6] [--at 1,5,9] [--views]
                                              contact sheet with timestamps; --views: front/right/back/left/up/down
    insv.py stitch  FILE -o 360.mp4 [--start S] [--duration S] [--width 5760]
                                              stitched, levelled 2:1 video, tagged 360 for YouTube / VLC
    insv.py view    FILE -o flat.mp4 [--yaw 0 --pitch 0 --fov 90 --size 1080x1920] [--keys "0:0,0,90 4:120,-10,75"]
                                              ordinary flat video; --keys moves the camera: TIME:YAW,PITCH,FOV
    insv.py install | doctor

yaw: + is right, 180 is behind; pitch: + is up; fov: width of the picture in degrees. Times in --keys count from the start
of the output. FILE may also be a 2:1 360 mp4 (from `stitch` or Insta360 Studio): for several views of one clip, stitch
once, then run `view` on the result. Source files are only ever read. Engine: OpenSpeleo/insta360-rs, built by `install`.
"""
import argparse, hashlib, json, math, os, platform, shutil, struct, subprocess, sys, tempfile, time, urllib.request

ROOT = os.path.expanduser(os.environ.get("VIDEO_STUDIO_INSV", "~/.local/share/video-studio/insta360"))
PY = os.path.join(ROOT, "venv", "bin", "python")
# The release on PyPI (0.2.1) refuses X6 files and cannot level them, so a fixed commit is built instead.
REPO, COMMIT = "https://github.com/OpenSpeleo/insta360-rs", "2f421840cdf0d5c5b4afd0e96a6956f3f5853723"
RUST = "1.98.0"
FF = ("https://ffmpeg.org/releases/ffmpeg-8.1.2.tar.xz", "464beb5e7bf0c311e68b45ae2f04e9cc2af88851abb4082231742a74d97b524c")
RAW = (".insv", ".lrv")


def die(m): sys.exit("insv: " + m)
def sh(*c, **k): return subprocess.run([str(x) for x in c], check=True, **k)


# ---------- install ----------
def fetch(url, dst, sha):
    with urllib.request.urlopen(url) as r, open(dst, "wb") as f: shutil.copyfileobj(r, f)
    h = hashlib.sha256()
    with open(dst, "rb") as f:
        while b := f.read(1 << 20): h.update(b)
    if h.hexdigest() != sha: die(f"checksum of {url} does not match, stopped")


def install():
    if (platform.system(), platform.machine()) != ("Darwin", "arm64"): die("install supports Apple Silicon Macs only")
    uv = shutil.which("uv") or die("needs uv: brew install uv")
    if subprocess.run(["xcode-select", "-p"], capture_output=True).returncode: die("needs: xcode-select --install")
    os.makedirs(ROOT, exist_ok=True)
    b = tempfile.mkdtemp(prefix="build-", dir=ROOT)     # Rust and all sources live here and are removed at the end
    prefix, log = os.path.join(ROOT, "ffmpeg"), os.path.join(ROOT, "install.log")
    t0 = time.time()
    try:
        with open(log, "w") as lf:
            out = dict(stdout=lf, stderr=subprocess.STDOUT)
            def step(m): print(f"[{time.time() - t0:4.0f}s] {m}", flush=True)
            step("FFmpeg libraries with the Mac's hardware HEVC encoder")
            fetch(*[FF[0], f"{b}/ff.tar.xz", FF[1]]); sh("tar", "-xf", f"{b}/ff.tar.xz", "-C", b)
            shutil.rmtree(prefix, ignore_errors=True)
            d = f"{b}/ffmpeg-8.1.2"
            sh("./configure", f"--prefix={prefix}", "--enable-shared", "--disable-static", "--disable-autodetect", "--enable-zlib",
               "--disable-doc", "--disable-debug", "--disable-programs", "--disable-network", "--disable-avdevice", "--disable-avfilter",
               "--disable-encoders", "--disable-decoders", "--enable-decoder=h264,hevc,mpeg4,mjpeg,png,rawvideo,aac,alac,pcm_s16le",
               "--enable-videotoolbox", "--enable-encoder=hevc_videotoolbox", cwd=d, **out)
            sh("make", f"-j{os.cpu_count()}", cwd=d, **out); sh("make", "install", cwd=d, **out)
            step("Rust compiler (temporary)")
            u = "https://static.rust-lang.org/rustup/dist/aarch64-apple-darwin/rustup-init"
            sha = urllib.request.urlopen(u + ".sha256").read().decode().split()[0]
            fetch(u, f"{b}/rustup-init", sha); os.chmod(f"{b}/rustup-init", 0o755)
            sdk = subprocess.check_output(["xcrun", "--sdk", "macosx", "--show-sdk-path"], text=True).strip()
            clang = subprocess.check_output(["xcrun", "--find", "clang"], text=True).strip()
            env = {**os.environ, "CARGO_HOME": f"{b}/cargo", "RUSTUP_HOME": f"{b}/rustup", "RUSTUP_TOOLCHAIN": RUST, "FFMPEG_DIR": prefix,
                   "SDKROOT": sdk, "LIBCLANG_PATH": os.path.join(os.path.dirname(os.path.dirname(clang)), "lib"),
                   "BINDGEN_EXTRA_CLANG_ARGS": f"--sysroot={sdk}", "PATH": f"{b}/cargo/bin:" + os.environ["PATH"],
                   "RUSTFLAGS": f"-C link-arg=-Wl,-rpath,{prefix}/lib"}
            sh(f"{b}/rustup-init", "-y", "--no-modify-path", "--profile", "minimal", "--default-toolchain", RUST, env=env, **out)
            step("insta360-rs source")
            src = f"{b}/src"; os.mkdir(src)
            genv = {**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}
            for c in (["init", "-q"], ["fetch", "-q", "--depth", "1", REPO, COMMIT], ["checkout", "-q", "FETCH_HEAD"]): sh("git", *c, cwd=src, env=genv, **out)
            pp = f"{src}/src-python/pyproject.toml"; s = open(pp).read()
            open(pp, "w").write(s.replace('"extension-module", "underwater-ai", "ai-stitching"', '"extension-module"'))   # no AI models
            step("compiling")
            sh(uv, "venv", "-q", "--clear", "--python", "3.12", os.path.join(ROOT, "venv"), **out)
            sh(uv, "tool", "run", "maturin@1.16.0", "build", "--release", "--locked", "--interpreter", PY, "--out", f"{b}/dist", cwd=f"{src}/src-python", env=env, **out)
            whl = [f for f in os.listdir(f"{b}/dist") if f.endswith(".whl")][0]
            sh(uv, "pip", "install", "-q", "--python", PY, f"{b}/dist/{whl}", **out)
    except subprocess.CalledProcessError as e:
        print("".join(open(log, errors="replace").readlines()[-25:])); die(f"install failed at: {' '.join(e.cmd)[:160]}\nfull log: {log}")
    finally:
        shutil.rmtree(b, ignore_errors=True)
    print(f"installed in {time.time() - t0:.0f} s: {ROOT}"); doctor()


def doctor():
    if not os.path.exists(PY): die(f"not installed: python3 {os.path.abspath(__file__)} install")
    r = subprocess.run([PY, "-I", "-c", "import insta360_rs as i;c=i.capabilities();print('ok insta360-rs', i.__version__, '| GPU', c.gpu_available, '|', *c.hevc_encoders)"], capture_output=True, text=True)
    if r.returncode: die("broken install, run install again:\n" + r.stderr[-600:])
    print(r.stdout.strip())


# ---------- helpers ----------
def ffprobe(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", f], capture_output=True, text=True)
    if r.returncode: die(f"cannot read {f}: {r.stderr.strip()[-200:]}")
    j = json.loads(r.stdout); return [s for s in j["streams"] if s["codec_type"] == "video"], float(j["format"].get("duration", 0)), j["streams"]


def kind(f):
    if not os.path.isfile(f): die(f"no such file: {f}")
    v, dur, _ = ffprobe(f)
    if not v: die(f"no video in {f}")
    w, h = v[0]["width"], v[0]["height"]
    if f.lower().endswith(".insv") or (len(v) == 2 and w == h): return "raw", v, dur
    if w == 2 * h: return ("raw" if f.lower().endswith(RAW) else "equirect"), v, dur
    return "flat", v, dur


def need360(f):
    k, v, dur = kind(f)
    if k == "flat": die(f"{os.path.basename(f)} is an ordinary flat {v[0]['width']}x{v[0]['height']} video (single-lens mode), not 360: use it as it is")
    return k, v, dur


def config(i, a):
    stab = {"lock": i.Stabilization.DIRECTION_LOCK, "follow": i.Stabilization.FLOW_STATE, "off": i.Stabilization.OFF}[a.stab]
    seam = {"flow": i.SeamMode.OPTICAL_FLOW, "dynamic": i.SeamMode.DYNAMIC, "fixed": i.SeamMode.FIXED}[a.seam]
    w = getattr(a, "width", None)
    return i.StitchConfig(stabilization=stab, seam_mode=seam, **({"width": w, "height": w // 2} if w else {}))


def tag360(p):
    """Add Google's spherical-video tag (what YouTube, VLC and Photos look for) to an mp4 whose index is at the end."""
    xml = ('<?xml version="1.0"?><rdf:SphericalVideo xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" '
           'xmlns:GSpherical="http://ns.google.com/videos/1.0/spherical/"><GSpherical:Spherical>true</GSpherical:Spherical>'
           '<GSpherical:Stitched>true</GSpherical:Stitched><GSpherical:StitchingSoftware>insv.py</GSpherical:StitchingSoftware>'
           '<GSpherical:ProjectionType>equirectangular</GSpherical:ProjectionType></rdf:SphericalVideo>').encode()
    box = struct.pack(">I4s", 24 + len(xml), b"uuid") + bytes.fromhex("ffcc8263f8554a938814587a02521fdd") + xml
    def boxes(d, s, e):
        while s + 8 <= e:
            n, t = struct.unpack(">I4s", d[s:s + 8]); hd = 8
            if n == 1: n, hd = struct.unpack(">Q", d[s + 8:s + 16])[0], 16
            if n < 8: return
            yield s, n, t, hd; s += n
    size = os.path.getsize(p); pos = 0; at = None
    with open(p, "r+b") as f:
        while pos < size:
            f.seek(pos); hd = f.read(16); n, t = struct.unpack(">I4s", hd[:8])
            if n == 1: n = struct.unpack(">Q", hd[8:16])[0]
            if n < 8: return False
            if t == b"moov": at = (pos, n)
            pos += n
        if not at or sum(at) != size: return False      # index before the data: offsets would shift
        f.seek(at[0]); m = bytearray(f.read())
        for s, n, t, hd in boxes(m, 8, len(m)):
            if t == b"trak" and b"vmhd" in m[s:s + n] and hd == 8:
                if b"GSpherical" in m[s:s + n]: return True
                m[s:s + 4] = struct.pack(">I", n + len(box)); m[s + n:s + n] = box; m[0:4] = struct.pack(">I", len(m))
                f.seek(at[0]); f.write(m); return True
    return False


def stitch(src, out, a, tag=True):
    import insta360_rs as i
    t, last = time.time(), 0
    job = i.start_export_video(src, out, config=config(i, a), quality=a.quality, audio=i.AudioPolicy.COPY, start=a.start or None, duration=a.duration)
    while not job.is_finished():
        time.sleep(.25); p = job.progress()
        if p and p.total and time.time() - last > 10 and p.completed:
            last = time.time(); print(f"  stitching {100 * p.completed / p.total:3.0f}%  {p.completed}/{p.total}", file=sys.stderr, flush=True)
    r = job.wait(); el = time.time() - t
    for w in job.take_warnings():
        if "audio is copied" not in w: print("  note:", w, file=sys.stderr)
    if tag and not tag360(out): print("  note: could not add the 360 tag", file=sys.stderr)
    print(f"  stitched {r.frames_written} frames in {el:.0f} s ({r.frames_written / el:.1f} fps, {str(r.backend.selected).split('.')[-1]})", file=sys.stderr)


def fresh(out, a, srcs):
    if any(os.path.exists(s) and os.path.exists(out) and os.path.samefile(s, out) for s in srcs): die("output is the source file")
    if os.path.exists(out):
        if not a.force: die(f"{out} exists (use --force to replace it)")
        os.remove(out)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)


# ---------- commands ----------
def info(a):
    k, v, dur = kind(a.file); _, _, st = ffprobe(a.file)
    d = {"file": os.path.basename(a.file), "type": {"raw": "360, two lenses (needs stitching)", "equirect": "360, already stitched (2:1)", "flat": "flat video, not 360"}[k],
         "seconds": round(dur, 2), "video": [f"{s['width']}x{s['height']} {s['codec_name']} {s['pix_fmt']} {s['r_frame_rate']} fps, {s.get('color_transfer', '?')}" for s in v],
         "audio": [f"{s['codec_name']} {s.get('channels')} ch" for s in st if s["codec_type"] == "audio"]}
    if k == "raw":
        import insta360_rs as i
        m = i.probe(a.file)
        d.update(camera=m.camera_name, firmware=m.firmware, calibration=[f"V{x}" for x in m.offset_versions], gyro_samples=m.gyro_sample_count)
        if m.optics.ambiguity: d["lens_note"] = m.optics.ambiguity
    print(json.dumps(d, ensure_ascii=False, indent=1))


def v360(yaw, pitch, fov, w, h, interp="lanczos"):
    vf = math.degrees(2 * math.atan(math.tan(math.radians(fov) / 2) * h / w))
    return f"v360=input=equirect:output=flat:yaw={yaw:.3f}:pitch={pitch:.3f}:h_fov={fov:.3f}:v_fov={vf:.3f}:w={w}:h={h}:interp={interp}"


def sheet(a):
    k, v, dur = need360(a.file); out = a.out or os.path.splitext(os.path.basename(a.file))[0] + "-sheet.jpg"
    fresh(out, a, [a.file])
    ts = [float(x) for x in a.at.split(",")] if a.at else [dur * (n + .5) / a.count for n in range(a.count)]
    ts = sorted(set(round(t, 3) for t in ts))
    if not ts or ts[0] < 0 or ts[-1] >= dur: die(f"times must be within 0-{dur:.2f} s")
    with tempfile.TemporaryDirectory() as tmp:
        if k == "raw":
            import insta360_rs as i
            a.width = 2880
            fs = [str(x) for x in i.export_frames(a.file, f"{tmp}/f", timestamps=ts, config=config(i, a), format=i.ImageFormat.JPEG, quality=92).outputs]
        else:
            fs = []
            for n, t in enumerate(ts):
                fs.append(f"{tmp}/{n}.jpg"); sh("ffmpeg", "-v", "error", "-ss", t, "-i", a.file, "-frames:v", 1, "-q:v", 2, fs[-1])
        if len(fs) != len(ts): die(f"got {len(fs)} pictures for {len(ts)} times")
        rows = []
        for n, (f, t) in enumerate(zip(fs, ts)):
            rows.append(f"{tmp}/r{n}.png")
            if a.views:
                vs = [(0, 0), (90, 0), (180, 0), (-90, 0), (0, 90), (0, -90)]
                fc = "[0:v]split=6" + "".join(f"[s{j}]" for j in range(6)) + ";" + ";".join(f"[s{j}]{v360(y, p, 100, 400, 400, 'linear')}[v{j}]" for j, (y, p) in enumerate(vs))
                fc += ";" + "".join(f"[v{j}]" for j in range(6)) + "hstack=6[o]"
            else: fc = "[0:v]scale=1000:500[o]"
            sh("ffmpeg", "-v", "error", "-i", f, "-filter_complex", fc, "-map", "[o]", "-frames:v", 1, rows[-1])
        cols = 1 if a.views or len(rows) == 1 else 2
        cw, ch = (2400, 400) if a.views else (1000, 500)
        while len(rows) % cols: rows.append(None)
        fc = ";".join(f"color=black:s={cw}x{ch}:d=1[c{n}]" if r is None else f"[{n}:v]null[c{n}]" for n, r in enumerate(rows))
        if len(rows) > 1:
            fc += ";" + "".join(f"[c{n}]" for n in range(len(rows))) + f"xstack=inputs={len(rows)}:layout=" + "|".join(f"{cw * (n % cols)}_{ch * (n // cols)}" for n in range(len(rows))) + "[o]"
        sh("ffmpeg", "-v", "error", *sum([["-i", r] for r in rows if r], []), "-filter_complex", fc, "-map", "[o]" if len(rows) > 1 else "[c0]", "-frames:v", 1, "-q:v", 3, out)
    print(out); print("times, left to right then down:" if not a.views else "one row per time (front, right, back, left, up, down):", ", ".join(f"{t:g}s" for t in ts))


def cmd_stitch(a):
    k, *_ = need360(a.file)
    if k == "equirect": die("this file is already stitched")
    if a.width and (a.width % 4 or a.width < 512): die("--width must be a multiple of 4, 512 or more")
    fresh(a.out, a, [a.file]); stitch(a.file, a.out, a); print(a.out)


def keyframes(s):
    ks = []
    for part in s.split():
        try: t, r = part.split(":"); y, p, f = map(float, r.split(",")); ks.append((float(t), y, p, f))
        except ValueError: die(f"bad key '{part}', expected TIME:YAW,PITCH,FOV")
    if any(b[0] <= x[0] for x, b in zip(ks, ks[1:])): die("--keys times must go up")
    return ks


def at(ks, t):
    if t <= ks[0][0]: return ks[0][1:]
    for a, b in zip(ks, ks[1:]):
        if t < b[0]:
            u = (t - a[0]) / (b[0] - a[0]); u = u * u * (3 - 2 * u)      # eases in and out; yaw goes the way the numbers go
            return tuple(x + (y - x) * u for x, y in zip(a[1:], b[1:]))
    return ks[-1][1:]


def view(a):
    k, v, dur = need360(a.file)
    try: w, h = map(int, a.size.lower().split("x"))
    except ValueError: die("--size is WIDTHxHEIGHT")
    if w % 2 or h % 2: die("--size must be even numbers")
    ks = keyframes(a.keys) if a.keys else [(0, a.yaw, a.pitch, a.fov)]
    if any(not 10 <= x[3] <= 150 or not -90 <= x[2] <= 90 for x in ks): die("fov must be 10-150, pitch -90 to 90")
    if a.start >= dur: die(f"--start is past the end ({dur:.2f} s)")
    fresh(a.out, a, [a.file])
    n, d = map(int, v[0]["r_frame_rate"].split("/")); fps = n / d; length = min(a.duration or dur, dur - a.start)
    with tempfile.TemporaryDirectory(dir=os.path.dirname(os.path.abspath(a.out))) as tmp:
        src, cut = a.file, ["-ss", a.start, "-t", length]
        if k == "raw": src, cut = f"{tmp}/360.mp4", []; stitch(a.file, src, a, tag=False)
        wrap = lambda y: (y + 180) % 360 - 180
        flt = v360(wrap(ks[0][1]), ks[0][2], ks[0][3], w, h)
        if len(ks) > 1:
            with open(f"{tmp}/c.txt", "w") as f:
                was = (ks[0][1], ks[0][2], ks[0][3])
                for j in range(int(length * fps) + 2):
                    y, p, fv = now = at(ks, j / fps)
                    if now == was: continue                  # every command rebuilds the map, so send only real changes
                    vf = math.degrees(2 * math.atan(math.tan(math.radians(fv) / 2) * h / w))
                    c = [("yaw", wrap(y))] if y != was[0] else []
                    if p != was[1]: c.append(("pitch", p))
                    if fv != was[2]: c += [("h_fov", fv), ("v_fov", vf)]
                    f.write(f"{max(0, (j - .5) / fps):.5f} " + ", ".join(f"v360 {n} {x:.4f}" for n, x in c) + ";\n"); was = now
            flt = "sendcmd=f=c.txt," + flt + ":reset_rot=1"     # without reset_rot v360 adds each angle to the last one
        sh("ffmpeg", "-v", "error", "-y", *cut, "-i", os.path.abspath(src), "-map", "0:v:0", "-map", "0:a:0?", "-vf", "setpts=PTS-STARTPTS," + flt + ",format=yuv420p",
           "-c:v", "libx264", "-crf", 17, "-preset", "fast", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k",
           "-movflags", "+faststart", os.path.abspath(a.out), cwd=tmp)
    print(a.out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("install"); s.add_parser("doctor"); s.add_parser("info").add_argument("file")
    c = {n: s.add_parser(n) for n in ("sheet", "stitch", "view")}
    for n, q in c.items():
        q.add_argument("file"); q.add_argument("-o", "--out", required=n != "sheet"); q.add_argument("--force", action="store_true", help="replace the output if it exists")
        q.add_argument("--stab", choices=["lock", "follow", "off"], default="lock", help="lock: level, fixed heading (default); follow: level, turns with the camera")
        q.add_argument("--seam", choices=["flow", "dynamic", "fixed"], default="fixed", help="fixed: straight edges, fastest (default); flow / dynamic bend the picture to meet, try them when something close to the camera is doubled")
        if n != "sheet":
            q.add_argument("--start", type=float, default=0.0); q.add_argument("--duration", type=float); q.add_argument("--width", type=int, help="width of the 360 picture (default: full size)")
            q.add_argument("--quality", type=int, default=90)
    c["sheet"].add_argument("--count", type=int, default=6); c["sheet"].add_argument("--at"); c["sheet"].add_argument("--views", action="store_true")
    q = c["view"]; q.add_argument("--yaw", type=float, default=0.0); q.add_argument("--pitch", type=float, default=0.0); q.add_argument("--fov", type=float, default=90.0)
    q.add_argument("--size", default="1080x1920"); q.add_argument("--keys")
    a = p.parse_args()
    if a.cmd == "install": return install()
    if a.cmd == "doctor": return doctor()
    if a.cmd in ("sheet", "stitch", "view") and getattr(a, "duration", None) is not None and a.duration <= 0: die("--duration must be more than 0")
    if getattr(a, "start", 0) < 0: die("--start cannot be negative")
    if getattr(a, "count", 1) < 1: die("--count must be 1 or more")
    if sys.prefix != os.path.join(ROOT, "venv"):        # switch to the python that has the engine
        if os.path.exists(PY): os.execv(PY, [PY, "-I", os.path.abspath(__file__), *sys.argv[1:]])
        if kind(a.file)[0] == "raw": die(f"first run: python3 {os.path.abspath(__file__)} install")
    try: {"info": info, "sheet": sheet, "stitch": cmd_stitch, "view": view}[a.cmd](a)
    except subprocess.CalledProcessError as e: die(f"failed: {' '.join(map(str, e.cmd))[:300]}")
    except Exception as e:
        if type(e).__module__.startswith(("insta360_rs", "_native", "builtins")) and "Error" in type(e).__name__ and "insta360" in str(type(e).__mro__).lower(): die(f"{type(e).__name__}: {e}")
        raise


if __name__ == "__main__": main()