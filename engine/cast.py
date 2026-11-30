"""Money Behind cast: draws every fictional character as an SVG bust from universe/characters.json.

Same input -> same drawing, so a character looks identical in every episode.
The SVG exposes hooks the renderer animates per frame:
  .eyes-open / .eyes-closed  (blink)
  .mouth-rest / .mouth-talk + ellipse.mouth-o  (talking, driven by the voice level)
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
BIBLE = os.path.join(HERE, "..", "universe", "characters.json")

EXPRESSIONS = ["neutral", "smile", "happy", "worried", "shocked", "confident", "sad", "stern", "thinking"]


def load_bible():
    with open(BIBLE) as f:
        return json.load(f)


def _shade(hex_color, f):
    """f < 1 darkens, f > 1 lightens."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    if f < 1:
        r, g, b = (int(c * f) for c in (r, g, b))
    else:
        r, g, b = (int(c + (255 - c) * (f - 1)) for c in (r, g, b))
    return "#%02x%02x%02x" % (max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))


# ---------- expression tables ----------
# brows: (inner_dy, outer_dy, tilt) ; lid: upper-lid drop 0..1 ; mouth: kind
EXPR = {
    "neutral":   dict(bi=0, bo=0, lid=0.10, mouth="flat"),
    "smile":     dict(bi=-2, bo=-2, lid=0.12, mouth="smile"),
    "happy":     dict(bi=-8, bo=-6, lid=0.05, mouth="grin"),
    "worried":   dict(bi=-12, bo=6, lid=0.05, mouth="worried"),
    "shocked":   dict(bi=-16, bo=-14, lid=0.0, mouth="o"),
    "confident": dict(bi=4, bo=-4, lid=0.32, mouth="smirk"),
    "sad":       dict(bi=-10, bo=8, lid=0.30, mouth="sad"),
    "stern":     dict(bi=9, bo=-3, lid=0.25, mouth="tight"),
    "thinking":  dict(bi=-6, bo=2, lid=0.20, mouth="side"),
}


def _mouth(kind, lip, cx=300, y=428):
    s = f'stroke="{lip}" stroke-width="6" stroke-linecap="round" fill="none"'
    if kind == "flat":
        return f'<path d="M{cx-26} {y} Q{cx} {y+4} {cx+26} {y}" {s}/>'
    if kind == "smile":
        return f'<path d="M{cx-34} {y-4} Q{cx} {y+20} {cx+34} {y-4}" {s}/>'
    if kind == "grin":
        return (f'<path d="M{cx-38} {y-6} Q{cx} {y+34} {cx+38} {y-6} Q{cx} {y+6} {cx-38} {y-6}Z" fill="#3a1414"/>'
                f'<path d="M{cx-30} {y-2} Q{cx} {y+6} {cx+30} {y-2} L{cx+26} {y+5} Q{cx} {y+11} {cx-26} {y+5}Z" fill="#f4efe6"/>')
    if kind == "worried":
        return f'<path d="M{cx-26} {y+6} Q{cx-10} {y-6} {cx} {y+2} Q{cx+12} {y+8} {cx+26} {y}" {s}/>'
    if kind == "o":
        return f'<ellipse cx="{cx}" cy="{y+4}" rx="15" ry="20" fill="#3a1414"/>'
    if kind == "smirk":
        return f'<path d="M{cx-24} {y+2} Q{cx+4} {y+8} {cx+30} {y-8}" {s}/>'
    if kind == "sad":
        return f'<path d="M{cx-28} {y+10} Q{cx} {y-8} {cx+28} {y+10}" {s}/>'
    if kind == "tight":
        return f'<path d="M{cx-24} {y+2} L{cx+24} {y+2}" {s}/>'
    if kind == "side":
        return f'<path d="M{cx-14} {y+2} Q{cx+8} {y+6} {cx+28} {y-2}" {s}/>'
    return ""


