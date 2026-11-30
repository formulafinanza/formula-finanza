"""Money Behind renderer.

    python3 engine/render.py episode.json OUTDIR

Produces in OUTDIR: episode.mp4 (1080x1920, 30 fps, voice + original score + SFX + burnt-in subtitles),
cover.jpg, contact.jpg (one frame per scene), qc.json (automatic technical checks).
Uses only free, open-source tools: Kokoro-82M (voice), NumPy (music/SFX), Chrome headless via Playwright (frames), FFmpeg.
"""
import asyncio, html, json, os, re, shutil, subprocess, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import audio
from cast import character_svg, load_bible
from sets import layers as set_layers, W as SW, H as SH

FPS, W, H = 30, 1080, 1920
SAFE = dict(left=60, top=165, right=W - 140, bottom=H - 410)  # clear of TikTok / Reels buttons and captions
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
GOLD, GOLD_L, RED = "#C9A54C", "#E8CF8A", "#C2553F"
GAP, LEAD, TAIL = 0.16, 0.22, 0.45


def esc(s):
    return html.escape(str(s), quote=True)


def rich(s):
    """Allow <em> in titles only."""
    return esc(s).replace("&lt;em&gt;", "<em>").replace("&lt;/em&gt;", "</em>")


# ---------------------------------------------------------------- timeline
def chunk_words(text, max_chars=24, max_words=5):
    words = re.sub(r"<[^>]+>", "", text).split()
    chunks, cur = [], []
    for w in words:
        trial = " ".join(cur + [w])
        if cur and (len(trial) > max_chars or len(cur) >= max_words):
            chunks.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.!?;:]$", w) and len(cur) >= 2:
            chunks.append(cur); cur = []
    if cur:
        chunks.append(cur)
    return chunks


def word_times(chunks, start, dur):
    weights = []
    for ch in chunks:
        for w in ch:
            weights.append(len(w) + 2 + (4 if re.search(r"[.!?]$", w) else 2 if re.search(r"[,;:]$", w) else 0))
    total = sum(weights) or 1
    t, i, out = start, 0, []
    for ch in chunks:
        ws = []
        for w in ch:
            d = dur * weights[i] / total
            ws.append(dict(w=w, s=round(t, 3), e=round(t + d, 3)))
            t += d; i += 1
        out.append(ws)
    return out


def build_timeline(ep, bible, voice, workdir):
    scenes, voice_track, subs, events = [], [], [], [("logo", 0.0)]
    t = 0.0
    for si, sc in enumerate(ep["scenes"]):
        start = t
        lt = LEAD if si else 0.12
        lines = []
        for li, ln in enumerate(sc.get("lines", [])):
            who = ln.get("who", "narrator")
            vname = bible[who]["voice"] if who in bible else bible["narrator"]["voice"]
            spoken = ln.get("say") or audio.speakable(ln["text"])
            sig = voice.say(spoken, vname, speed=ln.get("speed", sc.get("speed", ep.get("speed", 1.1))))
            d = len(sig) / audio.SR
            ls = start + lt
            voice_track.append((ls, sig))
            env = audio.envelope(sig, FPS)
            lines.append(dict(who=who, start=round(ls, 3), end=round(ls + d, 3), expr=ln.get("expr"), env=env,
                              text=ln["text"], spoken=spoken, dur=round(d, 2)))
            label = bible[who]["short"].upper() if who in bible and who != "narrator" else ""
            for ws in word_times(chunk_words(ln["text"]), ls, d):
                subs.append(dict(start=ws[0]["s"], end=ws[-1]["e"], label=label, words=ws))
            lt += d + GAP
        dur = max(lt - GAP + TAIL + sc.get("hold", 0), sc.get("min_sec", 0), 2.2 if sc.get("type") == "end" else 1.6)
        end = start + dur
        g = sc.get("graphic")
        if g:
            g = dict(g); g.setdefault("at", 0.35)
            if g["type"] == "stamp":
                events.append(("impact", start + g["at"]))
            if g["type"] == "stat":
                events.append(("ding", start + g["at"] + g.get("dur", 1.3)))
            if g["type"] == "compare":
                events.append(("reveal", start + g["at"] + 1.1))
            if g["type"] in ("line",) and g.get("tone") == "red":
                events.append(("riser", max(start, start + g["at"] - 0.2)))
        title = sc.get("title")
        if title and si == 0:
            events.append(("impact", start + 0.05))
        if sc.get("type") == "end":
            events.append(("outro", start + 0.1))
        if si > 0 and sc.get("transition", "whip") == "whip":
            events.append(("whoosh", start - 0.12))
        for fx in sc.get("sfx", []):
            name, at = (fx, 0.2) if isinstance(fx, str) else (fx["name"], fx.get("at", 0.2))
            events.append((name, start + at))
        scenes.append(dict(i=si, start=round(start, 3), end=round(end, 3), camera=sc.get("camera", "push"),
                           transition=sc.get("transition", "whip" if si else "cut"), lines=lines, graphic=g,
                           title=title, set=sc.get("set", "void"), cast=sc.get("cast", []), type=sc.get("type", "story"),
                           next=sc.get("next"), layout=sc.get("layout"), sides=sc.get("sides")))
        t = end
    return dict(total=round(t, 3), scenes=scenes, subs=subs), voice_track, events


# ---------------------------------------------------------------- html
def fmt_money_js():
    return r"""
function fmtNum(v, dec){ const s = Math.abs(v).toFixed(dec); const [a,b] = s.split('.');
  const w = a.replace(/\B(?=(\d{3})+(?!\d))/g, ','); return (v<0?'−':'') + w + (b ? '.'+b : ''); }"""


