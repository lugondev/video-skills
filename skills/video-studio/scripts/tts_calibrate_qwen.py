"""Runs inside the Qwen3-TTS virtualenv (started by `tts.py calibrate`).

Finds, for each character of a profile, how to make Qwen sound like the character's own clip, the same on every line.
stdin: {"model", "sentences": [...], "takes": 2, "chars": {who: {"goal_hz", "fx", "heard": wav of the clip as heard,
        "sources": {"ref"|"base": {"wav", "text"}}}}}
For every source it speaks the sentences (best of `takes` by likeness to that source), moves ALL of them by ONE constant
factor so their median pitch lands on the clip's pitch, adds the character's effect, then measures likeness to the clip as
heard and likeness between the lines. stdout: one JSON line per character with every source's numbers and the winner.
A constant factor per character keeps the voice identical from line to line; a different shift per line would change the
timbre line by line (the 2026-12-16 mistake).
"""
import itertools
import json
import logging
import os
import subprocess
import sys
import tempfile
import zlib

import mlx.core as mx
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import voice_metrics as vm  # noqa: E402

logging.disable(logging.WARNING)
from mlx_audio.tts.utils import load_model  # noqa: E402

req = json.load(sys.stdin)
tts = load_model(req["model"])
SR = tts.sample_rate
tmp = tempfile.mkdtemp(prefix="vs-cal-")


def l24(p):
    a, sr = sf.read(p, dtype="float32")
    a = a.mean(1) if a.ndim > 1 else a
    return resample_poly(a, SR, sr).astype(np.float32) if sr != SR else a


def emb(a):
    e = np.array(tts.extract_speaker_embedding(mx.array(a.astype(np.float32)), SR)).reshape(-1)
    return e / (np.linalg.norm(e) + 1e-9)


def post(src, dst, k, fx):
    af = f"aresample=48000,asetrate={round(48000 * k)},aresample=48000,atempo={1 / k:.4f}" + ("," + fx if fx else "")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-af", af, "-ac", "1", dst], check=True)
    return dst


for who, c in req["chars"].items():
    target = emb(l24(c["heard"]))
    out = {"who": who, "goal_hz": c["goal_hz"], "sources": {}}
    for name, s in c["sources"].items():
        ref = emb(l24(s["wav"]))
        seed = zlib.crc32((who + name).encode()) % 100000
        raws = []
        for n, text in enumerate(req["sentences"]):
            best = None
            for k in range(req.get("takes", 2)):
                mx.random.seed(seed + n * 7 + k * 101)
                a = np.concatenate([np.array(r.audio) for r in tts.generate(text=text, lang_code="Auto", ref_audio=s["wav"], ref_text=s["text"],
                                                                            temperature=0.7, top_k=40, top_p=0.95, repetition_penalty=1.05, verbose=False)])
                sim = float(emb(a) @ ref)
                if best is None or sim > best[0]:
                    best = (sim, a)
            p = os.path.join(tmp, f"{who}-{name}-{n}.wav")
            sf.write(p, best[1], SR)
            raws.append(p)
            mx.clear_cache()
        hz = [h for h in (vm.f0(vm.load(r)) for r in raws) if h]
        med = float(np.median(hz))
        k = float(2 ** (vm.semitones(c["goal_hz"], med) / 12))
        es = [emb(l24(post(r, r[:-4] + "-heard.wav", k, c["fx"]))) for r in raws]
        like = [float(e @ target) for e in es]
        pair = [float(a @ b) for a, b in itertools.combinations(es, 2)]
        out["sources"][name] = {"raw_hz": round(med, 1), "shift": round(k, 4), "likeness": round(float(np.mean(like)), 4), "likeness_min": round(min(like), 4),
                                "between": round(float(np.mean(pair)), 4), "between_min": round(min(pair), 4), "score": round(float(np.mean(like) + np.mean(pair)), 4)}
    out["best"] = max(out["sources"], key=lambda n: out["sources"][n]["score"])
    print("@" + json.dumps(out, ensure_ascii=False), flush=True)