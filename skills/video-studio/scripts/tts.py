#!/usr/bin/env python3
"""Vietnamese voices on this computer, offline, no key. Two engines: VieNeu-TTS v3 Turbo (fast, any computer) and Qwen3-TTS 1.7B tuned for Vietnamese (clearer, slower, Apple Silicon).

    tts.py install [--fast] [--force]           set up its own Python, download the model (~0.9 GB in all), measure this machine, keep the best setting
    tts.py install --engine qwen               add Qwen3-TTS (~5 GB more, needs VieNeu first) and make it the default
    tts.py use     qwen|vieneu                 change the default engine; --engine on say / script / hear changes it once
    tts.py doctor                              what is installed, which setting, how fast
    tts.py voices  [--samples DIR]             the 25 built-in voices + your clones; --samples speaks one line with each
    tts.py say     "TEXT" -o a.wav [--voice NAME] [--speed 1.0]
    tts.py script  PROJECT [--redo 3,5]        PROJECT/build/voice.json -> one voice per character, timings, mouth tracks
    tts.py hear    PROFILE [-o DIR]            the characters of a profile introduce themselves
    tts.py design  PROFILE [--who partner] --from "Hải Đăng" --pitch 1.4 [--fx robot]   make a cartoon voice, kept in the profile
    tts.py design  PROFILE [--who partner] --ref CLIP.wav --text "WORDS IN IT" [--fx robot]   or use a recording as that character's voice
    tts.py calibrate PROFILE                   once per profile (and after a new clip): which clip Qwen clones + one pitch factor per character
    tts.py refcheck PROFILE                    do the words in each voice clip match its ref_text (whisper)?
    tts.py clone   NAME REF.wav [--text "…"]   your own voice from a clean 3-8 s clip (only a voice you have permission to use)
    tts.py tune    [--fast]                    measure again; --fast = int8, quicker and slightly less clear (without it: back to full quality)
    tts.py uninstall                           remove everything it installed

voice.json: {"start": 0.5, "gap": 0.35, "tail": 1.5, "pace": 1.0, "split": true, "lines": [{"who": "lead", "text": "Chào, mình là Tegu!"}, {"who": "partner", "text": "Nozzle đây.", "gap": 0.2}]}
  "read": spoken form when it differs from the caption ("1,75 mm" -> "một phẩy bảy lăm mi li mét"); "voice", "speed", "at" override one line.
  "pace" speeds the whole film up or down and keeps every character at its profile speed (a line's own "speed" leaves the profile: avoid).
One character = one voice: the profile's "f0" (Hz) is the character's approved pitch; each line is pulled to it, to the character's
speaking rate and to one speech level, and Qwen keeps the best of --takes per line. The table printed at the end shows what is left.
Voices come from the profile: "tts": {"ref": "voices/lead.wav", "fx": "robot"} (a clip in the profile) or {"voice": "…", "speed": 1.0, "read": {"Tegu": "Te Gu"}}, for the lead and inside "partner".
One mascot = one voice: another profile with the same character says "tts": {"same_as": "zorva3d"} or "zorva3d/partner"; a mascot without
a voice in its profile speaks with mascot.json "voice". New lines that drift from the character are retaken once by themselves (--no-fix).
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
import statistics
import subprocess
import sys

import studio

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("VIDEO_STUDIO_TTS") or os.path.expanduser("~/.local/share/video-studio/tts")
PY = os.path.join(ROOT, "venv", "Scripts" if os.name == "nt" else "bin", "python")
try:
    import voice_metrics as vm
except ModuleNotFoundError as e:
    # This python has no numpy: run again with the voice venv's python, or, before the first install, a temporary one from uv.
    if e.name != "numpy" or os.environ.get("VS_TTS_RERUN"):
        raise
    os.environ["VS_TTS_RERUN"] = "1"
    ready = os.path.exists(PY) and subprocess.run([PY, "-c", "import numpy"], capture_output=True).returncode == 0
    uv = shutil.which("uv")
    if not ready and not uv:
        sys.exit("needs numpy, or uv to fetch it: brew install uv")
    cmd = [PY] if ready else [uv, "run", "--no-project", "--python", "3.12", "--with", "numpy==2.5.5", "python"]
    sys.exit(subprocess.run([*cmd, os.path.abspath(__file__), *sys.argv[1:]]).returncode)
import numpy as np  # noqa: E402  (after the re-run above)

CONF = os.path.join(ROOT, "config.json")
CLONES = os.path.join(ROOT, "voices")
HOME_OUT = os.path.join(studio.HOME, "voices")
# gradio, librosa and torch are left out on purpose: only the web demo and other backends use them
PACKAGES = ["sea-g2p==0.11.0", "onnxruntime==1.32.0", "numpy==2.5.5", "soundfile==0.14.0", "soxr==1.2.0", "kaldi-native-fbank==1.23.3",
            "tokenizers==0.23.3", "huggingface-hub==2.7.0", "PyYAML==6.0.4"]
ENGINE = "vieneu==3.8.7"
QWEN = os.path.join(ROOT, "qwen")
QPY = os.path.join(QWEN, "venv", "bin", "python")
QMODEL = ("beyoru/Qwen3-TTS-12Hz-1.7B-Vi", "9d3d3afb8580ab0f26a8f8c6c3b71593bbb3ff78")  # Apache-2.0
QPACKAGES = ["mlx-audio==0.6.10", "mlx==0.32.5", "soundfile==0.14.0", "numpy==2.5.5", "transformers==5.27.1", "huggingface-hub==2.7.0"]
FALLBACK = {"lead": "Hải Đăng", "partner": "Minh Đức"}
# Keeping one character one voice across lines (see voice_metrics.py and tts_worker_qwen.py):
TAKES = 2          # Qwen speaks every line this many times and keeps the take closest to the character (likeness + pitch)
PULL = 0.0         # lines are no longer pulled to one speaking rate: it squeezed lines with pauses inside by up to 12 %
                   # (words ran together) and took away the change of pace that carries expression (2026-12-19). Only flagged.
FAST = 5.3         # syllables a second: above this a character's lines sound rushed (Tegu at pace 1.07 was 5.5): WARN
WOBBLE = 3.0       # semitones a line may sit away from its character's pitch before it is flagged for --redo
FIX_ST = 2.0       # a newly spoken line further than this from the character's pitch (or sounding less like it) is re-taken once, automatically
FIX_TAKES = 4      # takes for that automatic retake
FLAT = 8.0         # semitones of pitch movement (voice_metrics.liveliness): a line of 6+ syllables below this reads flat and is retaken too
LIVELY = 0.002     # per semitone (up to 16) in the choice between two takes, as in tts_worker_qwen.py
SHORT = 4          # lines under 4 syllables ("Chính xác!", "Đúng rồi!") rise in pitch as prosody, the same voice (measured 2026-12-19:
                   # +4..+6 st with any punctuation, lower case or a lead-in sentence), and a speaker embedding of <1 s is noise:
                   # they are neither retaken nor flagged
MAX_TEMPO = 0.12   # a line's speaking rate may be changed by at most 12 %
LEAD = "Đúng rồi đó."  # spoken before every line of a tuned voice and cut off again: the model's first sounds come out rough (2026-12-27)
PEAK = .8          # a tuned voice is never limited: the first word of a line is the loudest and the limiter bent it
VOICE_LUFS = -17   # the finished voice track; every line first gets the same active speech level
CACHE_V = "v3"
# Pitch is NEVER moved line by line: asetrate moves the timbre with the pitch, so a different shift per line makes each
# line a slightly different person. Each character gets ONE constant factor ("shift", from tts.py calibrate).
CAL_SENTENCES = ["Bản in này bám bàn rất chắc, lớp đầu đều và phẳng.", "Sao máy lại kêu lách tách vậy nhỉ?",
                 "Hãy sấy nhựa ở bốn mươi lăm độ trong bốn giờ.", "Được rồi, mình thử lại ngay!",
                 "Đầu phun là vật tư tiêu hao, cần thay định kỳ."]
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
    files = sorted(os.listdir(CLONES)) if os.path.isdir(CLONES) else []
    mine = [os.path.splitext(f)[0] for f in files if f.endswith((".wav", ".npz"))]
    clones = {**{n: {"npz": tuned(n)["npz"]} if tuned(n) else {"wav": os.path.join(CLONES, n + ".wav"), "denoise": True} for n in mine}, **(refs or {})}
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
                off = r.get("wrong")
                print(f"  {r['i'] + 1}/{len(jobs)}  {r['audio']:.1f} s of voice in {r['took']:.1f} s"
                      + (f", best of {r['takes']} takes" if r.get("takes") else "")
                      + (f"   WARN {off:.0%} of the words differ in the transcript (numbers count as different): listen, or --redo" if off and off > .12 else ""), flush=True)
    err = p.stderr.read() if p.stderr else ""
    if p.wait() or len(done) != len(jobs):
        sys.exit("TTS failed: " + (err.strip()[-900:] or "see the messages above"))
    return done, voices + [[f"{n} — giọng của bạn (clone)", n] for n in mine], load


def tuned(name):
    """A tuned voice (NAME.npz in CLONES: timbre + manner of speaking, VieNeu only) with its settings from NAME.json:
    "takes" per line and "rate", the person's own pace in syllables a second, pauses included. None for any other voice."""
    p = os.path.join(CLONES, str(name) + ".npz")
    return {"takes": 8, "rate": None, "art": None, "lead": LEAD, **(studio.read(p[:-4] + ".json", {}) or {}), "npz": p} if os.path.exists(p) else None


