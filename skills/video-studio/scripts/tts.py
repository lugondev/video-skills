#!/usr/bin/env python3
"""Vietnamese voices on this computer: installs and runs VieNeu-TTS v3 Turbo (Apache-2.0, offline, no key, no PyTorch).

    tts.py install [--fast] [--force]           set up its own Python, download the model (~0.9 GB in all), measure this machine, keep the best setting
    tts.py doctor                              what is installed, which setting, how fast
    tts.py voices  [--samples DIR]             the 25 built-in voices + your clones; --samples speaks one line with each
    tts.py say     "TEXT" -o a.wav [--voice NAME] [--speed 1.0]
    tts.py script  PROJECT [--redo 3,5]        PROJECT/build/voice.json -> one voice per character, timings, mouth tracks
    tts.py hear    PROFILE [-o DIR]            the characters of a profile introduce themselves
    tts.py design  PROFILE [--who partner] --from "Hải Đăng" --pitch 1.4 [--fx robot]   make a cartoon voice, kept in the profile
    tts.py design  PROFILE [--who partner] --ref CLIP.wav [--fx robot]                  or use a recording as that character's voice
    tts.py clone   NAME REF.wav                your own voice from a clean 3-8 s clip (only a voice you have permission to use)
    tts.py tune    [--fast]                    measure again; --fast = int8, quicker and slightly less clear (without it: back to full quality)
    tts.py uninstall                           remove everything it installed

voice.json: {"start": 0.5, "gap": 0.35, "tail": 1.5, "lines": [{"who": "lead", "text": "Chào, mình là Tegu!"}, {"who": "partner", "text": "Nozzle đây.", "gap": 0.2}]}
  "read": spoken form when it differs from the caption ("1,75 mm" -> "một phẩy bảy lăm mi li mét"); "voice", "speed", "at" override one line.
Voices come from the profile: "tts": {"ref": "voices/lead.wav", "fx": "robot"} (a clip in the profile) or {"voice": "…", "speed": 1.0, "read": {"Tegu": "Te Gu"}}, for the lead and inside "partner".
How to read PLA, PETG, TPU… is in plugins/pronounce.json.
Cues in the text: [cười] [thở dài] [hắng giọng].
"""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys

import studio

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("VIDEO_STUDIO_TTS") or os.path.expanduser("~/.local/share/video-studio/tts")
PY = os.path.join(ROOT, "venv", "Scripts" if os.name == "nt" else "bin", "python")
CONF = os.path.join(ROOT, "config.json")
CLONES = os.path.join(ROOT, "voices")
HOME_OUT = os.path.join(studio.HOME, "voices")
# gradio, librosa and torch are left out on purpose: only the web demo and other backends use them
PACKAGES = ["sea-g2p==0.11.0", "onnxruntime==1.32.0", "numpy==2.5.5", "soundfile==0.14.0", "soxr==1.2.0", "kaldi-native-fbank==1.23.3",
            "tokenizers==0.23.3", "huggingface-hub==2.7.0", "PyYAML==6.0.4"]
ENGINE = "vieneu==3.8.7"
FALLBACK = {"lead": "Hải Đăng", "partner": "Minh Đức"}
PROBE = ["Lớp đầu chưa bám, hãy lau sạch bàn in rồi cân lại đầu phun.", "Nhựa này in nhanh, chính xác, dễ dùng và không bị cong vênh."]


def env(offline=True):
    e = {**os.environ, "HF_HOME": os.path.join(ROOT, "models"), "HF_HUB_DISABLE_TELEMETRY": "1", "HF_HUB_DISABLE_PROGRESS_BARS": "0"}
    if offline:
        e["HF_HUB_OFFLINE"] = "1"
    return e


def need():
    if not os.path.exists(PY) or not os.path.exists(CONF):
        sys.exit("TTS is not installed — run: tts.py install")
    return studio.read(CONF)


