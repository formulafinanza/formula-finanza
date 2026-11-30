"""Genera le slide (PNG 1080x1920) e il video MP4 di una lezione Excel da un file JSON.
Uso: python3 make_lesson.py lezione.json cartella_output
"""
import json, sys, os, html, subprocess
from playwright.sync_api import sync_playwright

W, H = 1080, 1920
BRAND = "MONEY BEHIND"

CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1920px;background:#070707;color:#F5F3EE;font-family:'Inter',sans-serif;
 background-image:linear-gradient(rgba(255,255,255,.028) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,.028) 1px,transparent 1px);
 background-size:120px 60px;position:relative;overflow:hidden}
.glow{position:absolute;width:900px;height:900px;border-radius:50%;background:radial-gradient(circle,rgba(201,165,76,.20),transparent 65%);top:-300px;right:-350px}
.top{position:absolute;top:150px;left:90px;right:130px;display:flex;justify-content:space-between;align-items:center;font-size:30px;font-weight:700;letter-spacing:4px}
.brand{color:#C9A54C}.lez{color:#9A968E;letter-spacing:2px}
.bar{position:absolute;top:210px;left:90px;right:130px;display:flex;gap:10px}
.bar i{flex:1;height:8px;border-radius:4px;background:rgba(255,255,255,.14)}.bar i.on{background:#C9A54C}
.main{position:absolute;top:330px;left:90px;right:130px;bottom:440px;display:flex;flex-direction:column;justify-content:safe center;gap:40px}
h1{font-family:'Lora',serif;font-size:100px;line-height:1.06;font-weight:700;letter-spacing:-1px}
h2{font-family:'Lora',serif;font-size:70px;line-height:1.12;font-weight:700;letter-spacing:-.5px}
.kicker{font-size:34px;font-weight:700;color:#C9A54C;letter-spacing:3px;text-transform:uppercase}
p,.li{font-size:44px;line-height:1.32;color:#E6E3DC}
.li{display:flex;gap:26px}.li b.n{color:#C9A54C;font-weight:800;min-width:44px}
em{font-style:normal;color:#C9A54C;font-weight:700}
code{font-family:'DejaVu Sans Mono',monospace}
.card{background:#131312;border:2px solid #2E2B24;border-radius:24px;padding:36px 40px}
.formula{font-family:'DejaVu Sans Mono',monospace;font-size:38px;line-height:1.5;color:#F5F3EE;white-space:pre}
.formula .fn{color:#C9A54C;font-weight:700}
.note{font-size:36px;color:#9A968E;line-height:1.35}
.ann{display:grid;grid-template-columns:auto 1fr;gap:18px 30px;align-items:baseline}
.ann code{font-size:36px;color:#F5F3EE}.ann span{font-size:34px;color:#9A968E}
.result{display:flex;align-items:center;gap:24px;font-size:44px;font-weight:700}
.result .pill{background:#C9A54C;color:#070707;border-radius:16px;padding:10px 26px;font-family:'DejaVu Sans Mono',monospace}
.result .pill.bad{background:#E5484D;color:#fff}
table{border-collapse:collapse;font-size:34px;width:100%}
th,td{border:2px solid #2E2B24;padding:14px 18px;text-align:left}
th{background:#1A1916;color:#9A968E;font-weight:600;font-size:28px;text-align:center}
td.rn{background:#1A1916;color:#9A968E;text-align:center;font-size:28px;width:70px}
td.hl{background:rgba(201,165,76,.16);color:#EBD9A6}
td.rt{background:rgba(255,255,255,.10);color:#FFFFFF}
td.hit{outline:4px solid #C9A54C;outline-offset:-4px;font-weight:700}
.legend{display:flex;gap:34px;font-size:30px;color:#9A968E}
.sw{display:inline-block;width:26px;height:26px;border-radius:6px;vertical-align:-4px;margin-right:10px}
.cta{font-size:40px;color:#E6E3DC}
.who{display:flex;gap:40px;align-items:center}
.cell{position:relative;border:5px solid #C9A54C;border-radius:4px;flex:none}
.cell svg{width:100%;height:100%;display:block}
.handle{position:absolute;right:-12px;bottom:-12px;width:18px;height:18px;background:#C9A54C;border:4px solid #070707}
.nb{display:inline-block;font-size:44px;font-weight:700;padding:6px 22px;border:2px solid #2E2B24;background:#131312;margin-bottom:14px}
.fx{font-size:34px;color:#9A968E;line-height:1.3;display:flex;gap:16px}.fx i{color:#C9A54C;font-family:Georgia,serif;font-weight:700}
.cast{display:flex;flex-direction:column;gap:64px}
.big{font-size:150px;line-height:1;font-weight:700;color:#C9A54C;font-family:'Lora',serif}
.biglab{font-size:38px;color:#9A968E;margin-top:-20px}
.bars{display:flex;flex-direction:column;gap:22px}
.bar-row{display:grid;grid-template-columns:200px 1fr;align-items:center;gap:24px;font-size:34px}
.bar-row .lab{color:#9A968E}
.bar-track{position:relative;height:64px}
.bar-fill{height:64px;background:#C9A54C;border-radius:4px}
.bar-fill.dim{background:#3A362D}
.bar-val{position:absolute;top:50%;transform:translateY(-50%);font-weight:700;font-size:36px;padding-left:16px;white-space:nowrap}
.src{font-size:28px;color:#6F6C66}
"""

def fmt_formula(s):
    s = html.escape(s)
    for fn in FUNCS:
        s = s.replace(fn + "(", f'<span class="fn">{fn}</span>(')
    return s

FUNCS = []

def _face(bg, body, neck, skin, back="", hair="", extra_body="", extra_face="", cheeks=""):
    return (f'<svg viewBox="0 0 200 200" xmlns="http://www.w3.org/2000/svg"><rect width="200" height="200" fill="{bg}"/>'
            f'{back}<path d="M28 200 C30 158 62 142 100 142 C138 142 170 158 172 200 Z" fill="{body}"/>{extra_body}'
            f'<rect x="88" y="116" width="24" height="30" rx="10" fill="{neck}"/>'
            f'<circle cx="66" cy="96" r="8" fill="{skin}"/><circle cx="134" cy="96" r="8" fill="{skin}"/>'
            f'<ellipse cx="100" cy="92" rx="34" ry="38" fill="{skin}"/>{cheeks}{hair}'
            f'<circle cx="87" cy="95" r="3.2" fill="#151515"/><circle cx="113" cy="95" r="3.2" fill="#151515"/>'
            f'<path d="M81 84 L92 83 M108 83 L119 84" stroke="#2A1A12" stroke-width="3" stroke-linecap="round"/>'
            f'<path d="M90 112 Q100 120 110 112" fill="none" stroke="#151515" stroke-width="3" stroke-linecap="round"/>{extra_face}</svg>')

CHARS = {
  "sam": {"name": "Sam", "bio": "College student living on $1,200 a month", "svg": _face(
      "#1D3046", "#3B82C4", "#7A4C31", "#8D5A3B",
      hair='<g fill="#24170F"><circle cx="72" cy="72" r="13"/><circle cx="82" cy="58" r="14"/><circle cx="98" cy="52" r="15"/><circle cx="115" cy="55" r="14"/><circle cx="128" cy="67" r="13"/><circle cx="133" cy="80" r="10"/><circle cx="67" cy="84" r="9"/></g>',
      extra_body='<path d="M70 150 C78 170 122 170 130 150" fill="none" stroke="#2C6AA6" stroke-width="6" stroke-linecap="round"/><path d="M92 160 L90 186 M108 160 L110 186" stroke="#F2F2F2" stroke-width="3" stroke-linecap="round"/>',
      extra_face='<g fill="none" stroke="#151515" stroke-width="3"><rect x="76" y="86" width="21" height="17" rx="6"/><rect x="103" y="86" width="21" height="17" rx="6"/><path d="M97 93 L103 93"/></g>')},
  "mia": {"name": "Mia", "bio": "Runs a small café and tracks every dollar", "svg": _face(
      "#3A2B20", "#EFE6D8", "#E2B48E", "#F2C9A5",
      back='<circle cx="100" cy="44" r="15" fill="#9A4A26"/><ellipse cx="100" cy="86" rx="38" ry="38" fill="#9A4A26"/>',
      hair='<path d="M66 88 C66 62 82 52 100 52 C118 52 134 62 134 88 C124 72 112 66 100 68 C88 66 76 72 66 88 Z" fill="#9A4A26"/>',
      extra_body='<path d="M72 200 L76 160 Q100 166 124 160 L128 200 Z" fill="#2E9E6A"/><path d="M78 162 L84 146 M122 162 L116 146" stroke="#2E9E6A" stroke-width="5" stroke-linecap="round"/>',
      extra_face='<circle cx="66" cy="106" r="3" fill="#E8B04A"/><circle cx="134" cy="106" r="3" fill="#E8B04A"/>',
      cheeks='<circle cx="80" cy="108" r="6" fill="#E89A86" opacity=".5"/><circle cx="120" cy="108" r="6" fill="#E89A86" opacity=".5"/>')},
  "leo": {"name": "Leo", "bio": "First job, first paycheck, first $200 invested", "svg": _face(
      "#22303B", "#3A4B5C", "#B87B52", "#C98C62",
      hair='<path d="M64 92 C62 60 80 46 102 46 C124 46 138 60 136 90 C134 80 130 72 124 68 C110 72 88 70 74 64 C68 72 65 82 64 92 Z" fill="#1C1C1C"/>',
      extra_body='<path d="M84 146 L100 192 L116 146 Z" fill="#DCEAF7"/><path d="M86 146 L100 160 L114 146 L108 142 L100 150 L92 142 Z" fill="#FFFFFF"/><path d="M96 154 L104 154 L106 178 L100 188 L94 178 Z" fill="#22476E"/>')},
}

def char_card(cid, big=False):
    c = CHARS[cid]; sz = 260 if big else 120
    return (f'<div class="who"><div class="cell" style="width:{sz}px;height:{sz}px">{c["svg"]}<i class="handle"></i></div>'
            f'<div class="whotxt"><div class="nb">{c["name"]}</div><div class="fx"><i>fx</i>{html.escape(c["bio"])}</div></div></div>')

def sheet(t):
    cols = t["cols"]; rows = t["rows"]
    hl = set(t.get("hl", [])); rt = set(t.get("rt", [])); hit = tuple(t.get("hit", [-1, -1]))
    out = ['<table><tr><th></th>' + ''.join(f'<th>{chr(65+i)}</th>' for i in range(len(cols))) + '</tr>']
    out.append('<tr><td class="rn">1</td>' + ''.join(f'<td><b>{html.escape(c)}</b></td>' for c in cols) + '</tr>')
    for r, row in enumerate(rows):
        cells = []
        for c, v in enumerate(row):
            cls = []
            if chr(65+c) in hl: cls.append('hl')
            if chr(65+c) in rt: cls.append('rt')
            if (r, c) == hit: cls.append('hit')
            cells.append(f'<td class="{" ".join(cls)}">{html.escape(v)}</td>')
        out.append(f'<tr><td class="rn">{r+2}</td>' + ''.join(cells) + '</tr>')
    out.append('</table>')
    leg = []
    if hl and t.get("legend", True): leg.append(f'<span><i class="sw" style="background:rgba(201,165,76,.55)"></i>{t.get("hl_label", "searched here")}</span>')
    if rt and t.get("legend", True): leg.append(f'<span><i class="sw" style="background:rgba(255,255,255,.35)"></i>{t.get("rt_label", "returned")}</span>')
    return ''.join(out) + (f'<div class="legend">{"".join(leg)}</div>' if leg else '')

def body(s, lesson):
    k = s["type"]; parts = []
    if s.get("kicker"): parts.append(f'<div class="kicker">{s["kicker"]}</div>')
    if k == "cast":
        parts.append(f'<h2>{s["title"]}</h2>')
        parts.append('<div class="cast">' + ''.join(char_card(c, big=True) for c in s["cast"]) + '</div>')
        if s.get("sub"): parts.append(f'<p>{s["sub"]}</p>')
        return ''.join(parts)
    if s.get("char"): parts.append(char_card(s["char"]))
    if k == "cover":
        parts.append(f'<h1>{s["title"]}</h1>')
        if s.get("sub"): parts.append(f'<p>{s["sub"]}</p>')
    else:
        if s.get("title"): parts.append(f'<h2>{s["title"]}</h2>')
    if s.get("text"): parts.append(f'<p>{s["text"]}</p>')
    for i, li in enumerate(s.get("bullets", [])):
        parts.append(f'<div class="li"><b class="n">{i+1}</b><span>{li}</span></div>')
    if s.get("table"): parts.append(sheet(s["table"]))
    if s.get("formula"):
        size = s.get("fsize", 38)
        parts.append(f'<div class="card"><div class="formula" style="font-size:{size}px">{fmt_formula(s["formula"])}</div></div>')
    if s.get("ann"):
        rows = ''.join(f'<code>{html.escape(a)}</code><span>{b}</span>' for a, b in s["ann"])
        parts.append(f'<div class="card ann">{rows}</div>')
    if s.get("result"):
        lab, val = s["result"]; bad = ' bad' if s.get("result_bad") else ''
        parts.append(f'<div class="result">{lab}<span class="pill{bad}">{html.escape(val)}</span></div>')
    if s.get("big"):
        parts.append(f'<div class="big">{s["big"]}</div>')
        if s.get("big_label"): parts.append(f'<div class="biglab">{s["big_label"]}</div>')
    if s.get("bars"):
        mx = max(b["value"] for b in s["bars"]) or 1; rows = []
        for b in s["bars"]:
            w = max(b["value"] / mx * 100, 2); dim = '' if b.get("hl", True) else ' dim'
            rows.append(f'<div class="bar-row"><span class="lab">{html.escape(b["label"])}</span><div class="bar-track"><div class="bar-fill{dim}" style="width:{w*0.72:.1f}%"></div><span class="bar-val" style="left:{w*0.72:.1f}%">{html.escape(b["display"])}</span></div></div>')
        parts.append('<div class="bars">' + ''.join(rows) + '</div>')
    if s.get("note"): parts.append(f'<div class="note">{s["note"]}</div>')
    if s.get("source"): parts.append(f'<div class="src">Source: {html.escape(s["source"])}</div>')
    if s.get("cta"): parts.append(f'<div class="cta">{s["cta"]}</div>')
    return ''.join(parts)

def page(s, i, n, lesson):
    bar = ''.join(f'<i class="{"on" if j <= i else ""}"></i>' for j in range(n))
    return (f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="glow"></div>'
            f'<div class="top"><span class="brand">{BRAND}</span><span class="lez">{lesson.get("label", "LESSON " + str(lesson["n"]))}</span></div>'
            f'<div class="bar">{bar}</div><div class="main">{body(s, lesson)}</div></body></html>')

def main(spec_path, out):
    lesson = json.load(open(spec_path, encoding="utf-8"))
    FUNCS[:] = sorted(lesson.get("funcs", []), key=len, reverse=True)
    os.makedirs(out, exist_ok=True)
    slides = lesson["slides"]; pngs = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = b.new_page(viewport={"width": W, "height": H})
        for i, s in enumerate(slides):
            pg.set_content(page(s, i, len(slides), lesson)); pg.wait_for_timeout(150)
            f = os.path.join(out, f"slide_{i+1:02d}.png"); pg.screenshot(path=f); pngs.append(f)
        b.close()
    # video: una scena per slide, dissolvenza d'ingresso dentro ogni file, poi concat senza ricodifica
    parts = []
    for i, (f, s) in enumerate(zip(pngs, slides)):
        d = s.get("sec", 4.0); tmp = os.path.join(out, f"_s{i:02d}.tmp.mp4"); fin = os.path.join(out, f"_s{i:02d}.mp4")
        vf = f"format=yuv420p,loop=-1:1,trim=duration={d},fade=t=in:st=0:d=0.25:color=0x070707"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "30", "-i", f, "-vf", vf, "-r", "30",
                        "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], check=True)
        os.replace(tmp, fin); parts.append(fin)
    lst = os.path.join(out, "_list.txt")
    open(lst, "w").write(''.join(f"file '{os.path.abspath(x)}'\n" for x in parts))
    video = os.path.join(out, f"lezione_{lesson['n']:03d}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-movflags", "+faststart", video], check=True)
    for x in parts: os.remove(x)
    os.remove(lst)
    print("\n".join(pngs + [video]))

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