def engine(a=None, plan=None, dir_=None, cast=None):
    """Asked now > the film's voice.json > what the film was spoken with before > the engine the characters' voices
    were calibrated on (a character sounds like itself only there) > the default."""
    e = getattr(a, "engine", None) or (plan or {}).get("engine")
    own = next((v for v in [getattr(a, "voice", None), *(ln.get("voice") for ln in (plan or {}).get("lines", []))] if v and tuned(v)), None)
    if own:
        if e == "qwen":
            sys.exit(f"the voice \"{own}\" is made for VieNeu: leave out --engine / \"engine\", or use vieneu")
        return "vieneu"
    if not e and dir_:
        old = studio.read(os.path.join(dir_, "build", "voice.timing.json"), {})
        e = old and old.get("engine", "vieneu")
    if not e and cast:
        cal = {studio.voice(c).get("calibrated", {}).get("engine", "qwen") for c in cast.values() if studio.voice(c).get("calibrated")}
        e = cal.pop() if len(cal) == 1 else None
    e = e or need().get("use", "vieneu")
    if e == "qwen" and not os.path.exists(os.path.join(QWEN, "model", "ready")):
        sys.exit("Qwen3-TTS is not installed — run: tts.py install --engine qwen   (or pass --engine vieneu)")
    return e


def clone_f0(name):
    """Pitch (Hz) of a cloned voice's own clip: every line is pulled to it, or takes wander 5-7 semitones apart."""
    p = os.path.join(CLONES, str(name) + ".wav")
    return vm.f0(vm.load(p)) if os.path.exists(p) else None


def speak(jobs, conf=None, refs=None, quiet=False, eng="vieneu"):
    """jobs: [{"text","voice","out","seed"?}]; refs: {voice id: {"wav","text"}} for clips that live in a profile."""
    if eng == "vieneu":
        return work(jobs, conf, refs={k: {"wav": r["wav"], "denoise": r.get("denoise", False)} for k, r in (refs or {}).items()}, quiet=quiet)[0]
    # Qwen has no voices of its own: each one is cloned from a clip and the words spoken in it. A built-in voice gets its clip from VieNeu, once.
    clips, make = dict(refs or {}), []
    for v in {j["voice"] for j in jobs} - set(clips):
        mine = os.path.join(CLONES, v + ".wav")
        if os.path.exists(mine):
            txt = mine[:-4] + ".txt"
            clips[v] = {"wav": mine, "text": open(txt, encoding="utf-8").read().strip() if os.path.exists(txt) else None, "f0": clone_f0(v)}
        else:
            clips[v] = {"wav": os.path.join(QWEN, "refs", v + ".wav"), "text": REF_TEXT}
            if not os.path.exists(clips[v]["wav"]):
                make.append({"text": REF_TEXT, "voice": v, "out": clips[v]["wav"]})
    if make:
        os.makedirs(os.path.join(QWEN, "refs"), exist_ok=True)
        work(make, conf, quiet=True)
    p = subprocess.Popen([QPY, os.path.join(HERE, "tts_worker_qwen.py")], env=env(), text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p.stdin.write(json.dumps({"model": os.path.join(QWEN, "model"), "clips": clips, "jobs": list(jobs)}))
    p.stdin.close()
    done = []
    for line in p.stdout:
        if not line.startswith("@"):
            continue
        r = json.loads(line[1:])
        done.append(r)
        if not quiet:
            print(f"  {r['i'] + 1}/{len(jobs)}  {r['audio']:.1f} s of voice in {r['took']:.1f} s, {r.get('takes', 1)} takes, likeness {r.get('sim', 0):.3f}" + ("   WARN ran to its limit: listen, or --redo" if r["capped"] else ""), flush=True)
    err = p.stderr.read()
    if p.wait() or len(done) != len(jobs):
        sys.exit("Qwen3-TTS failed: " + (err.strip()[-900:] or "no message"))
    return done


def install_qwen(a):
    need()
    if sys.platform != "darwin" or platform.machine() != "arm64":
        sys.exit("this build of Qwen3-TTS runs on Apple Silicon only; use VieNeu here")
    uv = shutil.which("uv") or sys.exit("needs uv: brew install uv")
    ready = os.path.join(QWEN, "model", "ready")
    if a.force or not os.path.exists(ready):
        free = shutil.disk_usage(ROOT).free / 1e9
        if free < 8:
            sys.exit(f"needs about 5 GB and some room to work: only {free:.1f} GB free")
        print("1/3 Python environment", flush=True)
        subprocess.run([uv, "venv", "-q", "--clear", "--python", "3.12", os.path.join(QWEN, "venv")], check=True)
        subprocess.run([uv, "pip", "install", "-q", "--python", QPY, *QPACKAGES], check=True)
        print("2/3 model (about 4.5 GB)", flush=True)
        subprocess.run([os.path.join(QWEN, "venv", "bin", "hf"), "download", QMODEL[0], "--revision", QMODEL[1], "--exclude", "samples/*", "--exclude", "adapter/*", "--local-dir", os.path.join(QWEN, "model")], env=env(False), check=True)
        with open(ready, "w") as f:
            f.write("@".join(QMODEL))
    print("3/3 measuring this machine", flush=True)
    out = os.path.join(QWEN, "t.wav")
    done = speak([{"text": t, "voice": "Minh Đức", "out": out} for t in ["Xin chào bạn.", *PROBE]], eng="qwen", quiet=True)[1:]
    os.remove(out)
    studio.write(CONF, {**studio.read(CONF), "use": "qwen", "qwen": {"model": "@".join(QMODEL), "speed": round(sum(d["audio"] for d in done) / sum(d["took"] for d in done), 2)}})
    cmd_doctor(a)


def cmd_use(a):
    conf = need()
    engine(a)
    studio.write(CONF, {**conf, "use": a.engine})
    print(f"ok default engine: {a.engine}")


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
    if a.engine == "qwen":
        return install_qwen(a)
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
    print(f"ok {c['engine']}: {c['precision']}, {c['threads']} threads, {c['speed']}x real time, loads in {c['load']} s, {size:.1f} GB in {ROOT}"
          + (f"; Qwen3-TTS Vi 1.7B: {c['qwen']['speed']}x real time" if c.get("qwen") else "") + f"; default: {c.get('use', 'vieneu')}"
          + ("; rubberband ok" if RUBBERBAND else "; WARN no rubberband (brew install rubberband): falls back to atempo, which bends tones"))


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
    "polish": "highpass=f=80,equalizer=f=500:t=q:w=1:g=-2,equalizer=f=3000:t=q:w=1.2:g=2.5,deesser=i=0.3,acompressor=threshold=-26dB:ratio=3:attack=3:release=20:makeup=3",  # narrator: clear on a phone (references/sound.md); opt-in
    "robot": "highpass=f=140,aecho=0.85:0.75:9|17:0.32|0.2,tremolo=f=46:d=0.28",
    "robot-clear": "highpass=f=190,equalizer=f=320:t=q:w=1:g=-4,equalizer=f=2900:t=q:w=1:g=5,highshelf=f=6000:g=3,aecho=0.9:0.6:7:0.2,tremolo=f=52:d=0.14",  # words first, machine second
    "robot-metal": "highpass=f=160,chorus=0.7:0.8:14|22:0.35|0.25:0.3|0.4:1.6|2,aecho=0.85:0.8:7:0.4,tremolo=f=60:d=0.4",
    "robot-radio": "highpass=f=180,acrusher=bits=9:mix=0.35:mode=log:aa=1,aecho=0.85:0.8:6|13:0.4|0.25,tremolo=f=38:d=0.22",
}