def _eye(cx, cy, iris, lid, side, skin_dark, lash):
    # almond eye; side = -1 left, +1 right (outer corner direction)
    w, h = 27, 14
    o = cx + side * w
    i = cx - side * w
    white = f'M{i} {cy} Q{cx} {cy-h-4} {o} {cy-2} Q{cx} {cy+h} {i} {cy}Z'
    lid_y = cy - h + lid * 2 * h
    out = [f'<path d="{white}" fill="#f3eee6"/>',
           f'<clipPath id="EYE{{uid}}{side}"><path d="{white}"/></clipPath>',
           f'<g clip-path="url(#EYE{{uid}}{side})">',
           f'<circle cx="{cx}" cy="{cy+1}" r="12.5" fill="{iris}"/>',
           f'<circle cx="{cx}" cy="{cy+1}" r="6" fill="#0d0a08"/>',
           f'<circle cx="{cx+4}" cy="{cy-4}" r="3.2" fill="#ffffff" opacity="0.9"/>',
           f'<rect x="{cx-40}" y="{cy-40}" width="80" height="{max(0, lid_y-(cy-40))}" fill="{skin_dark}"/>',
           '</g>',
           f'<path d="M{i} {cy} Q{cx} {lid_y-6 if lid < 0.2 else lid_y-3} {o} {cy-2}" stroke="{lash}" stroke-width="4.5" fill="none" stroke-linecap="round"/>']
    return "".join(out)


def _eye_closed(cx, cy, side, lash):
    w = 27
    return f'<path d="M{cx-w} {cy+1} Q{cx} {cy+9} {cx+w} {cy+1}" stroke="{lash}" stroke-width="4.5" fill="none" stroke-linecap="round"/>'


def _brow(cx, cy, side, bi, bo, color, thick=9):
    i = cx - side * 26
    o = cx + side * 30
    return (f'<path d="M{i} {cy+bi} Q{cx} {cy-8+(bi+bo)/2} {o} {cy+bo+4}" stroke="{color}" '
            f'stroke-width="{thick}" stroke-linecap="round" fill="none"/>')


# ---------- hair ----------
def _hair_back(style, c):
    if style == "bun":
        return (f'<path d="M178 330 C170 180 240 140 300 140 C360 140 430 180 422 330 C410 250 380 205 300 205 C220 205 190 250 178 330Z" fill="{c}"/>'
                f'<circle cx="300" cy="118" r="62" fill="{c}"/>'
                f'<path d="M262 96 Q300 70 338 96" stroke="{_shade(c,1.25)}" stroke-width="6" fill="none" opacity=".6"/>')
    if style == "bob":
        return f'<path d="M168 300 C160 170 230 128 300 128 C370 128 440 170 432 300 L440 440 Q405 462 372 446 L370 300 L230 300 L228 446 Q195 462 160 440Z" fill="{c}"/>'
    if style == "curly":
        blobs = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x, y, r in
                        [(210, 230, 52), (250, 180, 56), (300, 165, 60), (350, 180, 56), (392, 230, 52), (190, 290, 40), (410, 290, 40)])
        return blobs
    return ""