def work(jobs=(), conf=None, offline=True, names=False, quiet=False, refs=None):
    """Run the worker once for all jobs; returns (results, voices, load seconds)."""
    conf = conf or need()
    mine = [os.path.splitext(f)[0] for f in sorted(os.listdir(CLONES)) if f.endswith(".wav")] if os.path.isdir(CLONES) else []
    clones = {**{n: {"wav": os.path.join(CLONES, n + ".wav"), "denoise": True} for n in mine}, **(refs or {})}
    p = subprocess.Popen([PY, os.path.join(HERE, "tts_worker.py")], env=env(offline), text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                         stderr=None if not offline else subprocess.PIPE)
    p.stdin.write(json.dumps({"precision": conf["precision"], "threads": conf["threads"], "clones": clones, "jobs": list(jobs), "list": names}))
    p.stdin.close()
    done, voices, load = [], [], 0
    for line in p.stdout:
        if not line.startswith("@"):
            continue
        r = json.loads(line[1:])
        if r["event"] == "ready":
            load = r["load"]
        elif r["event"] == "voices":
            voices = r["voices"]
        else:
            done.append(r)
            if not quiet:
                print(f"  {r['i'] + 1}/{len(jobs)}  {r['audio']:.1f} s of voice in {r['took']:.1f} s", flush=True)
    err = p.stderr.read() if p.stderr else ""
    if p.wait() or len(done) != len(jobs):
        sys.exit("TTS failed: " + (err.strip()[-900:] or "see the messages above"))
    return done, voices + [[f"{n} — giọng của bạn (clone)", n] for n in mine], load


def tune(fast=False):
    """Time this machine with a few thread counts. Full precision (fp32) unless --fast (int8).
    Apple M1, 2026-12: fp32 2.2-2.5x real time, int8 3.4x. Whisper read back 12 hard sentences twice: 33 wrong words of 324 for fp32, 37 for int8,
    so int8 is usable on Apple chips although the model card only vouches for Intel VNNI; on older Intel/AMD CPUs it can sound garbled."""
    prec = "int8" if fast else "fp32"
    if fast:
        work([], {"precision": prec, "threads": 4}, offline=False)  # fetches its own graphs, about 165 MB
    cores = os.cpu_count() or 4
    if sys.platform == "darwin":
        r = subprocess.run(["sysctl", "-n", "hw.perflevel0.physicalcpu"], capture_output=True, text=True)
        cores = int(r.stdout) if r.returncode == 0 and r.stdout.strip().isdigit() else cores
    tmp = os.path.join(ROOT, "tune")
    os.makedirs(tmp, exist_ok=True)
    rows = []
    for th in sorted({max(2, cores - 1), cores, min(cores + 2, os.cpu_count() or cores)}):
        jobs = [{"text": t, "voice": "Mai Anh", "out": os.path.join(tmp, "t.wav")} for t in ["Xin chào.", *PROBE, *PROBE]]
        done, _, load = work(jobs, {"precision": prec, "threads": th}, quiet=True)
        done = done[1:]
        rows.append({"precision": prec, "threads": th, "speed": round(sum(d["audio"] for d in done) / sum(d["took"] for d in done), 2), "load": load})
        print(f"  {th} threads: {rows[-1]['speed']}x real time")
    shutil.rmtree(tmp)
    top = max(r["speed"] for r in rows)
    best = next(r for r in rows if r["speed"] >= top * .95)  # fewest threads within 5 % of the fastest: leaves cores for the render
    studio.write(CONF, {**studio.read(CONF, {}), "engine": ENGINE, **best, "tried": rows, "machine": f"{platform.machine()} {cores} fast cores"})
    print(f"ok {best['threads']} threads, {best['speed']}x real time")


def cmd_install(a):
    if os.path.exists(CONF) and not a.force:
        return cmd_doctor(a)
    uv = shutil.which("uv") or sys.exit("needs uv: brew install uv   (https://docs.astral.sh/uv)")
    os.makedirs(ROOT, exist_ok=True)
    free = shutil.disk_usage(ROOT).free / 1e9
    if free < 3:
        sys.exit(f"needs about 1 GB and some room to work: only {free:.1f} GB free")
    if not os.path.exists(PY) or a.force:
        print("1/3 Python environment")
        subprocess.run([uv, "venv", "-q", "--clear", "--python", "3.12", os.path.join(ROOT, "venv")], check=True)
        subprocess.run([uv, "pip", "install", "-q", "--python", PY, "--no-deps", ENGINE], check=True)
        subprocess.run([uv, "pip", "install", "-q", "--python", PY, *PACKAGES], check=True)
    print("2/3 model (first download, about 600 MB)", flush=True)
    work([{"text": "Xin chào.", "voice": "Mai Anh", "out": os.path.join(ROOT, "hello.wav")}], {"precision": "fp32", "threads": 4}, offline=False, quiet=True)
    os.remove(os.path.join(ROOT, "hello.wav"))
    print("3/3 measuring this machine", flush=True)
    tune(a.fast)
    cmd_doctor(a)


