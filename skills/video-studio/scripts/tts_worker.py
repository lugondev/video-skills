"""Runs inside the TTS virtualenv (started by tts.py). stdin: {"precision","threads","clones":{name:{"wav","denoise"}},"jobs":[{"text","voice","out"}]}; one JSON line per result."""
import json
import logging
import sys
import time

logging.disable(logging.WARNING)
from vieneu import Vieneu  # noqa: E402

req = json.load(sys.stdin)
t0 = time.time()
tts = Vieneu(backend="onnx", precision=req["precision"], threads=req["threads"])


def emit(**k):
    print("@" + json.dumps(k, ensure_ascii=False), flush=True)


emit(event="ready", load=round(time.time() - t0, 1))
if req.get("list"):
    emit(event="voices", voices=[[label, vid] for label, vid in tts.list_preset_voices()])
wanted = {j["voice"] for j in req.get("jobs", [])}
for name, c in req.get("clones", {}).items():
    if name in wanted:
        tts.add_voice(name, c["wav"], denoise=c["denoise"])
for i, j in enumerate(req.get("jobs", [])):
    t = time.time()
    audio = tts.infer(j["text"], voice=j["voice"])
    tts.save(audio, j["out"])
    emit(event="done", i=i, audio=round(len(audio) / 48000, 3), took=round(time.time() - t, 3))