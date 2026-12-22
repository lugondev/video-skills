"""Runs inside the Qwen3-TTS virtualenv (started by tts.py).

stdin: {"model", "clips": {voice: {"wav", "text", "f0"?}}, "jobs": [{"text", "voice", "out", "seed"?, "takes"?, "split"?}], "temperature"?}
One JSON line per result: {"i", "audio", "took", "capped", "sim", "f0", "takes"}.

Why it works this way: every line is a separate generation, so with free sampling each line came out a slightly
different person (same clip, other timbre and pitch). Here each voice has its own fixed seed, sampling is calmer, and
each line is spoken `takes` times; the take kept is the one closest to the character's clip (speaker embedding from the
model's own encoder) and to the character's target pitch ("f0", Hz, of the raw voice before the profile's pitch shift).
"""
import json
import logging
import re
import os
import sys
import time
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
SR = tts.sample_rate  # 24 kHz
TEMP = req.get("temperature", 0.7)
LIVELY_WEIGHT = 0.002  # per semitone of pitch movement, up to LIVELY_CAP: takes of one line differ by ~0.005 in likeness but by 4-6 st in
LIVELY_CAP = 16        # movement, and the likeness-only choice sometimes kept the flattest (zorva-top-z lines 12, 21; 2026-12-19). Capped: a
                       # glitchy take can show huge movement.
PITCH_WEIGHT = 0.03  # 1 semitone off the target costs as much as 0.03 of speaker similarity (keeps films on the profile pitch)


def embed(audio24):
    e = np.array(tts.extract_speaker_embedding(mx.array(audio24.astype(np.float32)), SR)).reshape(-1)
    return e / (np.linalg.norm(e) + 1e-9)


refs = {}
for v, c in req["clips"].items():
    a, sr = sf.read(c["wav"], dtype="float32")
    a = a.mean(1) if a.ndim > 1 else a
    refs[v] = embed(resample_poly(a, SR, sr) if sr != SR else a)

# Spoken one sentence at a time ("split"): as one long generation Qwen leaves only ~0.2 s between sentences and words run
# together; alone, each sentence gets its own ending and the pause is set here (measured on zorva-top-z, 2026-12-19:
# sentence pauses 0.19-0.25 s -> 0.3-0.45 s, whisper word errors 9.9 % -> 9.3 %). Sentences under SHORT syllables stay
# with the next one ("Đúng. Nhưng…"): alone they come out high and clipped.
SHORT = 4
PAUSE = {".": .34, "?": .4, "!": .38, "…": .5, ";": .3, ":": .28}


def sentences(text):
    parts = [x for x in re.split(r"(?<=[.!?…;:])\s+", text.strip()) if x]
    out = []
    for p in parts:
        if out and len(re.findall(r"\w+", out[-1])) < SHORT:
            out[-1] += " " + p
        else:
            out.append(p)
    if len(out) > 1 and len(re.findall(r"\w+", out[-1])) < SHORT:
        last = out.pop()  # pop first: `out[-2] += out.pop()` indexes the shrunk list
        out[-1] += " " + last
    return out


def trim(a, floor=.02):
    """Cut silence at both ends (keeps 40 ms), so the pause between sentences is the one chosen here."""
    on = np.flatnonzero(np.abs(a) > floor * (np.abs(a).max() + 1e-9))
    if not len(on):
        return a
    pad = int(.04 * SR)
    return a[max(0, on[0] - pad):on[-1] + pad]


def best_take(text, clip, ref, base, takes, target):
    cap = max(50, round(len(text) / 8 * 12.5))  # 12.5 tokens = 1 s; twice the normal time means it is rambling
    best, tried, audio = None, 0, np.zeros(1, np.float32)
    for k in range(max(1, takes) + 2):  # up to two extra tries for takes that ramble or come out empty
        if best is not None and tried >= takes:
            break
        mx.random.seed(base + k * 101)
        parts = [np.array(r.audio) for r in tts.generate(text=text, lang_code="Auto", ref_audio=clip["wav"], ref_text=clip.get("text") or None,
                                                         temperature=TEMP, top_k=40, top_p=0.95, repetition_penalty=1.05, max_tokens=cap, verbose=False)]
        audio = np.concatenate(parts) if parts else np.zeros(1, np.float32)
        if len(audio) / SR >= cap / 12.5 - .2 or len(audio) < SR * .2:
            continue
        tried += 1
        sim = float(embed(audio) @ ref)
        a16 = resample_poly(audio, 2, 3).astype(np.float32)
        hz = vm.f0(a16)
        score = sim - (PITCH_WEIGHT * abs(vm.semitones(hz, target)) if target and hz else 0) + LIVELY_WEIGHT * min(vm.liveliness(a16), LIVELY_CAP)
        if best is None or score > best[0]:
            best = (score, audio, sim)
    if best is None:  # every try rambled: keep the last one and say so
        return audio, 0.0, True, tried
    return best[1], best[2], False, tried


for i, j in enumerate(req["jobs"]):
    t = time.time()
    clip = req["clips"][j["voice"]]
    base = j.get("seed", zlib.crc32(j["voice"].encode()) % 100000)
    parts = sentences(j["text"]) if j.get("split") else [j["text"]]
    pieces, sims, capped, tried = [], [], False, 0
    for n, text in enumerate(parts):
        a, sim, cp, tr = best_take(text, clip, refs[j["voice"]], base + n * 7, j.get("takes", 2), clip.get("f0"))
        a = trim(a) if len(parts) > 1 else a
        pieces.append(a)
        if n < len(parts) - 1:
            pieces.append(np.zeros(int(PAUSE.get(text.rstrip()[-1:], .3) * SR), np.float32))
        sims.append((sim, len(a)))
        capped, tried = capped or cp, tried + tr
        mx.clear_cache()
    audio = np.concatenate(pieces)
    sim = sum(s * n for s, n in sims) / max(1, sum(n for _, n in sims))
    hz = vm.f0(resample_poly(audio, 2, 3).astype(np.float32))
    audio = resample_poly(audio, 48000, SR)  # everything after this step works at 48 kHz
    sf.write(j["out"], np.clip(audio, -1, 1), 48000)
    print("@" + json.dumps({"i": i, "audio": round(len(audio) / 48000, 3), "took": round(time.time() - t, 3), "capped": bool(capped),
                            "sim": round(sim, 4), "f0": round(hz, 1) if hz else None, "takes": tried, "sentences": len(parts)}), flush=True)
