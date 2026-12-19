#!/usr/bin/env python3
"""Lint a film's narration (build/voice.json) before TTS, and optionally the spoken voice after it.

    script_check.py [P] [--register explain|talk] [--audio [WAV]] [--model medium|small] [--json]

P = project folder (default: current). Reads P/build/voice.json ({"lines": [{"who", "text", "read"?, "facts"?}]}),
P/build/facts.json if present ([{"id", "claim", "status": verified|contested|unverified, "source", "caveat"?}]),
and other films' voice.json under the same media/content/ to spot phrases turning into a mould.

Rules (references/directing.md §2-4, from shorts-kit SOUL, measured on Vietnamese knowledge shorts):
  ERROR  colon / dash / "v.v." in spoken text (they show in captions and make no pause)
  ERROR  greeting or follow/like call in the hook (first 2 lines)
  ERROR  a line cites a fact that is missing, unverified, or contested without caveat
  WARN   hype / essay / trailer-wrapper phrases; more than one intensifier per film
  WARN   sentence longer than the register allows (syllables; numbers count as one); 3 sentences opening with the same word
  WARN   more than 8 years mentioned; a line with a number and no fact id; 4-word phrases reused from other films
  WARN   a line that will run longer than ~12 s (Qwen keeps a line under that)
--audio transcribes the voice (default P/film/assets/audio/voice.wav) with the local whisper-cli and flags 1-3 word
runs repeated 3 times (a TTS loop passes every numeric check; only an ear or this catches it). Transcript is written to
P/build/voice.transcript.txt for you to read against the script. You still cannot hear: say so to the user.
Exit 1 on any ERROR.
"""
import argparse
import glob
import json
import os
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import unicodedata

HOOK_BANNED = ["xin chào", "chào các bạn", "chào mừng", "chào cả nhà", "hello", "hi mọi người", "đăng ký kênh",
               "theo dõi kênh", "nhấn follow", "bấm follow", "like và share", "đừng quên"]
BANNED = {
    "hype": ["không thể tin", "đỉnh của chóp", "đỉnh cao", "siêu đỉnh", "cực đỉnh", "khó tin nổi", "choáng ngợp",
             "tuyệt vời nhất", "ấn tượng", "mind-blowing", "you won't believe", "amazing", "incredible"],
    "essay joint": ["hơn nữa", "bên cạnh đó", "ngoài ra", "tuy nhiên thì", "nhìn chung", "tóm lại là", "có thể nói",
                    "furthermore", "moreover", "that being said"],
    "trailer wrapper": ["bạn có biết", "các bạn có biết", "hãy cùng", "cùng tìm hiểu", "cùng mình", "trong video hôm nay",
                        "video hôm nay", "chúng ta sẽ cùng", "let's dive", "did you know", "in today's video", "buckle up"],
}
INTENSIFIERS = ["thật sự", "thực sự", "cực kỳ", "vô cùng", "siêu", "rất rất", "quá trời", "không chỉ"]
SPOKEN_MARKS = [(r":", "colon"), (r"[—–]", "dash"), (r"\s-\s", "dash"), (r"\bv\.v\b|\bvv\b|\betc\b", "v.v./etc")]
REGISTER = {"explain": {"max": 25, "median": (10, 22)}, "talk": {"max": 18, "median": (5, 14)}}
RATE = 4.2  # syllables per second at speed 1.0, Vietnamese TTS (measure yours from voice.timing.json)
# a number standing alone (not "3D", not "zorva3d.com"), with an optional unit
NUM = re.compile(r"(?<![\w.])\d[\d.,]*(?:\s*(?:%|°c|°|mm|cm|m|kg|g|đ|k|h|s|x)(?!\w)|(?![\w]))", re.I)
YEAR = re.compile(r"\b(1[5-9]\d\d|20\d\d)\b")


def norm(s):
    return unicodedata.normalize("NFC", s).lower()


def words(s):
    """Syllable tokens; a number with its unit is one token."""
    s = NUM.sub(" 0 ", norm(s))
    return [w for w in re.findall(r"[\wÀ-ỹ']+", s) if w]


def sentences(text):
    return [x.strip() for x in re.split(r"(?<=[.!?…])\s+", text.strip()) if x.strip()]


def has(phrase, text):
    return re.search(r"(?<![\wÀ-ỹ])" + re.escape(phrase) + r"(?![\wÀ-ỹ])", text) is not None


def grams(ws, n=4):
    return {" ".join(ws[i:i + n]) for i in range(len(ws) - n + 1)}