def _hair_front(style, c, acc):
    hl = _shade(c, 1.22)
    dk = _shade(c, 0.75)
    if style == "bun":
        return (f'<path d="M186 300 C190 210 250 186 300 188 C356 186 412 214 414 300 C392 238 350 224 312 226 C330 240 334 252 330 262 C300 236 250 232 214 262 C204 272 194 286 186 300Z" fill="{c}"/>'
                f'<path d="M232 220 Q280 200 330 212" stroke="{hl}" stroke-width="5" fill="none" opacity=".55"/>')
    if style == "curly":
        blobs = "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>' for x, y, r in
                        [(222, 238, 30), (258, 214, 32), (298, 206, 34), (338, 214, 32), (376, 236, 30), (200, 270, 24), (400, 270, 24)])
        rings = "".join(f'<circle cx="{x}" cy="{y}" r="10" stroke="{hl}" stroke-width="3" fill="none" opacity=".45"/>' for x, y in
                        [(240, 222), (300, 200), (356, 222), (214, 258), (388, 258), (276, 186), (326, 186)])
        return blobs + rings
    if style == "sidepart":
        return (f'<path d="M184 312 C176 200 240 160 306 162 C372 160 428 206 418 312 C410 262 396 236 372 226 C330 246 270 236 236 214 C214 236 196 270 184 312Z" fill="{c}"/>'
                f'<path d="M236 214 C270 236 330 246 372 226" stroke="{dk}" stroke-width="4" fill="none" opacity=".6"/>'
                f'<path d="M262 180 Q320 166 380 196" stroke="{hl}" stroke-width="6" fill="none" opacity=".6"/>')
    if style == "swept":
        return (f'<path d="M190 330 C176 206 232 146 302 144 C374 144 428 204 410 330 C406 296 402 268 394 250 C380 226 356 214 330 214 C304 216 276 212 252 218 C226 226 210 242 204 262 C198 280 194 304 190 330Z" fill="{c}"/>'
                f'<path d="M232 196 Q300 160 382 204 M226 222 Q300 186 392 232 M250 176 Q310 150 366 178" stroke="{_shade(c,0.78)}" stroke-width="4" fill="none" opacity=".75"/>')
    if style == "bob":
        return (f'<path d="M184 300 C182 196 240 150 300 150 C360 150 418 196 416 300 C402 268 386 256 372 250 L372 262 L230 262 L228 250 C212 256 196 270 184 300Z" fill="{c}"/>'
                f'<path d="M228 262 L372 262" stroke="{c}" stroke-width="2"/>'
                f'<path d="M240 190 Q300 170 360 190" stroke="{_shade(c,1.6)}" stroke-width="6" fill="none" opacity=".35"/>')
    if style == "slick":
        tmp = ""
        if "temples" in acc:
            tmp = ('<path d="M192 300 Q196 266 210 244 M200 312 Q204 276 216 256 M408 300 Q404 266 390 244 M400 312 Q396 276 384 256" '
                   'stroke="#9A958F" stroke-width="5" fill="none" stroke-linecap="round" opacity=".9"/>')
        return (f'<path d="M186 318 C176 196 236 146 302 146 C368 146 428 196 414 318 C410 282 404 256 392 240 C368 230 336 226 300 240 C264 226 234 230 210 240 C198 258 190 284 186 318Z" fill="{c}"/>'
                f'<path d="M236 196 Q300 166 372 196 M224 216 Q300 186 382 218 M214 232 Q300 202 392 234" stroke="{hl}" stroke-width="4" fill="none" opacity=".5"/>' + tmp)
    return ""


