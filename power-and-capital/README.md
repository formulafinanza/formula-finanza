# POWER & CAPITAL

Second brand of this repository: real economic, financial, corporate and geopolitical news, explained with sources. Separate from MONEY BEHIND in everything except the shared voice model, the music synthesiser and the frame capture, which it imports without modifying.

| File | What it is |
| --- | --- |
| `brand.json` | Name, taglines, editions, colours, fonts, risk policy, schedule, Money Behind channel ids that must never be used |
| `editorial.md` | Categories, analysis method (Fatti / Analisi / Scenari), formats, verification, priority score, risk, QC rubric, corrections |
| `schedule.md` | Daily programme (Daily Brief 07:45, breaking checks, Daily Recap 20:30, weekly report) and the task prompts — not active yet |
| `sources/registry.json` | The only domains a research record may cite, by tier |
| `research/` | One verified research record per slot, shared by the Italian and English scripts |
| `scripts/` | One script per edition (`_it.json`, `_en.json`): scenes, layers, graphics, captions, hashtags, editorial score |
| `engine/render_pc.py` | Renderer: `python3 power-and-capital/engine/render_pc.py SCRIPT OUTDIR [--preview]` |
| `engine/guard.py` | Last check before Buffer: right brand, edition and channel, QC passed, score ≥ 85, risk class present → publish (no approval needed since 2 December 2026) |
| `engine/speak_it.py` | Italian numbers, clock times and abbreviations for the voice |
| `engine/voice_pc.py` | Smoother voice: full-precision Kokoro model, each scene spoken in one pass, clean resampling, gentle levelling. Speed is set once in `brand.json` → `voice_speed` |
| `engine/geo.py`, `assets/` | Natural Earth maps (public domain) |
| `qc/` | QC reports of produced videos |
| `log.csv`, `insights.md`, `corrections.md` | Separate log, analytics and corrections for this brand |

Fonts in `fonts/pc/` (Source Serif 4, IBM Plex Sans Condensed) are under the SIL Open Font License; the licence files are next to them. Voices: Italian `if_sara`, `im_nicola`; English `bm_daniel`, `bf_isabella` (none used by Money Behind).
