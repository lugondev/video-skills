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