def speaker(who, p, line=None, pace=1.0, eng="qwen"):
    """What one line is spoken with. The character's voice comes from studio.voice(): its own tts, or the one it shares
    with "same_as" / its mascot, so the same mascot sounds the same in every profile and film.
    Speed = the character's speed x the film's pace (a line's own "speed" overrides it, and then it no longer follows the profile).
    "f0" = the character's pitch in Hz as approved; "shift" = the ONE constant factor (tts.py calibrate) every line gets."""
    t, line = studio.voice(p), line or {}
    name = (p or {}).get("name", who)
    out = {"id": line.get("voice") or t.get("voice") or FALLBACK[who], "speed": line.get("speed") or t.get("speed", 1.0) * pace, "pitch": 1.0, "fx": "", "refs": {}, "read": t.get("read"),
           "f0": clone_f0(line["voice"]) if line.get("voice") else t.get("f0"), "owner": None if line.get("voice") else t.get("_owner"), "clip": None}
    out["label"] = out["id"]
    if line.get("voice") or not t:
        return out
    out["fx"] = line["fx"] if "fx" in line else t.get("fx", "")  # "fx": "" on a line = this film without the robot effect
    if out["fx"] not in ("",) and out["fx"] not in FX:
        sys.exit(f"no voice effect '{out['fx']}' — have: {', '.join(FX)}")
    cal = t.get("calibrated") or {}
    if cal.get("files") and cal["files"] != studio.voice_files(t):
        sys.exit(f"{name}: the voice clip of {t['_owner']} changed after it was calibrated — run: tts.py calibrate {t['_owner'].split('/')[0]}")
    if eng != "qwen" and t.get("voice") and t.get("f0"):
        # VieNeu (drafts): its built-in voice is stable by itself; one factor brings it to the character's pitch
        base = os.path.join(t["_dir"], t["base"]) if t.get("base") else None
        hz = vm.f0(vm.load(base)) if base and os.path.exists(base) else None
        out.update(id=t["voice"], pitch=round(t["f0"] / hz, 4) if hz else t.get("pitch", 1.0), clip=t["voice"])
        out["label"] = f"{name} ({t['voice']} x{out['pitch']:.2f}, VieNeu draft)"
        return out
    # "clone": "base" = clone the natural source voice instead of the designed clip (tts.py calibrate decides)
    out["pitch"] = t.get("shift", t.get("pitch", 1.0)) if eng == "qwen" else t.get("pitch", 1.0)
    src = t.get("base") if t.get("clone") == "base" and t.get("base") else t.get("ref")
    if src:
        wav = os.path.join(t["_dir"], src)
        if not os.path.exists(wav):
            sys.exit(f"{name}: no voice clip {wav}")
        out["id"] = out["clip"] = "ref-" + studio.file_id(wav)
        out["label"] = f"{name} ({t['_owner']}: {src})"
        out["refs"] = {out["id"]: {"wav": wav, "denoise": False, "text": t.get("ref_text"),
                                   **({"f0": t["f0"] / (out["pitch"] or 1)} if t.get("f0") else {})}}
    return out


RUBBERBAND = shutil.which("rubberband")


