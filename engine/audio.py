"""Money Behind audio: original score and sound effects synthesised with NumPy (no samples, no licences),
voice from Kokoro-82M (Apache 2.0), and the final mix.
"""
import os, re, json, subprocess
import numpy as np

SR = 48000
HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.environ.get("MB_TTS_DIR", "/home/claude/tts")
MODEL_URLS = {
    "kokoro-v1.0.int8.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}


# ---------------- voice ----------------
def ensure_models():
    os.makedirs(MODEL_DIR, exist_ok=True)
    for name, url in MODEL_URLS.items():
        path = os.path.join(MODEL_DIR, name)
        if not os.path.exists(path) or os.path.getsize(path) < 1_000_000:
            subprocess.run(["curl", "-sL", "--retry", "3", "-o", path, url], check=True)
    return os.path.join(MODEL_DIR, "kokoro-v1.0.int8.onnx"), os.path.join(MODEL_DIR, "voices-v1.0.bin")


def speakable(text):
    """Turn on-screen text into words the voice reads correctly ($1.2M -> one point two million dollars)."""
    from num2words import num2words
    t = re.sub(r"<[^>]+>", "", text).replace("’", "'")
    mult = {"k": "thousand", "K": "thousand", "M": "million", "B": "billion", "bn": "billion"}

    def money(m):
        num, suf = m.group(1).replace(",", ""), m.group(2) or ""
        if suf in mult:
            words = (num2words(float(num)) if "." in num else num2words(int(num))).replace(" point zero", "")
            return f"{words} {mult[suf]} dollars"
        whole, _, cents = num.partition(".")
        w = num2words(int(whole)) + (" dollar" if int(whole) == 1 else " dollars")
        if cents and int(cents.ljust(2, "0")[:2]):
            c = int(cents.ljust(2, "0")[:2])
            w += " and " + num2words(c) + (" cent" if c == 1 else " cents")
        return w

    t = re.sub(r"\$(\d[\d,]*(?:\.\d+)?)(?:\s?(bn|[kKMB])\b)?", money, t)
    t = re.sub(r"(\d+(?:\.\d+)?)\s?%", lambda m: f"{num2words(float(m.group(1))) if '.' in m.group(1) else num2words(int(m.group(1)))} percent", t)
    t = re.sub(r"\b(19|20)(\d\d)\b", lambda m: num2words(int(m.group(0)), to="year"), t)
    t = re.sub(r"\d[\d,]*(?:\.\d+)?", lambda m: num2words(float(m.group(0).replace(",", ""))) if "." in m.group(0)
               else num2words(int(m.group(0).replace(",", ""))), t)
    t = t.replace(" & ", " and ").replace("&", " and ")
    return re.sub(r"\s+", " ", t).strip()


HQ_MODEL = ("kokoro-v1.0.onnx", "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx")


def ensure_hq_model():
    """Full-precision model (cleaner, less metallic than int8). Falls back to int8 if the download fails."""
    m_int8, voices = ensure_models()
    path = os.path.join(MODEL_DIR, HQ_MODEL[0])
    if not os.path.exists(path) or os.path.getsize(path) < 300_000_000:
        tmp = path + ".part"
        r = subprocess.run(["curl", "-sL", "--retry", "3", "-o", tmp, HQ_MODEL[1]])
        if r.returncode == 0 and os.path.exists(tmp) and os.path.getsize(tmp) > 300_000_000:
            os.replace(tmp, path)
        else:
            return m_int8, voices
    return path, voices


def _level(x, ratio=3.0, over_db=5.0, release=0.06):
    """Gentle levelling: peaks more than over_db above the speech level are compressed 3:1."""
    hop = int(0.0025 * SR)
    n = len(x) // hop
    if n < 8:
        return x
    pk = np.abs(x[: n * hop]).reshape(n, hop).max(axis=1) + 1e-6
    speech = pk[pk > 0.02 * pk.max()]
    if not len(speech):
        return x
    thr = 20 * np.log10(np.sqrt(np.mean(x ** 2) / max(1e-9, len(speech) / n)) + 1e-9) + over_db
    gdb = -np.clip(20 * np.log10(pk) - thr, 0, None) * (1 - 1 / ratio)
    gdb = np.minimum(gdb, np.concatenate([gdb[1:], gdb[-1:]]))
    a = np.exp(-0.0025 / release)
    out = np.empty_like(gdb)
    g = 0.0
    for i, v in enumerate(gdb):
        g = v if v < g else a * g + (1 - a) * v
        out[i] = g
    gain = np.interp(np.arange(len(x)), np.arange(n) * hop + hop / 2, 10 ** (out / 20)).astype(np.float32)
    return x * gain


class Voice:
    VERSION = "v2"  # v2: full-precision model, polyphase resampling, gentle levelling (same voices, same timing rules)

    def __init__(self):
        from kokoro_onnx import Kokoro
        m, v = ensure_hq_model()
        self.model_name = os.path.basename(m)
        self.k = Kokoro(m, v)

    def say(self, text, voice, speed=1.0):
        import hashlib
        cache = os.environ.get("MB_TTS_CACHE", "/tmp/mb_tts_cache")
        os.makedirs(cache, exist_ok=True)
        key = os.path.join(cache, hashlib.sha1(f"{self.VERSION}|{getattr(self, 'model_name', '')}|{text}|{voice}|{speed}".encode()).hexdigest() + ".npy")
        if os.path.exists(key):
            return np.load(key)
        a = self._say(text, voice, speed)
        np.save(key, a)
        return a

    def _say(self, text, voice, speed=1.0):
        lang = "en-gb" if voice.startswith("b") else "en-us"
        a, sr = self.k.create(text, voice=voice, speed=speed, lang=lang)
        a = np.asarray(a, dtype=np.float32)
        # trim leading/trailing silence
        idx = np.where(np.abs(a) > 0.01)[0]
        if len(idx):
            a = a[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.08 * sr)]
        # resample 24k -> 48k: polyphase (clean); linear interpolation added a buzzy top end
        try:
            from scipy.signal import resample_poly
            a = resample_poly(a, SR // 1000, sr // 1000).astype(np.float32)
        except Exception:
            x = np.arange(len(a) * SR // sr) * (sr / SR)
            a = np.interp(x, np.arange(len(a)), a).astype(np.float32)
        return _level(a)


def envelope(sig, fps=30):
    hop = SR // fps
    n = int(np.ceil(len(sig) / hop))
    pad = np.zeros(n * hop, dtype=np.float32)
    pad[:len(sig)] = sig
    rms = np.sqrt((pad.reshape(n, hop) ** 2).mean(axis=1))
    return (rms / (rms.max() + 1e-9)).round(3).tolist()


# ---------------- synthesis helpers ----------------
def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def tone(freq, dur, harmonics=(1, .5, .33, .25), detune=0.0):
    t = np.arange(int(dur * SR)) / SR
    out = np.zeros_like(t)
    for i, a in enumerate(harmonics, 1):
        out += a * np.sin(2 * np.pi * freq * i * t * (1 + detune))
    return out


def adsr(n, a=0.01, d=0.1, s=0.7, r=0.2):
    env = np.ones(n) * s
    A, D, R = int(a * SR), int(d * SR), int(r * SR)
    A = min(A, n)
    env[:A] = np.linspace(0, 1, A)
    D2 = min(D, max(0, n - A))
    env[A:A + D2] = np.linspace(1, s, D2)
    if R and n > R:
        env[-R:] *= np.linspace(1, 0, R)
    return env


def lowpass(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    X *= 1 / np.sqrt(1 + (f / cutoff) ** 4)
    return np.fft.irfft(X, len(x))


def reverb(x, secs=2.4, mix=0.35, seed=1):
    rng = np.random.default_rng(seed)
    n = int(secs * SR)
    ir = rng.standard_normal(n) * np.exp(-np.linspace(0, 7, n))
    ir = lowpass(ir, 5000)
    ir /= np.abs(ir).sum() ** 0.5 * 12
    size = 1 << int(np.ceil(np.log2(len(x) + n)))
    wet = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), size)[:len(x)]
    return (1 - mix) * x + mix * wet / (np.abs(wet).max() + 1e-9) * np.abs(x).max()


def place(buf, sig, t):
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[:j - i]


# ---------------- score ----------------
MOODS = {
    #           key, chords (semitones from key root, as triads/7ths), bpm, layers
    "rise":       dict(root=50, chords=[[0, 4, 7, 11], [7, 11, 14], [9, 12, 16], [5, 9, 12, 16]], bpm=96, arp=True, kick=True, pulse=False, tick=False, bells=False),
    "fall":       dict(root=45, chords=[[0, 3, 7], [-4, 0, 3], [-7, -3, 0], [-5, -1, 2]], bpm=100, arp=False, kick=False, pulse=True, tick=True, bells=False, drone=True),
    "decision":   dict(root=52, chords=[[0, 7, 14, 15], [-4, 3, 10, 14], [-7, 0, 7, 12], [-2, 5, 9, 14]], bpm=80, arp=False, kick=False, pulse=False, tick=False, bells=False, sparse=True),
    "billionaire": dict(root=49, chords=[[0, 4, 7, 11], [5, 9, 12, 16], [2, 5, 9, 12], [7, 11, 14, 17]], bpm=72, arp=False, kick=False, pulse=False, tick=False, bells=True),
    "game":       dict(root=48, chords=[[0, 3, 7], [-4, 0, 3, 7], [-2, 2, 5], [-5, -1, 2]], bpm=112, arp=False, kick=True, pulse=True, tick=False, bells=False),
    "explained":  dict(root=53, chords=[[0, 4, 7, 11], [-3, 0, 4, 7], [-7, -3, 0, 4], [-5, -1, 2, 5]], bpm=88, arp=True, kick=False, pulse=False, tick=False, bells=False),
    "psychology": dict(root=51, chords=[[0, 4, 7, 11], [-3, 0, 3, 7, 10], [5, 9, 12, 16], [-5, 0, 2, 7]], bpm=76, arp=False, kick=False, pulse=False, tick=False, bells=False, sparse=True),
    "numbers":    dict(root=55, chords=[[0, 3, 7], [-2, 2, 5], [-4, 0, 3], [-5, -1, 2]], bpm=104, arp=False, kick=False, pulse=True, tick=True, bells=False),
}


def score(mood, dur, seed=3):
    m = MOODS.get(mood, MOODS["explained"])
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    out = np.zeros(n)
    beat = 60 / m["bpm"]
    bar = beat * 4
    # pads: one chord per bar
    t, ci = 0.0, 0
    while t < dur:
        ch = m["chords"][ci % len(m["chords"])]
        seg = min(bar * 1.15, dur - t)
        if seg <= 0.05:
            break
        k = int(seg * SR)
        chord = np.zeros(k)
        for s in ch:
            f = midi(m["root"] + 12 + s)
            chord += tone(f, seg, (1, .45, .25, .12), detune=0.002)[:k] + tone(f, seg, (1, .4, .2), detune=-0.003)[:k]
        chord *= adsr(k, a=0.6, d=0.4, s=0.8, r=0.5) / (len(ch) * 2)
        place(out, chord * 0.55, t)
        # bass
        bass = tone(midi(m["root"] - 12 + ch[0]), seg, (1, .3))[:k] * adsr(k, 0.05, 0.3, 0.6, 0.3)
        place(out, bass * 0.32, t)
        t += bar
        ci += 1
    out = lowpass(out, 2600)
    if m.get("drone"):
        d = tone(midi(m["root"] - 12), dur, (1, .5, .3))[:n] + tone(midi(m["root"] - 5), dur, (1, .3))[:n]
        out += lowpass(d, 400) * 0.18 * (0.7 + 0.3 * np.sin(np.linspace(0, dur * 0.6, n)))
    if m.get("arp"):
        t, i = bar, 0
        while t < dur - 0.2:
            ch = m["chords"][int(t // bar) % len(m["chords"])]
            note = m["root"] + 24 + ch[i % len(ch)] + (12 if i % 8 >= 6 else 0)
            p = tone(midi(note), 0.6, (1, .3, .1))[: int(0.6 * SR)] * np.exp(-np.linspace(0, 7, int(0.6 * SR)))
            place(out, p * 0.10, t)
            t += beat / 2
            i += 1
    if m.get("sparse"):
        for t in np.arange(bar * 0.5, dur - 1, beat * 3):
            ch = m["chords"][int(t // bar) % len(m["chords"])]
            note = m["root"] + 24 + ch[int(rng.integers(len(ch)))]
            p = tone(midi(note), 1.6, (1, .25, .08))[: int(1.6 * SR)] * np.exp(-np.linspace(0, 5, int(1.6 * SR)))
            place(out, p * 0.12, t)
    if m.get("pulse"):
        t = bar
        while t < dur - 0.1:
            ch = m["chords"][int(t // bar) % len(m["chords"])]
            k = int(beat / 2 * SR)
            p = lowpass(tone(midi(m["root"] - 12 + ch[0]), beat / 2, (1, .6, .4, .3))[:k] * np.exp(-np.linspace(0, 6, k)), 700)
            place(out, p * 0.22, t)
            t += beat / 2
    if m.get("kick"):
        t = bar * 2
        while t < dur - 0.3:
            k = int(0.35 * SR)
            tt = np.arange(k) / SR
            f = 45 + 75 * np.exp(-tt * 30)
            kick = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt * 9)
            place(out, kick * 0.30, t)
            t += beat * 2
    if m.get("tick"):
        t = bar
        while t < dur - 0.1:
            k = int(0.02 * SR)
            click = rng.standard_normal(k) * np.exp(-np.linspace(0, 8, k))
            place(out, click * 0.05, t)
            t += beat
    if m.get("bells"):
        for t in np.arange(bar, dur - 2, bar * 2):
            ch = m["chords"][int(t // bar) % len(m["chords"])]
            place(out, bell(midi(m["root"] + 36 + ch[-1]), 2.5) * 0.06, t)
    out = reverb(out, 2.6, 0.32, seed)
    # fade in/out
    fi, fo = int(1.2 * SR), int(1.5 * SR)
    out[:fi] *= np.linspace(0, 1, fi)
    out[-fo:] *= np.linspace(1, 0, fo)
    return out / (np.abs(out).max() + 1e-9) * 0.5


# ---------------- sound effects ----------------
def bell(f, dur):
    k = int(dur * SR)
    t = np.arange(k) / SR
    s = sum(a * np.sin(2 * np.pi * f * p * t) * np.exp(-t * d) for p, a, d in [(1, 1, 2.2), (2.76, .5, 3.5), (5.4, .25, 5), (8.93, .12, 7)])
    return s * np.minimum(1, t * 200)


def sfx(kind, seed=0):
    rng = np.random.default_rng(seed)
    if kind == "whoosh":
        k = int(0.5 * SR)
        x = rng.standard_normal(k)
        env = np.sin(np.linspace(0, np.pi, k)) ** 2
        X = np.fft.rfft(x)
        f = np.fft.rfftfreq(k, 1 / SR)
        X *= np.exp(-((f - 1800) / 1500) ** 2)
        return np.fft.irfft(X, k) * env * 0.9
    if kind == "impact":
        k = int(1.2 * SR)
        t = np.arange(k) / SR
        f = 38 + 80 * np.exp(-t * 18)
        boom = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2)
        hit = lowpass(rng.standard_normal(k) * np.exp(-t * 30), 1500) * 0.6
        return reverb(boom + hit, 1.8, 0.25) * 0.9
    if kind == "riser":
        k = int(1.4 * SR)
        t = np.arange(k) / SR
        f = 200 * 2 ** (t * 2.2)
        tone_ = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3
        noise = rng.standard_normal(k) * 0.4
        env = (t / t[-1]) ** 2
        return lowpass(tone_ + noise, 6000) * env * 0.6
    if kind == "ding":
        out = bell(1567.98, 1.6) * 0.35
        place(out, bell(2093.0, 1.4) * 0.2, 0.0)
        return out
    if kind == "logo":  # sonic signature: a short gold chime arpeggio
        out = np.zeros(int(2.2 * SR))
        for i, n in enumerate([73, 77, 80, 85]):
            place(out, bell(midi(n), 1.8) * (0.32 - i * 0.04), i * 0.09)
        return reverb(out, 2.0, 0.3)
    if kind == "tick":
        k = int(0.03 * SR)
        return rng.standard_normal(k) * np.exp(-np.linspace(0, 9, k)) * 0.5
    if kind == "cash":
        out = np.zeros(int(1.0 * SR))
        place(out, sfx("tick", 1) * 1.5, 0)
        place(out, bell(2637.0, 0.9) * 0.4, 0.06)
        return out
    if kind == "reveal":  # upward shimmer for a reveal
        out = np.zeros(int(1.6 * SR))
        for i, n in enumerate([84, 88, 91, 96]):
            place(out, bell(midi(n), 1.2) * 0.16, i * 0.05)
        place(out, sfx("whoosh", seed) * 0.35, 0.0)
        return reverb(out, 1.6, 0.3)
    if kind == "suspense":  # low swell before a decision
        k = int(1.8 * SR)
        t = np.arange(k) / SR
        sub = np.sin(2 * np.pi * 55 * t) * 0.5 + np.sin(2 * np.pi * 82.4 * t) * 0.25
        noise = lowpass(rng.standard_normal(k), 900) * 0.4
        return (sub + noise) * (t / t[-1]) ** 1.6 * 0.6
    if kind == "outro":  # descending gold chime: the brand signature in reverse
        out = np.zeros(int(2.6 * SR))
        for i, n in enumerate([85, 80, 77, 73]):
            place(out, bell(midi(n), 2.0) * (0.22 + i * 0.03), i * 0.12)
        place(out, sfx("impact", seed) * 0.25, 0.4)
        return reverb(out, 2.2, 0.35)
    return np.zeros(10)


# ---------------- ambience (one bed per location) ----------------
AMBIENCE = {"skyline": "city", "site": "city", "tower": "city", "street": "rain", "office": "office", "boardroom": "office",
            "bank": "office", "loft": "office", "cafe": "room", "apartment": "room", "penthouse": "room", "void": None}


def ambience(kind, dur, seed=0):
    rng = np.random.default_rng(seed)
    n = int(dur * SR)
    if not kind or n <= 0:
        return np.zeros(max(n, 1))
    if kind == "city":  # distant traffic rumble with passing swells
        base = lowpass(np.cumsum(rng.standard_normal(n)) / 400, 250)
        base = base / (np.abs(base).max() + 1e-9) * 0.5
        for _ in range(max(1, int(dur / 4))):
            k = int(rng.uniform(2.0, 3.5) * SR)
            swell = lowpass(rng.standard_normal(k), 700) * np.sin(np.linspace(0, np.pi, k)) ** 2 * 0.25
            place(base, swell, rng.uniform(0, max(0.1, dur - 2)))
        out = base
    elif kind == "rain":
        out = rng.standard_normal(n)
        X = np.fft.rfft(out); f = np.fft.rfftfreq(n, 1 / SR)
        X *= np.clip((f - 1500) / 3000, 0, 1) * np.exp(-f / 9000)
        out = np.fft.irfft(X, n) * 0.6
    elif kind == "office":  # air conditioning hum and the odd keystroke
        t = np.arange(n) / SR
        out = lowpass(rng.standard_normal(n), 1800) * 0.18 + np.sin(2 * np.pi * 60 * t) * 0.03
        for _ in range(int(dur * 1.2)):
            place(out, sfx("tick", int(rng.integers(1000))) * 0.10, rng.uniform(0, dur))
    else:  # room tone with soft clinks (cafe, apartment, penthouse)
        out = lowpass(rng.standard_normal(n), 1200) * 0.16
        for _ in range(max(1, int(dur / 5))):
            place(out, bell(rng.uniform(2400, 3400), 0.5) * 0.05, rng.uniform(0, dur))
    fade = min(int(0.3 * SR), n // 3)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    return out / (np.abs(out).max() + 1e-9) * 0.35


# ---------------- mix ----------------
def write_wav(path, sig):
    import soundfile as sf
    sf.write(path, np.clip(sig, -1, 1).astype(np.float32), SR)


def mix(voice, music, effects, out_path, duck=0.6, amb=None):
    n = max(len(voice), len(music), len(effects))
    v = np.zeros(n); v[:len(voice)] = voice
    m = np.zeros(n); m[:len(music)] = music
    e = np.zeros(n); e[:len(effects)] = effects
    # duck music under the voice
    hop = SR // 50
    k = int(np.ceil(n / hop))
    pad = np.zeros(k * hop); pad[:n] = np.abs(v)
    act = (pad.reshape(k, hop).mean(axis=1) > 0.01).astype(float)
    ker = np.ones(12) / 12
    act = np.convolve(act, ker, mode="same").clip(0, 1)
    gain = 1 - duck * np.repeat(act, hop)[:n]
    a = np.zeros(n)
    if amb is not None:
        a[:min(n, len(amb))] = amb[:n]
    total = v * 1.0 + m * 0.42 * gain + e * 0.55 + a * 0.30
    raw = out_path.replace(".m4a", "_raw.wav")
    write_wav(raw, total / (np.abs(total).max() + 1e-9) * 0.9)
    # two-pass loudness normalisation (accurate on short videos too)
    r = subprocess.run(["ffmpeg", "-i", raw, "-af", "loudnorm=I=-14:TP=-2.5:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-2.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:"
          f"measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", af,
                    "-ar", "48000", "-c:a", "aac", "-b:a", "192k", out_path], check=True)
    return out_path
