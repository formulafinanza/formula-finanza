"""Money Behind sets: the locations of Goldmere, drawn as layered SVG (far / mid / near) for parallax.

Each set is 1188 x 2112 (10% larger than the 1080 x 1920 frame) so the camera can move.
Deterministic: same set name -> same picture.
"""
import random

W, H = 1188, 2112
GOLD, GOLD_L, GOLD_D = "#C9A54C", "#E8CF8A", "#8A7236"


def _glow(cx, cy, r, color=GOLD, op=0.35, gid="g"):
    return (f'<radialGradient id="{gid}" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{color}" stop-opacity="{op}"/>'
            f'<stop offset="1" stop-color="{color}" stop-opacity="0"/></radialGradient>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#{gid})"/>')


def _windows(rng, x, y, w, h, cols, rows, lit=0.35, color=GOLD_L):
    out = []
    cw, rh = w / cols, h / rows
    for r in range(rows):
        for c in range(cols):
            if rng.random() < lit:
                op = 0.35 + 0.6 * rng.random()
                out.append(f'<rect x="{x + c * cw + cw * 0.22:.1f}" y="{y + r * rh + rh * 0.25:.1f}" width="{cw * 0.56:.1f}" '
                           f'height="{rh * 0.5:.1f}" fill="{color}" opacity="{op:.2f}"/>')
    return "".join(out)