def finish(src, dst, speed, fx="", pitch=1.0, gain=None, pad=0.0):
    """Pitch (asetrate: the timbre moves with it, the character's ONE factor) then speed, 48 kHz mono, silence at both ends trimmed.
    The time-stretch is Rubber Band R3 when installed: ffmpeg atempo after asetrate bent Vietnamese tones (whisper heard
    "Hở"->"Hờ", "nhựa"->"nhợ", "Rẻ"->"Dẻ" on zorva-top-z, 2026-12-19; Rubber Band: word errors 10.2 % -> 8.8 %). brew install rubberband.
    pad = seconds of silence in front during the time-stretch, removed after it, so that it does not start on the first word.
    gain (dB) = a fixed gain chosen from the line's active speech level; without it, loudnorm (fine for one clip, uneven on 1 s lines)."""
    trim = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03"
    level = f"volume={gain:.2f}dB,alimiter=limit=0.89:level=false" if gain is not None else "loudnorm=I=-17:TP=-2:LRA=7"
    tempo = speed / pitch
    run = lambda args: subprocess.run(args, capture_output=True, text=True)
    if RUBBERBAND and abs(tempo - 1) > .002:
        a, b = dst + ".p.wav", dst + ".t.wav"
        r = run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", f"{trim},areverse,{trim},areverse,asetrate={round(48000 * pitch)},aresample=48000{f',adelay={round(pad * 1000)}' if pad else ''}", "-ac", "1", "-c:a", "pcm_f32le", a])
        r = r if r.returncode else run([RUBBERBAND, "-3", "-q", "-T", f"{tempo:.5f}", a, b])
        r = r if r.returncode else run(["ffmpeg", "-v", "error", "-y", "-i", b, "-af", f"{f'atrim=start={pad / tempo:.4f},asetpts=PTS-STARTPTS,' if pad else ''}{FX[fx] + ',' if fx else ''}{level},aresample=48000", "-ac", "1", "-c:a", "pcm_s16le", dst])
        for x in (a, b):
            if os.path.exists(x):
                os.remove(x)
    else:
        flt = f"{trim},areverse,{trim},areverse,asetrate={round(48000 * pitch)},aresample=48000,atempo={tempo:.4f},{FX[fx] + ',' if fx else ''}{level},aresample=48000"
        r = run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", flt, "-ac", "1", "-c:a", "pcm_s16le", dst])
    if r.returncode:
        sys.exit("finish: " + (r.stderr or r.stdout)[-400:])


def _pcm(p):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32).copy()


