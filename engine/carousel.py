"""Money Behind carousel engine: 7 Instagram slides (1080x1350, 4:5) from a JSON file.

    python3 engine/carousel.py carousels/2026-12-03_revenue-vs-profit.json /tmp/car

Structure (from the brief): 1 hook, 2 problem, 3 example, 4 explanation, 5 common mistake, 6 lesson, 7 CTA.
Slide keys: kicker, title (allows <em>), body, rows [[label, value], ...], char (character id), note, source.
Writes slide_01.jpg ... slide_07.jpg.
"""
import asyncio, html, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cast import character_svg, load_bible

W, H = 1080, 1350
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
GOLD, GOLD_L, GOLD_D, INK, MUTED = "#C9A54C", "#E8CF8A", "#8A7236", "#F5F3EE", "#A39D90"


def rich(s):
    return html.escape(str(s)).replace("&lt;em&gt;", "<em>").replace("&lt;/em&gt;", "</em>")


def slide_html(sl, i, n, bible):
    fonts = os.path.join(REPO, "fonts")
    kind = sl.get("kind", "text")
    body = f'<div class="body">{rich(sl["body"])}</div>' if sl.get("body") else ""
    rows = ""
    if sl.get("rows"):
        rows = '<div class="rows">' + "".join(
            f'<div class="row{" hl" if len(r) > 2 and r[2] else ""}"><span>{rich(r[0])}</span><b>{rich(r[1])}</b></div>' for r in sl["rows"]) + "</div>"
    note = f'<div class="note">{rich(sl["note"])}</div>' if sl.get("note") else ""
    src = f'<div class="src">Source: {rich(sl["source"])}</div>' if sl.get("source") else ""
    char = ""
    if sl.get("char"):
        char = (f'<div class="badge"><div class="bsvg">{character_svg(sl["char"], sl.get("expr", "neutral"), uid=f"c{i}", bible=bible)}</div></div>'
                f'<div class="bname">{html.escape(bible[sl["char"]]["short"])}</div>')
    title_cls = "title big" if kind in ("hook", "cta") else "title"
    swipe = '<div class="swipe">Swipe &rarr;</div>' if i == 1 else ""
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>
@font-face{{font-family:Lora;src:url(file://{fonts}/Lora.ttf)}}
@font-face{{font-family:Lora;font-style:italic;src:url(file://{fonts}/Lora-Italic.ttf)}}
@font-face{{font-family:Archivo;src:url(file://{fonts}/Archivo.ttf)}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{W}px;height:{H}px;background:#000;color:{INK};font-family:Archivo;overflow:hidden;position:relative}}
.glow{{position:absolute;inset:0;background:radial-gradient(ellipse 80% 55% at 70% 0%,rgba(201,165,76,.16),transparent 70%)}}
.frame{{position:absolute;left:84px;right:84px;top:110px;bottom:150px;display:flex;flex-direction:column;justify-content:center}}
.kicker{{font-weight:700;font-stretch:85%;font-size:34px;letter-spacing:2px;color:{GOLD};display:flex;align-items:center;gap:18px;margin-bottom:34px}}
.kicker:before{{content:'';width:54px;height:3px;background:{GOLD}}}
.title{{font-family:Lora;font-weight:600;font-size:84px;line-height:1.06;letter-spacing:-1px}}
.title.big{{font-size:110px;line-height:1.0}}
.title em{{font-style:italic;color:{GOLD_L}}}
.body{{font-size:46px;line-height:1.32;color:#DAD5CA;margin-top:40px;max-width:880px}}
.body em{{color:{GOLD_L};font-style:normal;font-weight:700}}
.rows{{margin-top:44px;border-top:2px solid #2E2B24}}
.row{{display:flex;justify-content:space-between;align-items:baseline;padding:24px 4px;border-bottom:2px solid #2E2B24;font-size:40px}}
.row span{{color:#CFC9BD}} .row b{{font-family:Lora;font-weight:600;font-size:52px;color:{INK}}}
.row.hl b{{color:{GOLD_L}}} .row.hl{{background:rgba(201,165,76,.08)}}
.note{{margin-top:34px;font-size:34px;color:{MUTED};line-height:1.3}}
.src{{margin-top:22px;font-size:26px;color:#7E786C}}
.badge{{position:absolute;right:84px;top:96px;width:180px;height:180px;border-radius:50%;overflow:hidden;border:4px solid {GOLD};background:#14120F}}
.bsvg{{position:absolute;left:-92px;top:-126px;width:364px;height:607px}} .bsvg svg{{width:100%;height:100%}}
.bname{{position:absolute;right:84px;top:288px;width:180px;text-align:center;font-weight:700;font-stretch:85%;font-size:28px;letter-spacing:2px;color:{GOLD_L}}}
.foot{{position:absolute;left:84px;right:84px;bottom:56px;display:flex;justify-content:space-between;font-size:26px;color:{MUTED};letter-spacing:2px;font-weight:600;font-stretch:85%}}
.foot b{{color:{GOLD};font-weight:700}}
.swipe{{position:absolute;right:84px;bottom:110px;font-size:32px;font-weight:700;color:{GOLD_L}}}
.rule{{position:absolute;left:0;right:0;bottom:0;height:8px;background:linear-gradient(90deg,{GOLD_D},{GOLD},{GOLD_D})}}
</style></head><body><div class="glow"></div>{char}
<div class="frame">{f'<div class="kicker">{rich(sl["kicker"])}</div>' if sl.get("kicker") else ''}<div class="{title_cls}">{rich(sl.get("title", ""))}</div>{body}{rows}{note}{src}</div>
{swipe}<div class="foot"><span><b>MONEY BEHIND</b> &nbsp;·&nbsp; Fictional stories. Real money lessons.</span><span>{i}/{n}</span></div><div class="rule"></div>
</body></html>"""


async def render(slides, outdir, bible):
    from playwright.async_api import async_playwright
    paths = []
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
        pg = await b.new_page(viewport={"width": W, "height": H})
        for i, sl in enumerate(slides, 1):
            f = os.path.join(outdir, f"slide_{i:02d}.html")
            open(f, "w").write(slide_html(sl, i, len(slides), bible))
            await pg.goto("file://" + f)
            await pg.evaluate("document.fonts.ready")
            over = await pg.evaluate("""() => { const f = document.querySelector('.frame'); const r = f.getBoundingClientRect();
                return [...f.children].some(c => c.getBoundingClientRect().bottom > r.bottom + 2 || c.scrollWidth > c.clientWidth + 2); }""")
            out = os.path.join(outdir, f"slide_{i:02d}.jpg")
            await pg.screenshot(path=out, type="jpeg", quality=92)
            os.remove(f)
            paths.append((out, over))
        await b.close()
    return paths


def run(src, outdir):
    os.makedirs(outdir, exist_ok=True)
    car = json.load(open(src))
    slides = car["slides"]
    if len(slides) != 7:
        print(f"warning: {len(slides)} slides (the brief asks for 7)")
    res = asyncio.run(render(slides, outdir, load_bible()))
    overflow = [os.path.basename(p) for p, o in res if o]
    report = dict(passed=not overflow and len(slides) == 7, slides=[os.path.basename(p) for p, _ in res], overflow=overflow)
    json.dump(report, open(os.path.join(outdir, "qc.json"), "w"), indent=1)
    from PIL import Image
    ims = [Image.open(p).resize((270, 338)) for p, _ in res]
    sheet = Image.new("RGB", (270 * len(ims), 338), "black")
    for k, im in enumerate(ims):
        sheet.paste(im, (270 * k, 0))
    sheet.save(os.path.join(outdir, "contact.jpg"), quality=88)
    print(json.dumps(report))
    return report


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
