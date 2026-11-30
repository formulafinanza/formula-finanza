# Money Behind video engine

Free and open-source only: Kokoro-82M voice (Apache 2.0, model downloaded from GitHub Releases on first run),
NumPy (original music and sound effects), Chrome headless via Playwright (frames), FFmpeg (encoding, mixing, loudness), Lora and Archivo fonts (OFL, in `fonts/`).

```
pip install kokoro-onnx soundfile num2words playwright --break-system-packages
python3 engine/render.py episodes/2026-12-01_the-rise-01.json /tmp/out
```
Output in `/tmp/out`: `episode.mp4` (1080x1920, 30 fps, AAC), `cover.jpg`, `contact.jpg` (one frame per scene), `qc.json`.
About 5 minutes for a 50-second episode on 2 CPUs. Voice clips are cached in `/tmp/mb_tts_cache`, so a re-render after a visual fix is faster.

## Episode file (`episodes/YYYY-MM-DD_series-nn.json`)
Top level: `date`, `series` (e.g. "THE FALL"), `format` (one of the 12 in universe/formats.md), `label` (on-screen tag for standalone formats, e.g. "POV · GOLDMERE"; omit for series episodes), `episode` (int, 0 for standalone formats), `title`, `mood` (rise | fall | decision | billionaire | game | explained | psychology | numbers),
`hook_type` (number | question | contrast | story), `hooks` (the three hooks you wrote), `fictional` (false only for BEHIND THE NUMBERS),
`pillar` (A | B | C), `characters`, `lesson`, `cover_at` (seconds; the frame used as cover, default 1.4 — when the scene-1 title is fully on screen), `scenes`.

Scene keys:
- `set`: cafe | street | skyline | site | tower | office | boardroom | apartment | bank | penthouse | loft | void (districts in universe/goldmere.md)
- `camera`: push | pull | left | right | rise | still | punch (sudden zoom, for reveals and fast cuts) | slow (slow-motion feel for decisive moments) · `transition`: whip (default) | cut | fade
- `layout`: "split" + `"sides": ["LEO", "SAM"]` = split screen with two characters (RICH VS POOR) · `hold`: extra seconds of silence after the lines (dramatic pause)
- `cast`: up to 2 of `{"id": "mia", "expr": "worried", "pos": "left|right|center", "flip": true}`; ids from `universe/characters.json`
  expressions: neutral, smile, happy, worried, shocked, confident, sad, stern, thinking
- `lines`: `{"who": "narrator" | character id, "text": "on-screen words", "say": "optional spoken form", "expr": "speaker expression from this line"}`
  Numbers and $ amounts are converted to words automatically ($4.50 -> four dollars and fifty cents). Use `say` only for unusual names or symbols.
- `title` (hook card): `{"kicker": "...", "big": "$40,000", "sub": "and one shot."}` — scene 1 should have one; it is the cover.
- `graphic` (one per scene, the cast shrinks to the corner automatically):
  - `stat`: `{"type":"stat","value":100,"from":0,"prefix":"$","suffix":"","decimals":0,"label":"...","tone":"gold|red","source":"..."}`
  - `bars`: `{"type":"bars","title":"...","items":[{"label":"Needed","value":100,"display":"100/day","tone":"gold|red|grey"}]}`
  - `line`: `{"type":"line","title":"...","points":[...],"labels":[...],"tone":"red","end_label":"-75%"}`
  - `sheet` (Excel inside the story): `{"type":"sheet","title":"Mia's spreadsheet","cols":["A","B"],"rows":[["Price","$4.50"]],"formula":"=B1-B2","hl":[2,1],"result":"..."}`
  - `equation` / `list`: `{"type":"equation","title":"...","steps":["$9,450 ÷ $3.15 = <em>3,000</em>"]}` (`items` for list)
  - `stamp`: `{"type":"stamp","text":"DEFAULT","tone":"red"}`
  - `compare`: `{"type":"compare","title":"...","left":{"label":"Leo","value":"$244,000","sub":"..."},"right":{"label":"Sam","value":"$0","tone":"red"}}`
  - any graphic: `"source": "Federal Reserve, 2023"` prints a source line; `"at": 0.35` delays the reveal.
- `sfx`: extra sounds: whoosh | impact | riser | reveal | suspense | ding | cash | tick (`{"name":"cash","at":1.2}`). Automatic: signature chime at 0 s, whoosh on whip cuts, impact on the scene-1 title and stamps, reveal on compare, outro on the end card, ambience per location.
- `min_sec`: hold a scene longer. `type: "end"` + `next: {"kicker","title"}` = end card (last scene).

Write the number of scenes the format needs (formats.md), 25–90 seconds in total. Keep each line under ~14 words; subtitles split them automatically.

## Automatic checks (`qc.json`)
1080x1920 · 30 fps · 25–90 s · audio present · loudness −16 to −12 LUFS · true peak below −1 dBTP · every line voiced ·
only characters from the bible · title, cards and subtitles inside the safe zones (clear of TikTok/Reels buttons) with no overflowing text.
`passed: false` = do not publish; fix and re-render.

## Carousels (Instagram)
`python3 engine/carousel.py carousels/YYYY-MM-DD_slug.json /tmp/car` → slide_01..07.jpg (1080x1350), contact.jpg, qc.json (fails if text overflows or there are not 7 slides).
Slide keys: kind (hook | text | example | cta), kicker, title (<em> allowed), body, rows [[label, value, highlight]], char + expr (round character badge), note, source.
Reference: carousels/2026-12-03_revenue-vs-profit.json. Publish as an Instagram post with the 7 images as assets (type "post").
