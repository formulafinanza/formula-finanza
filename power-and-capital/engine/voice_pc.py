"""POWER & CAPITAL voice: smoother, less robotic Kokoro speech.

What changes compared with the shared Money Behind voice (engine/audio.py, left untouched):
- full-precision Kokoro model (kokoro-v1.0.onnx) instead of the int8 one: fewer metallic artefacts,
  and on this CPU it is also faster;
- the lines of one scene are spoken in a single pass, so intonation runs on from one sentence
  to the next and the pauses between sentences are the model's own, not fixed 0.12 s cuts;
- proper 24 -> 48 kHz resampling (polyphase) instead of linear interpolation, which added a
  harsh, buzzy top end;
- a light clean-up: low-cut at 75 Hz and soft fades so clips never click.
Line start and end times inside a scene are recovered from the pauses, for the subtitles.
"""
import hashlib
import os
import subprocess

import numpy as np
from scipy.signal import butter, resample_poly, sosfilt

import audio  # shared engine, used read-only (SR, model folder, voices file)

HQ_NAME = "kokoro-v1.0.onnx"
HQ_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx"
KSR = 24000


def ensure_hq_model():
    """Download the full-precision model next to the shared one; fall back to int8 if it fails."""
    m_int8, voices = audio.ensure_models()
    path = os.path.join(audio.MODEL_DIR, HQ_NAME)
    if not os.path.exists(path) or os.path.getsize(path) < 300_000_000:
        tmp = path + ".part"
        r = subprocess.run(["curl", "-sL", "--retry", "3", "-o", tmp, HQ_URL])
        if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 300_000_000:
            os.replace(tmp, path)
        else:
            return m_int8, voices
    return path, voices


def lang_for(voice):
    return "it" if voice[:2] in ("if", "im") else ("en-gb" if voice.startswith("b") else "en-us")


def _silences(a, sr, min_len=0.07):
    """Runs of near-silence as (start_s, end_s)."""
    hop = int(0.01 * sr)
    n = len(a) // hop
    if n == 0:
        return []
    rms = np.sqrt(np.mean(a[: n * hop].reshape(n, hop) ** 2, axis=1))
    thr = max(0.004, 0.06 * np.percentile(rms, 90))
    quiet = rms < thr
    runs, i = [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if (j - i) * 0.01 >= min_len:
                runs.append((i * 0.01, j * 0.01))
            i = j
        else:
            i += 1
    return runs


def split_lines(a, sr, texts):
    """Start/end (seconds) of each line inside one clip, using the pauses closest to where each
    line should end by length. Falls back to proportional timing when no pause is found."""
    total = len(a) / sr
    if len(texts) == 1:
        return [(0.0, total)]
    w = np.array([max(1, len(t)) for t in texts], dtype=float)
    expected = np.cumsum(w)[:-1] / w.sum() * total
    runs = [r for r in _silences(a, sr) if 0.25 < r[0] and r[1] < total - 0.25]
    bounds, last = [], 0.0
    for k, e in enumerate(expected):
        cands = [r for r in runs if r[0] > last + 0.3]
        best = None
        if cands:
            best = min(cands, key=lambda r: abs((r[0] + r[1]) / 2 - e) - 1.5 * (r[1] - r[0]))
            if abs((best[0] + best[1]) / 2 - e) > max(1.2, 0.35 * (e - last)):
                best = None
        if best is None:
            best = (e - 0.05, e + 0.05)
        bounds.append(best)
        last = best[1]
    out, s = [], 0.0
    for b in bounds:
        out.append((s, b[0]))
        s = b[1]
    out.append((s, total))
    return out


_HP = butter(2, 75, "highpass", fs=audio.SR, output="sos")


def level(x, ratio=3.0, over_db=5.0, release=0.06):
    """Gentle broadcast-style levelling: peaks more than `over_db` above the speech level are
    compressed 3:1, so the voice sits evenly and the final mix reaches its loudness target."""
    hop = int(0.0025 * audio.SR)
    n = len(x) // hop
    if n < 8:
        return x
    pk = np.abs(x[: n * hop]).reshape(n, hop).max(axis=1) + 1e-6
    speech = pk[pk > 0.02 * pk.max()]
    if not len(speech):
        return x
    thr = 20 * np.log10(np.sqrt(np.mean(x ** 2) / max(1e-9, len(speech) / n)) + 1e-9) + over_db
    lv = 20 * np.log10(pk)
    gdb = -np.clip(lv - thr, 0, None) * (1 - 1 / ratio)
    gdb = np.minimum(gdb, np.concatenate([gdb[1:], gdb[-1:]]))          # react a frame early (no overshoot)
    a = np.exp(-0.0025 / release)
    out = np.empty_like(gdb)
    g = 0.0
    for i, v in enumerate(gdb):                                        # instant attack, smooth release
        g = v if v < g else a * g + (1 - a) * v
        out[i] = g
    gain = np.interp(np.arange(len(x)), np.arange(n) * hop + hop / 2, 10 ** (out / 20)).astype(np.float32)
    return x * gain


def polish(x):
    """Low-cut, gentle levelling and 8 ms fades; nothing that colours the voice."""
    x = level(sosfilt(_HP, x).astype(np.float32))
    f = min(len(x) // 4, int(0.008 * audio.SR))
    if f > 0:
        ramp = np.linspace(0, 1, f, dtype=np.float32)
        x[:f] *= ramp
        x[-f:] *= ramp[::-1]
    return x


class VoiceSmooth(audio.Voice):
    VERSION = "smooth-2"

    def __init__(self):
        from kokoro_onnx import Kokoro
        m, v = ensure_hq_model()
        self.model_name = os.path.basename(m)
        self.k = Kokoro(m, v)

    def say_lines(self, texts, voice, speed=1.0):
        """Speak several lines as one clip. Returns (signal at audio.SR, [(start_s, end_s), ...])."""
        texts = [t.strip() for t in texts]
        texts = [t if t[-1:] in ".!?:;," else t + "." for t in texts]
        cache = os.environ.get("MB_TTS_CACHE", "/tmp/mb_tts_cache")
        os.makedirs(cache, exist_ok=True)
        key = hashlib.sha1(f"{self.VERSION}|{self.model_name}|{'|'.join(texts)}|{voice}|{speed}".encode()).hexdigest()
        fa, fs = os.path.join(cache, key + ".npy"), os.path.join(cache, key + ".seg.npy")
        if os.path.exists(fa) and os.path.exists(fs):
            return np.load(fa), [tuple(s) for s in np.load(fs)]
        a, sr = self.k.create(" ".join(texts), voice=voice, speed=speed, lang=lang_for(voice),
                              trim=True, sentence_pause=0.3, clause_pause=0.12)
        a = np.asarray(a, dtype=np.float32)
        idx = np.where(np.abs(a) > 0.008)[0]
        if len(idx):
            a = a[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.14 * sr)]
        segs = split_lines(a, sr, texts)
        x = polish(resample_poly(a, audio.SR // 1000, sr // 1000).astype(np.float32))
        np.save(fa, x)
        np.save(fs, np.array(segs))
        return x, segs

    def say(self, text, voice, speed=1.0):
        return self.say_lines([text], voice, speed)[0]