def cmd_doctor(a):
    c = need()
    size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(ROOT) for f in fs if not os.path.islink(os.path.join(d, f))) / 1e9
    print(f"ok {c['engine']}: {c['precision']}, {c['threads']} threads, {c['speed']}x real time, loads in {c['load']} s, {size:.1f} GB in {ROOT}")


def cmd_voices(a):
    _, voices, _ = work(names=True)
    for label, vid in voices:
        print("  " + label)
    if a.samples:
        os.makedirs(a.samples, exist_ok=True)
        jobs = [{"text": f"Chào bạn, mình là {v}. Hôm nay mình hướng dẫn bạn in một món đồ thật đẹp.", "voice": v, "out": os.path.abspath(os.path.join(a.samples, f"{i:02d} {v}.wav"))} for i, (_, v) in enumerate(voices, 1)]
        work(jobs)
        print(f"ok {a.samples}")


def respell(text, own=None):
    """Words the model misreads (it says "PLA" as one syllable): plugins/pronounce.json, then the profile's tts.read."""
    words = {**studio.read(os.path.join(studio.BUILTIN, "pronounce.json")), **(own or {})}
    for w in sorted(words, key=len, reverse=True):
        text = re.sub(rf"(?<!\w){re.escape(w)}(?!\w)", lambda _, v=words[w]: v, text)
    return text


# Colour that cloning cannot carry. The voice stays readable: tones and consonants are untouched, only the "material" changes.
FX = {
    "soft": "equalizer=f=3600:t=q:w=1.1:g=-3.5,highshelf=f=6500:g=-5,deesser=i=0.35",  # takes the edge off a high voice
    "robot": "highpass=f=140,aecho=0.85:0.75:9|17:0.32|0.2,tremolo=f=46:d=0.28",
    "robot-clear": "highpass=f=190,equalizer=f=320:t=q:w=1:g=-4,equalizer=f=2900:t=q:w=1:g=5,highshelf=f=6000:g=3,aecho=0.9:0.6:7:0.2,tremolo=f=52:d=0.14",  # words first, machine second
    "robot-metal": "highpass=f=160,chorus=0.7:0.8:14|22:0.35|0.25:0.3|0.4:1.6|2,aecho=0.85:0.8:7:0.4,tremolo=f=60:d=0.4",
    "robot-radio": "highpass=f=180,acrusher=bits=9:mix=0.35:mode=log:aa=1,aecho=0.85:0.8:6|13:0.4|0.25,tremolo=f=38:d=0.22",
}


def speaker(who, p, line=None):
    """What one line is spoken with: the line's own voice, else the character's clip in the profile ("ref"), else its built-in voice."""
    t, line = (p or {}).get("tts", {}), line or {}
    out = {"id": line.get("voice") or t.get("voice") or FALLBACK[who], "speed": line.get("speed") or t.get("speed", 1.0), "pitch": 1.0, "fx": "", "refs": {}, "read": t.get("read")}
    out["label"] = out["id"]
    if not line.get("voice"):
        out["fx"], out["pitch"] = t.get("fx", ""), t.get("pitch", 1.0)
        if t.get("ref"):
            wav = os.path.join(p["dir"], t["ref"])
            if not os.path.exists(wav):
                sys.exit(f"{p.get('name', who)}: no voice clip {wav}")
            with open(wav, "rb") as f:
                out["id"] = "ref-" + hashlib.sha1(f.read()).hexdigest()[:10]
            out["label"] = f"{p.get('name', who)} ({t['ref']})"
            out["refs"] = {out["id"]: {"wav": wav, "denoise": False}}
    if out["fx"] and out["fx"] not in FX:
        sys.exit(f"no voice effect '{out['fx']}' — have: {', '.join(FX)}")
    return out


