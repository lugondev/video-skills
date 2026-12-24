#!/usr/bin/env python3
"""One page that shows what video-studio has on this computer: profiles, mascots (animated), styles, voices,
installed tools, vendored engines/skills, other skills, projects and reference docs.

    studio.py ui [-o FILE] [--open] [--projects DIR]      (or: dashboard.py …)

Everything is read when the page is built (nothing is installed, no network); run it again to refresh.
The page is self-contained (fonts, avatars and rigs inlined); videos and sheets of projects are linked as local files.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time

import studio
import videos

HERE = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.realpath(os.path.join(HERE, ".."))
VENDOR = os.path.realpath(os.path.join(SKILL, "vendor"))
TTS_ROOT = os.environ.get("VIDEO_STUDIO_TTS") or os.path.expanduser("~/.local/share/video-studio/tts")


def sh(cmd, timeout=8):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout or r.stderr).strip() if r.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def first(s, pat=r"(\d+(?:\.\d+)+)"):
    if not s:
        return None
    m = re.search(pat, s)
    return m.group(1) if m else s.splitlines()[0][:40]


def frontmatter(p):
    """name + description of a SKILL.md (YAML front matter, one-line values), else the first paragraph."""
    try:
        head = open(p, encoding="utf-8").read(6000)
    except OSError:
        return {}
    out = {}
    m = re.match(r"---\n(.*?)\n---", head, re.S)
    lines = m.group(1).splitlines() if m else []
    for n, line in enumerate(lines):
        k, _, v = line.partition(":")
        if line[:1].isspace() or k.strip() not in ("name", "description"):
            continue
        v = v.strip()
        if v in (">", "|", ">-", "|-", ""):  # YAML block: the indented lines below
            v = " ".join(x.strip() for x in __import__("itertools").takewhile(lambda x: x[:1].isspace() or not x.strip(), lines[n + 1:]))
        if v:
            out[k.strip()] = v.strip("'\"")
    if "description" not in out:
        body = re.sub(r"^---.*?---", "", head, flags=re.S)
        para = next((x.strip() for x in body.split("\n\n") if x.strip() and not x.strip().startswith(("#", "<", "!", "[", "|", "```", "-", ">", "**"))
                     and "](" not in x[:80]), "")
        para = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", para)  # links -> their text
        out["description"] = re.sub(r"\s+", " ", re.sub(r"[*_`]", "", para))[:300]
    return out


# ---------- tools ----------
def app_version(app):
    """Version of a macOS .app from its Info.plist (fast; running the app to ask can take seconds)."""
    import plistlib
    try:
        with open(os.path.join(app, "Contents", "Info.plist"), "rb") as f:
            return plistlib.load(f).get("CFBundleShortVersionString") or "có"
    except OSError:
        return None


def tools():
    rows = []

    def add(group, name, ver, why, fix="", ok=None):
        rows.append({"group": group, "name": name, "ok": bool(ver) if ok is None else ok, "ver": ver or "", "why": why, "fix": fix})

    add("Lõi", "ffmpeg", first(sh(["ffmpeg", "-version"])), "cắt, ghép, mix, xuất mọi video", "brew install ffmpeg")
    add("Lõi", "ffprobe", first(sh(["ffprobe", "-version"])), "đọc thông số file", "brew install ffmpeg")
    add("Lõi", "python3", first(sh(["python3", "--version"])), "mọi script của skill (≥ 3.10)", "brew install python")
    add("Lõi", "node", first(sh(["node", "-v"])), "HyperFrames, Remotion, LumReels (≥ 22.19)", "brew install node")
    add("Lõi", "uv", first(sh(["uv", "--version"])), "môi trường Python riêng của TTS", "brew install uv")
    add("Lõi", "yt-dlp", first(sh(["yt-dlp", "--version"]), r"(\S+)"), "tải video, âm thanh, phụ đề từ link", "brew install yt-dlp")
    add("Lõi", "Google Chrome", app_version("/Applications/Google Chrome.app") or ("có" if shutil.which("google-chrome") or shutil.which("chromium") else None),
        "render HyperFrames, ảnh mascot, gallery", "cài Google Chrome")
    conf = studio.read(os.path.join(TTS_ROOT, "config.json"), {})
    add("Giọng nói", "VieNeu-TTS", f"{conf.get('engine', '')} · {conf.get('speed', '?')}x thời gian thực" if conf else None,
        "giọng Việt nhanh, 25 giọng có sẵn (bản nháp)", "python3 scripts/tts.py install")
    q = conf.get("qwen") if conf else None
    add("Giọng nói", "Qwen3-TTS Vi 1.7B", (f"{q.get('speed', '?')}x thời gian thực" + (" · mặc định" if conf.get("use") == "qwen" else "")) if q else None,
        "giọng Việt rõ nhất, clone giọng nhân vật (bản cuối)", "python3 scripts/tts.py install --engine qwen")
    cd = os.path.join(TTS_ROOT, "voices")
    clones = sorted(os.path.splitext(f)[0] for f in os.listdir(cd) if f.endswith(".wav")) if os.path.isdir(cd) else []
    add("Giọng nói", "Giọng clone riêng", ", ".join(clones) or "chưa có", "tts.py clone TÊN clip.wav", ok=True)
    add("Giọng nói", "Rubber Band", first(sh(["rubberband", "--version"])) or ("có" if shutil.which("rubberband") else None),
        "đổi tốc độ giọng không méo dấu thanh", "brew install rubberband")
    models = sorted({os.path.basename(p)[5:-4] for d in ("~/.cache/hyperframes/whisper/models", "~/.cache/whisper", "~/.local/share/video-studio/whisper")
                     for p in glob.glob(os.path.expanduser(d + "/ggml-*.bin"))})
    add("Giọng nói", "whisper-cli", ("có" + (f" · model {', '.join(models)}" if models else " · chưa có model")) if shutil.which("whisper-cli") else None,
        "nghe lại giọng, phụ đề, bắt lỗi đọc", "brew install whisper-cpp")
    add("Tuỳ chọn", "Blender", app_version("/Applications/Blender.app") or (first(sh(["blender", "--version"], 20)) if shutil.which("blender") else None), "cảnh 3D, thế giới Blender", "cài Blender")
    add("Tuỳ chọn", "pnpm", first(sh(["pnpm", "-v"])), "build motionclone", "npm i -g pnpm")
    add("Tuỳ chọn", "manim", first(sh(["manim", "--version"])), "skill manim (toán, sơ đồ)", "pip install manim")
    add("Tuỳ chọn", "faster-whisper", "có" if sh(["python3", "-c", "import faster_whisper"]) is not None else None, "claude-shorts, ghost-editor", "setup.sh của claude-shorts")
    add("Tuỳ chọn", "GPU NVIDIA", "có" if shutil.which("nvidia-smi") else None, "MotionClone (diffusion)", "không có trên Mac")
    for k, why in (("FREESOUND_API_KEY", "SFX từ Freesound"), ("JAMENDO_CLIENT_ID", "nhạc từ Jamendo"), ("HEYGEN_API_KEY", "avatar, lồng tiếng HeyGen (trả phí)")):
        add("Khoá API", k, "đã đặt" if os.environ.get(k) else None, why, "đặt biến môi trường (không bắt buộc)")
    return rows


# ---------- engines and skills ----------
def vendor():
    out = []
    for d in sorted(glob.glob(os.path.join(VENDOR, "*"))):
        if not os.path.isdir(d):
            continue
        owner, _, name = os.path.basename(d).partition("_")
        skills = sorted(glob.glob(os.path.join(d, "SKILL.md")) + glob.glob(os.path.join(d, "*", "SKILL.md")) + glob.glob(os.path.join(d, "*", "*", "SKILL.md")))
        info = frontmatter(skills[0]) if skills else frontmatter(os.path.join(d, "README.md"))
        git = sh(["git", "-C", d, "log", "-1", "--format=%h %cs"]) if os.path.isdir(os.path.join(d, ".git")) else None
        out.append({"id": os.path.basename(d), "owner": owner, "name": name or owner, "git": git or "", "skills": [os.path.relpath(os.path.dirname(s), d) for s in skills],
                    "about": info.get("description", "")[:260], "npm": os.path.isdir(os.path.join(d, "node_modules")), "path": d})
    return out


def routes():
    """The route tables of SKILL.md §2: [{group, need, engine, read}]."""
    txt = studio.text(os.path.join(SKILL, "SKILL.md"))
    part = txt[txt.find("## 2."):txt.find("## 3.")]
    out, group = [], ""
    for line in part.splitlines():
        m = re.match(r"\*\*(.+?)\*\*\s*$", line.strip())
        if m:
            group = m.group(1)
        elif line.startswith("|") and not re.match(r"\|\s*(Need|-)", line):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) >= 3:
                out.append({"group": group, "need": cells[0], "engine": cells[1], "read": cells[2]})
    return out


def other_skills():
    out = []
    for root, where in (("~/.claude/skills", "Claude Code"), ("~/.config/opencode/skills", "OpenCode")):
        for p in sorted(glob.glob(os.path.expanduser(root + "/*/SKILL.md"))):
            fm = frontmatter(p)
            out.append({"name": fm.get("name") or os.path.basename(os.path.dirname(p)), "where": where, "about": fm.get("description", "")[:240],
                        "path": os.path.dirname(p)})
    return out


# ---------- plugins ----------
def avatar(p):
    pic = os.path.join(p["dir"], p.get("image", "avatar.png"))
    return studio.data_uri(pic) if os.path.exists(pic) else ""


def voice_card(c):
    t = studio.voice(c)
    if not t:
        return None
    cal = t.get("calibrated") or {}
    out = {"owner": t.get("_owner"), "linked": t.get("_owner") != f"{c.get('id')}/{c.get('role', 'lead')}", "base": t.get("voice"), "fx": t.get("fx", ""),
           "f0": t.get("f0"), "shift": t.get("shift"), "clone": t.get("clone"), "speed": t.get("speed", 1.0), "engine": cal.get("engine"), "date": cal.get("date"),
           "stale": bool(cal.get("files")) and cal.get("files") != studio.voice_files(t), "sample": None}
    wav = os.path.join(studio.HOME, "voices", t["_owner"].split("/")[0], (c.get("name") or "") + ".wav")
    if os.path.exists(wav):
        out["sample"] = "file://" + wav
    return out


def profiles(prefs):
    ms = studio.plugins("mascot")
    out = []
    for pid, p in studio.plugins("profile").items():
        chars = []
        for c in filter(None, ({**p, "role": "lead"}, studio.partner({**p, "_own": True}))):
            chars.append({"role": c["role"], "name": c.get("name"), "about": c.get("about", ""), "mascot": c.get("mascot"), "mascot_name": ms.get(c.get("mascot"), {}).get("name", ""),
                          "options": studio.options(c), "animation": c.get("animation", {}), "sound": c.get("sound", {}), "phrases": c.get("phrases", {}), "voice": voice_card(c)})
        out.append({"id": pid, "title": p.get("title") or p.get("name"), "tagline": p.get("tagline", ""), "about": p.get("about", ""), "style": p.get("style"),
                    "colors": p.get("colors", {}), "topics": videos.load(p)["topics"], "music": p.get("music", ""), "voice_text": p.get("voice", ""), "user": p["user"], "image": avatar(p), "chars": chars,
                    "default_for": [u for u, v in prefs.items() if v.get("profile") == pid]})
    return out


SAMPLE = """<!doctype html><meta charset="utf-8"><style>{css}
html,body{{margin:0;height:100%;overflow:hidden}}.wrap{{width:1080px;height:1350px;position:relative;box-sizing:border-box;padding:110px 80px}}
.vs-title{{margin:0 0 40px}}.vs-card{{margin-top:56px;padding:44px}}.vs-caption{{position:absolute;left:80px;right:80px;bottom:90px}}</style>
<div class="wrap vs-bg"><h1 class="vs-title">Nhựa mờ giấu<br>đường lớp</h1><p class="vs-text">Mặt nhám tán xạ ánh sáng, nên vân lớp in khó thấy hơn.</p>
<div class="vs-card"><p class="vs-text" style="margin:0">Nhiệt độ in</p><p class="vs-data" style="margin:12px 0 0;font-size:64px">215–230 °C</p></div>
<div class="vs-caption">Thử là ra, đo rồi hãy tin.</div></div>"""


def styles():
    out = []
    for sid, m in studio.plugins("style").items():
        out.append({"id": sid, "name": m.get("name", sid), "about": m.get("about", ""), "guide": m.get("guide", ""), "fonts": m.get("fonts", []), "user": m["user"],
                    "draw": m.get("draw", {}), "art": m.get("art", {}), "doc": SAMPLE.format(css=studio.style_css(m))})
    lum = os.path.join(VENDOR, "lumtekvn_lumreels", "templates", "guidance")
    return out, (sorted(os.path.splitext(f)[0] for f in os.listdir(lum) if f.endswith(".md")) if os.path.isdir(lum) else [])


# ---------- projects and docs ----------
def projects(root):
    out = []
    for pj in glob.glob(os.path.join(root, "*", "project.json")):
        d = os.path.dirname(pj)
        p = studio.read(pj, {})
        tj = studio.read(os.path.join(d, "build", "voice.timing.json"), {})
        vids = sorted(glob.glob(os.path.join(d, "out", "*.mp4")), key=os.path.getmtime)
        pics = sorted(glob.glob(os.path.join(d, "out", "*cover*.*")) + glob.glob(os.path.join(d, "out", "*sheet*.png")))
        brief = os.path.join(d, "brief.md")
        title = next((l.lstrip("# ").strip() for l in open(brief, encoding="utf-8") if l.startswith("# ")), "") if os.path.exists(brief) else ""
        out.append({"name": os.path.basename(d), "title": title, "dir": d, "aspect": p.get("aspect", ""), "profile": p.get("profile", ""), "mascot": p.get("mascot", ""),
                    "style": p.get("style", ""), "duration": tj.get("duration"), "engine": tj.get("engine"), "lines": len(tj.get("lines", [])),
                    "video": "file://" + vids[-1] if vids else None, "pic": "file://" + pics[0] if pics else None,
                    "caption": os.path.exists(os.path.join(d, "out", "caption.txt")),
                    "mtime": max(os.path.getmtime(x) for x in [pj, *vids])})
    return sorted(out, key=lambda x: -x["mtime"])


def find_projects():
    d = SKILL
    for _ in range(5):
        c = os.path.join(d, "media", "content")
        if os.path.isdir(c):
            return c
        d = os.path.dirname(d)
    return None


def docs():
    out = [{"name": "SKILL.md", "path": os.path.join(SKILL, "SKILL.md"), "title": "Bộ định tuyến chính của skill", "kb": round(os.path.getsize(os.path.join(SKILL, "SKILL.md")) / 1024, 1)}]
    for p in sorted(glob.glob(os.path.join(SKILL, "references", "*.md"))):
        t = next((l.lstrip("# ").strip() for l in open(p, encoding="utf-8") if l.startswith("# ")), "")
        out.append({"name": os.path.basename(p), "path": p, "title": t, "kb": round(os.path.getsize(p) / 1024, 1)})
    return out


def build(a):
    t0 = time.time()
    prefs = studio.read(studio.PREFS, {})
    ms = studio.plugins("mascot")
    sty, lum = styles()
    proot = getattr(a, "projects", None) or find_projects()
    data = {
        "built": time.strftime("%Y-%m-%d %H:%M"), "skill": SKILL, "home": studio.HOME, "prefs": prefs,
        "default": studio.read(os.path.join(studio.BUILTIN, "defaults.json"), {}),
        "profiles": profiles(prefs),
        "mascots": [{"id": k, "name": v["name"], "about": v.get("about", ""), "type": v.get("type"), "voice": v.get("voice"), "user": v["user"],
                     "poses": [p for p in studio.STANDARD if v.get("type") != "images" or p in v.get("images", {})]} for k, v in ms.items()],
        "styles": sty, "lumreels": lum, "tools": tools(), "vendor": vendor(), "routes": routes(), "skills": other_skills(),
        "projects": projects(proot) if proot else [], "projects_root": proot, "docs": docs(),
        "gallery": "file://" + os.path.join(studio.HOME, "gallery.html"),
    }
    code = studio.text(os.path.join(studio.BUILTIN, "runtime.js")) + "".join(studio.mascot_js(m) for m in ms.values())
    page = studio.text(os.path.join(studio.BUILTIN, "dashboard.html"))
    page = page.replace("/*CODE*/", code.replace("</script", "<\\/script")).replace("/*DATA*/null", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    out = os.path.abspath(getattr(a, "output", None) or os.path.join(studio.HOME, "dashboard.html"))
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    gal = os.path.join(studio.HOME, "gallery.html")  # the gallery this page links to: rebuilt when a plugin is newer (it synthesises every sound: ~15 s)
    newest = max((os.path.getmtime(os.path.join(r, f)) for root in (studio.BUILTIN, studio.USER) for r, _, fs in os.walk(root) for f in fs), default=0)
    if not os.path.exists(gal) or os.path.getmtime(gal) < newest:
        studio.cmd_gallery(argparse.Namespace(output=None, user="me"))
    print(f"ok {out}  ({len(page) // 1024} KB, {time.time() - t0:.1f} s)")
    if getattr(a, "open", False):
        subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", out])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-o", "--output")
    ap.add_argument("--open", action="store_true", help="open it in the browser")
    ap.add_argument("--projects", help="folder of film projects (default: media/content above the skill)")
    build(ap.parse_args())


if __name__ == "__main__":
    main()