def graphic_html(g, si):
    t = g["type"]
    tone = RED if g.get("tone") == "red" else GOLD
    src = f'<div class="src">Source: {esc(g["source"])}</div>' if g.get("source") else ""
    head = f'<div class="g-title">{rich(g["title"])}</div>' if g.get("title") else ""
    if t == "stat":
        return (f'<div class="card g g-stat" data-g="{si}">{head}<div class="g-num" style="color:{tone}" data-v="{g["value"]}" '
                f'data-from="{g.get("from", 0)}" data-dec="{g.get("decimals", 0)}" data-pre="{esc(g.get("prefix", ""))}" '
                f'data-suf="{esc(g.get("suffix", ""))}">{esc(g.get("prefix", ""))}0</div>'
                f'<div class="g-rule" style="background:{tone}"></div><div class="g-label">{rich(g.get("label", ""))}</div>{src}</div>')
    if t == "bars":
        mx = max(abs(float(i["value"])) for i in g["items"]) or 1
        rows = "".join(
            f'<div class="bar"><div class="bar-l">{rich(i["label"])}</div><div class="bar-t"><div class="bar-f" data-w="{abs(float(i["value"])) / mx * 100:.1f}" '
            f'style="background:{RED if i.get("tone") == "red" else ("#5A564E" if i.get("tone") == "grey" else GOLD)}"></div></div>'
            f'<div class="bar-v">{esc(i.get("display", i["value"]))}</div></div>' for i in g["items"])
        return f'<div class="card g g-bars" data-g="{si}">{head}{rows}{src}</div>'
    if t == "line":
        pts = [float(p) for p in g["points"]]
        lo, hi = min(pts), max(pts)
        lo, hi = (lo - 1, hi + 1) if hi == lo else (lo, hi)
        cw, ch = 820, 420
        xy = [(40 + i * (cw - 80) / (len(pts) - 1), 30 + (hi - p) / (hi - lo) * (ch - 70)) for i, p in enumerate(pts)]
        poly = " ".join(f"{x:.1f},{y:.1f}" for x, y in xy)
        labels = "".join(f'<text x="{xy[i][0]:.0f}" y="{ch - 4}" text-anchor="middle" class="ax">{esc(l)}</text>'
                         for i, l in enumerate(g.get("labels", [])) if i < len(xy))
        endlab = (f'<text x="{min(xy[-1][0], cw - 60):.0f}" y="{max(26, xy[-1][1] - 22):.0f}" text-anchor="end" class="endlab" '
                  f'fill="{tone}">{esc(g["end_label"])}</text>' if g.get("end_label") else "")
        return (f'<div class="card g g-line" data-g="{si}">{head}<svg viewBox="0 0 {cw} {ch}" width="{cw}" height="{ch}">'
                f'<line x1="40" x2="{cw - 40}" y1="{ch - 40}" y2="{ch - 40}" stroke="#3A372F" stroke-width="2"/>'
                f'<polyline class="ln" points="{poly}" fill="none" stroke="{tone}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>'
                f'<circle class="dot" cx="{xy[-1][0]:.1f}" cy="{xy[-1][1]:.1f}" r="13" fill="{tone}"/>{labels}{endlab}</svg>{src}</div>')
    if t == "sheet":
        cols = g["cols"]
        hl = g.get("hl")
        cells = "".join(f'<div class="sh-h">{esc(c)}</div>' for c in [""] + cols)
        for r, row in enumerate(g["rows"]):
            cells += f'<div class="sh-n">{r + 1}</div>' + "".join(
                f'<div class="sh-c{" sh-hl" if hl and hl[0] == r and hl[1] == c else ""}" data-r="{r}">{esc(v)}</div>' for c, v in enumerate(row))
        return (f'<div class="card g g-sheet" data-g="{si}">{head}<div class="sh-fx"><span>fx</span><b class="sh-f" data-f="{esc(g.get("formula", ""))}"></b></div>'
                f'<div class="sh-grid" style="grid-template-columns:70px repeat({len(cols)},1fr)">{cells}</div>'
                f'<div class="sh-res">{rich(g.get("result", ""))}</div>{src}</div>')
    if t in ("equation", "list"):
        items = g.get("steps") or g.get("items")
        cls = "eq" if t == "equation" else "li"
        rows = "".join(f'<div class="{cls}">{rich(s)}</div>' for s in items)
        return f'<div class="card g g-{cls}" data-g="{si}">{head}{rows}{src}</div>'
    if t == "stamp":
        return f'<div class="g g-stamp" data-g="{si}" style="color:{tone};border-color:{tone}">{esc(g["text"])}</div>'
    if t == "compare":
        L, R = g["left"], g["right"]
        return (f'<div class="card g g-cmp" data-g="{si}">{head}<div class="cmp">'
                f'<div class="cmp-c"><div class="cmp-l">{rich(L["label"])}</div><div class="cmp-v" style="color:{GOLD}">{esc(L["value"])}</div><div class="cmp-s">{rich(L.get("sub", ""))}</div></div>'
                f'<div class="cmp-vs">vs</div>'
                f'<div class="cmp-c"><div class="cmp-l">{rich(R["label"])}</div><div class="cmp-v" style="color:{RED if R.get("tone") == "red" else "#F5F3EE"}">{esc(R["value"])}</div><div class="cmp-s">{rich(R.get("sub", ""))}</div></div>'
                f'</div>{src}</div>')
    return ""


