"""Runs inside the TTS virtualenv (started by tts.py). stdin: {"precision","threads","clones":{name:{"wav","denoise"} or {"npz"}},"jobs":[{"text","voice","out","takes"?}]}; one JSON line per result.

A "tuned" voice is an .npz with "speaker_emb" (timbre, averaged over several clips) and "codes" (manner of speaking, from one fluent clip).
With "takes" > 1 the job is spoken that many times and the best take is kept: right words first (whisper), then likeness, pace,
pitch movement and a sentence end that is not drawn out. One take of a clone is often slow or has a wrong word."""
import difflib
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

import numpy as np

logging.disable(logging.WARNING)
from vieneu import Vieneu  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script_check as sc  # noqa: E402
import voice_metrics as vm  # noqa: E402

req = json.load(sys.stdin)
t0 = time.time()
tts = Vieneu(backend="onnx", precision=req["precision"], threads=req["threads"])
MODEL = next((m for m in map(sc.whisper_model, ("large-v3-turbo-q5_0", "large-v3-turbo", "large-v3", "medium", "small")) if m), None) if sc.whisper_bin() else None
TAIL = .5  # seconds: a last syllable longer than this sounds drawn out


def emit(**k):
    print("@" + json.dumps(k, ensure_ascii=False), flush=True)


def hear(p):
    """(words, clearness) of a file read back by whisper: clearness = mean log probability of the words, near 0 = clearly spoken."""
    t = tempfile.mkdtemp(prefix="vs-hear-")
    try:
        w16 = os.path.join(t, "a.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p, "-ac", "1", "-ar", "16000", w16], check=True)
        subprocess.run([sc.whisper_bin(), "-m", MODEL, "-l", "vi", "-f", w16, "-ojf", "-of", os.path.join(t, "o"), "-np"], capture_output=True, check=True)
        with open(os.path.join(t, "o.json"), encoding="utf-8", errors="replace") as f:
            seg = json.load(f)["transcription"]
    finally:
        shutil.rmtree(t, ignore_errors=True)
    pr = [k["p"] for s in seg for k in s["tokens"] if not k["text"].startswith("[_") and re.search(r"\w", k["text"])]
    return re.findall(r"\w+", " ".join(s["text"] for s in seg).lower()), float(np.log(np.array(pr or [1e-4]) + 1e-4).mean())


def tail(a):
    """Length in seconds of the last syllable."""
    f = vm.frames(a, 400)
    if len(f) < 5:
        return 0.0
    db = 20 * np.log10(np.sqrt((f * f).mean(1)) + 1e-9)
    top = np.percentile(db, 95)
    end = i = int(np.flatnonzero(db > top - 22)[-1])
    db = np.convolve(db, np.ones(3) / 3, "same")
    while i > 0 and db[i] < top - 10:
        i -= 1
    while i > 0 and db[i] > top - 13:
        i -= 1
    return (end - i) * .01


def cut_lead(a):
    """Remove the lead-in sentence: cut in the first clear pause after 0.4 s (not the longest: that was once a comma of the line itself). None when there is no clear pause."""
    n = 480
    k = len(a) // n
    db = 20 * np.log10(np.sqrt((a[:k * n].reshape(k, n) ** 2).mean(1)) + 1e-7)
    q = db < np.percentile(db, 10) + 9
    top, i = None, 0
    while top is None and i < min(k, 160):
        j = i
        while j < k and q[j]:
            j += 1
        if i >= 40 and j - i >= 14:
            top = (i, j)
        i = max(j, i + 1)
    return a[max(top[0] + 3, top[1] - 15) * n:] if top else None


def best(job, voice):
    """Speak the job job["takes"] times, leave the best take in job["out"]; returns (seconds of audio, share of wrong words or None)."""
    words = re.findall(r"\w+", job["text"].lower())
    want = np.asarray(voice["speaker_emb"], dtype=np.float32).reshape(-1)
    rows = []
    for k in range(job["takes"]):
        audio = None
        if job.get("lead"):
            audio = cut_lead(np.asarray(tts.infer(job["lead"] + " " + job["text"], voice=voice), dtype=np.float32).reshape(-1))
        led = audio is not None
        if not led:
            audio = tts.infer(job["text"], voice=voice)
        tmp = f"{job['out']}.take{k}.wav"
        tts.save(audio, tmp)
        x = vm.load(tmp)
        got = np.asarray(tts.engine._ensure_speaker_encoder().embed(x, vm.SR), dtype=np.float32).reshape(-1)
        like = float(got @ want / (np.linalg.norm(got) * np.linalg.norm(want) + 1e-9))
        wrong, clear = None, 0.0
        if MODEL:
            heard, clear = hear(tmp)
            wrong = 1 - difflib.SequenceMatcher(None, words, heard).ratio()
        rate = len(words) / max(vm.span(x), .3)
        pace = -.12 * max(0, abs(vm.articulation(x, len(words)) - job["art"]) - .2) if job.get("art") else .05 * min(rate, 4.5)
        score = .3 * like + pace + .8 * max(clear, -.4) + .006 * min(vm.liveliness(x), 12) - .4 * max(0, tail(x) - TAIL) - vm.breathless(x)
        if job.get("lead") and not led:
            score -= .1
        rows.append((wrong or 0, score, tmp, len(audio) / 48000, wrong))
    low = min(r[0] for r in rows)
    pick = max((r for r in rows if r[0] <= low + .03), key=lambda r: r[1])
    os.replace(pick[2], job["out"])
    for r in rows:
        if r is not pick:
            os.remove(r[2])
    return pick[3], pick[4]


emit(event="ready", load=round(time.time() - t0, 1))
if req.get("list"):
    emit(event="voices", voices=[[label, vid] for label, vid in tts.list_preset_voices()])
wanted = {j["voice"] for j in req.get("jobs", [])}
tuned = {}
for name, c in req.get("clones", {}).items():
    if name not in wanted:
        continue
    if c.get("npz"):
        z = np.load(c["npz"])
        tuned[name] = {"speaker_emb": z["speaker_emb"], "codes": z["codes"]}
    else:
        tts.add_voice(name, c["wav"], denoise=c["denoise"])
for i, j in enumerate(req.get("jobs", [])):
    t = time.time()
    if j["voice"] in tuned:
        sec, wrong = best({**j, "takes": max(1, j.get("takes", 1))}, tuned[j["voice"]])
        emit(event="done", i=i, audio=round(sec, 3), took=round(time.time() - t, 3), takes=j.get("takes", 1), wrong=None if wrong is None else round(wrong, 3))
        continue
    audio = tts.infer(j["text"], voice=j["voice"])
    tts.save(audio, j["out"])
    emit(event="done", i=i, audio=round(len(audio) / 48000, 3), took=round(time.time() - t, 3))