def _towers(rng, base_y, n, hmin, hmax, color, lit, x0=-40, x1=W + 40, wmin=90, wmax=190):
    out = []
    x = x0
    while x < x1:
        w = rng.randint(wmin, wmax)
        h = rng.randint(hmin, hmax)
        out.append(f'<rect x="{x}" y="{base_y - h}" width="{w}" height="{h + 400}" fill="{color}"/>')
        if lit:
            out.append(_windows(rng, x + 8, base_y - h + 20, w - 16, h - 30, max(3, w // 26), max(4, h // 34), lit))
        x += w + rng.randint(6, 30)
    return "".join(out)


def _skyline_core(rng, horizon, crane=False, sign=None):
    far = (f'<rect width="{W}" height="{H}" fill="url(#sky)"/>' + _glow(820, 520, 360, "#E8CF8A", 0.22, "moon")
           + f'<circle cx="820" cy="520" r="54" fill="#EDE3C6" opacity=".85"/>'
           + _towers(rng, horizon, 0, 260, 620, "#0E1219", 0.10))
    mid = _towers(rng, horizon + 60, 0, 380, 900, "#080A0F", 0.30, wmin=120, wmax=230)
    if crane:
        mid += ('<g stroke="#1B1F27" stroke-width="10" fill="none"><path d="M300 1400 L300 560 M300 600 L760 600 M300 600 L160 640 '
                'M300 560 L300 520 L330 600 M700 600 L700 820"/></g><rect x="680" y="820" width="40" height="40" fill="#1B1F27"/>'
                '<circle cx="300" cy="520" r="7" fill="#C2553F"/>')
    if sign:
        mid += (f'<rect x="420" y="{horizon - 980}" width="300" height="64" fill="#0B0D12" stroke="{GOLD_D}" stroke-width="3"/>'
                f'<text x="570" y="{horizon - 935}" text-anchor="middle" font-family="Lora" font-size="38" fill="{GOLD_L}" '
                f'letter-spacing="6">{sign}</text>')
    near = (f'<rect x="0" y="{horizon + 60}" width="{W}" height="{H}" fill="url(#water)"/>'
            + "".join(f'<rect x="{rng.randint(0, W)}" y="{horizon + 90 + rng.randint(0, 500)}" width="{rng.randint(30, 140)}" height="3" '
                      f'fill="{GOLD_L}" opacity="{0.08 + 0.2 * rng.random():.2f}"/>' for _ in range(70)))
    defs = ('<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#05070C"/>'
            '<stop offset="0.55" stop-color="#101827"/><stop offset="1" stop-color="#1A1A1F"/></linearGradient>'
            '<linearGradient id="water" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0B0E14"/>'
            '<stop offset="1" stop-color="#000"/></linearGradient>')
    return defs, far, mid, near


def layers(name, seed=7):
    rng = random.Random(f"{name}-{seed}")
    defs, far, mid, near = "", "", "", ""
    if name in ("skyline", "site", "tower"):
        defs, far, mid, near = _skyline_core(rng, 1500, crane=(name == "site"), sign="WHITLOCK" if name == "tower" else None)
    elif name == "cafe":
        defs = ('<linearGradient id="wall" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#140D09"/>'
                '<stop offset="1" stop-color="#070504"/></linearGradient>'
                '<linearGradient id="counter" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#3A2518"/>'
                '<stop offset="1" stop-color="#120B07"/></linearGradient>'
                '<linearGradient id="street" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0B1220"/>'
                '<stop offset="1" stop-color="#16151A"/></linearGradient>')
        bokeh = "".join(f'<circle cx="{rng.randint(60, 520)}" cy="{rng.randint(420, 1180)}" r="{rng.randint(10, 34)}" '
                        f'fill="{rng.choice([GOLD_L, "#F0B36B", "#9FB4D9"])}" opacity="{0.12 + 0.3 * rng.random():.2f}"/>' for _ in range(26))
        far = (f'<rect width="{W}" height="{H}" fill="url(#wall)"/>'
               f'<rect x="40" y="360" width="520" height="900" rx="6" fill="url(#street)"/>{bokeh}'
               f'<path d="M40 360 h520 v900 h-520Z M300 360 v900 M40 800 h520" stroke="#2A1D14" stroke-width="16" fill="none"/>'
               f'<rect x="640" y="420" width="470" height="300" rx="10" fill="#0F1512" stroke="#3A2A1C" stroke-width="10"/>'
               f'<text x="875" y="500" text-anchor="middle" font-family="Lora" font-style="italic" font-size="50" fill="{GOLD_L}">Ember &amp; Bean</text>'
               + "".join(f'<rect x="690" y="{540 + i * 40}" width="{rng.randint(220, 340)}" height="8" rx="4" fill="#E9E4DA" opacity=".35"/>'
                         f'<rect x="1030" y="{540 + i * 40}" width="44" height="8" rx="4" fill="{GOLD}" opacity=".7"/>' for i in range(4)))
        lamps = ""
        for i, x in enumerate((250, 600, 950)):
            lamps += (f'<line x1="{x}" y1="0" x2="{x}" y2="300" stroke="#2A2420" stroke-width="4"/>'
                      f'<path d="M{x - 60} 360 Q{x} 270 {x + 60} 360Z" fill="#1E1A16"/>'
                      + _glow(x, 380, 300, "#F2B865", 0.30, f"lamp{i}") + f'<ellipse cx="{x}" cy="362" rx="44" ry="10" fill="#FFD9A0" opacity=".9"/>')
        mid = lamps + (f'<rect x="640" y="760" width="470" height="14" fill="#2A1D14"/>'
                       + "".join(f'<rect x="{660 + i * 74}" y="{712}" width="50" height="48" rx="10" fill="#E9E4DA" opacity=".75"/>' for i in range(6)))
        near = (f'<rect x="0" y="1480" width="{W}" height="700" fill="url(#counter)"/>'
                f'<rect x="0" y="1480" width="{W}" height="10" fill="{GOLD_D}" opacity=".8"/>'
                f'<rect x="820" y="1290" width="250" height="200" rx="16" fill="#1C1B1D" stroke="#5A5650" stroke-width="5"/>'
                f'<rect x="850" y="1320" width="190" height="34" rx="6" fill="#2E2C2F"/><circle cx="900" cy="1400" r="18" fill="#3A3A3E"/>'
                f'<circle cx="990" cy="1400" r="18" fill="#3A3A3E"/><rect x="880" y="1440" width="40" height="40" rx="6" fill="#E9E4DA" opacity=".8"/>'
                f'<rect x="80" y="1400" width="120" height="80" rx="10" fill="#E9E4DA" opacity=".6"/>')
    elif name in ("office", "boardroom"):
        d2, f2, m2, n2 = _skyline_core(rng, 1240)
        defs = d2 + ('<linearGradient id="desk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1D1C1F"/>'
                     '<stop offset="1" stop-color="#050505"/></linearGradient>')
        far = f'<g opacity=".75">{f2}{m2}</g>'
        mullions = "".join(f'<rect x="{x}" y="0" width="16" height="1500" fill="#0A0A0C"/>' for x in range(0, W, 300))
        mid = (mullions + f'<rect x="0" y="0" width="{W}" height="120" fill="#09090B"/>'
               f'<rect x="0" y="1420" width="{W}" height="90" fill="#0C0C0E"/>' + _glow(594, 60, 700, GOLD, 0.10, "ceil"))
        if name == "office":
            near = (f'<rect x="0" y="1500" width="{W}" height="700" fill="url(#desk)"/><rect x="0" y="1500" width="{W}" height="6" fill="{GOLD_D}"/>'
                    f'<rect x="700" y="1180" width="400" height="260" rx="12" fill="#0B0F16" stroke="#2C3340" stroke-width="6"/>'
                    f'<polyline points="730,1390 790,1350 850,1370 910,1300 970,1320 1030,1240 1070,1260" stroke="{GOLD}" stroke-width="6" fill="none"/>'
                    f'<rect x="880" y="1440" width="40" height="60" fill="#1A1A1D"/>' + _glow(900, 1310, 340, "#6F8FCB", 0.18, "mon")
                    + f'<path d="M150 1500 L190 1260 L240 1260 L200 1500Z" fill="#1E1C1A"/>' + _glow(215, 1250, 260, "#F2B865", 0.28, "dl"))
        else:
            near = (f'<path d="M0 2112 L380 1460 L808 1460 L1188 2112Z" fill="url(#desk)"/>'
                    f'<path d="M380 1460 L808 1460" stroke="{GOLD_D}" stroke-width="5"/>'
                    + "".join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#0D0D10"/>'
                              for x, y, w, h in [(250, 1420, 90, 160), (848, 1420, 90, 160), (120, 1600, 130, 230), (938, 1600, 130, 230)]))
    elif name == "apartment":
        defs = ('<linearGradient id="awall" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#16131A"/>'
                '<stop offset="1" stop-color="#08070A"/></linearGradient>')
        d2, f2, m2, n2 = _skyline_core(rng, 1100)
        defs += d2
        far = (f'<rect width="{W}" height="{H}" fill="url(#awall)"/><g transform="translate(640 380) scale(0.42)">{f2}{m2}</g>'
               f'<rect x="640" y="380" width="500" height="560" fill="none" stroke="#1F1B22" stroke-width="22"/>'
               f'<path d="M890 380 v560 M640 660 h500" stroke="#1F1B22" stroke-width="12"/>'
               f'<rect x="90" y="420" width="300" height="400" fill="#141118" stroke="#2A2430" stroke-width="8"/>'
               f'<circle cx="240" cy="580" r="80" fill="none" stroke="{GOLD_D}" stroke-width="6" opacity=".6"/>')
        mid = _glow(240, 1230, 420, "#F2B865", 0.26, "alamp") + '<path d="M180 1260 L210 1120 L270 1120 L300 1260Z" fill="#2A2420"/>'
        near = (f'<rect x="0" y="1500" width="{W}" height="700" fill="#120F0D"/><rect x="0" y="1500" width="{W}" height="6" fill="{GOLD_D}" opacity=".7"/>'
                f'<path d="M640 1500 L700 1330 L1000 1330 L1060 1500Z" fill="#1A1C22"/>' + _glow(850, 1400, 280, "#8FA9E0", 0.20, "lap")
                + "".join(f'<rect x="{120 + i * 6}" y="{1440 - i * 14}" width="240" height="14" fill="#E9E4DA" opacity="{0.5 + 0.08 * i:.2f}" transform="rotate({rng.randint(-4, 4)} 240 1440)"/>' for i in range(5)))
    elif name == "bank":
        defs = ('<linearGradient id="marble" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#121214"/>'
                '<stop offset="1" stop-color="#050506"/></linearGradient>')
        far = (f'<rect width="{W}" height="{H}" fill="url(#marble)"/>'
               + "".join(f'<rect x="{x}" y="200" width="110" height="1300" fill="#17171A"/><rect x="{x - 14}" y="180" width="138" height="40" fill="#1E1E22"/>' for x in (90, 380, 700, 990)))
        mid = (_glow(594, 900, 560, GOLD, 0.16, "vault") + f'<circle cx="594" cy="900" r="330" fill="#0E0E10" stroke="{GOLD_D}" stroke-width="18"/>'
               f'<circle cx="594" cy="900" r="250" fill="none" stroke="#2A2A2E" stroke-width="10"/>'
               + "".join(f'<line x1="594" y1="900" x2="{594 + 230 * c:.0f}" y2="{900 + 230 * s:.0f}" stroke="{GOLD}" stroke-width="12" stroke-linecap="round"/>'
                         for c, s in [(1, 0), (-0.5, 0.866), (-0.5, -0.866)]) + f'<circle cx="594" cy="900" r="40" fill="{GOLD}"/>')
        near = (f'<rect x="0" y="1500" width="{W}" height="700" fill="#0A0A0B"/>'
                + "".join(f'<path d="M{x} 1500 L{x * 2 - 594} 2112" stroke="#1C1C20" stroke-width="3"/>' for x in range(0, W + 1, 132)))
    elif name == "street":
        defs = ('<linearGradient id="road" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#101219"/>'
                '<stop offset="1" stop-color="#030304"/></linearGradient>')
        far = (f'<rect width="{W}" height="{H}" fill="#06070A"/>' + _towers(rng, 900, 0, 300, 700, "#0C0E13", 0.18))
        shops = ""
        for i, (x, w, sign) in enumerate([(-20, 420, "PAWN"), (420, 360, "EMBER &amp; BEAN"), (800, 420, "FOR LEASE")]):
            col = GOLD_L if i == 1 else ("#C2553F" if i == 2 else "#9FB4D9")
            shops += (f'<rect x="{x}" y="700" width="{w}" height="820" fill="#0E0D10" stroke="#1B1A1E" stroke-width="10"/>'
                      f'<rect x="{x + 30}" y="900" width="{w - 60}" height="520" fill="{col}" opacity=".12"/>'
                      f'<text x="{x + w / 2}" y="820" text-anchor="middle" font-family="Archivo" font-weight="700" font-size="44" '
                      f'letter-spacing="4" fill="{col}">{sign}</text>' + _glow(x + w / 2, 1160, 300, col, 0.14, f"shop{i}"))
        mid = shops
        rain = "".join(f'<line x1="{(x := rng.randint(0, W))}" y1="{(y := rng.randint(0, 1900))}" x2="{x - 10}" y2="{y + 60}" stroke="#C9D3E8" '
                       f'stroke-width="2" opacity="{0.08 + 0.15 * rng.random():.2f}"/>' for _ in range(160))
        near = (f'<rect x="0" y="1520" width="{W}" height="700" fill="url(#road)"/>'
                + "".join(f'<rect x="{rng.randint(0, W)}" y="{1560 + rng.randint(0, 400)}" width="{rng.randint(40, 160)}" height="4" fill="{rng.choice([GOLD_L, "#C2553F"])}" '
                          f'opacity="{0.1 + 0.2 * rng.random():.2f}"/>' for _ in range(40)) + rain)
    elif name == "penthouse":  # Gold Hill
        d2, f2, m2, n2 = _skyline_core(rng, 1500)
        defs = d2 + ('<linearGradient id="pfloor" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1A1714"/>'
                     '<stop offset="1" stop-color="#050404"/></linearGradient>')
        far = (f'<rect width="{W}" height="{H}" fill="#07070A"/><g transform="translate(0 300) scale(1 0.8)" opacity=".9">{f2}{m2}</g>'
               + "".join(f'<rect x="{x}" y="120" width="14" height="1400" fill="#0B0B0D"/>' for x in (0, 396, 792, 1174)))
        mid = (f'<rect x="0" y="0" width="{W}" height="130" fill="#0A090B"/>' + _glow(594, 150, 520, GOLD_L, 0.20, "chand")
               + f'<path d="M594 0 V110" stroke="{GOLD_D}" stroke-width="4"/>'
               + "".join(f'<circle cx="{594 + 120 * __import__("math").cos(a / 6 * 6.283):.0f}" cy="{150 + 26 * __import__("math").sin(a / 6 * 6.283):.0f}" r="9" fill="{GOLD_L}"/>' for a in range(6))
               + f'<ellipse cx="594" cy="150" rx="130" ry="30" fill="none" stroke="{GOLD}" stroke-width="5"/>')
        near = (f'<rect x="0" y="1500" width="{W}" height="700" fill="url(#pfloor)"/><rect x="0" y="1500" width="{W}" height="5" fill="{GOLD_D}"/>'
                f'<path d="M60 1500 Q60 1380 180 1380 L500 1380 Q560 1380 560 1440 L560 1500Z" fill="#1E1B19"/>'
                f'<rect x="760" y="1420" width="300" height="20" rx="10" fill="#2A2622"/><rect x="900" y="1440" width="20" height="60" fill="#2A2622"/>'
                f'<path d="M840 1420 l14 -60 l14 60Z" fill="{GOLD_L}" opacity=".55"/>')
    elif name == "loft":  # North Quay startup
        defs = ('<linearGradient id="brick" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1B1210"/>'
                '<stop offset="1" stop-color="#0A0706"/></linearGradient>')
        bricks = "".join(f'<rect x="{(c * 120 + (60 if r % 2 else 0)) - 60}" y="{r * 46}" width="112" height="40" fill="#2A1914" opacity="{0.35 + 0.35 * rng.random():.2f}"/>'
                         for r in range(0, 32) for c in range(0, 11))
        far = (f'<rect width="{W}" height="{H}" fill="url(#brick)"/>{bricks}'
               f'<rect x="80" y="330" width="460" height="640" fill="#0B1322"/>'
               + "".join(f'<path d="M80 {y} h460" stroke="#151515" stroke-width="10"/>' for y in (490, 650, 810))
               + "".join(f'<path d="M{x} 330 v640" stroke="#151515" stroke-width="10"/>' for x in (233, 386))
               + f'<rect x="80" y="330" width="460" height="640" fill="none" stroke="#151515" stroke-width="18"/>'
               f'<text x="860" y="520" text-anchor="middle" font-family="Archivo" font-weight="800" font-size="60" letter-spacing="6" fill="{GOLD_L}" opacity=".9">KESTREL PAY</text>'
               + _glow(860, 500, 320, GOLD, 0.16, "neon"))
        mid = "".join(f'<line x1="{x}" y1="0" x2="{x}" y2="{y}" stroke="#2A2420" stroke-width="3"/><circle cx="{x}" cy="{y + 14}" r="14" fill="#FFD9A0"/>'
                      + _glow(x, y + 14, 160, "#F2B865", 0.30, f"bulb{i}") for i, (x, y) in enumerate([(200, 220), (420, 300), (700, 240), (960, 310)]))
        mid += (f'<rect x="640" y="700" width="440" height="300" rx="8" fill="#E9E4DA" opacity=".10" stroke="#E9E4DA" stroke-opacity=".25" stroke-width="4"/>'
                f'<polyline points="670,960 740,920 810,930 880,860 950,880 1040,760" stroke="{GOLD}" stroke-width="6" fill="none"/>')
        near = (f'<rect x="0" y="1480" width="{W}" height="700" fill="#141012"/><rect x="0" y="1480" width="{W}" height="6" fill="{GOLD_D}" opacity=".7"/>'
                + "".join(f'<path d="M{x} 1480 L{x + 40} 1330 L{x + 280} 1330 L{x + 320} 1480Z" fill="#1C1F26"/>' + _glow(x + 160, 1400, 220, "#8FA9E0", 0.16, f"lt{x}") for x in (80, 760)))
    else:  # void: the explainer room
        defs = ('<radialGradient id="vd" cx="0.5" cy="0.42" r="0.75"><stop offset="0" stop-color="#17140C"/>'
                '<stop offset="1" stop-color="#000"/></radialGradient>')
        far = f'<rect width="{W}" height="{H}" fill="url(#vd)"/>'
        grid = "".join(f'<path d="M{594 + (x - 594) * 0.25:.0f} 1300 L{x} 2112" stroke="{GOLD_D}" stroke-width="2" opacity=".35"/>' for x in range(-600, 1800, 120))
        grid += "".join(f'<line x1="0" y1="{y}" x2="{W}" y2="{y}" stroke="{GOLD_D}" stroke-width="2" opacity="{0.08 + (y - 1300) / 2200:.2f}"/>'
                        for y in (1300, 1340, 1400, 1480, 1590, 1740, 1940))
        mid = grid
        near = "".join(f'<circle cx="{rng.randint(0, W)}" cy="{rng.randint(0, H)}" r="{rng.choice([1.5, 2, 3])}" fill="{GOLD_L}" '
                       f'opacity="{0.15 + 0.4 * rng.random():.2f}"/>' for _ in range(90))
    return defs, far, mid, near


def build(name, seed=7):
    defs, far, mid, near = layers(name, seed)
    return (f'<svg class="set" viewBox="0 0 {W} {H}" width="{W}" height="{H}" xmlns="http://www.w3.org/2000/svg">'
            f'<defs>{defs}</defs><g class="L-far">{far}</g><g class="L-mid">{mid}</g><g class="L-near">{near}</g></svg>')


SETS = ["cafe", "skyline", "site", "tower", "office", "boardroom", "apartment", "bank", "street", "penthouse", "loft", "void"]

if __name__ == "__main__":
    html = ['<html><head><style>@font-face{font-family:Lora;src:url(../fonts/Lora.ttf)}@font-face{font-family:Archivo;src:url(../fonts/Archivo.ttf)}</style></head>'
            '<body style="margin:0;background:#000;display:flex;flex-wrap:wrap;width:1900px">']
    for n in SETS:
        html.append(f'<div style="width:380px;height:676px;overflow:hidden"><div style="transform:scale(0.32);transform-origin:0 0">{build(n)}</div></div>')
    open("/home/claude/formula-finanza/engine/_sets.html", "w").write("".join(html) + "</body></html>")