# ---------- outfits ----------
def _outfit(kind, top, accent, skin):
    torso = "M40 1000 C52 640 160 588 248 566 L352 566 C440 588 548 640 560 1000Z"
    dk = _shade(top, 0.72)
    out = [f'<path d="{torso}" fill="{top}"/>']
    if kind == "apron":
        out += [f'<path d="M262 566 L300 640 L338 566 Z" fill="{skin}"/>',
                f'<path d="M248 566 L300 650 L352 566 L372 572 L300 676 L228 572Z" fill="{_shade(top,0.88)}"/>',
                f'<path d="M200 1000 L214 640 Q300 668 386 640 L400 1000Z" fill="{accent}"/>',
                f'<path d="M214 640 L232 584 M386 640 L368 584" stroke="{accent}" stroke-width="16" stroke-linecap="round"/>',
                f'<rect x="262" y="700" width="76" height="46" rx="8" fill="{_shade(accent,0.8)}"/>']
    elif kind == "hoodie":
        out += [f'<path d="M188 600 Q300 690 412 600 Q400 560 352 556 Q300 610 248 556 Q200 560 188 600Z" fill="{dk}"/>',
                f'<path d="M282 640 L276 728 M318 640 L324 728" stroke="{accent}" stroke-width="6" stroke-linecap="round"/>',
                f'<circle cx="276" cy="732" r="6" fill="{accent}"/><circle cx="324" cy="732" r="6" fill="{accent}"/>',
                f'<path d="M190 1000 Q300 760 410 1000" stroke="{dk}" stroke-width="10" fill="none" opacity=".6"/>']
    elif kind == "blazer_tie":
        out += [f'<path d="M248 566 L300 610 L352 566 L340 1000 L260 1000Z" fill="#F1EEE8"/>',
                f'<path d="M290 612 L310 612 L318 760 L300 790 L282 760Z" fill="{accent}"/>',
                f'<path d="M288 600 L312 600 L310 618 L290 618Z" fill="{_shade(accent,0.75)}"/>',
                f'<path d="M248 566 L300 612 L262 1000 L170 1000 L196 640Z" fill="{dk}"/>',
                f'<path d="M352 566 L300 612 L338 1000 L430 1000 L404 640Z" fill="{dk}"/>',
                f'<path d="M248 566 L222 600 L270 690 L300 612Z" fill="{_shade(top,1.12)}"/>',
                f'<path d="M352 566 L378 600 L330 690 L300 612Z" fill="{_shade(top,1.12)}"/>']
    elif kind == "suit_open":
        out += [f'<path d="M252 566 L300 640 L348 566 L338 1000 L262 1000Z" fill="#F1EEE8"/>',
                f'<path d="M262 566 L300 640 L338 566 L320 562 L300 600 L280 562Z" fill="{skin}"/>',
                f'<path d="M252 566 L300 640 L266 1000 L170 1000 L196 640Z" fill="{dk}"/>',
                f'<path d="M348 566 L300 640 L334 1000 L430 1000 L404 640Z" fill="{dk}"/>',
                f'<path d="M252 566 L224 602 L276 700 L300 640Z" fill="{_shade(top,1.18)}"/>',
                f'<path d="M348 566 L376 602 L324 700 L300 640Z" fill="{_shade(top,1.18)}"/>',
                f'<path d="M372 690 L404 680 L410 700 L378 708Z" fill="{accent}"/>']
    elif kind == "blazer_top":
        out += [f'<path d="M244 566 Q300 620 356 566 L346 1000 L254 1000Z" fill="{accent}"/>',
                f'<path d="M244 566 L300 650 L262 1000 L170 1000 L194 640Z" fill="{dk}"/>',
                f'<path d="M356 566 L300 650 L338 1000 L430 1000 L406 640Z" fill="{dk}"/>',
                f'<path d="M244 566 L216 604 L272 712 L300 650Z" fill="{_shade(top,1.15)}"/>',
                f'<path d="M356 566 L384 604 L328 712 L300 650Z" fill="{_shade(top,1.15)}"/>']
    elif kind == "suit_tie_loose":
        out += [f'<path d="M248 566 L300 618 L352 566 L340 1000 L260 1000Z" fill="#F1EEE8"/>',
                f'<path d="M262 566 L300 600 L338 566 L322 560 L300 584 L278 560Z" fill="{skin}"/>',
                f'<path d="M292 626 L314 626 L326 770 L306 796 L288 770Z" fill="{accent}" transform="rotate(4 300 626)"/>',
                f'<path d="M290 610 L314 610 L314 630 L292 630Z" fill="{_shade(accent,0.75)}" transform="rotate(4 300 620)"/>',
                f'<path d="M248 566 L300 618 L262 1000 L170 1000 L196 640Z" fill="{dk}"/>',
                f'<path d="M352 566 L300 618 L338 1000 L430 1000 L404 640Z" fill="{dk}"/>',
                f'<path d="M248 566 L222 600 L270 690 L300 618Z" fill="{_shade(top,1.15)}"/>',
                f'<path d="M352 566 L378 600 L330 690 L300 618Z" fill="{_shade(top,1.15)}"/>']
    return "".join(out)


