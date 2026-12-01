"""Maps for POWER & CAPITAL from Natural Earth data (public domain), pre-simplified in power-and-capital/assets.

world.json  : 1:110m countries, Equal Earth projection (background and world maps)
europe.json : 1:50m countries clipped to Europe, Lambert azimuthal equal-area centred on 10E 52N
Country keys are Natural Earth ADM0_A3 codes (ITA, DEU, FRA ...).
"""
import json, math, os

ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
_cache = {}

EURO_AREA = ["AUT", "BEL", "BGR", "HRV", "CYP", "EST", "FIN", "FRA", "DEU", "GRC", "IRL", "ITA", "LVA", "LTU", "LUX", "MLT",
             "NLD", "PRT", "SVK", "SVN", "ESP"]  # 21 members since 1 January 2026 (ECB press release, 1 Jan 2026)


def _load(name):
    if name not in _cache:
        _cache[name] = json.load(open(os.path.join(ASSETS, name + ".json")))
    return _cache[name]


def equal_earth(lon, lat):
    A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
    M = math.sqrt(3) / 2
    l, p = math.radians(lon), math.radians(lat)
    th = math.asin(M * math.sin(p))
    t2, t6 = th * th, th ** 6
    x = 2 * math.sqrt(3) * l * math.cos(th) / (3 * (9 * A4 * t6 * t2 + 7 * A3 * t6 + 3 * A2 * t2 + A1))
    y = th * (A1 + A2 * t2 + t6 * (A3 + A4 * t2))
    return x, -y


def laea(lon, lat, lon0=10.0, lat0=52.0):
    l, p, l0, p0 = map(math.radians, (lon, lat, lon0, lat0))
    k = math.sqrt(2 / (1 + math.sin(p0) * math.sin(p) + math.cos(p0) * math.cos(p) * math.cos(l - l0)))
    x = k * math.cos(p) * math.sin(l - l0)
    y = k * (math.cos(p0) * math.sin(p) - math.sin(p0) * math.cos(p) * math.cos(l - l0))
    return x, -y


def _paths(data, proj, fit, width, height, pad=0.04):
    """Project every country, scale so that the `fit` box (x0, y0, x1, y1 in projected units) fills width x height."""
    x0, y0, x1, y1 = fit
    s = min(width / (x1 - x0), height / (y1 - y0)) * (1 - 2 * pad)
    ox = (width - (x1 - x0) * s) / 2 - x0 * s
    oy = (height - (y1 - y0) * s) / 2 - y0 * s
    out = {}
    for iso, c in data.items():
        d = []
        for ring in c["r"]:
            pts = [proj(lon, lat) for lon, lat in ring]
            d.append("M" + "L".join(f"{x * s + ox:.1f},{y * s + oy:.1f}" for x, y in pts) + "Z")
        out[iso] = "".join(d)
    return out, (lambda lon, lat: (proj(lon, lat)[0] * s + ox, proj(lon, lat)[1] * s + oy))


def _bounds(data, isos, proj):
    xs, ys = [], []
    for iso in isos:
        for ring in data[iso]["r"]:
            for lon, lat in ring:
                x, y = proj(lon, lat)
                xs.append(x); ys.append(y)
    return min(xs), min(ys), max(xs), max(ys)


def world_background(width, height):
    """Thin-stroke world map used as the moving backdrop of every scene."""
    data = _load("world")
    data = {k: v for k, v in data.items() if k != "ATA"}
    paths, _ = _paths(data, equal_earth, _bounds(data, data.keys(), equal_earth), width, height, pad=0.0)
    return "".join(f'<path d="{d}"/>' for d in paths.values())


def europe_map(highlight, width, height, focus=None, labels=None):
    """SVG body for a Europe map. highlight: list of ISO codes, revealed in order by the page script.
    focus: ISO list whose bounding box fills the frame (default: highlighted countries).
    labels: list of dicts {lon, lat, text} placed as markers."""
    data = _load("europe")
    focus = [i for i in (focus or highlight) if i in data]
    x0, y0, x1, y1 = _bounds(data, focus, laea)
    padx, pady = (x1 - x0) * 0.06, (y1 - y0) * 0.06
    paths, pt = _paths(data, laea, (x0 - padx, y0 - pady, x1 + padx, y1 + pady), width, height, pad=0.0)
    order = {iso: i for i, iso in enumerate(highlight)}
    body = []
    for iso, d in paths.items():
        if iso in order:
            body.append(f'<path class="cty hl" data-k="{order[iso]}" d="{d}"/>')
        else:
            body.append(f'<path class="cty" d="{d}"/>')
    for lb in labels or []:
        x, y = pt(lb["lon"], lb["lat"])
        body.append(f'<g class="mk"><circle cx="{x:.1f}" cy="{y:.1f}" r="9"/><text x="{x + 18:.1f}" y="{y + 10:.1f}">{lb["text"]}</text></g>')
    return "".join(body), len(highlight)