def finish(src, dst, speed, fx="", pitch=1.0):
    """Same loudness for every line, speed and pitch apart from each other (pitch 0.92 = a little lower, 1.08 = a little higher), 48 kHz mono, silence at both ends trimmed."""
    trim = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03"
    flt = f"{trim},areverse,{trim},areverse,asetrate={round(48000 * pitch)},aresample=48000,atempo={speed / pitch:.4f},{FX[fx] + ',' if fx else ''}loudnorm=I=-17:TP=-2:LRA=7,aresample=48000"
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", flt, "-ac", "1", "-c:a", "pcm_s16le", dst], capture_output=True, text=True)
    if r.returncode:
        sys.exit("ffmpeg: " + r.stderr[-400:])


def length(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True, check=True)
    return float(r.stdout)


def cmd_say(a):
    conf = need()
    raw = a.output + ".raw.wav"
    work([{"text": respell(a.text), "voice": a.voice, "out": os.path.abspath(raw)}], conf)
    finish(raw, a.output, a.speed)
    os.remove(raw)
    print(f"ok {a.output} ({length(a.output):.2f} s)")


def cmd_script(a):
    conf = need()
    plan = studio.read(os.path.join(a.dir, "build", "voice.json"))
    prof = studio.character(studio.resolve(argparse.Namespace(profile=None, mascot=None, style=None, user=a.user, dir=a.dir)))
    cast = {"lead": prof, "partner": studio.partner(prof) if prof else {}}
    vo, plug, audio = (os.path.join(a.dir, *p) for p in (("build", "vo"), ("film", "assets", "plugins"), ("film", "assets", "audio")))
    for d in (vo, plug, audio):
        os.makedirs(d, exist_ok=True)
    redo = {int(x) for x in a.redo.split(",")} if a.redo else set()
    lines, jobs, refs = [], [], {}
    for i, ln in enumerate(plan["lines"], 1):
        who = ln.get("who", "lead")
        if who not in cast:
            sys.exit(f'line {i}: "who" is lead or partner, not "{who}"')
        sp = speaker(who, cast[who], ln)
        refs.update(sp["refs"])
        text = ln.get("read") or respell(ln["text"], sp["read"])
        key = hashlib.sha1(json.dumps([text, sp["id"], conf["engine"], conf["precision"]]).encode()).hexdigest()[:12]
        raw = os.path.abspath(os.path.join(vo, key + ".raw.wav"))
        if i in redo or not os.path.exists(raw):
            jobs.append({"text": text, "voice": sp["id"], "out": raw})
        lines.append({"who": who, "text": ln["text"], "voice": sp["label"], "speed": sp["speed"], "fx": sp["fx"], "pitch": sp["pitch"], "raw": raw, "gap": ln.get("gap", plan.get("gap", .35)), "at": ln.get("at")})
    print(f"{len(lines)} lines, {len(jobs)} to speak")
    if jobs:
        work(jobs, conf, refs=refs)
    t = plan.get("start", .5)
    for i, ln in enumerate(lines, 1):
        ln["file"] = os.path.join(vo, f"{i:02d}-{ln['who']}.wav")
        finish(ln["raw"], ln["file"], ln["speed"], ln["fx"], ln["pitch"])
        ln["at"] = round(t if ln["at"] is None else ln["at"], 2)
        ln["dur"] = round(length(ln["file"]), 2)
        t = ln["at"] + ln["dur"] + ln["gap"]
    total = round(lines[-1]["at"] + lines[-1]["dur"] + plan.get("tail", 1.5), 2)

    def lay(rows, out):
        ins = [x for ln in rows for x in ("-i", ln["file"])]
        flt = ";".join(f"[{i}]adelay={round(ln['at'] * 1000)}[a{i}]" for i, ln in enumerate(rows)) + ";" + "".join(f"[a{i}]" for i in range(len(rows)))
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", f"{flt}amix=inputs={len(rows)}:normalize=0,apad=whole_dur={total},atrim=0:{total}[o]",
                        "-map", "[o]", "-c:a", "pcm_s16le", out], check=True)

    lay(lines, os.path.join(audio, "voice.wav"))
    for who in cast:
        rows = [ln for ln in lines if ln["who"] == who]
        mouth = os.path.join(plug, f"mouth-{who}.js")
        if rows:
            one = os.path.join(vo, who + ".wav")
            lay(rows, one)
            subprocess.run([sys.executable, os.path.join(HERE, "mouth.py"), one, "-o", mouth, "--name", who], check=True, stdout=subprocess.DEVNULL)
        else:
            with open(mouth, "w", encoding="utf-8") as f:
                f.write("window.VS_MOUTH = window.VS_MOUTH || {};\n")
    studio.write(os.path.join(a.dir, "build", "voice.timing.json"), {"duration": total, "lines": [{k: ln[k] for k in ("who", "text", "voice", "at", "dur")} for ln in lines]})
    for i, ln in enumerate(lines, 1):
        print(f"  {i:>2} {ln['at']:>6.2f} +{ln['dur']:<5.2f} {ln['who']:<8}{ln['voice']}: {ln['text']}")
    print(f"ok {audio}/voice.wav ({total} s), mouth-lead.js, mouth-partner.js, build/voice.timing.json")