def page_html(ep, tl, bible):
    font_dir = os.path.join(REPO, "fonts")
    series = esc(ep["series"])
    tag = esc(ep["label"]) if ep.get("label") else (f'{series} · EP {ep["episode"]}' if ep.get("episode") else series)
    disclaimer = "Fictional story · Real finance" if ep.get("fictional", True) else "Real companies · Official data"
    rng = np.random.default_rng(5)
    noise = (rng.random((256, 256)) * 255).astype(np.uint8)
    from PIL import Image
    import io, base64
    bio = io.BytesIO(); Image.fromarray(noise, "L").save(bio, "PNG")
    noise_uri = "data:image/png;base64," + base64.b64encode(bio.getvalue()).decode()

    scenes_html = []
    for sc in tl["scenes"]:
        defs, far, mid, near = set_layers(sc["set"])
        has_g = bool(sc["graphic"] and sc["graphic"]["type"] != "stamp") or bool(sc["title"])
        cast_html = []
        n = len(sc["cast"])
        for ci, c in enumerate(sc["cast"]):
            exprs = [c.get("expr", "neutral")] + [l["expr"] for l in sc["lines"] if l["who"] == c["id"] and l.get("expr")]
            exprs = list(dict.fromkeys(exprs))
            variants = "".join(f'<div class="var" data-e="{e}">{character_svg(c["id"], e, uid=f"s{sc["i"]}c{ci}{e}", bible=bible, flip=c.get("flip", False))}</div>' for e in exprs)
            pos = c.get("pos") or ("center" if n == 1 else ("left" if ci == 0 else "right"))
            size = "duo" if sc.get("layout") == "split" else ("small" if has_g else ("duo" if n > 1 else "solo"))
            cast_html.append((size, f'<div class="cast {size} {pos}" data-id="{c["id"]}" data-def="{exprs[0]}">{variants}</div>'))
        gh = graphic_html(sc["graphic"], sc["i"]) if sc["graphic"] else ""
        th = ""
        if sc["title"]:
            T = sc["title"]
            th = (f'<div class="title" data-s="{sc["i"]}">' + (f'<div class="t-k">{rich(T["kicker"])}</div>' if T.get("kicker") else "")
                  + f'<div class="t-b">{rich(T.get("big", ""))}</div>' + (f'<div class="t-s">{rich(T["sub"])}</div>' if T.get("sub") else "") + '</div>')
        splith = ""
        if sc.get("layout") == "split":
            L, R = (sc.get("sides") or ["", ""])[:2]
            splith = (f'<div class="split-div"></div><div class="side side-l">{rich(L)}</div><div class="side side-r">{rich(R)}</div>')
        endh = ""
        if sc["type"] == "end":
            nx = sc.get("next") or {}
            endh = (f'<div class="endcard"><div class="mono"><span class="m">M</span><span class="b">B</span></div>'
                    f'<div class="e-k">{rich(nx.get("kicker", "Next episode"))}</div><div class="e-t">{rich(nx.get("title", ""))}</div>'
                    f'<div class="e-f">Follow Money Behind</div></div>')
        scenes_html.append(
            f'<div class="scene" id="s{sc["i"]}">'
            f'<div class="lay far"><svg viewBox="0 0 {SW} {SH}" width="{SW}" height="{SH}"><defs>{defs}</defs>{far}</svg></div>'
            f'<div class="lay mid"><svg viewBox="0 0 {SW} {SH}" width="{SW}" height="{SH}"><defs>{defs}</defs>{mid}</svg></div>'
            f'<div class="lay castl">{"".join(h for z, h in cast_html if z != "small" and sc.get("layout") != "split")}</div>'
            f'<div class="lay near"><svg viewBox="0 0 {SW} {SH}" width="{SW}" height="{SH}"><defs>{defs}</defs>{near}</svg></div>'
            f'<div class="lay castf">{"".join(h for z, h in cast_html if z == "small" or sc.get("layout") == "split")}</div>'
            f'<div class="shade"></div>{splith}{th}{gh}{endh}</div>')

    data = dict(total=tl["total"], subs=tl["subs"],
                scenes=[dict(i=s["i"], start=s["start"], end=s["end"], camera=s["camera"], transition=s["transition"],
                             g=s["graphic"], title=bool(s["title"]),
                             lines=[dict(who=l["who"], start=l["start"], end=l["end"], expr=l["expr"], env=l["env"]) for l in s["lines"]])
                        for s in tl["scenes"]])
    css = f"""
@font-face{{font-family:Lora;src:url(file://{font_dir}/Lora.ttf)}}
@font-face{{font-family:Lora;font-style:italic;src:url(file://{font_dir}/Lora-Italic.ttf)}}
@font-face{{font-family:Archivo;src:url(file://{font_dir}/Archivo.ttf)}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{W}px;height:{H}px;background:#000;overflow:hidden}}
#stage{{position:absolute;inset:0;overflow:hidden;background:#000;font-family:Archivo,sans-serif;color:#F5F3EE}}
.scene{{position:absolute;inset:0;display:none;overflow:hidden}}
.lay{{position:absolute;left:{(W - SW) / 2}px;top:{(H - SH) / 2}px;width:{SW}px;height:{SH}px;transform-origin:50% 45%}}
.lay svg{{display:block}}
.castl .cast,.castf .cast{{position:absolute;transform-origin:50% 100%;-webkit-mask-image:linear-gradient(to bottom,#000 72%,transparent 97%)}}
.cast .var{{position:absolute;inset:0;display:none}} .cast .var svg{{width:100%;height:100%}}
.cast.solo{{width:780px;height:1300px;left:{SW / 2 - 390}px;top:{(H - SH) / 2 * -1 + 300}px}}
.cast.duo{{width:610px;height:1017px;top:{(H - SH) / 2 * -1 + 430}px}}
.cast.duo.left{{left:{SW / 2 - 560}px}} .cast.duo.right{{left:{SW / 2 - 50}px}} .cast.duo.center{{left:{SW / 2 - 305}px}}
.cast.small{{width:540px;height:900px;top:{(H - SH) / 2 * -1 + 690}px}}
.cast.small.center,.cast.small.right{{left:{SW / 2 + 10}px}} .cast.small.left{{left:{SW / 2 - 560}px}}
.shade{{position:absolute;inset:0;background:radial-gradient(ellipse 85% 70% at 50% 42%,transparent 40%,rgba(0,0,0,.72) 100%),
  linear-gradient(to bottom,rgba(0,0,0,.55) 0,transparent 14%,transparent 58%,rgba(0,0,0,.78) 82%,#000 100%)}}
.title{{position:absolute;left:70px;right:150px;top:330px;text-align:left}}
.t-k{{font-family:Archivo;font-weight:700;font-size:34px;color:{GOLD};font-stretch:85%;letter-spacing:1px;margin-bottom:18px}}
.t-b{{font-family:Lora;font-weight:600;font-size:150px;line-height:.98;color:#F5F3EE;letter-spacing:-2px}}
.t-b em{{font-style:italic;color:{GOLD_L}}}
.t-s{{font-family:Lora;font-style:italic;font-size:62px;line-height:1.1;color:#E6E1D6;margin-top:22px}}
.card{{position:absolute;left:70px;width:{W - 70 - 150}px;top:300px;background:rgba(12,11,9,.95);border:2px solid #3A3426;
  border-radius:26px;padding:42px 44px;box-shadow:0 30px 80px rgba(0,0,0,.6)}}
.g-title{{font-family:Lora;font-size:52px;line-height:1.12;margin-bottom:26px}} .g-title em{{color:{GOLD_L}}}
.g-num{{font-family:Lora;font-weight:600;font-size:150px;line-height:1;letter-spacing:-3px}}
.g-rule{{height:6px;width:0;margin:22px 0 18px;border-radius:3px}}
.g-label{{font-size:42px;color:#CFC9BD;font-weight:500}}
.src{{margin-top:24px;font-size:26px;color:#8E887C}}
.bar{{display:grid;grid-template-columns:230px 1fr 190px;align-items:center;gap:18px;margin:18px 0;font-size:38px}}
.bar-l{{color:#E6E1D6;font-weight:600;font-stretch:90%}} .bar-t{{height:40px;background:#1E1C18;border-radius:8px;overflow:hidden}}
.bar-f{{height:100%;width:0;border-radius:8px}} .bar-v{{font-family:Lora;font-weight:600;font-size:44px;text-align:right;opacity:0}}
.g-line svg{{display:block;width:100%;height:auto}} .ax{{font-family:Archivo;font-size:28px;fill:#8E887C}} .endlab{{font-family:Lora;font-weight:700;font-size:56px}}
.sh-fx{{display:flex;gap:18px;align-items:center;background:#0B0B0A;border:2px solid #2E2B24;border-radius:10px;padding:14px 18px;margin-bottom:18px;font-family:'DejaVu Sans Mono',monospace;font-size:34px;min-height:70px}}
.sh-fx span{{font-style:italic;color:{GOLD};font-family:Lora}} .sh-f{{color:#F5F3EE;font-weight:400}}
.sh-grid{{display:grid;border-left:2px solid #2E2B24;border-top:2px solid #2E2B24;font-size:36px}}
.sh-grid>div{{border-right:2px solid #2E2B24;border-bottom:2px solid #2E2B24;padding:14px 16px;white-space:nowrap;overflow:hidden}}
.sh-h,.sh-n{{background:#1A1916;color:#8E887C;text-align:center;font-size:28px}} .sh-c{{opacity:0}}
.sh-hl{{outline:5px solid {GOLD};outline-offset:-5px;background:rgba(201,165,76,.16)}}
.sh-res{{margin-top:22px;font-family:Lora;font-size:56px;font-weight:600;color:{GOLD_L};opacity:0}}
.eq,.li{{font-family:Lora;font-size:54px;line-height:1.2;margin:16px 0;opacity:0}} .eq em,.li em{{color:{GOLD_L};font-style:normal}}
.li{{font-family:Archivo;font-size:44px;padding-left:40px;position:relative}} .li:before{{content:'';position:absolute;left:0;top:22px;width:18px;height:18px;background:{GOLD};border-radius:50%}}
.g-stamp{{position:absolute;left:50%;top:640px;transform:translate(-50%,-50%) rotate(-8deg);font-family:Archivo;font-weight:900;font-stretch:80%;
  font-size:150px;letter-spacing:6px;border:12px solid;border-radius:22px;padding:6px 40px;opacity:0;white-space:nowrap;background:rgba(0,0,0,.35)}}
.cmp{{display:grid;grid-template-columns:1fr 90px 1fr;align-items:center;text-align:center}}
.cmp-l{{font-size:40px;font-weight:600;color:#CFC9BD}} .cmp-v{{font-family:Lora;font-weight:600;font-size:96px;margin:12px 0}} .cmp-s{{font-size:30px;color:#8E887C}}
.cmp-vs{{font-family:Lora;font-style:italic;font-size:48px;color:#8E887C}} .cmp-c{{opacity:0}}
#tag{{position:absolute;left:70px;top:178px;font-family:Archivo;font-weight:700;font-stretch:85%;font-size:32px;color:{GOLD};letter-spacing:2px;display:flex;align-items:center;gap:16px}}
#tag:before{{content:'';width:46px;height:3px;background:{GOLD}}}
#disc{{position:absolute;left:132px;top:222px;font-size:25px;color:#A39D90;font-weight:500}}
#sub{{position:absolute;left:70px;right:150px;top:1215px;text-align:center}}
#sublab{{font-family:Archivo;font-weight:700;font-stretch:85%;font-size:30px;letter-spacing:3px;color:{GOLD};margin-bottom:10px;min-height:36px}}
#subtxt{{font-family:Archivo;font-weight:800;font-stretch:88%;font-size:74px;line-height:1.08;color:#F5F3EE;
  text-shadow:0 4px 18px rgba(0,0,0,.9),0 0 3px #000}}
#subtxt .w{{opacity:.92}} #subtxt .on{{color:{GOLD_L};opacity:1}}
#grain{{position:absolute;inset:-64px;background-image:url({noise_uri});opacity:.045;mix-blend-mode:overlay;pointer-events:none}}
#flash{{position:absolute;inset:0;background:#000;opacity:0;pointer-events:none}}
.split-div{{position:absolute;left:{W / 2 - 1}px;top:300px;width:3px;height:900px;background:linear-gradient({GOLD},transparent)}}
.side{{position:absolute;top:300px;width:340px;font-family:Archivo;font-weight:800;font-stretch:85%;font-size:44px;letter-spacing:2px;color:{GOLD_L};text-align:center}}
.side-l{{left:{W / 2 - 380}px}} .side-r{{left:{W / 2 + 40}px}}
.endcard{{position:absolute;left:70px;right:150px;top:470px;text-align:center}}
.mono{{position:relative;width:260px;height:260px;margin:0 auto 60px;border:3px solid {GOLD};border-radius:50%}}
.mono .b{{position:absolute;left:0;right:0;top:12px;font-family:Lora;font-size:210px;color:transparent;-webkit-text-stroke:3px #8A7236}}
.mono .m{{position:absolute;left:0;right:0;top:30px;font-family:Lora;font-weight:600;font-size:170px;color:{GOLD};z-index:2}}
.e-k{{font-size:40px;font-weight:700;font-stretch:85%;color:{GOLD};letter-spacing:2px}}
.e-t{{font-family:Lora;font-size:92px;line-height:1.05;margin:20px 0 40px}} .e-t em{{color:{GOLD_L}}}
.e-f{{display:inline-block;font-size:40px;font-weight:700;border:3px solid #F5F3EE;border-radius:60px;padding:16px 44px}}
"""
    js = ("""
const TL = __DATA__;
const ease = p => p<=0?0:p>=1?1:1-Math.pow(1-p,3);
const easeIO = p => p<=0?0:p>=1?1:(p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2);
""" + fmt_money_js() + r"""
const scenesEl = TL.scenes.map(s => document.getElementById('s'+s.i));
const subLab = document.getElementById('sublab'), subTxt = document.getElementById('subtxt');
let lastSub = -1;
function cam(s, p, lay, k){
  const e = easeIO(p); let sc=1, tx=0, ty=0;
  if (s.camera==='push') sc = 1 + .075*e; else if (s.camera==='pull') sc = 1.075 - .075*e;
  else if (s.camera==='left') {tx = 34 - 68*e; sc=1.04;} else if (s.camera==='right') {tx = -34 + 68*e; sc=1.04;}
  else if (s.camera==='rise') {ty = 30 - 60*e; sc=1.04;}
  else if (s.camera==='punch') { const lt = p*(s.end-s.start); sc = 1 + .12*ease(lt/.18) + .03*e; }
  else if (s.camera==='slow') sc = 1 + .035*easeIO(p);
  else sc = 1 + .02*e;
  lay.style.transform = `translate(${tx*k}px,${ty*k}px) scale(${1+(sc-1)*k})`;
}
function setTime(t){
  let si = TL.scenes.findIndex(s => t>=s.start && t<s.end); if (si<0) si = TL.scenes.length-1;
  const s = TL.scenes[si], el = scenesEl[si];
  scenesEl.forEach((e,i)=>{ e.style.display = i===si?'block':'none'; });
  const lt = t - s.start, dur = s.end - s.start, p = lt/dur;
  const L = el.querySelectorAll('.lay');
  cam(s,p,L[0],.45); cam(s,p,L[1],.7); cam(s,p,L[2],1); cam(s,p,L[3],1.18); if (L[4]) cam(s,p,L[4],1.05);
  // transition in
  let tr = '', op = 1, blur = 0;
  if (s.transition==='whip' && lt < .3){ const q = ease(lt/.3); tr = `translateX(${(1-q)*150}px)`; blur = (1-q)*14; op = .35+.65*q; }
  if (s.transition==='fade' && lt < .4){ op = ease(lt/.4); }
  el.style.transform = tr; el.style.filter = blur?`blur(${blur}px)`:''; el.style.opacity = op;
  // cast
  el.querySelectorAll('.cast').forEach((c, ci) => {
    const id = c.dataset.id; let ex = c.dataset.def, talk = 0;
    for (const l of s.lines){ if (l.who===id && l.expr && t>=l.start) ex = l.expr;
      if (l.who===id && t>=l.start && t<l.end){ const k = Math.floor((t-l.start)*30); talk = l.env[Math.min(k,l.env.length-1)]||0; } }
    c.querySelectorAll('.var').forEach(v => v.style.display = v.dataset.e===ex?'block':'none');
    const v = c.querySelector(`.var[data-e="${ex}"]`);
    const blink = ((t*1000 + ci*1300) % 3900) < 120;
    v.querySelector('.eyes-open').style.display = blink?'none':'';
    v.querySelector('.eyes-closed').style.display = blink?'':'none';
    const mt = v.querySelector('.mouth-talk'), mr = v.querySelector('.mouth-rest');
    if (talk > .07){ mt.style.display=''; mr.style.display='none'; mt.querySelector('.mouth-o').setAttribute('ry', (3+17*talk).toFixed(1)); }
    else { mt.style.display='none'; mr.style.display=''; }
    const br = 1 + .006*Math.sin(t*1.7 + ci), sw = 3*Math.sin(t*.9 + ci*2);
    c.style.transform = `translateX(${sw}px) scaleY(${br})`;
  });
  // title
  const ti = el.querySelector('.title');
  if (ti){ const q = ease((lt-.02)/.35); ti.style.opacity = q; ti.style.transform = `translateY(${(1-q)*40}px)`;
    const sub = ti.querySelector('.t-s'); if (sub){ const q2 = ease((lt-.5)/.4); sub.style.opacity = q2; } }
  // graphic
  const g = s.g, ge = el.querySelector('.g');
  if (g && ge){
    const at = g.at, gl = lt - at, inq = ease(gl/.45);
    if (g.type!=='stamp'){ ge.style.opacity = inq; ge.style.transform = `translateY(${(1-inq)*50}px)`; }
    if (g.type==='stat'){ const n = ge.querySelector('.g-num'); const q = easeIO((gl-.1)/(g.dur||1.3));
      const v = +n.dataset.from + (+n.dataset.v - +n.dataset.from)*q; n.textContent = n.dataset.pre + fmtNum(v, +n.dataset.dec) + n.dataset.suf;
      ge.querySelector('.g-rule').style.width = (q*100)+'%'; }
    if (g.type==='bars'){ ge.querySelectorAll('.bar').forEach((b,i)=>{ const q = easeIO((gl-.3-i*.45)/.9);
      b.querySelector('.bar-f').style.width = (q*+b.querySelector('.bar-f').dataset.w)+'%'; b.querySelector('.bar-v').style.opacity = ease((gl-.7-i*.45)/.3); }); }
    if (g.type==='line'){ const ln = ge.querySelector('.ln'); const Ln = ln.getTotalLength(); const q = easeIO((gl-.3)/(g.dur||1.8));
      ln.style.strokeDasharray = Ln; ln.style.strokeDashoffset = Ln*(1-q);
      const d = ge.querySelector('.dot'); d.style.opacity = q>=1?1:0; const e = ge.querySelector('.endlab'); if (e) e.style.opacity = ease((gl-.3-(g.dur||1.8))/.3); }
    if (g.type==='sheet'){ const rows = ge.querySelectorAll('.sh-c'); const nr = Math.max(...[...rows].map(r=>+r.dataset.r))+1;
      rows.forEach(r => r.style.opacity = ease((gl-.2-(+r.dataset.r)*.35)/.3));
      const f = ge.querySelector('.sh-f'), full = f.dataset.f, k = Math.floor(Math.max(0,Math.min(1,(gl-.3-nr*.35)/1.0))*full.length);
      f.textContent = full.slice(0,k) + ((k<full.length && Math.floor(t*3)%2)?'|':'');
      ge.querySelector('.sh-res').style.opacity = ease((gl-.5-nr*.35-1.0)/.3); }
    if (g.type==='equation'||g.type==='list'){ const items = ge.querySelectorAll('.eq,.li'); const span = Math.max(.6,(dur-at-.8)/items.length);
      items.forEach((it,i)=>{ const q = ease((gl-.15-i*span)/.35); it.style.opacity = q; it.style.transform = `translateX(${(1-q)*30}px)`; }); }
    if (g.type==='stamp'){ const q = ease(gl/.22); ge.style.opacity = gl>0?Math.min(1,q*1.4):0;
      ge.style.transform = `translate(-50%,-50%) rotate(-8deg) scale(${2.3-1.3*q})`; }
    if (g.type==='compare'){ ge.querySelectorAll('.cmp-c').forEach((c,i)=>{ const q = ease((gl-.2-i*.9)/.4); c.style.opacity=q; c.style.transform=`scale(${.9+.1*q})`; }); }
  }
  // end card
  const ec = el.querySelector('.endcard'); if (ec){ const q = ease((lt-.1)/.5); ec.style.opacity = q; ec.style.transform = `scale(${.96+.04*q})`; }
  // subtitles
  let k = -1; for (let i=0;i<TL.subs.length;i++){ const sb = TL.subs[i]; if (t >= sb.start-.04 && t < sb.end+.12){ k = i; } }
  if (k!==lastSub){ lastSub = k; if (k<0){ subTxt.innerHTML=''; subLab.textContent=''; }
    else { const sb = TL.subs[k]; subLab.textContent = sb.label; subTxt.innerHTML = sb.words.map((w,i)=>`<span class="w" data-i="${i}">${w.w}</span>`).join(' '); } }
  if (k>=0){ const sb = TL.subs[k]; subTxt.querySelectorAll('.w').forEach((sp,i)=>{ const w = sb.words[i]; sp.classList.toggle('on', t>=w.s-.03 && t<w.e+.05); }); }
  const showTop = s.g===null || true; document.getElementById('tag').style.opacity = 1;
  document.getElementById('grain').style.backgroundPosition = `${(Math.floor(t*10)*73)%256}px ${(Math.floor(t*10)*151)%256}px`;
  const endFade = TL.total - t; document.getElementById('flash').style.opacity = endFade < .35 ? (1-endFade/.35)*.9 : 0;
}
function qcBoxes(){
  const out = []; const sel = ['#sub','#tag','#disc','.scene[style*="block"] .card','.scene[style*="block"] .title','.scene[style*="block"] .endcard','.scene[style*="block"] .g-stamp','.scene[style*="block"] .side'];
  for (const q of sel){ document.querySelectorAll(q).forEach(e => { if (!e.offsetParent && e.id!=='sub') return; const r = e.getBoundingClientRect();
    if (r.width===0) return;
    const over = [...e.querySelectorAll('*')].some(c => c.scrollWidth > c.clientWidth + 2 && getComputedStyle(c).overflow==='hidden');
    out.push({sel:q, x:r.left, y:r.top, r:r.right, b:r.bottom, over}); }); }
  return out;
}
window.setTime = setTime; window.qcBoxes = qcBoxes;
""").replace("__DATA__", json.dumps(data))
    return (f'<!doctype html><html><head><meta charset="utf-8"><style>{css}</style></head><body><div id="stage">'
            + "".join(scenes_html)
            + f'<div id="tag">{tag}</div><div id="disc">{esc(disclaimer)}</div>'
            + '<div id="sub"><div id="sublab"></div><div id="subtxt"></div></div><div id="grain"></div><div id="flash"></div>'
            + f'</div><script>{js}</script></body></html>')