def character_svg(cid, expr="neutral", uid="0", bible=None, rim="#E8CF8A", flip=False):
    bible = bible or load_bible()
    ch = bible[cid]
    L = ch["look"]
    skin = L["skin"]
    sk_dk = _shade(skin, 0.82)
    sk_dk2 = _shade(skin, 0.70)
    lip = L.get("lip") or _shade(skin, 0.55)
    hair = L["hair"]
    acc = L.get("acc", [])
    e = EXPR.get(expr, EXPR["neutral"])
    fw = L.get("face", 1.0)
    jaw = L.get("jaw", 1.0)
    brow_c = _shade(hair, 0.8) if hair not in ("#C9C6C0",) else "#9C9892"
    lash = "#1b1210"

    face = (f"M{300-115*fw} 300 C{300-115*fw} 175 {300+115*fw} 175 {300+115*fw} 300 "
            f"C{300+115*fw} {395*jaw if jaw < 1 else 395} {300+70*jaw} 470 300 {482} "
            f"C{300-70*jaw} 470 {300-115*fw} {395*jaw if jaw < 1 else 395} {300-115*fw} 300Z")

    parts = []
    parts.append(f'<defs>'
                 f'<linearGradient id="SH{uid}" x1="0" x2="1"><stop offset="0.45" stop-color="#000" stop-opacity="0"/>'
                 f'<stop offset="1" stop-color="#000" stop-opacity="0.28"/></linearGradient>'
                 f'<linearGradient id="TS{uid}" x1="0" x2="1"><stop offset="0" stop-color="#000" stop-opacity="0"/>'
                 f'<stop offset="0.6" stop-color="#000" stop-opacity="0.10"/><stop offset="1" stop-color="#000" stop-opacity="0.42"/></linearGradient>'
                 f'<linearGradient id="RIM{uid}" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="{rim}" stop-opacity="0.95"/>'
                 f'<stop offset="1" stop-color="{rim}" stop-opacity="0.15"/></linearGradient>'
                 f'<clipPath id="FC{uid}"><path d="{face}"/></clipPath>'
                 f'<clipPath id="LH{uid}"><rect x="0" y="0" width="300" height="1000"/></clipPath>'
                 f'</defs>')
    HT = '<g transform="translate(0 32) translate(300 300) scale(1.08) translate(-300 -300)">'
    hb = _hair_back(L["hair_style"], hair)
    hf = _hair_front(L["hair_style"], hair, acc)
    rimcopy = re.sub(r'stroke="[^"]*"', '', re.sub(r'fill="[^"]*"', 'fill="none"', hb + hf))
    parts.append(HT + f'<g clip-path="url(#LH{uid})"><g stroke="{rim}" stroke-width="9" opacity=".55">{rimcopy}</g></g>' + hb + '</g>')
    # neck
    parts.append(f'<path d="M254 440 L254 574 Q300 600 346 574 L346 440Z" fill="{sk_dk}"/>')
    parts.append(f'<path d="M254 500 Q300 548 346 500 L346 530 Q300 566 254 530Z" fill="{sk_dk2}" opacity=".5"/>')
    parts.append(_outfit(L["outfit"], L["top"], L["accent"], skin))
    parts.append(f'<path d="M40 1000 C52 640 160 588 248 566 L352 566 C440 588 548 640 560 1000Z" fill="url(#TS{uid})"/>')
    parts.append(HT)
    parts.append(f'<ellipse cx="{300-118*fw}" cy="338" rx="19" ry="33" fill="{sk_dk}"/>'
                 f'<ellipse cx="{300+118*fw}" cy="338" rx="19" ry="33" fill="{sk_dk}"/>')
    # face
    parts.append(f'<path d="{face}" fill="{skin}"/>')
    parts.append(f'<g clip-path="url(#FC{uid})"><rect x="150" y="150" width="320" height="360" fill="url(#SH{uid})"/>'
                 f'<ellipse cx="300" cy="470" rx="90" ry="26" fill="{sk_dk}" opacity=".35"/></g>')
    if "beard" in acc:
        parts.append(f'<path d="M{300-110*fw} 362 C{300-106*fw} 440 {300-62} 490 300 496 C{300+62} 490 {300+106*fw} 440 {300+110*fw} 362 '
                     f'L{300+98*fw} 360 C{300+92*fw} 404 352 420 300 414 C248 420 {300-92*fw} 404 {300-98*fw} 360Z" fill="{hair}" opacity=".96"/>'
                     f'<path d="M258 412 Q300 394 342 412 Q300 424 258 412Z" fill="{hair}"/>')
    # cheeks
    parts.append(f'<ellipse cx="236" cy="392" rx="26" ry="14" fill="#d9776b" opacity=".12"/>'
                 f'<ellipse cx="364" cy="392" rx="26" ry="14" fill="#d9776b" opacity=".12"/>')
    # eyes
    ey = 338
    parts.append('<g class="eyes-open">' + _eye(252, ey, L["iris"], e["lid"], -1, sk_dk, lash).replace("{uid}", uid)
                 + _eye(348, ey, L["iris"], e["lid"], 1, sk_dk, lash).replace("{uid}", uid) + '</g>')
    parts.append('<g class="eyes-closed" style="display:none">' + _eye_closed(252, ey, -1, lash)
                 + _eye_closed(348, ey, 1, lash) + '</g>')
    # brows
    parts.append(_brow(252, 298, -1, e["bi"], e["bo"], brow_c) + _brow(348, 298, 1, e["bi"], e["bo"], brow_c))
    # nose
    parts.append(f'<path d="M304 348 C300 372 288 388 290 396 Q300 404 312 396" stroke="{sk_dk2}" stroke-width="5" fill="none" stroke-linecap="round" opacity=".8"/>')
    # mouth
    mouth_y = 430
    parts.append(f'<g class="mouth-rest">{_mouth(e["mouth"], lip, 300, mouth_y)}</g>')
    parts.append(f'<g class="mouth-talk" style="display:none"><ellipse class="mouth-o" cx="300" cy="{mouth_y+2}" rx="22" ry="6" fill="#3a1414"/>'
                 f'<path d="M278 {mouth_y-3} Q300 {mouth_y-10} 322 {mouth_y-3}" stroke="{lip}" stroke-width="5" fill="none" stroke-linecap="round"/></g>')
    # hair front
    parts.append(hf)
    # accessories
    if "glasses" in acc:
        parts.append('<g stroke="#1a1410" stroke-width="6" fill="none"><circle cx="252" cy="340" r="36"/><circle cx="348" cy="340" r="36"/>'
                     '<path d="M288 336 Q300 328 312 336 M216 334 L188 326 M384 334 L412 326"/></g>'
                     '<path d="M226 318 L240 312" stroke="#fff" stroke-width="4" opacity=".35"/>')
    if "hoops" in acc:
        parts.append(f'<circle cx="{300-118*fw}" cy="384" r="11" stroke="#D9B45A" stroke-width="4" fill="none"/>'
                     f'<circle cx="{300+118*fw}" cy="384" r="11" stroke="#D9B45A" stroke-width="4" fill="none"/>')
    if "geo_earrings" in acc:
        for x in (300 - 118 * fw, 300 + 118 * fw):
            parts.append(f'<path d="M{x} 372 L{x-11} 400 L{x+11} 400Z" fill="none" stroke="#D9B45A" stroke-width="4"/>')
    # rim light on the left contour (gold practical light behind)
    parts.append(f'<path d="M{300-114*fw} 318 C{300-114*fw} 390 {300-80*jaw} 452 {300-34} 476" stroke="{rim}" stroke-width="4" fill="none" stroke-linecap="round" opacity=".7"/>')
    parts.append('</g>')
    parts.append(f'<path d="M44 800 C56 650 160 596 246 572" stroke="url(#RIM{uid})" stroke-width="6" fill="none" stroke-linecap="round" opacity=".75"/>')

    tr = ' transform="translate(600 0) scale(-1 1)"' if flip else ""
    return (f'<svg class="char" data-id="{cid}" viewBox="0 0 600 1000" xmlns="http://www.w3.org/2000/svg">'
            f'<g{tr}>' + "".join(parts) + '</g></svg>')


if __name__ == "__main__":
    import sys
    b = load_bible()
    ids = [k for k in b if not k.startswith("_") and k != "narrator"]
    html = ['<html><body style="margin:0;background:#111;display:flex;flex-wrap:wrap;width:1800px">']
    for i, cid in enumerate(ids):
        for j, ex in enumerate(sys.argv[1:] or ["neutral", "happy", "worried"]):
            html.append(f'<div style="width:300px;height:400px">{character_svg(cid, ex, uid=f"{i}{j}", bible=b)}</div>')
    html.append("</body></html>")
    open("/tmp/cast.html", "w").write("".join(html))
