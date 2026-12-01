"""POWER & CAPITAL renderer.

    python3 power-and-capital/engine/render_pc.py power-and-capital/scripts/<file>.json OUTDIR

Writes OUTDIR/video.mp4, cover.jpg, contact.jpg and qc.json.
Reuses Money Behind's engine read-only (frame capture, subtitle timing, voice model, music synth, mix) without
changing a line of it: Money Behind keeps working exactly as before. Nothing from Money Behind's universe
(characters, sets, voices, music moods, sounds, end cards) is used here, and the QC refuses it if it appears.
"""
import asyncio, html, json, os, re, string, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PC = os.path.dirname(HERE)
REPO = os.path.dirname(PC)
sys.path.insert(0, os.path.join(REPO, "engine"))
sys.path.insert(0, HERE)
import audio                                    # noqa: E402  (shared, unchanged)
from render import chunk_words, word_times, capture, probe, loudness, FPS, W, H, SAFE   # noqa: E402
import geo                                      # noqa: E402
from speak_it import speakable as speakable_it  # noqa: E402
from voice_pc import VoiceSmooth                 # noqa: E402

BRAND = json.load(open(os.path.join(PC, "brand.json")))
C = BRAND["colors"]
GAP, LEAD, TAIL = 0.12, 0.22, 0.4

UI = {
    "it": dict(fatti="Fatti", analisi="Analisi", scenari="Scenari", src="Fonte", srcs="Fonti", disc="Non è consulenza finanziaria.",
               follow="Segui per capire cosa c'è dietro le notizie", tag=BRAND["tagline"]["it"], alt="oppure", summary="In sintesi",
               of="di"),
    "en": dict(fatti="Facts", analisi="Analysis", scenari="Scenarios", src="Source", srcs="Sources", disc="Not financial advice.",
               follow="Follow to understand the forces behind the news", tag=BRAND["tagline"]["en"], alt="or", summary="In short",
               of="of"),
}

# ---------------------------------------------------------------- audio identity (in-process only)
audio.MOODS.setdefault("pc_news", dict(root=50, chords=[[0, 3, 7, 10], [-4, 0, 3, 7], [-7, -3, 0, 5], [-2, 2, 5, 9]], bpm=96,
                                       arp=False, kick=False, pulse=True, tick=True, bells=False, drone=True))
audio.MOODS.setdefault("pc_breaking", dict(root=48, chords=[[0, 3, 7], [1, 5, 8], [0, 3, 7], [-2, 2, 5]], bpm=112,
                                           arp=False, kick=True, pulse=True, tick=True, bells=False, drone=True))


def sting(kind="open", seed=0):
    """POWER & CAPITAL sonic mark: a low struck fifth with a single high bell (no Money Behind chime)."""
    SR = audio.SR
    d = 2.2
    k = int(d * SR)
    t = np.arange(k) / SR
    rng = np.random.default_rng(seed)
    low = audio.tone(audio.midi(38), d, (1, .55, .3, .15))[:k] * np.exp(-t * 1.6)
    fifth = audio.tone(audio.midi(45), d, (1, .4, .2))[:k] * np.exp(-t * 2.0)
    hit = audio.lowpass(rng.standard_normal(k) * np.exp(-t * 40), 2200) * 0.5
    out = 0.55 * low + 0.35 * fifth + hit
    if kind == "open":
        audio.place(out, audio.bell(audio.midi(81), 1.6) * 0.18, 0.05)
    elif kind == "end":
        audio.place(out, audio.bell(audio.midi(74), 1.8) * 0.16, 0.12)
    elif kind == "alert":
        for i in range(3):
            audio.place(out, audio.tone(audio.midi(84), 0.09, (1, .3))[: int(0.09 * SR)] * 0.12, 0.05 + i * 0.16)
    return audio.reverb(out, 2.0, 0.28, seed) * 0.9