# ---------------------------------------------------------------- frames
async def capture(page_path, tl, outdir, sample_times):
    from playwright.async_api import async_playwright
    total_frames = int(round(tl["total"] * FPS))
    files, qc_boxes, stills = [], {}, {}
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox", "--disable-gpu"])
        pg = await b.new_page(viewport={"width": W, "height": H})
        await pg.goto("file://" + page_path)
        await pg.evaluate("document.fonts.ready")
        await pg.wait_for_timeout(300)
        for sc in tl["scenes"]:
            f0, f1 = int(round(sc["start"] * FPS)), int(round(sc["end"] * FPS))
            if sc is tl["scenes"][-1]:
                f1 = total_frames
            tmp = os.path.join(outdir, f"scene_{sc['i']:02d}.part.mp4")
            ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-",
                                   "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp],
                                  stdin=subprocess.PIPE)
            for f in range(f0, f1):
                t = f / FPS
                await pg.evaluate(f"setTime({t:.4f})")
                jpg = await pg.screenshot(type="jpeg", quality=92)
                ff.stdin.write(jpg)
                for name, st in sample_times.items():
                    if abs(st - t) < 0.5 / FPS:
                        stills[name] = jpg
                        qc_boxes[name] = await pg.evaluate("qcBoxes()")
            ff.stdin.close()
            if ff.wait() != 0:
                raise RuntimeError(f"ffmpeg failed on scene {sc['i']}")
            final = tmp.replace(".part.mp4", ".mp4")
            os.replace(tmp, final)
            files.append(final)
        await b.close()
    return files, stills, qc_boxes


