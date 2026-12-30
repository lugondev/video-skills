"""Measurements that keep a character's voice the same from line to line (numpy only, ffmpeg for decoding).

Used by tts.py (any engine) and tts_worker_qwen.py (choosing the best take). All functions take mono float32 audio at 16 kHz.
"""
import subprocess

import numpy as np

SR = 16000


def load(path):
    """Any audio file -> mono float32 at 16 kHz."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def frames(a, size=640, hop=160):
    n = max(0, (len(a) - size) // hop + 1)
    if n == 0:
        return np.zeros((0, size), dtype=np.float32)
    idx = np.arange(size)[None, :] + hop * np.arange(n)[:, None]
    return a[idx]


def active(a, floor_db=-40):
    """Frames that carry speech: within 40 dB of the loudest frame."""
    f = frames(a)
    if not len(f):
        return f, np.zeros(0, bool)
    rms = np.sqrt((f * f).mean(1) + 1e-12)
    return f, 20 * np.log10(rms) > 20 * np.log10(rms.max() + 1e-12) + floor_db


def f0(a, lo=70, hi=600):
    """Median pitch in Hz of the voiced frames (normalised autocorrelation), or None."""
    f, on = active(a, -30)
    out = []
    for x in f[on]:
        x = x - x.mean()
        c = np.correlate(x, x, "full")[len(x) - 1:]
        if c[0] <= 0:
            continue
        c = c / c[0]
        a0, a1 = int(SR / hi), int(SR / lo)
        k = a0 + int(np.argmax(c[a0:a1]))
        if c[k] > 0.55:
            out.append(SR / k)
    return float(np.median(out)) if len(out) >= 5 else None


def contour(a, lo=70, hi=600):
    """Pitch in Hz of every voiced 10 ms frame (same method as f0)."""
    f, on = active(a, -30)
    out = []
    for x in f[on]:
        x = x - x.mean()
        c = np.correlate(x, x, "full")[len(x) - 1:]
        if c[0] <= 0:
            continue
        c = c / c[0]
        a0, a1 = int(SR / hi), int(SR / lo)
        k = a0 + int(np.argmax(c[a0:a1]))
        if c[k] > 0.55:
            out.append(SR / k)
    return np.array(out)


def liveliness(a):
    """How much the voice moves: semitones between the 10th and 90th percentile of its pitch. A flat read is ~6, a lively one 12-16."""
    c = contour(a)
    if len(c) < 10:
        return 0.0
    st = 12 * np.log2(c / np.median(c))
    return float(np.percentile(st, 90) - np.percentile(st, 10))


def level(a):
    """Active speech level in dB (RMS of the speech frames only): fair for a 1 s line and a 6 s line alike."""
    f, on = active(a)
    if not on.any():
        return None
    x = f[on]
    return float(10 * np.log10((x * x).mean() + 1e-12))


def span(a):
    """Seconds from the first to the last speech frame (pauses inside a line count, silence at the ends does not)."""
    _, on = active(a)
    if not on.any():
        return 0.0
    i = np.flatnonzero(on)
    return (i[-1] - i[0] + 4) * 160 / SR


def semitones(hz_a, hz_b):
    return 12 * np.log2(hz_a / hz_b)


def phrases(a, drop=20, pause=14):
    """Stretches of speech between pauses of 0.14 s or more: [(start s, end s, level in dB against the loud parts of the clip)]."""
    f = frames(a, 320, 160)
    if not len(f):
        return []
    d = 20 * np.log10(np.sqrt((f * f).mean(1)) + 1e-7)
    top = np.percentile(d, 95)
    at = np.flatnonzero(d > top - drop)
    if not len(at):
        return []
    out = []
    for g in np.split(at, np.flatnonzero(np.diff(at) > pause) + 1):
        if len(g) >= 15:
            out.append((g[0] / 100, (g[-1] + 1) / 100, float(np.percentile(d[g], 75) - top)))
    return out


def breathless(a):
    """How much a take runs out of breath: 0 = fine. A phrase that fades more than 4 dB, or more than 2.2 s without a pause.
    The person's own recordings: phrases of about 1 s (longest 2.3), ends about 2 dB down (2026-12-27)."""
    p = phrases(a)
    return sum(max(0, -4 - v) for *_, v in p) * .02 + sum(max(0, e - s - 2.2) for s, e, _ in p) * .08


def articulation(a, syllables):
    """Syllables a second while speaking, pauses left out. Above about 5.3 a cloned voice sounds tongue-tied."""
    return syllables / max(sum(e - s for s, e, _ in phrases(a)), .3)