def load(p, default=None):
    if not os.path.exists(p):
        return default
    return json.load(open(p, encoding="utf-8"))


def whisper_bin():
    return shutil.which("whisper-cli")


def whisper_model(name):
    for d in ("~/.cache/hyperframes/whisper/models", "~/.cache/whisper", "~/.local/share/video-studio/whisper"):
        p = os.path.expanduser(f"{d}/ggml-{name}.bin")
        if os.path.exists(p):
            return p
    return None


def transcribe(wav, model):
    tmp = tempfile.mkdtemp(prefix="vs-asr-")
    w16 = os.path.join(tmp, "a.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", wav, "-ac", "1", "-ar", "16000", w16], check=True)
    subprocess.run([whisper_bin(), "-m", model, "-l", "vi", "-f", w16, "-oj", "-of", os.path.join(tmp, "t"), "-np"],
                   check=True, capture_output=True)
    doc = json.load(open(os.path.join(tmp, "t.json"), encoding="utf-8"))
    shutil.rmtree(tmp, ignore_errors=True)
    segs = []
    for s in doc.get("transcription", []):
        off = s.get("offsets", {})
        segs.append((off.get("from", 0) / 1000, s.get("text", "").strip()))
    return segs


def loops(segs):
    found = []
    toks = []
    for t0, text in segs:
        toks += [(t0, w) for w in re.findall(r"[\wÀ-ỹ']+", norm(text))]
    ws = [w for _, w in toks]
    i = 0
    while i < len(ws):
        hit = False
        for n in (3, 2, 1):
            if i + 3 * n <= len(ws) and ws[i:i + n] == ws[i + n:i + 2 * n] == ws[i + 2 * n:i + 3 * n]:
                if n == 1 and len(ws[i]) <= 2:
                    continue  # "à à à", "ừ ừ ừ" can be written on purpose
                found.append((toks[i][0], " ".join(ws[i:i + n])))
                i += 3 * n
                hit = True
                break
        if not hit:
            i += 1
    return found


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], epilog=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir", nargs="?", default=".")
    ap.add_argument("--register", choices=list(REGISTER), default="explain",
                    help="explain (teaching over visuals) or talk (mascot banter, talking to one person)")
    ap.add_argument("--audio", nargs="?", const="", help="also transcribe the voice and look for loops")
    ap.add_argument("--model", default="medium", help="whisper.cpp model name (medium is better for Vietnamese)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    P = os.path.abspath(a.dir)
    vj = os.path.join(P, "build", "voice.json")
    voice = load(vj)
    if not voice:
        sys.exit(f"no {vj}")
    lines = voice.get("lines", [])
    facts = load(os.path.join(P, "build", "facts.json"))
    fact_by = {f["id"]: f for f in (facts or [])}
    errors, warns, info = [], [], []

    def at(i):
        return f"line {i + 1}"

    # other films, for the mould check
    others = set()
    root = os.path.dirname(P)
    for p in glob.glob(os.path.join(root, "*", "build", "voice.json")):
        if os.path.abspath(os.path.dirname(os.path.dirname(p))) == P:
            continue
        try:
            for ln in load(p, {}).get("lines", []):
                others |= grams(words(ln.get("text", "")))
        except (json.JSONDecodeError, AttributeError):
            pass

    all_sent, firsts, intens, years, est_total = [], [], [], 0, 0.0
    mould = {}
    reg = REGISTER[a.register]
    for i, ln in enumerate(lines):
        text = ln.get("text", "")
        spoken = ln.get("read", text)
        t = norm(spoken)
        for rx, name in SPOKEN_MARKS:
            if re.search(rx, spoken):
                errors.append(f"{at(i)}: {name} in spoken text, split into sentences instead: “{text}”")
        if i < 2:
            for b in HOOK_BANNED:
                if has(b, t):
                    errors.append(f"{at(i)}: “{b}” in the hook; the first seconds are the most expensive part")
        for fam, lst in BANNED.items():
            for b in lst:
                if has(b, t):
                    warns.append(f"{at(i)}: {fam} “{b}”")
        for x in INTENSIFIERS:
            if has(x, t):
                intens.append(f"{at(i)} “{x}”")
        years += len(YEAR.findall(text))
        for sid in ln.get("facts", []):
            f = fact_by.get(sid)
            if not f:
                errors.append(f"{at(i)}: cites fact {sid}, not in build/facts.json")
            elif f.get("status") == "unverified":
                errors.append(f"{at(i)}: cites {sid} which is unverified: verify the source or cut the claim")
            elif f.get("status") == "contested" and not f.get("caveat"):
                errors.append(f"{at(i)}: cites contested {sid} with no caveat")
        if NUM.search(text) and not ln.get("facts"):
            warns.append(f"{at(i)}: a number with no fact id: “{text}”")
        g = grams(words(text)) & others
        for x in g:
            mould.setdefault(x, at(i))
        ws_line = words(spoken)
        speed = float(ln.get("speed", 1) or 1)
        est = len(ws_line) / (RATE * speed)
        est_total += est + float(ln.get("gap", voice.get("gap", 0.4)) or 0)
        if est > 12:
            warns.append(f"{at(i)}: about {est:.0f} s spoken in one line; split it (Qwen keeps a line under ~12 s)")
        for s in sentences(spoken):
            ws = words(s)
            if not ws:
                continue
            all_sent.append(len(ws))
            firsts.append((i, ws[0]))
            if len(ws) > reg["max"]:
                warns.append(f"{at(i)}: {len(ws)} syllables in one sentence (register {a.register} max {reg['max']}): “{s}”")

    for k in range(len(firsts) - 2):
        if firsts[k][1] == firsts[k + 1][1] == firsts[k + 2][1]:
            warns.append(f"{at(firsts[k][0])}: three sentences in a row open with “{firsts[k][1]}” (an outline wearing a story)")
    if len(intens) > 1:
        warns.append(f"intensifiers {len(intens)} times (max 1 per film): " + ", ".join(intens))
    if years > 8:
        warns.append(f"{years} years mentioned (max ~8 per film); a year that only locates goes on the frame")
    if mould:
        some = list(mould.items())[:6]
        warns.append("phrases already used in other films (a mould forming; fine for a fixed share/CTA line): "
                     + "; ".join(f"“{g}” {w}" for g, w in some))
    if facts is None and any(NUM.search(ln.get("text", "")) for ln in lines):
        warns.append("no build/facts.json: numbers and claims are unchecked (directing.md §4)")
    if all_sent:
        med = statistics.median(all_sent)
        short = sum(n <= 7 for n in all_sent) / len(all_sent)
        lo, hi = reg["median"]
        info.append(f"{len(all_sent)} sentences, median {med:g} syllables (register {a.register}: {lo}-{hi}), "
                    f"≤7 syllables {short:.0%}")
        if not lo <= med <= hi:
            warns.append(f"median sentence {med:g} syllables is outside {lo}-{hi} for register {a.register}")
    tj = load(os.path.join(P, "build", "voice.timing.json"))
    if tj:
        rows = tj.get("lines", tj if isinstance(tj, list) else [])
        tot = sum(len(words(r.get("text", ""))) for r in rows if isinstance(r, dict))
        dur = sum(float(r.get("dur", 0)) for r in rows if isinstance(r, dict))
        if dur:
            info.append(f"measured voice: {tot / dur:.1f} syllables/s over {dur:.1f} s of speech")
    else:
        info.append(f"estimated length ≈ {est_total + float(voice.get('start', 0)) + float(voice.get('tail', 0)):.0f} s "
                    f"at {RATE} syllables/s × speed")

    asr = None
    if a.audio is not None:
        wav = a.audio or os.path.join(P, "film", "assets", "audio", "voice.wav")
        model = whisper_model(a.model) or whisper_model("small")
        if not os.path.exists(wav):
            errors.append(f"--audio: no {wav}")
        elif not whisper_bin() or not model:
            warns.append("--audio: whisper-cli or a ggml model not found (brew install whisper-cpp; hyperframes transcribe downloads models)")
        else:
            segs = transcribe(wav, model)
            out = os.path.join(P, "build", "voice.transcript.txt")
            open(out, "w", encoding="utf-8").write("\n".join(f"{t:7.2f}  {x}" for t, x in segs) + "\n")
            asr = out
            for t0, run in loops(segs):
                errors.append(f"voice ~{t0:.1f} s: “{run}” repeated 3 times; a TTS loop. Rewrite that line (move the repeated name to the frame), do not re-roll")
            info.append(f"transcript ({os.path.basename(model)}): {os.path.relpath(out)}; read it against the script. "
                        "The sound itself was not listened to: ask the user to check by ear")

    if a.json:
        print(json.dumps({"errors": errors, "warnings": warns, "info": info, "transcript": asr}, ensure_ascii=False, indent=1))
    else:
        for x in errors:
            print("ERROR ", x)
        for x in warns:
            print("WARN  ", x)
        for x in info:
            print("info  ", x)
        print(f"{'FAIL' if errors else 'PASS'}: {len(errors)} errors, {len(warns)} warnings, {len(lines)} lines")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()