def profile(pid):
    studio.exists("profile", pid)
    p = studio.plugins("profile").get(pid) or sys.exit("that profile has no character")
    return p, {"lead": p, "partner": studio.partner({**p, "_own": True})}


def cmd_hear(a):
    """Each character introduces itself, then both in one file."""
    p, cast = profile(a.profile)
    out = os.path.abspath(a.output or os.path.join(HOME_OUT, a.profile))
    os.makedirs(out, exist_ok=True)
    rows, refs = [], {}
    for who, c in cast.items():
        if not c:
            continue
        sp = speaker(who, c)
        refs.update(sp["refs"])
        text = a.text or c.get("tts", {}).get("sample") or f"{c.get('phrases', {}).get('hello', 'Chào, mình là {name}!').replace('{name}', c['name'])} Rất vui được gặp bạn."
        rows.append({"sp": sp, "text": text, "raw": os.path.join(out, f".{who}.wav"), "file": os.path.join(out, f"{c['name']}.wav")})
    work([{"text": respell(r["text"], r["sp"]["read"]), "voice": r["sp"]["id"], "out": r["raw"]} for r in rows], refs=refs, quiet=True)
    for r in rows:
        finish(r["raw"], r["file"], r["sp"]["speed"], r["sp"]["fx"], r["sp"]["pitch"])
        os.remove(r["raw"])
        print(f"  {r['sp']['label']}: {r['text']}\n    {r['file']}")
    if len(rows) > 1:
        both = os.path.join(out, "ca-hai.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", *[x for r in rows for x in ("-i", r["file"])], "-filter_complex",
                        "".join(f"[{i}]apad=pad_dur=0.45[a{i}];" for i in range(len(rows))) + "".join(f"[a{i}]" for i in range(len(rows))) + f"concat=n={len(rows)}:v=0:a=1", both], check=True)
        print("    " + both)


REF_TEXT = "Ồ, hay quá! Mình vừa nghĩ ra một ý tưởng mới. Bạn ơi, mình cùng làm thử ngay nhé!"