class VoicePC(audio.Voice):
    """Same Kokoro model; picks the phonemizer language from the voice name (if_/im_ = Italian)."""

    def _say(self, text, voice, speed=1.0):
        lang = "it" if voice[:2] in ("if", "im") else ("en-gb" if voice.startswith("b") else "en-us")
        a, sr = self.k.create(text, voice=voice, speed=speed, lang=lang)
        a = np.asarray(a, dtype=np.float32)
        idx = np.where(np.abs(a) > 0.01)[0]
        if len(idx):
            a = a[max(0, idx[0] - int(0.03 * sr)): idx[-1] + int(0.08 * sr)]
        x = np.arange(len(a) * audio.SR // sr) * (sr / audio.SR)
        return np.interp(x, np.arange(len(a)), a).astype(np.float32)


def speakable(text, lang):
    if lang == "it":
        return speakable_it(text)
    return audio.speakable(text.replace("€", "EUR "))


def esc(s):
    return html.escape(str(s), quote=True)


# ---------------------------------------------------------------- timeline
def build_timeline(ep, voice):
    lang = ep["edition"]
    hooked = (ep["scenes"][0].get("graphic") or {}).get("type") == "hook"
    # one place decides the pace of every video: brand.json voice_speed (a script can only override it with "speed_lock")
    base_speed = ep.get("speed", 1.0) if ep.get("speed_lock") else BRAND.get("voice_speed", {}).get(lang, ep.get("speed", 1.0))
    scenes, vtrack, subs, events = [], [], [], [("sting_alert" if ep.get("breaking") else "sting_open", 0.0)]
    if hooked:
        events.append(("impact", 0.02))
    t = 0.0
    for si, sc in enumerate(ep["scenes"]):
        start = t
        lt = LEAD if si else (0.1 if hooked else 0.35)
        lines = []
        is_hook = (sc.get("graphic") or {}).get("type") == "hook"
        hook_words = []
        items = []
        for ln in sc.get("lines", []):
            ln = {"text": ln} if isinstance(ln, str) else ln
            toks = ln["text"].split()
            items.append(dict(keys={i for i, tk in enumerate(toks) if "*" in tk},
                              clean=" ".join(tk.replace("*", "") for tk in toks),
                              v=ln.get("voice", sc.get("voice", ep["voice"])),
                              sp=ln.get("speed", sc.get("speed", base_speed)),
                              say=ln.get("say")))
            items[-1]["spoken"] = items[-1]["say"] or speakable(items[-1]["clean"], lang)
        groups = []                      # consecutive lines with the same voice and speed are spoken in one pass
        for it in items:
            if groups and (groups[-1][0]["v"], groups[-1][0]["sp"]) == (it["v"], it["sp"]) and hasattr(voice, "say_lines"):
                groups[-1].append(it)
            else:
                groups.append([it])
        for grp in groups:
            if hasattr(voice, "say_lines"):
                sig, segs = voice.say_lines([it["spoken"] for it in grp], grp[0]["v"], speed=grp[0]["sp"])
            else:
                sig = voice.say(grp[0]["spoken"], grp[0]["v"], speed=grp[0]["sp"])
                segs = [(0.0, len(sig) / audio.SR)]
            g0 = start + lt
            vtrack.append((g0, sig))
            for it, (a0, a1) in zip(grp, segs):
                ls, d, clean, keys = g0 + a0, a1 - a0, it["clean"], it["keys"]
                lines.append(dict(start=round(ls, 3), end=round(ls + d, 3), text=clean, spoken=it["spoken"], dur=round(d, 2)))
                idx = 0
                for ws in word_times(chunk_words(clean, max_chars=22, max_words=4), ls, d):
                    for w in ws:
                        if idx in keys or re.search(r"\d", w["w"]):
                            w["k"] = 1
                        idx += 1
                    if is_hook:
                        if hook_words and ws is not None and idx - len(ws) == 0:
                            ws[0]["br"] = 1          # each hook sentence starts on its own line
                        hook_words.extend(ws)
                    else:
                        subs.append(dict(start=ws[0]["s"], end=ws[-1]["e"], label="", words=ws))
            lt += len(sig) / audio.SR + GAP
        dur = max(lt - GAP + TAIL + sc.get("hold", 0), sc.get("min_sec", 0), 3.2 if sc.get("type") == "end" else 1.8)
        end = start + dur
        g = sc.get("graphic")
        if g:
            g = dict(g)
            g.setdefault("at", 0.25)
            if is_hook:
                g["at"] = 0.0
                g["words"] = hook_words
            ty = g["type"]
            if ty == "stat":
                events.append(("ding", start + g["at"] + g.get("dur", 1.2)))
            elif ty in ("bars", "points", "source"):
                n = len(g.get("items") or g.get("points") or [])
                for i in range(n):
                    events.append(("tick", start + g["at"] + 0.35 + i * 0.45))
            elif ty == "timeline":
                for i in range(len(g["items"])):
                    events.append(("tick", start + g["at"] + 0.3 + i * g.get("step", 0.55)))
            elif ty == "map":
                events.append(("reveal", start + g["at"] + 0.2))
            elif ty == "headline" and g.get("alert"):
                events.append(("riser", max(0.0, start + g["at"] - 0.3)))
        if si > 0:
            events.append(("whoosh", start - 0.08))
        if sc.get("type") == "end":
            events.append(("sting_end", start + 0.15))
        scenes.append(dict(i=si, start=round(start, 3), end=round(end, 3), layer=sc.get("layer"), chapter=sc.get("chapter"),
                           graphic=g, type=sc.get("type", "story"), lines=lines,
                           camera=sc.get("camera", "punch" if is_hook else "push")))
        t = end
    return dict(total=round(t, 3), scenes=scenes, subs=subs), vtrack, events


# ---------------------------------------------------------------- graphics
def fmt_num_py(v, dec, lang):
    s = f"{abs(v):,.{dec}f}"
    if lang == "it":
        s = s.replace(",", "§").replace(".", ",").replace("§", ".")
    return ("−" if v < 0 else "") + s


def src_line(g, research, lang):
    ids = g.get("src")
    if not ids:
        return ""
    ids = [ids] if isinstance(ids, str) else ids
    labels = [research["by_id"][i]["label"][lang] for i in ids]
    word = UI[lang]["src"] if len(labels) == 1 else UI[lang]["srcs"]
    return f'<div class="src">{word}: {esc("; ".join(labels))}</div>'


def graphic_html(g, si, research, lang):
    t = g["type"]
    src = src_line(g, research, lang)
    head = f'<div class="g-title">{esc(g["title"])}</div>' if g.get("title") else ""
    tone = C["red"] if g.get("tone") == "red" else C["white"]
    if t == "hook":
        k = f'<div class="hk-k">{esc(g["kicker"])}</div>' if g.get("kicker") else ""
        words = "".join(("<br>" if w.get("br") else "") + f'<span class="hw{" key" if w.get("k") else ""}" data-i="{i}">{esc(w["w"])}</span> '
                        for i, w in enumerate(g.get("words", [])))
        return f'<div class="gfx g-hook" data-g="{si}">{k}<div class="hk-t">{words}</div>{src}</div>'
    if t == "headline":
        k = f'<div class="hl-k">{esc(g["kicker"])}</div>' if g.get("kicker") else ""
        sub = f'<div class="hl-s">{esc(g["sub"])}</div>' if g.get("sub") else ""
        return f'<div class="gfx g-hl" data-g="{si}">{k}<div class="hl-b">{esc(g["big"])}</div><div class="hl-rule"></div>{sub}{src}</div>'
    if t == "stat":
        return (f'<div class="gfx g-stat" data-g="{si}">{head}<div class="st-n" style="color:{tone}" data-v="{g["value"]}" data-from="{g.get("from", 0)}" '
                f'data-dec="{g.get("decimals", 0)}" data-pre="{esc(g.get("prefix", ""))}" data-suf="{esc(g.get("suffix", ""))}">'
                f'{esc(g.get("prefix", ""))}{fmt_num_py(float(g["value"]), g.get("decimals", 0), lang)}{esc(g.get("suffix", ""))}</div>'
                f'<div class="st-l">{esc(g.get("label", ""))}</div>{src}</div>')
    if t == "bars":
        mx = max(abs(float(i["value"])) for i in g["items"]) or 1
        rows = "".join(
            f'<div class="bar"><div class="bar-l">{esc(i["label"])}</div><div class="bar-t"><div class="bar-f" data-w="{abs(float(i["value"])) / mx * 100:.1f}" '
            f'style="background:{C["red"] if i.get("tone") == "red" else (C["gold"] if i.get("tone") == "gold" else "#C9CCD2")}"></div></div>'
            f'<div class="bar-v">{esc(i.get("display", i["value"]))}</div></div>' for i in g["items"])
        return f'<div class="gfx g-bars" data-g="{si}">{head}{rows}{src}</div>'
    if t == "timeline":
        rows = "".join(f'<div class="tl-i {esc(i.get("state", "done"))}"><div class="tl-d">{esc(i["date"])}</div><div class="tl-t">{esc(i["text"])}</div></div>'
                       for i in g["items"])
        return f'<div class="gfx g-tl" data-g="{si}" data-step="{g.get("step", 0.55)}">{head}<div class="tl">{rows}</div>{src}</div>'
    if t == "map":
        body, n = geo.europe_map(g["highlight"], 850, g.get("height", 600), focus=g.get("focus"), labels=g.get("labels"))
        big = (f'<div class="mp-row"><div class="mp-n">{esc(g["big"])}</div><div class="mp-l">{esc(g.get("label", ""))}</div></div>'
               if g.get("big") else "")
        return (f'<div class="gfx g-map" data-g="{si}" data-n="{n}">{head}<svg viewBox="0 0 850 {g.get("height", 600)}" width="850" '
                f'height="{g.get("height", 600)}">{body}</svg>{big}{src}</div>')
    if t == "source":
        pts = "".join(f'<div class="doc-p">{esc(p)}</div>' for p in g["points"])
        return (f'<div class="gfx g-doc" data-g="{si}"><div class="doc-kind">{esc(g["kind"])}</div><div class="doc-iss">{esc(g["issuer"])}</div>'
                f'<div class="doc-meta">{esc(g["date"])} &nbsp;&nbsp; {esc(g["domain"])}</div><div class="doc-title">{esc(g["doc_title"])}</div>'
                f'<div class="doc-lab">{UI[lang]["summary"]}</div>{pts}</div>')
    if t == "paths":
        A, B = g["a"], g["b"]
        return (f'<div class="gfx g-paths" data-g="{si}">{head}'
                f'<div class="path"><div class="pa-h">{esc(A["if"])}</div><div class="pa-b">{esc(A["then"])}</div></div>'
                f'<div class="pa-or">{UI[lang]["alt"]}</div>'
                f'<div class="path"><div class="pa-h">{esc(B["if"])}</div><div class="pa-b">{esc(B["then"])}</div></div>{src}</div>')
    if t == "points":
        rows = "".join(f'<div class="pt"><span class="pt-m"></span><span>{esc(p)}</span></div>' for p in g["items"])
        return f'<div class="gfx g-pts" data-g="{si}">{head}{rows}{src}</div>'
    if t == "agenda":
        rows = "".join(f'<div class="ag-i"><div class="ag-h">{esc(i["time"])}</div><div class="ag-t"><b>{esc(i["what"])}</b>'
                       + (f'<span>{esc(i["note"])}</span>' if i.get("note") else "") + '</div></div>' for i in g["items"])
        dense = " dense" if len(g["items"]) > 3 else ""
        return f'<div class="gfx g-ag{dense}" data-g="{si}">{head}{rows}{src}</div>'
    raise ValueError(f"unknown graphic type {t}")


CSS = string.Template(r"""
@font-face{font-family:'Source Serif 4';src:url(file://$fonts/SourceSerif4.ttf);font-weight:200 900}
@font-face{font-family:'Source Serif 4';font-style:italic;src:url(file://$fonts/SourceSerif4-Italic.ttf);font-weight:200 900}
@font-face{font-family:Plex;src:url(file://$fonts/IBMPlexSansCondensed-Regular.ttf);font-weight:400}
@font-face{font-family:Plex;src:url(file://$fonts/IBMPlexSansCondensed-Medium.ttf);font-weight:500}
@font-face{font-family:Plex;src:url(file://$fonts/IBMPlexSansCondensed-SemiBold.ttf);font-weight:600}
@font-face{font-family:Plex;src:url(file://$fonts/IBMPlexSansCondensed-Bold.ttf);font-weight:700}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:${W}px;height:${H}px;background:$graphite;overflow:hidden}
#stage{position:absolute;inset:0;overflow:hidden;background:$graphite;font-family:Plex,sans-serif;color:$white}
#bg{position:absolute;left:-260px;top:250px;width:1700px;height:860px;opacity:.55}
#bg svg{width:100%;height:100%} #bg path{fill:#1B1E23;stroke:#2A2E36;stroke-width:1.2}
#grid{position:absolute;inset:0;background-image:linear-gradient(#ffffff06 1px,transparent 1px),linear-gradient(90deg,#ffffff06 1px,transparent 1px);background-size:90px 90px}
#vig{position:absolute;inset:0;background:radial-gradient(ellipse 90% 70% at 40% 40%,transparent 45%,rgba(8,9,11,.75) 100%),linear-gradient(to bottom,rgba(10,11,13,.7) 0,transparent 13%,transparent 60%,rgba(10,11,13,.85) 86%)}
#brand{position:absolute;left:70px;top:172px;display:flex;align-items:center;gap:18px}
#brand .bb{width:4px;height:40px;background:$accent}
#brand .wm{font-family:'Source Serif 4';font-weight:620;font-size:31px;letter-spacing:3px;color:$white}
#show{position:absolute;left:92px;top:222px;font-family:Plex;font-weight:600;font-size:27px;letter-spacing:2px;color:$accent_l}
#show span{color:$muted;font-weight:500;letter-spacing:.5px;margin-left:14px}
#chap{position:absolute;left:92px;top:268px;display:flex;gap:10px}
#chap i{display:block;width:56px;height:5px;background:#353A43;border-radius:3px}
#chap i.on{background:$white} #chap i.done{background:#80858F}
.scene{position:absolute;inset:0;display:none}
.layer{position:absolute;left:70px;top:316px;display:flex;align-items:center;gap:14px;font-family:Plex;font-weight:600;font-size:30px;letter-spacing:1px;color:$white}
.layer i{display:block;width:20px;height:20px}
.layer.fatti i{background:$white} .layer.analisi i{background:$gold} .layer.scenari i{border:3px solid $gold_l}
.layer.analisi{color:$gold_l} .layer.scenari{color:$gold_l}
.gfx{position:absolute;left:70px;width:850px;top:372px}
.g-title{font-family:'Source Serif 4';font-weight:560;font-size:58px;line-height:1.12;margin-bottom:30px;color:$white}
.src{margin-top:30px;font-size:28px;color:$muted;font-weight:500;line-height:1.3}
.g-hl{top:360px}
.hk-k{font-family:Plex;font-weight:600;font-size:34px;color:$accent_l;letter-spacing:1px;margin-bottom:24px}
.hk-t{font-family:'Source Serif 4';font-weight:660;font-size:118px;line-height:1.04;letter-spacing:-1.5px;color:$white}
.hk-t .hw{display:inline-block;opacity:0} .hk-t .key{color:$accent_l}
.hl-k{font-family:Plex;font-weight:600;font-size:34px;color:$accent_l;letter-spacing:1px;margin-bottom:22px}
.hl-b{font-family:'Source Serif 4';font-weight:640;font-size:118px;line-height:1.02;letter-spacing:-1.5px;color:$white}
.hl-rule{height:4px;width:0;background:$accent;margin:34px 0 26px}
.hl-s{font-family:'Source Serif 4';font-style:italic;font-size:48px;line-height:1.18;color:#D3D5DA}
.st-n{font-family:'Source Serif 4';font-weight:640;font-size:290px;line-height:.95;letter-spacing:-6px}
.st-l{font-size:50px;line-height:1.2;color:#D3D5DA;margin-top:22px;font-weight:500}
.bar{display:grid;grid-template-columns:300px 1fr 185px;align-items:center;gap:20px;margin:34px 0}
.bar-l{font-size:40px;line-height:1.1;font-weight:500;color:#E4E5E8}
.bar-t{height:44px;background:#262A31} .bar-f{height:100%;width:0}
.bar-v{font-family:'Source Serif 4';font-weight:640;font-size:58px;text-align:right;opacity:0}
.tl{position:relative;padding-left:46px;border-left:3px solid $gold}
.tl-i{position:relative;margin:0 0 34px;opacity:0}
.tl-i:before{content:'';position:absolute;left:-58px;top:10px;width:21px;height:21px;border-radius:50%;background:$graphite;border:3px solid $gold_l}
.tl-i.now:before{background:$gold_l} .tl-i.next:before{border-style:dashed}
.tl-d{font-weight:600;font-size:36px;color:$gold_l;letter-spacing:.5px}
.tl-t{font-family:'Source Serif 4';font-size:50px;line-height:1.14;color:$white;margin-top:4px}
.tl-i.next .tl-t{color:#C8CBD1;font-style:italic}
.g-map svg{display:block} .cty{fill:#22262D;stroke:#3A3F48;stroke-width:1} .cty.hl{fill:#E9E7E1;fill-opacity:0}
.mk circle{fill:$red} .mk text{font-family:Plex;font-weight:600;font-size:30px;fill:$white}
.mp-row{display:flex;align-items:baseline;gap:24px;margin-top:6px}
.mp-n{font-family:'Source Serif 4';font-weight:640;font-size:130px;line-height:1}
.mp-l{font-size:42px;line-height:1.15;color:#D3D5DA;font-weight:500}
.g-doc{background:$panel;border:1px solid $line;border-top:5px solid $accent;padding:40px 44px 44px}
.doc-kind{font-size:28px;color:$muted;font-weight:500;letter-spacing:.5px}
.doc-iss{font-family:'Source Serif 4';font-weight:640;font-size:58px;line-height:1.05;margin-top:8px}
.doc-meta{font-size:28px;color:$muted;margin-top:12px}
.doc-title{font-family:'Source Serif 4';font-style:italic;font-size:40px;line-height:1.15;color:#E4E5E8;margin-top:26px;padding-bottom:26px;border-bottom:1px solid $line}
.doc-lab{font-weight:600;font-size:28px;color:$accent_l;margin:26px 0 8px}
.doc-p{font-family:'Source Serif 4';font-size:48px;line-height:1.18;margin:14px 0;opacity:0}
.path{border:3px dashed #6B707A;padding:30px 36px;opacity:0}
.pa-h{font-weight:600;font-size:38px;color:$gold_l;line-height:1.2}
.pa-b{font-family:'Source Serif 4';font-size:58px;line-height:1.12;margin-top:10px}
.pa-or{font-family:'Source Serif 4';font-style:italic;font-size:40px;color:$muted;margin:18px 0 18px 36px;opacity:0}
.pt{display:flex;gap:26px;align-items:flex-start;font-family:'Source Serif 4';font-size:58px;line-height:1.14;margin:0 0 40px;opacity:0}
.pt-m{flex:0 0 20px;height:20px;margin-top:24px;background:$accent}
.ag-i{display:grid;grid-template-columns:190px 1fr;gap:26px;padding:32px 0;border-top:1px solid $line;opacity:0}
.ag-i:last-child{border-bottom:1px solid $line}
.dense .ag-i{padding:20px 0} .dense .ag-t b{font-size:48px} .dense .ag-t span{font-size:31px;margin-top:4px} .dense .ag-h{font-size:58px}
.ag-h{font-family:'Source Serif 4';font-weight:640;font-size:64px;line-height:1;color:$accent_l}
.ag-t b{display:block;font-family:'Source Serif 4';font-weight:560;font-size:52px;line-height:1.12}
.ag-t span{display:block;font-size:34px;color:$muted;margin-top:8px;line-height:1.25}
.endcard{position:absolute;left:70px;width:850px;top:340px}
.ec-wm{font-family:'Source Serif 4';font-weight:660;font-size:96px;line-height:1;letter-spacing:2px}
.ec-tag{font-family:'Source Serif 4';font-style:italic;font-size:46px;color:#D3D5DA;margin-top:18px}
.ec-rule{height:4px;width:160px;background:$accent;margin:40px 0 34px}
.ec-lab{font-weight:600;font-size:28px;color:$accent_l;letter-spacing:.5px}
.ec-src{font-size:31px;line-height:1.35;color:#E4E5E8;margin-top:10px}
.ec-disc{font-size:28px;color:$muted;margin-top:26px}
.ec-cta{display:inline-block;margin-top:40px;font-weight:600;font-size:36px;border:3px solid $white;padding:16px 36px}
#sub{position:absolute;left:70px;right:140px;top:1232px;text-align:left}
#subtxt{font-family:Plex;font-weight:700;font-size:70px;line-height:1.08;color:$white;text-shadow:0 4px 18px rgba(0,0,0,.85),0 0 3px #000}
#subtxt .w{opacity:.92} #subtxt .key{color:$accent_l} #subtxt .on{opacity:1;text-decoration:underline;text-decoration-color:$accent;text-decoration-thickness:7px;text-underline-offset:12px}
#grain{position:absolute;inset:-64px;background-image:url($noise);opacity:.04;mix-blend-mode:overlay}
#fade{position:absolute;inset:0;background:#000;opacity:0}
""")

JS = r"""
const TL = __DATA__;
const ease = p => p<=0?0:p>=1?1:1-Math.pow(1-p,3);
const easeIO = p => p<=0?0:p>=1?1:(p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2);
function fmt(v, dec){ let s = Math.abs(v).toFixed(dec); let [a,b] = s.split('.');
  if (TL.lang==='it'){ a = a.replace(/\B(?=(\d{3})+(?!\d))/g,'.'); return (v<0?'−':'')+a+(b?','+b:''); }
  a = a.replace(/\B(?=(\d{3})+(?!\d))/g,','); return (v<0?'−':'')+a+(b?'.'+b:''); }
const scenesEl = TL.scenes.map(s => document.getElementById('s'+s.i));
const subTxt = document.getElementById('subtxt'); let lastSub = -1;
function fitHeadlines(){ document.querySelectorAll('.hl-b').forEach(e=>{ let fs = 104; while (e.scrollHeight > 600 && fs > 64){ fs -= 4; e.style.fontSize = fs+'px'; } });
  document.querySelectorAll('.hk-t').forEach(e=>{ let fs = 118; while (e.scrollHeight > 640 && fs > 64){ fs -= 4; e.style.fontSize = fs+'px'; } }); }
function fitIn(el, b, room){ el.querySelectorAll('.hl-b').forEach(e=>{ let fs = parseFloat(getComputedStyle(e).fontSize); while ((e.scrollHeight > 600 || b.offsetHeight > room) && fs > 64){ fs -= 4; e.style.fontSize = fs+'px'; } });
  el.querySelectorAll('.hk-t').forEach(e=>{ let fs = parseFloat(getComputedStyle(e).fontSize); while ((e.scrollHeight > 640 || b.offsetHeight > room) && fs > 64){ fs -= 4; e.style.fontSize = fs+'px'; } }); }
function place(el){ if (el.dataset.placed) return; const b = el.querySelector('.gfx') || el.querySelector('.endcard'); if (!b) return;
  fitIn(el, b, 1180 - 372 - 16);
  const top0 = 372, bottom = 1180, h = b.offsetHeight; const top = top0 + Math.max(0, (bottom - top0 - h) * 0.42);
  b.style.top = top + 'px'; const ly = el.querySelector('.layer'); if (ly) ly.style.top = (top - 58) + 'px'; el.dataset.placed = 1; }
function setTime(t){
  let si = TL.scenes.findIndex(s => t>=s.start && t<s.end); if (si<0) si = TL.scenes.length-1;
  const s = TL.scenes[si], el = scenesEl[si];
  scenesEl.forEach((e,i)=>{ e.style.display = i===si?'block':'none'; });
  const lt = t - s.start, dur = s.end - s.start, p = lt/dur;
  // background drift and gentle push on content
  document.getElementById('bg').style.transform = `translateX(${-t*2.2}px) scale(${1+.0006*t})`;
  const push = s.camera==='still' ? 1 : (s.camera==='punch' ? 1.07 - .07*ease(lt/.4) + .015*easeIO(p) : 1 + .025*easeIO(p));
  el.style.transform = `scale(${push})`; el.style.transformOrigin = '30% 35%';
  const q0 = ease(lt/.35); el.style.opacity = si===0 ? 1 : .25 + .75*q0;
  // chapter strip
  document.querySelectorAll('#chap i').forEach((c,i)=>{ c.className = (s.chapter && i+1===s.chapter)?'on':((s.chapter && i+1<s.chapter)?'done':''); });
  document.getElementById('chap').style.opacity = s.chapter ? 1 : 0;
  const ly = el.querySelector('.layer'); if (ly){ const q = ease((lt-.05)/.3); ly.style.opacity = q; ly.style.transform = `translateX(${(1-q)*-20}px)`; }
  const g = s.g, ge = el.querySelector('.gfx');
  place(el);
  if (g && ge){
    const gl = lt - g.at, inq = ease(gl/.4);
    ge.style.opacity = inq; ge.style.transform = `translateY(${(1-inq)*36}px)`;
    if (g.type==='hook'){ ge.style.opacity = 1; ge.style.transform = 'none';
      ge.querySelectorAll('.hw').forEach(sp=>{ const w = g.words[+sp.dataset.i]; const q = ease((t - w.s + .06)/.14);
        sp.style.opacity = q; sp.style.transform = `translateY(${(1-q)*22}px)`; }); }
    if (g.type==='headline'){ const r = ge.querySelector('.hl-rule'); r.style.width = (easeIO((gl-.25)/.6)*240)+'px';
      const sb = ge.querySelector('.hl-s'); if (sb) sb.style.opacity = ease((gl-.55)/.4); }
    if (g.type==='stat'){ const n = ge.querySelector('.st-n'); const q = easeIO((gl-.1)/(g.dur||1.2));
      const v = +n.dataset.from + (+n.dataset.v - +n.dataset.from)*q; n.textContent = n.dataset.pre + fmt(v, +n.dataset.dec) + n.dataset.suf; }
    if (g.type==='bars'){ ge.querySelectorAll('.bar').forEach((b,i)=>{ const q = easeIO((gl-.3-i*.45)/.8);
      b.querySelector('.bar-f').style.width = (q*+b.querySelector('.bar-f').dataset.w)+'%'; b.querySelector('.bar-v').style.opacity = ease((gl-.6-i*.45)/.3); }); }
    if (g.type==='timeline'){ const st = +ge.dataset.step; ge.querySelectorAll('.tl-i').forEach((it,i)=>{ const q = ease((gl-.3-i*st)/.35); it.style.opacity=q; it.style.transform=`translateX(${(1-q)*24}px)`; }); }
    if (g.type==='map'){ const n = +ge.dataset.n; ge.querySelectorAll('.cty.hl').forEach(c=>{ const k = +c.dataset.k; const q = ease((gl-.2-k*(1.1/Math.max(1,n)))/.25); c.style.fillOpacity = (q*.92).toFixed(3); });
      const r = ge.querySelector('.mp-row'); if (r) r.style.opacity = ease((gl-1.2)/.4); ge.querySelectorAll('.mk').forEach(m=> m.style.opacity = ease((gl-1.0)/.3)); }
    if (g.type==='source'){ ge.querySelectorAll('.doc-p').forEach((it,i)=>{ const q = ease((gl-.6-i*.9)/.35); it.style.opacity=q; it.style.transform=`translateY(${(1-q)*16}px)`; }); }
    if (g.type==='paths'){ const ps = ge.querySelectorAll('.path'); ps.forEach((it,i)=>{ const q = ease((gl-.2-i*1.4)/.4); it.style.opacity=q; it.style.transform=`translateY(${(1-q)*20}px)`; });
      ge.querySelector('.pa-or').style.opacity = ease((gl-1.2)/.3); }
    if (g.type==='points'){ const its = ge.querySelectorAll('.pt'); const span = Math.max(.7,(dur-g.at-.8)/its.length);
      its.forEach((it,i)=>{ const q = ease((gl-.15-i*span)/.35); it.style.opacity=q; it.style.transform=`translateX(${(1-q)*24}px)`; }); }
    if (g.type==='agenda'){ const its = ge.querySelectorAll('.ag-i'); const span = Math.max(.6,(dur-g.at-.8)/its.length);
      its.forEach((it,i)=>{ const q = ease((gl-.15-i*span)/.35); it.style.opacity=q; it.style.transform=`translateY(${(1-q)*18}px)`; }); }
  }
  if (!g) place(el);
  const ec = el.querySelector('.endcard'); if (ec){ const q = ease((lt-.1)/.5); ec.style.opacity = q; ec.style.transform = `translateY(${(1-q)*24}px)`; }
  let k = -1; for (let i=0;i<TL.subs.length;i++){ const sb = TL.subs[i]; if (t >= sb.start-.04 && t < sb.end+.12){ k = i; } }
  if (k!==lastSub){ lastSub = k; if (k<0){ subTxt.innerHTML=''; }
    else { const sb = TL.subs[k]; subTxt.innerHTML = sb.words.map((w,i)=>`<span class="w${w.k?' key':''}">${w.w}</span>`).join(' '); } }
  if (k>=0){ const sb = TL.subs[k]; subTxt.querySelectorAll('.w').forEach((sp,i)=>{ const w = sb.words[i]; sp.classList.toggle('on', t>=w.s-.03 && t<w.e+.05); }); }
  document.getElementById('grain').style.backgroundPosition = `${(Math.floor(t*10)*73)%256}px ${(Math.floor(t*10)*151)%256}px`;
  const endFade = TL.total - t; document.getElementById('fade').style.opacity = endFade < .35 ? (1-endFade/.35)*.9 : 0;
}
function qcBoxes(){
  const out = []; const sel = ['#sub','#brand','#show','.scene[style*="block"] .layer','.scene[style*="block"] .gfx','.scene[style*="block"] .endcard'];
  for (const q of sel){ document.querySelectorAll(q).forEach(e => { const r = e.getBoundingClientRect(); if (r.width===0) return;
    const over = [...e.querySelectorAll('*')].some(c => c.scrollWidth > c.clientWidth + 2 && getComputedStyle(c).overflow==='hidden');
    out.push({sel:q, x:r.left, y:r.top, r:r.right, b:r.bottom, over}); }); }
  // a graphic must end above the subtitles
  document.querySelectorAll('.scene[style*="block"] .gfx, .scene[style*="block"] .endcard').forEach(e=>{ const r = e.getBoundingClientRect();
    if (r.bottom > 1222) out.push({sel:'overlaps subtitles', x:r.left, y:r.top, r:r.right, b:r.bottom, over:true}); });
  return out;
}
fitHeadlines();
window.setTime = setTime; window.qcBoxes = qcBoxes;
"""


def page_html(ep, tl, research):
    lang = ep["edition"]
    from PIL import Image
    import io, base64
    rng = np.random.default_rng(7)
    bio = io.BytesIO()
    Image.fromarray((rng.random((256, 256)) * 255).astype(np.uint8), "L").save(bio, "PNG")
    noise = "data:image/png;base64," + base64.b64encode(bio.getvalue()).decode()
    accent = C["red"] if ep.get("breaking") else C["gold"]
    accent_l = "#E0766A" if ep.get("breaking") else C["gold_light"]
    css = CSS.substitute(fonts=os.path.join(REPO, "fonts", "pc"), W=W, H=H, graphite=C["graphite"], panel=C["panel"], line=C["line"],
                         white=C["white"], muted=C["muted"], gold=C["gold"], gold_l=C["gold_light"], red=C["red"],
                         accent=accent, accent_l=accent_l, noise=noise)
    scenes_html = []
    for sc in tl["scenes"]:
        parts = []
        if sc["layer"]:
            parts.append(f'<div class="layer {sc["layer"]}"><i></i>{UI[lang][sc["layer"]]}</div>')
        if sc["graphic"]:
            parts.append(graphic_html(sc["graphic"], sc["i"], research, lang))
        if sc["type"] == "end":
            e = ep["end"]
            srcs = "<br>".join(esc(research["by_id"][i]["label"][lang]) for i in e["sources"])
            parts.append(f'<div class="endcard"><div class="ec-wm">POWER &amp; CAPITAL</div><div class="ec-tag">{esc(UI[lang]["tag"])}</div>'
                         f'<div class="ec-rule"></div><div class="ec-lab">{UI[lang]["srcs"]}</div><div class="ec-src">{srcs}</div>'
                         f'<div class="ec-disc">{UI[lang]["disc"]}</div><div class="ec-cta">{esc(e.get("cta", UI[lang]["follow"]))}</div></div>')
        scenes_html.append(f'<div class="scene" id="s{sc["i"]}">{"".join(parts)}</div>')
    nchap = max([s["chapter"] or 0 for s in tl["scenes"]] + [0])
    data = dict(total=tl["total"], subs=tl["subs"], lang=lang,
                scenes=[dict(i=s["i"], start=s["start"], end=s["end"], g=s["graphic"], chapter=s["chapter"], camera=s["camera"]) for s in tl["scenes"]])
    bg = geo.world_background(1700, 860)
    return ('<!doctype html><html><head><meta charset="utf-8"><style>' + css + '</style></head><body><div id="stage">'
            + f'<div id="bg"><svg viewBox="0 0 1700 860">{bg}</svg></div><div id="grid"></div><div id="vig"></div>'
            + "".join(scenes_html)
            + f'<div id="brand"><div class="bb"></div><div class="wm">POWER &amp; CAPITAL</div></div>'
            + f'<div id="show">{esc(ep["show"])}<span>{esc(ep["dateline"])}</span></div>'
            + f'<div id="chap">{"".join("<i></i>" for _ in range(nchap))}</div>'
            + '<div id="sub"><div id="subtxt"></div></div><div id="grain"></div><div id="fade"></div>'
            + '</div><script>' + JS.replace("__DATA__", json.dumps(data)) + '</script></body></html>')


# ---------------------------------------------------------------- research + checks
def load_research(ep):
    r = json.load(open(os.path.join(REPO, ep["research"])))
    r["by_id"] = {s["id"]: s for s in r["sources"]}
    return r


def editorial_checks(ep, research, tl):
    """Checks specific to a news brand. Every failure is a blocker."""
    from urllib.parse import urlparse
    checks = []
    lang = ep["edition"]
    reg = json.load(open(os.path.join(PC, "sources", "registry.json")))
    allowed = {}
    for tier, groups in reg["tiers"].items():
        for grp in groups.values():
            for name, doms in grp.items():
                for d in doms:
                    allowed[d] = int(tier)
    bad_src, tiers = [], []
    for s in research["sources"]:
        host = urlparse(s["url"]).netloc.lower().replace("www.", "")
        url = s["url"].lower()
        cands = [(len(d), tv) for d, tv in allowed.items() if not d.startswith("(") and (host.endswith(d) or d in url)]
        tier = max(cands)[1] if cands else None  # the most specific match wins (e.g. Radiocor pages on borsaitaliana.it)
        if tier is None or tier != s["tier"]:
            bad_src.append(f'{s["id"]} ({host}, declared tier {s["tier"]}, registry {tier})')
        tiers.append(tier)
        for key in ("name", "url", "published", "event_date", "retrieved", "claims", "status", "access"):
            if not s.get(key):
                bad_src.append(f'{s["id"]} missing {key}')
    checks.append(("sources in registry, complete records", not bad_src, "; ".join(bad_src)))
    checks.append(("at least one Tier 1 source", 1 in tiers, ""))
    used = set()
    missing = []
    for i, sc in enumerate(ep["scenes"]):
        g = sc.get("graphic") or {}
        ids = g.get("src") or []
        ids = [ids] if isinstance(ids, str) else ids
        used |= set(ids)
        if sc.get("layer") == "fatti" and not ids and not sc.get("src_ok"):
            missing.append(f"scene {i}")
        for x in ids:
            if x not in research["by_id"]:
                missing.append(f"scene {i}: unknown source {x}")
            elif research["by_id"][x]["status"] not in ("verificata", "verified"):
                missing.append(f"scene {i}: source {x} is {research['by_id'][x]['status']}")
    for x in ep["end"]["sources"]:
        if x not in research["by_id"]:
            missing.append(f"end card: unknown source {x}")
    checks.append(("every Fatti scene cites a verified source", not missing, "; ".join(missing)))
    checks.append(("sources listed on the end card and in the caption", bool(ep["end"]["sources"]) and
                   all(research["by_id"][x]["label"][lang].split(",")[0] in ep["caption"] for x in ep["end"]["sources"] if x in research["by_id"]), ""))
    # language
    words = " ".join([l["text"] for s in tl["scenes"] for l in s["lines"]] + [json.dumps(s.get("graphic") or {}, ensure_ascii=False) for s in ep["scenes"]]
                     + [ep["caption"]]).lower()
    toks = re.findall(r"[a-zàèéìòù']+", words)
    it_sw = sum(t in {"il", "la", "di", "che", "e", "è", "per", "non", "un", "una", "del", "della", "le", "si", "con", "più", "sono", "alla", "nel"} for t in toks)
    en_sw = sum(t in {"the", "of", "and", "to", "is", "in", "that", "for", "with", "on", "are", "it", "this", "by", "from", "was"} for t in toks)
    ok_lang = (it_sw > 3 * max(1, en_sw)) if lang == "it" else (en_sw > 3 * max(1, it_sw))
    checks.append((f"single language ({lang})", ok_lang, f"it={it_sw} en={en_sw}"))
    # hedged scenarios
    hedge = {"it": r"\b(se|potrebbe|potrebbero|possibile|ipotesi|dipende|scenari|oppure)\b", "en": r"\b(if|could|might|may|possible|depends|or)\b"}[lang]
    unhedged = [f"scene {i}" for i, sc in enumerate(ep["scenes"]) if sc.get("layer") == "scenari" and not re.search(
        hedge, " ".join((l if isinstance(l, str) else l["text"]) for l in sc.get("lines", [])).lower() + " " + json.dumps(sc.get("graphic") or {}, ensure_ascii=False).lower())]
    checks.append(("scenarios worded as uncertain", not unhedged, "; ".join(unhedged)))
    # hook and structure (editorial.md, "Hook e struttura")
    first = ep["scenes"][0]
    fg = first.get("graphic") or {}
    checks.append(("opens with a kinetic hook scene that cites a source", fg.get("type") == "hook" and bool(fg.get("src")), ""))
    l0 = tl["scenes"][0]["lines"][0] if tl["scenes"][0]["lines"] else None
    checks.append(("first sentence ends within ~3 s", bool(l0) and l0["end"] <= 3.6, f'{l0["end"] if l0 else "-"} s'))
    banned = {"it": ["buongiorno", "buonasera", "ciao", "benvenut", "oggi parliamo", "ecco le ultime notizie", "ecco la giornata",
                     "in questo video", "ultim'ora", "le notizie di oggi"],
              "en": ["good morning", "good evening", "hello", "hi everyone", "welcome", "today we", "here are", "here's",
                     "in this video", "breaking from", "breaking news", "today's news"]}[lang]
    opening = " ".join(l["text"] for l in tl["scenes"][0]["lines"]).lower()
    hit = [b for b in banned if opening.startswith(b) or (" " + b) in (" " + opening)]
    checks.append(("no greeting, channel intro or generic opener", not hit, ", ".join(hit)))
    techniques = {"frase ad effetto", "domanda provocatoria", "numero sorprendente", "rivelazione inaspettata", "contrasto", "conseguenza diretta"}
    tech = ep.get("hook_technique")
    checks.append(("hook technique declared", tech in techniques, str(tech)))
    order = {"THE DAILY BRIEF": 1, "BREAKING NOW": 2, "THE DAILY RECAP": 3}
    me = (ep["date"], order.get(ep["show"], 9))
    prev = None
    sd = os.path.join(PC, "scripts")
    for f in os.listdir(sd):
        try:
            o = json.load(open(os.path.join(sd, f)))
        except Exception:
            continue
        if o.get("edition") != lang or not o.get("hook_technique"):
            continue
        k = (o.get("date", ""), order.get(o.get("show"), 9))
        if k < me and (prev is None or k > prev[0]):
            prev = (k, o["hook_technique"])
    checks.append(("opening technique differs from the previous video", prev is None or prev[1] != tech, f"previous: {prev[1] if prev else '-'}"))
    end = [sc for sc in ep["scenes"] if sc.get("type") == "end"]
    end_text = " ".join((l if isinstance(l, str) else l["text"]) for sc in end for l in sc.get("lines", []))
    clo = ep.get("closing")
    checks.append(("closing: memorable line, question or call to comment", clo in ("frase", "domanda", "commento") and bool(end_text)
                   and (clo != "domanda" or "?" in end_text), str(clo)))
    review = ep.get("hook_review") or {}
    keys = ["cattura", "motivo_3s", "specifico", "curiosita", "nulla_di_superfluo", "fonti_verificate", "finale"]
    missing_r = [k for k in keys if review.get(k) is not True]
    checks.append(("hook review passed (7 questions)", not missing_r, ", ".join(missing_r)))
    # no Money Behind universe
    mb = json.load(open(os.path.join(REPO, "universe", "characters.json")))
    names = set()
    for cid, c in mb.items():
        if cid.startswith("_") or not isinstance(c, dict):
            continue
        for k in ("name", "short"):
            if c.get(k):
                names.add(str(c[k]).lower())
    names |= {"goldmere", "money behind", "whitlock row", "harbor street", "north quay", "old market", "gold hill", "the spire"}
    blob = json.dumps(ep, ensure_ascii=False).lower()
    hits = sorted(n for n in names if len(n) > 3 and re.search(r"\b" + re.escape(n) + r"\b", blob))
    hits += [k for k in ("cast", "set") if any(k in sc for sc in ep["scenes"])]
    checks.append(("no Money Behind characters, places or sets", not hits, ", ".join(hits)))
    # voices
    mb_voices = {c.get("voice") for c in mb.values() if isinstance(c, dict)}
    used_v = {ep["voice"]} | {l.get("voice") for sc in ep["scenes"] for l in sc.get("lines", []) if isinstance(l, dict) and l.get("voice")}
    checks.append(("voice not used by Money Behind", not (used_v & mb_voices), ", ".join(sorted(used_v & mb_voices))))
    return checks


def run(ep_path, outdir):
    os.makedirs(outdir, exist_ok=True)
    ep = json.load(open(ep_path))
    research = load_research(ep)
    voice = VoiceSmooth()
    tl, vtrack, events = build_timeline(ep, voice)
    total = tl["total"]
    n = int(total * audio.SR) + audio.SR
    vbuf = np.zeros(n, dtype=np.float32)
    for t0, sig in vtrack:
        audio.place(vbuf, sig, t0)
    music = audio.score(ep.get("mood", "pc_news"), total + 0.5, seed=7)
    fx = np.zeros(n)
    for name, at in events:
        sig = sting(name.split("_")[1], int(at * 10)) if name.startswith("sting_") else audio.sfx(name, seed=int(at * 10)) * (0.5 if name == "tick" else 1)
        audio.place(fx, sig, max(0.0, at))
    audio_path = audio.mix(vbuf, music, fx, os.path.join(outdir, "audio.m4a"), duck=0.65)

    page = os.path.join(outdir, "page.html")
    open(page, "w").write(page_html(ep, tl, research))
    cover_at = ep.get("cover_at", 1.2)
    samples = {"cover": round(round(cover_at * FPS) / FPS, 4)}
    for sc in tl["scenes"]:
        samples[f"scene{sc['i']:02d}"] = round(round((sc["start"] + (sc["end"] - sc["start"]) * 0.8) * FPS) / FPS, 4)
    files, stills, boxes = asyncio.run(capture(page, tl, outdir, samples))
    lst = os.path.join(outdir, "scenes.txt")
    open(lst, "w").write("".join(f"file '{os.path.basename(f)}'\n" for f in files))
    silent = os.path.join(outdir, "video_silent.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True, cwd=outdir)
    final = os.path.join(outdir, "video.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", audio_path, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "copy", "-shortest", "-movflags", "+faststart", final], check=True)
    for name, jpg in stills.items():
        open(os.path.join(outdir, f"{name}.jpg"), "wb").write(jpg)
    from PIL import Image
    imgs = [os.path.join(outdir, f"scene{sc['i']:02d}.jpg") for sc in tl["scenes"] if os.path.exists(os.path.join(outdir, f"scene{sc['i']:02d}.jpg"))]
    cols = min(5, len(imgs)); rows = (len(imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 360, rows * 640), "black")
    for i, pth in enumerate(imgs):
        sheet.paste(Image.open(pth).resize((360, 640)), ((i % cols) * 360, (i // cols) * 640))
    sheet.save(os.path.join(outdir, "contact.jpg"), quality=88)

    checks = []
    pr = probe(final)
    vs = [s for s in pr["streams"] if s["codec_type"] == "video"][0]
    dur = float(pr["format"]["duration"])
    num, den = (int(x) for x in vs["r_frame_rate"].split("/"))
    lo, hi = ep.get("duration_range", [20, 90])
    checks.append(("size 1080x1920", vs["width"] == W and vs["height"] == H, f'{vs["width"]}x{vs["height"]}'))
    checks.append(("30 fps", abs(num / den - FPS) < 0.01, f"{num / den:.2f}"))
    checks.append((f"duration {lo}-{hi} s", lo <= dur <= hi, f"{dur:.1f}s"))
    checks.append(("audio track", any(s["codec_type"] == "audio" for s in pr["streams"]), ""))
    li, tp = loudness(final)
    checks.append(("loudness -16..-12 LUFS", -16 <= li <= -12, f"{li:.1f} LUFS"))
    checks.append(("true peak < -1 dB", tp < -1.0, f"{tp:.1f} dBTP"))
    short = [l["text"] for s in tl["scenes"] for l in s["lines"] if l["dur"] < 0.3]
    checks.append(("every line voiced", not short, "; ".join(short)))
    bad = []
    for name, bx in boxes.items():
        for b in bx:
            if b["sel"] == "#sub" and b["b"] - b["y"] < 5:
                continue
            if b["sel"] != "overlaps subtitles" and (b["x"] < SAFE["left"] - 1 or b["r"] > SAFE["right"] + 1 or b["y"] < SAFE["top"] - 1 or b["b"] > SAFE["bottom"] + 1):
                bad.append(f'{name}:{b["sel"]} [{b["x"]:.0f},{b["y"]:.0f},{b["r"]:.0f},{b["b"]:.0f}]')
            if b["over"]:
                bad.append(f'{name}:{b["sel"]} overflow/overlap [{b["y"]:.0f}-{b["b"]:.0f}]')
    checks.append(("text inside safe zones, no overlap", not bad, "; ".join(bad[:8])))
    checks += editorial_checks(ep, research, tl)
    passed = all(c[1] for c in checks)
    qc = dict(passed=passed, brand="power-and-capital", edition=ep["edition"], show=ep["show"], risk=ep["risk"],
              duration=round(dur, 2), loudness=li, true_peak=tp, cover_offset_ms=int(cover_at * 1000),
              checks=[dict(name=c[0], ok=bool(c[1]), detail=c[2]) for c in checks],
              editorial_score=ep.get("qc_score"),
              lines=[dict(scene=s["i"], layer=s["layer"], text=l["text"], spoken=l["spoken"], sec=l["dur"]) for s in tl["scenes"] for l in s["lines"]])
    json.dump(qc, open(os.path.join(outdir, "qc.json"), "w"), indent=2, ensure_ascii=False)
    for f in files + [silent, lst, audio_path.replace(".m4a", "_raw.wav")]:
        if os.path.exists(f):
            os.remove(f)
    print(json.dumps(dict(passed=passed, duration=round(dur, 1), failed=[c[0] + ": " + c[2] for c in checks if not c[1]]), indent=1, ensure_ascii=False))
    return qc


def preview(ep_path, outdir, times=None):
    """Full-size stills at chosen times (default: 80% into each scene), no audio or video. Uses cached voice."""
    os.makedirs(outdir, exist_ok=True)
    ep = json.load(open(ep_path))
    research = load_research(ep)
    tl, _, _ = build_timeline(ep, VoiceSmooth())
    page = os.path.join(outdir, "page.html")
    open(page, "w").write(page_html(ep, tl, research))
    times = times or [round(s["start"] + (s["end"] - s["start"]) * 0.8, 2) for s in tl["scenes"]]

    async def go():
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
            pg = await b.new_page(viewport={"width": W, "height": H})
            await pg.goto("file://" + page)
            await pg.evaluate("document.fonts.ready")
            await pg.wait_for_timeout(200)
            for t in times:
                await pg.evaluate(f"setTime({t})")
                await pg.screenshot(path=os.path.join(outdir, f"prev_{t:06.2f}.jpg"), type="jpeg", quality=88)
            await b.close()
    asyncio.run(go())
    return tl


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[3] == "--preview":
        preview(sys.argv[1], sys.argv[2])
    else:
        run(sys.argv[1], sys.argv[2])