# ---------------------------------------------------------------- qc
def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                          "-of", "json", path], capture_output=True, text=True).stdout
    return json.loads(out)


def loudness(path):
    r = subprocess.run(["ffmpeg", "-i", path, "-af", "loudnorm=I=-14:TP=-1.5:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    return float(j["input_i"]), float(j["input_tp"])


def run(ep_path, outdir):
    os.makedirs(outdir, exist_ok=True)
    ep = json.load(open(ep_path))
    bible = load_bible()
    voice = audio.Voice()
    tl, voice_track, events = build_timeline(ep, bible, voice, outdir)
    total = tl["total"]
    n = int(total * audio.SR) + audio.SR
    vbuf = np.zeros(n, dtype=np.float32)
    for t0, sig in voice_track:
        audio.place(vbuf, sig, t0)
    music = audio.score(ep.get("mood", "explained"), total + 0.5, seed=ep.get("episode", 1))
    fx = np.zeros(n)
    for name, at in events:
        audio.place(fx, audio.sfx(name, seed=int(at * 10)), max(0.0, at))
    amb = np.zeros(n)
    for sc in tl["scenes"]:
        kind = audio.AMBIENCE.get(sc["set"])
        if kind:
            audio.place(amb, audio.ambience(kind, sc["end"] - sc["start"] + 0.3, seed=sc["i"]), max(0.0, sc["start"] - 0.15))
    audio_path = audio.mix(vbuf, music, fx, os.path.join(outdir, "audio.m4a"), amb=amb)

    page = os.path.join(outdir, "page.html")
    open(page, "w").write(page_html(ep, tl, bible))
    cover_at = ep.get("cover_at", 1.4)
    samples = {"cover": cover_at}
    for sc in tl["scenes"]:
        mid = sc["start"] + (sc["end"] - sc["start"]) * 0.7
        samples[f"scene{sc['i']:02d}"] = round(round(mid * FPS) / FPS, 4)
    samples["cover"] = round(round(cover_at * FPS) / FPS, 4)
    files, stills, boxes = asyncio.run(capture(page, tl, outdir, samples))

    lst = os.path.join(outdir, "scenes.txt")
    open(lst, "w").write("".join(f"file '{os.path.basename(f)}'\n" for f in files))
    silent = os.path.join(outdir, "video_silent.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent], check=True, cwd=outdir)
    final = os.path.join(outdir, "episode.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", audio_path, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "copy", "-shortest", "-movflags", "+faststart", final], check=True)

    # stills
    for name, jpg in stills.items():
        open(os.path.join(outdir, f"{name}.jpg"), "wb").write(jpg)
    from PIL import Image
    scene_imgs = [os.path.join(outdir, f"scene{sc['i']:02d}.jpg") for sc in tl["scenes"] if os.path.exists(os.path.join(outdir, f"scene{sc['i']:02d}.jpg"))]
    cols = min(5, len(scene_imgs))
    rows = (len(scene_imgs) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * 360, rows * 640), "black")
    for i, pth in enumerate(scene_imgs):
        sheet.paste(Image.open(pth).resize((360, 640)), ((i % cols) * 360, (i // cols) * 640))
    sheet.save(os.path.join(outdir, "contact.jpg"), quality=88)

    # checks
    checks = []
    pr = probe(final)
    vs = [s for s in pr["streams"] if s["codec_type"] == "video"][0]
    has_audio = any(s["codec_type"] == "audio" for s in pr["streams"])
    dur = float(pr["format"]["duration"])
    num, den = (int(x) for x in vs["r_frame_rate"].split("/"))
    checks.append(("size 1080x1920", vs["width"] == W and vs["height"] == H, f'{vs["width"]}x{vs["height"]}'))
    checks.append(("30 fps", abs(num / den - FPS) < 0.01, f"{num / den:.2f}"))
    checks.append(("duration 25-90 s", 25 <= dur <= 90, f"{dur:.1f}s"))
    checks.append(("audio track", has_audio, ""))
    li, tp = loudness(final)
    checks.append(("loudness -16..-12 LUFS", -16 <= li <= -12, f"{li:.1f} LUFS"))
    checks.append(("true peak < -1 dB", tp < -1.0, f"{tp:.1f} dBTP"))
    short = [l["text"] for s in tl["scenes"] for l in s["lines"] if l["dur"] < 0.3]
    checks.append(("every line voiced", not short, "; ".join(short)))
    unknown = [c["id"] for s in ep["scenes"] for c in s.get("cast", []) if c["id"] not in bible or c["id"].startswith("_")]
    unknown += [l.get("who") for s in ep["scenes"] for l in s.get("lines", []) if l.get("who", "narrator") not in bible]
    checks.append(("only bible characters", not unknown, ", ".join(map(str, unknown))))
    bad = []
    for name, bx in boxes.items():
        for b in bx:
            if b["sel"] in ("#sub",) and b["b"] - b["y"] < 5:
                continue
            if b["x"] < SAFE["left"] - 1 or b["r"] > SAFE["right"] + 1 or b["y"] < SAFE["top"] - 1 or b["b"] > SAFE["bottom"] + 1:
                bad.append(f'{name}:{b["sel"]} [{b["x"]:.0f},{b["y"]:.0f},{b["r"]:.0f},{b["b"]:.0f}]')
            if b["over"]:
                bad.append(f'{name}:{b["sel"]} text overflow')
    checks.append(("text inside safe zones", not bad, "; ".join(bad[:8])))
    passed = all(c[1] for c in checks)
    qc = dict(passed=passed, duration=round(dur, 2), loudness=li, true_peak=tp,
              cover_offset_ms=int(cover_at * 1000),
              checks=[dict(name=c[0], ok=bool(c[1]), detail=c[2]) for c in checks],
              lines=[dict(scene=s["i"], who=l["who"], text=l["text"], spoken=l["spoken"], sec=l["dur"]) for s in tl["scenes"] for l in s["lines"]])
    json.dump(qc, open(os.path.join(outdir, "qc.json"), "w"), indent=2)
    for f in files + [silent, lst, audio_path.replace(".m4a", "_raw.wav")]:
        if os.path.exists(f):
            os.remove(f)
    print(json.dumps(dict(passed=passed, duration=round(dur, 1), failed=[c[0] + ": " + c[2] for c in checks if not c[1]]), indent=1))
    return qc


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])


def preview(ep_path, outdir, times):
    """Render a few full-size stills (no video) to check layout before a full render."""
    os.makedirs(outdir, exist_ok=True)
    ep = json.load(open(ep_path))
    bible = load_bible()
    tl, _, _ = build_timeline(ep, bible, audio.Voice(), outdir)
    page = os.path.join(outdir, "page.html")
    open(page, "w").write(page_html(ep, tl, bible))

    async def go():
        from playwright.async_api import async_playwright
        async with async_playwright() as p:
            b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
            pg = await b.new_page(viewport={"width": W, "height": H})
            await pg.goto("file://" + page)
            await pg.evaluate("document.fonts.ready")
            for t in times:
                tt = t if t >= 0 else None
                await pg.evaluate(f"setTime({tt})")
                await pg.screenshot(path=os.path.join(outdir, f"prev_{t:05.2f}.jpg"), type="jpeg", quality=90)
            await b.close()
    asyncio.run(go())
    return tl