def cmd_design(a):
    """Give a character its own voice clip, kept inside the profile. A cartoon voice = a built-in voice in a smaller (or bigger) throat."""
    p, cast = profile(a.profile)
    if not cast[a.who]:
        sys.exit(f"profile {a.profile} has no partner")
    if bool(a.ref) == bool(a.source):
        sys.exit("pass either --from VOICE [--pitch 1.4] or --ref CLIP.wav")
    if a.fx and a.fx not in FX:
        sys.exit(f"--fx: {', '.join(FX)}")
    rel = os.path.join("voices", a.who + ".wav")
    dst = os.path.join(p["dir"], rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if a.ref:
        d = length(a.ref)
        if d < 3:
            sys.exit(f"the clip is {d:.1f} s: needs 3 to 8 s of one person speaking")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.ref, "-t", "8", "-ac", "1", "-ar", "48000", dst], check=True)
    else:
        if not .7 <= a.pitch <= 1.8:
            sys.exit("--pitch between 0.7 (big, deep) and 1.8 (tiny, high)")
        raw = dst + ".raw.wav"
        work([{"text": a.text or REF_TEXT, "voice": a.source, "out": raw}], quiet=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", f"asetrate={round(48000 * a.pitch)},aresample=48000,atempo={1 / a.pitch:.4f}", "-t", "8", "-ac", "1", dst], check=True)
        os.remove(raw)
    mp = os.path.join(p["dir"], "profile.json")
    doc = studio.read(mp)
    part = doc if a.who == "lead" else doc["partner"]
    part["tts"] = {**part.get("tts", {}), "ref": rel}
    part["tts"].pop("fx", None)
    if a.fx:
        part["tts"]["fx"] = a.fx
    studio.write(mp, doc)
    print(f"ok {dst} ({length(dst):.1f} s). Listen: tts.py hear {a.profile}")


def cmd_clone(a):
    need()
    if not os.path.exists(a.ref):
        sys.exit(f"no file {a.ref}")
    if "/" in a.name or a.name.startswith("."):
        sys.exit("NAME: plain text without '/'")
    d = length(a.ref)
    if d < 3:
        sys.exit(f"the clip is {d:.1f} s: needs 3 to 8 s of one person speaking")
    os.makedirs(CLONES, exist_ok=True)
    dst = os.path.join(CLONES, a.name + ".wav")
    if os.path.exists(dst):
        sys.exit(f"{a.name} exists — remove {dst} first")
    subprocess.run(["ffmpeg", "-v", "error", "-i", a.ref, "-t", "8", "-ac", "1", "-ar", "48000", dst], check=True)
    print(f"ok {a.name}: use it with --voice \"{a.name}\" or in a profile's tts.voice")


def cmd_uninstall(a):
    if not os.path.exists(os.path.join(ROOT, "venv")):
        sys.exit("nothing installed")
    kept = os.path.isdir(CLONES) and os.listdir(CLONES)
    for p in ("venv", "models", "tune"):
        shutil.rmtree(os.path.join(ROOT, p), ignore_errors=True)
    if os.path.exists(CONF):
        os.remove(CONF)
    print("ok removed" + (f"; your cloned voices stay in {CLONES}" if kept else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("install")
    p.add_argument("--force", action="store_true")
    p.add_argument("--fast", action="store_true", help="int8 model: about 1.4x faster on Apple M1, slightly less clear")
    sp.add_parser("doctor")
    sp.add_parser("tune").add_argument("--fast", action="store_true")
    sp.add_parser("uninstall")
    sp.add_parser("voices").add_argument("--samples", metavar="DIR")
    p = sp.add_parser("say")
    p.add_argument("text")
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--voice", default=FALLBACK["lead"])
    p.add_argument("--speed", type=float, default=1.0)
    p = sp.add_parser("script")
    p.add_argument("dir")
    p.add_argument("--redo", help="line numbers to speak again, e.g. 3,5")
    p.add_argument("--user", default="me")
    p = sp.add_parser("hear")
    p.add_argument("profile")
    p.add_argument("--text")
    p.add_argument("-o", "--output", metavar="DIR")
    p = sp.add_parser("design")
    p.add_argument("profile")
    p.add_argument("--who", choices=["lead", "partner"], default="lead")
    p.add_argument("--from", dest="source", metavar="VOICE")
    p.add_argument("--pitch", type=float, default=1.4)
    p.add_argument("--ref", metavar="CLIP")
    p.add_argument("--text", help="what the clip says: the mood of the sentence stays in the voice")
    p.add_argument("--fx")
    p = sp.add_parser("clone")
    p.add_argument("name")
    p.add_argument("ref")
    a = ap.parse_args()
    {"install": cmd_install, "doctor": cmd_doctor, "voices": cmd_voices, "say": cmd_say, "script": cmd_script, "hear": cmd_hear, "design": cmd_design, "clone": cmd_clone,
     "tune": lambda a: (need(), tune(a.fast)), "uninstall": cmd_uninstall}[a.cmd](a)


if __name__ == "__main__":
    main()