def _save(p, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", "48000", "-ac", "1", "-i", "-", "-c:a", "pcm_s16le", p], input=x.astype(np.float32).tobytes(), check=True)


def _db(x, n=480):
    k = len(x) // n
    return 20 * np.log10(np.sqrt((x[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-7)


SEAM_IN, SEAM_OUT = .02, .06  # seconds: fades at the ends of a tuned line, filled with room tone


def tidy(p):
    """A tuned voice carries the room of its recording (about -38 dB), so the ends of a line are never silent. Removes the stray
    sound the model sometimes starts after the last word (a burst of < 0.25 s that touches the end, after a pause) and a long tail."""
    x = _pcm(p)
    db = _db(x)
    loud = db > np.percentile(db, 10) + 8
    end = len(db)
    on = np.flatnonzero(loud)
    if len(on) and end - on[-1] <= 5:
        i = on[-1]
        while i > 0 and loud[max(0, i - 3):i].any():
            i -= 1
        before = on[on < i]
        if end - i < 25 and len(before) and i - before[-1] >= 10:
            end = i - 2
            on = before
    if len(on):
        end = min(end, on[-1] + 26)
    _save(p, x[:end * 480])


def steady(p, goal=-3.0, most=5.0):
    """Keeps the breath to the end of a line: a tuned voice fades by up to 9 dB in the second half of a paragraph. A slow gain
    (about 0.8 s) lifts the weak stretches only, never above the line's own peak."""
    x = _pcm(p)
    db = _db(x)
    top = np.percentile(db, 95)
    at = np.flatnonzero(db > top - 18)
    if len(at) < 20:
        return
    lvl = np.array([np.percentile(db[at[np.abs(at - i) <= 40]], 75) - top for i in at])
    g = np.interp(np.arange(len(db)), at, np.clip(goal - lvl, 0, most))
    k = np.hanning(43)
    g = np.convolve(np.pad(g, 21, mode="edge"), k / k.sum(), "valid")
    y = x * 10 ** (np.interp(np.arange(len(x)), np.arange(len(g)) * 480 + 240, g) / 20)
    _save(p, y * min(1, np.abs(x).max() / (np.abs(y).max() + 1e-9)))


def room_tone(whole, lines):
    """Fills the gaps between tuned lines with the room's own noise, cross-faded with the ends of the lines. Without it the noise
    stops dead at every join and the ear hears a hitch (2026-12-27)."""
    sr, x, parts, seg = 48000, _pcm(whole), [], []
    for ln in lines:
        v = _pcm(ln["file"])
        db = _db(v)
        q = db < np.percentile(db, 10) + 4
        ends = [db[-40:][q[-40:]], db[:15][q[:15]]]
        mid = float(np.median(db[q]))
        ln["_room"] = [float(np.median(e)) if len(e) else mid for e in ends]
        i = 0
        while i < len(q):
            j = i
            while j < len(q) and q[j]:
                j += 1
            if j - i >= 14:
                s = v[(i + 1) * 480:(j - 1) * 480]
                parts.append(s / (np.sqrt((s * s).mean()) + 1e-9))
            i = max(j, i + 1)
    if not parts:
        return
    rng, f = np.random.default_rng(7), int(.04 * sr)
    up = np.sin(np.linspace(0, np.pi / 2, f))
    tone, last = np.zeros(0, np.float32), -1
    while len(tone) < len(x):
        k = int(rng.integers(len(parts)))
        if k == last and len(parts) > 1:
            continue
        last, s = k, parts[k].copy()
        if len(tone):
            s[:f] *= up
            tone[-f:] = tone[-f:] * up[::-1] + s[:f]
            s = s[f:]
        tone = np.concatenate([tone, s])
    g = np.zeros(len(x))  # how much of the line is heard at each sample
    marks = []
    for ln in lines:
        a = round(ln["at"] * sr)
        b = min(len(x), a + round(length(ln["file"]) * sr))
        e = np.ones(b - a)
        n, m = int(SEAM_IN * sr), int(SEAM_OUT * sr)
        e[:n] = np.sin(np.linspace(0, np.pi / 2, n))
        e[-m:] = np.cos(np.linspace(0, np.pi / 2, m))
        g[a:b] = np.maximum(g[a:b], e)
        marks += [(a, ln["_room"][1]), (b, ln["_room"][0])]
    marks.sort()
    lvl = 10 ** (np.interp(np.arange(len(x)), [m[0] for m in marks], [m[1] for m in marks]) / 20)
    edge = np.ones(len(x))
    a, b = marks[0][0], marks[-1][0]
    edge[:a] = np.linspace(0, 1, a) if a else 1
    out = min(len(x) - b, int(.8 * sr))
    edge[b:b + out], edge[b + out:] = np.linspace(1, 0, out), 0
    _save(whole, x * g + tone[:len(x)] * lvl * edge * np.sqrt(1 - g * g))


def lufs(p):
    """Integrated loudness of a file."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", p, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else VOICE_LUFS


def length(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True, check=True)
    return float(r.stdout)


def own_pace(own, rate, art=None):
    """Speed that brings a tuned voice to the person's own pace. With "art" (syllables a second inside the phrases, pauses left
    out) it is a small correction both ways; "rate" counts the pauses, so a line with more breathing places was squeezed until
    it sounded tongue-tied (2026-12-27)."""
    if own.get("art") and art:
        return max(.88, min(1.06, own["art"] / art))
    return max(1.0, min(1.22, own["rate"] / rate)) if own.get("rate") else 1.0


def cmd_say(a):
    conf = need()
    raw = a.output + ".raw.wav"
    own = tuned(a.voice)
    speak([{"text": respell(a.text), "voice": a.voice, "out": os.path.abspath(raw), **({"takes": own["takes"], "lead": own["lead"], "art": own["art"]} if own else {})}], conf, eng=engine(a))
    speed = a.speed * (own_pace(own, len(re.findall(r"\w+", respell(a.text))) / max(vm.span(vm.load(raw)), .3), vm.articulation(vm.load(raw), len(re.findall(r"\w+", respell(a.text))))) if own else 1)
    finish(raw, a.output, speed, pad=.3 if own else 0)
    if own:
        tidy(a.output)
        steady(a.output)
    os.remove(raw)
    print(f"ok {a.output} ({length(a.output):.2f} s)")


def retake(lines, fresh, conf, refs, eng, split=False):
    """Lines spoken in this run that drift from their character (pitch more than FIX_ST semitones off its f0, or likeness
    clearly below its other lines) are spoken FIX_TAKES more times with another seed; the closer take is kept.
    Lines from earlier runs are never touched: a line the user already approved keeps its take."""
    bad = []
    for ln in lines:
        goal = ln["f0_target"]
        if ln["i"] not in fresh or not goal:
            continue
        off = vm.semitones(ln["hz"] * ln["pitch"], goal) if ln["hz"] else 0.0
        sims = sorted(x["sim"] for x in lines if x["who"] == ln["who"] and x["sim"] and x["syl"] >= SHORT)
        med = sims[len(sims) // 2] if sims else None
        flat = ln["syl"] >= 6 and ln["live"] < FLAT
        if ln["syl"] >= SHORT and (abs(off) > FIX_ST or flat or (ln["sim"] and med and ln["sim"] < med - .02)):
            bad.append((ln, off))
    if not bad:
        return
    print(f"  retaking {len(bad)} line(s) that drift from their character or read flat: {', '.join(str(ln['i']) for ln, _ in bad)} ({FIX_TAKES} takes each)")
    jobs = [{"text": ln["spoken"], "voice": ln["vid"], "out": ln["raw"][:-8] + ".alt.raw.wav", "takes": FIX_TAKES, "line": ln["i"], "split": split,
             "seed": int(hashlib.sha1((ln["raw"] + "fix").encode()).hexdigest()[:5], 16)} for ln, _ in bad]
    for (ln, off), j, r in zip(bad, jobs, speak(jobs, conf, refs, eng=eng, quiet=True)):
        x = vm.load(j["out"])
        hz = vm.f0(x)
        off2 = vm.semitones(hz * ln["pitch"], ln["f0_target"]) if hz else 12.0
        live2 = vm.liveliness(x)
        old = (ln["sim"] or 0) - .02 * abs(off) + LIVELY * min(ln["live"], 16)
        new = (r.get("sim") or 0) - .02 * abs(off2) + LIVELY * min(live2, 16)
        what = f"{off:+.1f} -> {off2:+.1f} st, movement {ln['live']:.1f} -> {live2:.1f} st, likeness {ln['sim'] or 0:.3f} -> {r.get('sim', 0):.3f}"
        if new > old:
            os.replace(j["out"], ln["raw"])
            studio.write(ln["meta"], {"sim": r.get("sim"), "takes": r.get("takes"), "retake": True})
            ln.update(hz=hz, lvl=vm.level(x), sim=r.get("sim"), live=live2, rate=ln["syl"] / max(vm.span(x), .3) * ln["speed"])
            print(f"    line {ln['i']}: {what}: kept the retake")
        else:
            os.remove(j["out"])
            print(f"    line {ln['i']}: {what}: kept the first")


def cmd_script(a):
    conf = need()
    plan = studio.read(os.path.join(a.dir, "build", "voice.json"))
    got = studio.resolve(argparse.Namespace(profile=None, mascot=None, style=None, user=a.user, dir=a.dir))
    prof = studio.character(got)
    mid = got.get("mascot", {}).get("id")
    if not prof and mid and mid != "none":  # no profile, but a mascot on screen: it speaks with the mascot's voice
        prof = {"mascot": mid, "name": studio.plugins("mascot")[mid]["name"], "dir": studio.plugins("mascot")[mid]["dir"]}
    cast = {"lead": prof and {**prof, "role": "lead"}, "partner": studio.partner(prof) if prof else {}}
    eng = engine(a, plan, a.dir, cast)
    for who, c in cast.items():
        if all(tuned(ln.get("voice")) for ln in plan["lines"] if ln.get("who", "lead") == who):
            continue  # this character does not speak in the film, or only with a tuned voice
        cal = studio.voice(c).get("calibrated") if c else None
        if cal and cal.get("engine", "qwen") != eng:
            print(f"  WARN {who}: its voice is calibrated on {cal.get('engine', 'qwen')}; {eng} gives a draft (same pitch, not the same timbre). Final voice: --engine {cal.get('engine', 'qwen')}")
    for who, c in cast.items():
        if c and not studio.voice(c):
            print(f"  WARN {who} ({c.get('name')}): no voice in its profile or mascot; it speaks with the built-in {FALLBACK[who]} and will sound different elsewhere")
    vo, plug, audio = (os.path.join(a.dir, *p) for p in (("build", "vo"), ("film", "assets", "plugins"), ("film", "assets", "audio")))
    for d in (vo, plug, audio):
        os.makedirs(d, exist_ok=True)
    redo = {int(x) for x in a.redo.split(",")} if a.redo else set()
    pace = float(plan.get("pace", 1.0))
    # one sentence at a time (tts_worker_qwen.py). A film voiced before this existed keeps its approved takes unless voice.json says "split": true
    old = studio.read(os.path.join(a.dir, "build", "voice.timing.json"), {})
    split = bool(plan.get("split", old.get("split", not old))) and eng == "qwen"
    takes = int(a.takes or plan.get("takes", TAKES))
    lines, jobs, refs = [], [], {}
    for i, ln in enumerate(plan["lines"], 1):
        who = ln.get("who", "lead")
        if who not in cast:
            sys.exit(f'line {i}: "who" is lead or partner, not "{who}"')
        if ln.get("speed"):
            print(f"  WARN line {i}: its own speed {ln['speed']} replaces the character's profile speed; use \"pace\" in voice.json for the whole film")
        own = tuned(ln["voice"]) if ln.get("voice") else None
        if ln.get("voice") and not own:
            print(f"  WARN line {i}: its own voice \"{ln['voice']}\" replaces the character's voice: this line will not sound like {who}")
        sp = speaker(who, cast[who], ln, pace, eng)
        refs.update(sp["refs"])
        text = ln.get("read") or respell(ln["text"], sp["read"])
        lead = plan.get("lead", own["lead"]) if own else ""
        key = hashlib.sha1(json.dumps([text, sp["id"], *(QMODEL if eng == "qwen" else (conf["engine"], conf["precision"])), CACHE_V, *(["split"] if split else []), *([studio.file_id(own["npz"])] if own else []), *(["lead", lead] if lead else [])]).encode()).hexdigest()[:12]
        raw = os.path.abspath(os.path.join(vo, key + ".raw.wav"))
        meta = raw[:-8] + ".json"
        if i in redo or not os.path.exists(raw):
            jobs.append({"text": text, "voice": sp["id"], "out": raw, "takes": int(a.takes or plan.get("takes", own["takes"])) if own else takes, "line": i, "split": split, **({"lead": lead} if lead else {}), **({"art": own["art"]} if own else {}),
                         **({"seed": int.from_bytes(os.urandom(3), "big")} if i in redo else {})})
        lines.append({"i": i, "who": who, "text": ln["text"], "spoken": text, "voice": sp["label"], "vid": sp["id"], "sp": sp, "speed": sp["speed"], "fx": sp["fx"], "pitch": sp["pitch"],
                      "f0_target": sp["f0"], "raw": raw, "meta": meta, "own": own, "gap": ln.get("gap", plan.get("gap", .35)), "at": ln.get("at")})
    print(f"{len(lines)} lines, {len(jobs)} to speak ({eng}{f', {takes} takes each' if eng == 'qwen' else ''}{', sentence by sentence' if split else ''}), pace {pace}")
    if jobs:
        for j, r in zip(jobs, speak(jobs, conf, refs, eng=eng)):
            studio.write(j["out"][:-8] + ".json", {"sim": r.get("sim"), "takes": r.get("takes")})
    # measure every line as the model made it
    for ln in lines:
        x = vm.load(ln["raw"])
        ln["hz"], ln["lvl"] = vm.f0(x), vm.level(x)
        ln["syl"] = len(re.findall(r"\w+", ln["spoken"]))
        ln["rate"] = ln["syl"] / max(vm.span(x), .3) * ln["speed"]
        if ln["own"]:
            up = own_pace(ln["own"], ln["rate"], vm.articulation(x, ln["syl"]))
            ln["speed"], ln["rate"] = ln["speed"] * up, ln["rate"] * up
        ln["live"] = vm.liveliness(x)
        ln["sim"] = (studio.read(ln["meta"], {}) or {}).get("sim")
    fresh = {j["line"] for j in jobs}
    if eng == "qwen" and fresh and not a.no_fix:
        retake(lines, fresh, conf, refs, eng, split)
    # one constant pitch per character (the profile's shift); only the speaking rate is evened out, which leaves the timbre alone
    for who in cast:
        rows = [ln for ln in lines if ln["who"] == who]
        if not rows:
            continue
        heard = sorted(ln["hz"] * ln["pitch"] for ln in rows if ln["hz"] and ln["syl"] >= SHORT)
        median_hz = float(statistics.median(heard)) if heard else None
        goal_hz = rows[0]["f0_target"]
        if goal_hz and median_hz and len(heard) >= 3 and abs(vm.semitones(goal_hz, median_hz)) > 1.5:
            print(f"  WARN {who}: lines sit {vm.semitones(median_hz, goal_hz):+.1f} semitones from the profile's {goal_hz:.0f} Hz: run tts.py calibrate on the profile")
        long_rates = sorted(ln["rate"] for ln in rows if ln["syl"] >= 6)
        goal_rate = long_rates[len(long_rates) // 2] if long_rates else None
        for ln in rows:
            ln["hz_out"] = ln["hz"] * ln["pitch"] if ln["hz"] else None
            ref_hz = goal_hz or median_hz  # the character's pitch, the same for every film; the film's median only without one
            ln["wobble"] = vm.semitones(ln["hz_out"], ref_hz) if ln["hz_out"] and ref_hz else 0.0
            ln["pitch_out"], ln["shift"] = ln["pitch"], 0.0
            ln["rate_off"] = goal_rate / ln["rate"] if goal_rate and ln["syl"] >= 6 else 1.0
            ln["tempo"] = max(1 - MAX_TEMPO, min(1 + MAX_TEMPO, ln["rate_off"] ** PULL)) if PULL and goal_rate and ln["syl"] >= 6 else 1.0
        if goal_rate and goal_rate > FAST:
            print(f"  WARN {who}: {goal_rate:.1f} syllables/s, words run together above {FAST}: lower \"pace\" in voice.json (now {pace}) or shorten the text")
    levels = [ln["lvl"] for ln in lines if ln["lvl"] is not None]
    goal_lvl = sorted(levels)[len(levels) // 2] if levels else -20
    room = [20 * np.log10(PEAK / (np.abs(_pcm(ln["raw"])).max() + 1e-9)) + ln["lvl"] for ln in lines if ln["own"] and ln["lvl"] is not None]
    goal_lvl = float(min([goal_lvl, *room]))  # the loudest line of a tuned voice still fits under PEAK
    t = plan.get("start", .5)
    for i, ln in enumerate(lines, 1):
        ln["file"] = os.path.join(vo, f"{i:02d}-{ln['who']}.wav")
        gain = max(-10, min(10, goal_lvl - ln["lvl"])) if ln["lvl"] is not None else 0
        finish(ln["raw"], ln["file"], ln["speed"] * ln["tempo"], ln["fx"], ln["pitch_out"], gain=gain, pad=.3 if ln["own"] else 0)
        if ln["own"]:
            tidy(ln["file"])
            steady(ln["file"])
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
    whole = os.path.join(audio, "voice.wav")
    g = VOICE_LUFS - lufs(whole)
    if any(ln["own"] for ln in lines):  # stay under PEAK rather than limit; finish.py sets the loudness of the film
        g = min(g, 20 * float(np.log10(PEAK / (np.abs(_pcm(whole)).max() + 1e-9))))
    for ln in lines:  # one gain for every line: the balance between lines and characters stays as set above
        tmp = ln["file"] + ".tmp.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", ln["file"], "-af", f"volume={g:.2f}dB,alimiter=limit=0.89:level=false", "-c:a", "pcm_s16le", tmp], check=True)
        os.replace(tmp, ln["file"])
    lay(lines, whole)
    if all(ln["own"] for ln in lines):
        room_tone(whole, lines)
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
    rnd = lambda v, n=1: None if v is None else round(v, n)
    tj = os.path.join(a.dir, "build", "voice.timing.json")
    voices = {}
    for ln in lines:
        sp = ln["sp"]
        if ln["who"] not in voices and sp["owner"]:
            voices[ln["who"]] = {"owner": sp["owner"], "clip": sp["clip"], "shift": sp["pitch"], "fx": sp["fx"], "engine": eng}
    for who, v in (studio.read(tj, {}).get("voices") or {}).items():
        if who in voices and v != voices[who]:
            print(f"  NOTE {who}: voice settings changed since the last run ({', '.join(k for k in v if v[k] != voices[who].get(k))}): all its lines now use the new ones")
    studio.write(tj, {"duration": total, "engine": eng, "pace": pace, "split": split, "voices": voices, "lines": [
        {**{k: ln[k] for k in ("who", "text", "voice", "at", "dur")}, "hz": rnd(ln["hz_out"]), "off_st": rnd(ln["wobble"], 2), "tempo": rnd(ln["tempo"], 3),
         "rate": rnd(ln["rate"] * ln["tempo"], 2), "likeness": rnd(ln["sim"], 3)} for ln in lines]})
    print("   #     at   dur  who     pitch Hz (st off character)  syl/s  likeness  moves  text")
    for i, ln in enumerate(lines, 1):
        flag = []
        if abs(ln.get("wobble", 0)) > WOBBLE and ln["syl"] >= SHORT:
            flag.append(f"pitch {ln['wobble']:+.1f} st off the character")
        if ln["syl"] >= 6 and ln["live"] < FLAT and not ln["own"]:
            flag.append(f"reads flat ({ln['live']:.1f} st)")
        if abs(ln.get("rate_off", 1) - 1) > 0.25:
            flag.append("speaking rate far off its character")
        others = [x["sim"] for x in lines if x["who"] == ln["who"] and x["sim"] and x["syl"] >= SHORT]
        if ln["syl"] >= SHORT and ln["sim"] and others and ln["sim"] < sorted(others)[len(others) // 2] - .02:
            flag.append("sounds less like the character")
        hz = f"{ln['hz_out']:.0f} ({ln['wobble']:+.1f})" if ln["hz_out"] else "-"
        print(f"  {i:>2} {ln['at']:>6.2f} {ln['dur']:>5.2f} {ln['who']:<8}{hz:>13}  {ln['rate'] * ln['tempo']:>8.1f}  {(ln['sim'] or 0):>8.3f}  {ln['live']:>5.1f}  {ln['text'][:44]}"
              + (f"   WARN {', '.join(flag)}: --redo {i}" if flag else ""))
    for who in cast:
        hz = [ln["hz_out"] for ln in lines if ln["who"] == who and ln["hz_out"] and ln["syl"] >= SHORT]
        if len(hz) > 1:
            sts = [vm.semitones(h, hz[0]) for h in hz]
            print(f"  {who}: pitch spread {max(sts) - min(sts):.1f} semitones across {len(hz)} lines" + (f", target {cast[who].get('tts', {}).get('f0')} Hz" if cast[who] and cast[who].get('tts', {}).get('f0') else ""))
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
    eng = engine(a, cast=cast)
    for who, c in cast.items():
        if not c:
            continue
        sp = speaker(who, c, eng=eng)
        refs.update(sp["refs"])
        text = a.text or c.get("tts", {}).get("sample") or f"{c.get('phrases', {}).get('hello', 'Chào, mình là {name}!').replace('{name}', c['name'])} Rất vui được gặp bạn."
        rows.append({"sp": sp, "text": text, "raw": os.path.join(out, f".{who}.wav"), "file": os.path.join(out, f"{c['name']}.wav")})
    speak([{"text": respell(r["text"], r["sp"]["read"]), "voice": r["sp"]["id"], "out": r["raw"], "takes": TAKES, "split": True} for r in rows], refs=refs, quiet=True, eng=eng)
    for r in rows:
        finish(r["raw"], r["file"], r["sp"]["speed"], r["sp"]["fx"], r["sp"]["pitch"])  # the same constant as in films
        os.remove(r["raw"])
        got = vm.f0(vm.load(r["file"]))
        print(f"  {r['sp']['label']}: {r['text']}\n    {r['file']}  ({got:.0f} Hz" + ("" if r["sp"]["f0"] else "; once approved, put this as \"f0\" in the character's tts") + ")" if got else f"  {r['sp']['label']}: {r['text']}\n    {r['file']}")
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
    # a new clip = a new voice: drop the link and the old calibration (they belonged to the previous clip)
    part["tts"] = {k: v for k, v in part.get("tts", {}).items() if k not in ("same_as", "fx", "ref_text", "clone", "base", "shift", "f0", "calibrated")}
    part["tts"]["ref"] = rel
    if a.source:
        part["tts"]["voice"], part["tts"]["pitch"] = a.source, 1.0
    mv = studio.plugins("mascot").get(cast[a.who]["mascot"], {}).get("voice")
    if mv and mv != f"{a.profile}/{a.who}":
        part["tts"]["own"] = True
        print(f"NOTE mascot {cast[a.who]['mascot']} already speaks with {mv}: this profile now has its own voice for it (\"own\": true), a different character on the same rig")
    if a.text or a.source:
        part["tts"]["ref_text"] = a.text or REF_TEXT
    else:
        print("WARN no --text (the words in the clip): Qwen3-TTS then copies the voice less closely")
    if a.fx:
        part["tts"]["fx"] = a.fx
    studio.write(mp, doc)
    print(f"ok {dst} ({length(dst):.1f} s). Next: tts.py calibrate {a.profile} (Qwen), then listen: tts.py hear {a.profile}")


def cmd_calibrate(a):
    """Measure, per character, which clip Qwen should clone and the ONE pitch factor that makes it sound like the profile's
    clip as heard, then write it into the profile ("clone", "base", "shift", "f0", "calibrated")."""
    conf = need()
    if engine(a) != "qwen":
        sys.exit("calibrate is for Qwen3-TTS (VieNeu speaks its built-in voices as they are)")
    p, cast = profile(a.profile)
    mp = os.path.join(p["dir"], "profile.json")
    doc = studio.read(mp)
    chars, base_jobs = {}, []
    for who, c in cast.items():
        t = (c or {}).get("tts", {})
        if c and studio.voice(c) and studio.voice(c)["_owner"] != f"{a.profile}/{who}":
            print(f"  {who}: speaks with the voice of {studio.voice(c)['_owner']} (same_as): calibrate that profile")
            continue
        if not c or not t.get("ref"):
            continue
        ref = os.path.join(p["dir"], t["ref"])
        text = t.get("ref_text") or REF_TEXT
        sources = {"ref": {"wav": ref, "text": text}}
        if t.get("voice"):  # the natural voice the clip was designed from, speaking the same words
            rel = os.path.join("voices", f"{who}-base.wav")
            base = os.path.join(p["dir"], rel)
            if not os.path.exists(base):
                base_jobs.append({"text": text, "voice": t["voice"], "out": base + ".raw.wav", "_dst": base})
            sources["base"] = {"wav": base, "text": text, "rel": rel}
        design = t.get("pitch", 1.0)
        heard = os.path.join(p["dir"], "voices", f".{who}-heard.wav")
        finish(ref, heard, 1.0, t.get("fx", ""), design)
        goal = vm.f0(vm.load(ref))
        if not goal:
            sys.exit(f"{who}: no pitch found in {ref}")
        chars[who] = {"goal_hz": round(goal * design, 1), "fx": FX.get(t.get("fx", ""), ""), "heard": heard, "sources": sources}
    if base_jobs:
        work([{k: v for k, v in j.items() if k != "_dst"} for j in base_jobs], conf, quiet=True)
        for j in base_jobs:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", j["out"], "-ac", "1", "-ar", "48000", j["_dst"]], check=True)
            os.remove(j["out"])
    if not chars:
        sys.exit(f"{a.profile}: no character with its own voice clip to calibrate")
    for who, c in chars.items():
        warn = refcheck(c["sources"]["ref"]["wav"], c["sources"]["ref"]["text"])
        if warn:
            print(f"  WARN {who}: {warn}")
    print(f"calibrating {', '.join(chars)} on {len(CAL_SENTENCES)} sentences x {a.takes} takes x {sum(len(c['sources']) for c in chars.values())} sources (a few minutes)")
    p_ = subprocess.Popen([QPY, os.path.join(HERE, "tts_calibrate_qwen.py")], env=env(), text=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    p_.stdin.write(json.dumps({"model": os.path.join(QWEN, "model"), "sentences": CAL_SENTENCES, "takes": a.takes,
                               "chars": {w: {**c, "sources": {n: {"wav": s["wav"], "text": s["text"]} for n, s in c["sources"].items()}} for w, c in chars.items()}}))
    p_.stdin.close()
    results = [json.loads(line[1:]) for line in p_.stdout if line.startswith("@")]
    err = p_.stderr.read()
    if p_.wait() or len(results) != len(chars):
        sys.exit("calibration failed: " + err.strip()[-900:])
    for r in results:
        who, best = r["who"], r["best"]
        part = doc if who == "lead" else doc["partner"]
        t = part["tts"]
        print(f"  {who} (clip heard at {r['goal_hz']:.0f} Hz):")
        for n, m in r["sources"].items():
            print(f"    clone {n:<4}  model speaks {m['raw_hz']:.0f} Hz -> x{m['shift']:.3f}   likeness to the clip {m['likeness']:.3f} (worst {m['likeness_min']:.3f})"
                  f"   line to line {m['between']:.3f} (worst {m['between_min']:.3f})" + ("   <- chosen" if n == best else ""))
        t["clone"], t["shift"], t["f0"] = best, r["sources"][best]["shift"], r["goal_hz"]
        if "base" in chars[who]["sources"]:
            t["base"] = chars[who]["sources"]["base"]["rel"]  # kept even when not cloned: VieNeu drafts measure their pitch on it
        t["calibrated"] = {"date": __import__("datetime").date.today().isoformat(), "engine": "qwen", "model": QMODEL[0],
                           "files": studio.voice_files({**t, "_dir": p["dir"]}), **{n: m for n, m in r["sources"].items()}}
        os.remove(chars[who]["heard"])
    studio.write(mp, doc)
    print(f"ok {mp}: every film now clones the chosen clip and moves all lines of a character by its one factor. Listen: tts.py hear {a.profile}")

def refcheck(wav, text):
    """Qwen copies a voice from its clip AND the words said in it (ref_text): when they differ, every line drifts.
    Transcribes the clip with the local whisper-cli; returns a warning, or "" when they match or whisper is missing."""
    try:
        import script_check as sc
    except ImportError:
        return ""
    model = sc.whisper_model("medium") or sc.whisper_model("small")
    if not sc.whisper_bin() or not model or not text:
        return "" if text else "no ref_text: Qwen copies the voice less closely"
    heard = " ".join(t for _, t in sc.transcribe(wav, model))
    norm = lambda x: re.findall(r"[\wÀ-ỹ]+", sc.norm(x))
    a_, b_ = norm(text), norm(heard)
    import difflib
    diff = [(" ".join(a_[i1:i2]), " ".join(b_[j1:j2])) for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a_, b_).get_opcodes() if op != "equal"]
    if not diff:
        return ""
    words = "; ".join(f"ref_text \"{x}\" / heard \"{y}\"" for x, y in diff)
    if len(diff) == 1 and len(diff[0][0].split()) <= 1:  # whisper misses a tone now and then: one word is a question for the ear
        return f"one word differs ({words}): whisper may have misheard; listen, and if the clip really says it, fix ref_text and calibrate"
    return f"ref_text and the clip differ ({words}). Fix ref_text to what is said, then calibrate"


def cmd_refcheck(a):
    p, cast = profile(a.profile)
    for who, c in cast.items():
        t = studio.voice(c)
        if not t or not t.get("ref"):
            continue
        for k in ("ref", "base"):
            if t.get(k):
                w = refcheck(os.path.join(t["_dir"], t[k]), t.get("ref_text"))
                print(f"  {who} {t['_owner']} {t[k]}: " + (w or "ok, ref_text matches"))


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
    if a.text:
        with open(dst[:-4] + ".txt", "w", encoding="utf-8") as f:
            f.write(a.text)
    print(f"ok {a.name}: use it with --voice \"{a.name}\" or in a profile's tts.voice")


def cmd_uninstall(a):
    if not os.path.exists(os.path.join(ROOT, "venv")):
        sys.exit("nothing installed")
    kept = os.path.isdir(CLONES) and os.listdir(CLONES)
    for p in ("venv", "models", "tune", "qwen"):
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
    both = {"choices": ["qwen", "vieneu"]}
    p.add_argument("--engine", **both, default="vieneu")
    sp.add_parser("use").add_argument("engine", **both)
    sp.add_parser("doctor")
    sp.add_parser("tune").add_argument("--fast", action="store_true")
    sp.add_parser("uninstall")
    sp.add_parser("voices").add_argument("--samples", metavar="DIR")
    p = sp.add_parser("say")
    p.add_argument("text")
    p.add_argument("-o", "--output", required=True)
    p.add_argument("--voice", default=FALLBACK["lead"])
    p.add_argument("--speed", type=float, default=1.0)
    p.add_argument("--engine", **both)
    p = sp.add_parser("script")
    p.add_argument("dir")
    p.add_argument("--redo", help="line numbers to speak again, e.g. 3,5")
    p.add_argument("--takes", type=int, help=f"Qwen: speak each line N times and keep the one closest to the character (default {TAKES})")
    p.add_argument("--no-fix", action="store_true", help="do not retake drifting lines automatically")
    p.add_argument("--user", default="me")
    p.add_argument("--engine", **both)
    p = sp.add_parser("hear")
    p.add_argument("profile")
    p.add_argument("--text")
    p.add_argument("-o", "--output", metavar="DIR")
    p.add_argument("--engine", **both)
    p = sp.add_parser("design")
    p.add_argument("profile")
    p.add_argument("--who", choices=["lead", "partner"], default="lead")
    p.add_argument("--from", dest="source", metavar="VOICE")
    p.add_argument("--pitch", type=float, default=1.4)
    p.add_argument("--ref", metavar="CLIP")
    p.add_argument("--text", help="what the clip says (with --ref: the words in the recording); the mood of the sentence stays in the voice")
    p.add_argument("--fx")
    p = sp.add_parser("calibrate")
    p.add_argument("profile")
    p.add_argument("--takes", type=int, default=2)
    p.add_argument("--engine", **both)
    sp.add_parser("refcheck").add_argument("profile")
    p = sp.add_parser("clone")
    p.add_argument("name")
    p.add_argument("ref")
    p.add_argument("--text", help="the exact words spoken in REF.wav (Qwen3-TTS copies the voice better with them)")
    a = ap.parse_args()
    {"install": cmd_install, "doctor": cmd_doctor, "voices": cmd_voices, "say": cmd_say, "script": cmd_script, "hear": cmd_hear, "design": cmd_design, "clone": cmd_clone, "calibrate": cmd_calibrate, "refcheck": cmd_refcheck, "use": cmd_use,
     "tune": lambda a: (need(), tune(a.fast)), "uninstall": cmd_uninstall}[a.cmd](a)


if __name__ == "__main__":
    main()