# POWER & CAPITAL — editorial rules

Real-world economic, financial, corporate and geopolitical analysis for the Western world.
Tagline: *Understanding the forces shaping the world.* / *Capire le forze che muovono il mondo.*

This is a news and analysis brand, not fiction. Nothing from Money Behind (characters, Goldmere, sets, voices, music, end cards) may appear here, and nothing from here goes to Money Behind's channels.

## Editions

| Edition | Status | Destination | Time |
| --- | --- | --- | --- |
| Italia (Italian) | Active | TikTok, via the third Buffer channel (to be connected) | 20:30 Europe/Rome |
| Global (English) | Not produced for now | none | — |

The Italian edition is written natively from the research, never translated: Italian terms (tassi di riferimento, OPA, utile netto, Consob), what changes for Italy and the euro area, amounts in euro with the date of any exchange rate. One language per video, always.

## Categories (target mix over a month)

1. Global economy — 20%
2. Mergers, acquisitions and takeovers — 20%
3. Geopolitics and energy — 15%
4. CEO and corporate governance — 15%
5. Corporate collapses — 10%
6. Big Tech and artificial intelligence — 10%
7. Banking, markets and investors — 10%

Priority regions: United States, European Union (with Italy first for the Italian edition), United Kingdom, Middle East (energy, trade, security). Elsewhere only when it matters for Western economies.

## Method: analysis first

Every story answers: what happened, when, who is involved, background, why it matters, which economic interests, who benefits, who may lose, possible consequences, what to watch next.

Every script line is tagged with one layer, and the layer is shown on screen:

- **Fatti** — directly supported by a source in the research record.
- **Analisi** — reasoning on the verified facts. No invented motives or hidden strategies.
- **Scenari** — possible outcomes, always worded as uncertain ("se…", "potrebbe…", two or more paths).

Deals: buyer, seller, value, financing, rationale, regulatory conditions, shareholders, synergies, execution risks.
CEO changes: what is officially confirmed, the company's position, documented context, governance, what is unknown.
Geopolitics: the verified development, actors, economic dimension, impact on energy/trade/financial stability, what is uncertain.

## Hook e struttura (mandatory for every video, from 1 December 2026)

Matteo's rule: first capture attention, then tell the news. Every video opens with a hook; never with the news read flat.

**Phase 1 — Hook (0–3 s).** The first sentence ends within about 3 seconds and gives a concrete reason to keep watching. No greeting, no page presentation, no generic intro ("Buongiorno", "Oggi parliamo di…", "Ecco le ultime notizie", "Ecco la giornata", "Ultim'ora", "Good morning", "Here are…"). Use at least one technique and declare it in `hook_technique`:
- `frase ad effetto` — a strong, true statement that creates curiosity;
- `domanda provocatoria` — a question the viewer wants answered;
- `numero sorprendente` — a verified figure that makes people stop;
- `rivelazione inaspettata` — a detail most people do not know;
- `contrasto` — two facts that seem incompatible;
- `conseguenza diretta` — why this touches the viewer's money, job or life.

Build it for this story: analyse the news, find its most surprising or important detail, pick the technique that fits, write an original sentence. Never invent, exaggerate a number or promise what the video does not deliver: curiosity, not clickbait. Never reuse the previous video's technique (the QC checks it).

**Phase 2 — Context (3–8 s):** what happened, who, where. **Phase 3 — Development (8–25 s):** the key facts, simple and fast. **Phase 4 — Value (25–35 s):** why it matters, consequences, what the viewer should know. **Phase 5 — Closing:** a memorable line, a pertinent question or an invitation to comment (`closing`: `frase`, `domanda` or `commento`), then the next appointment. Length follows the news: never stretch a video.

**Writing.** Short, punchy sentences; natural journalistic voice; high pace without sounding artificial; no academic constructions; every sentence has a job (capture, inform, keep attention); change rhythm and add a relevant detail every few seconds.

**On screen.** The opening scene is a `hook` graphic: the hook sentence appears word by word, in sync with the voice, with a punch-in camera; mark the key words with `*asterisks*` (numbers are highlighted automatically) — in the hook and in the subtitles they turn gold. Visual change at every scene (3–8 s). Real people's photos, logos and third-party footage are not used; images are maps, charts, documents and kinetic type.

**Check before publishing** (`hook_review`, all must be true, otherwise rewrite and re-render): `cattura` (does the first sentence really grab attention?), `motivo_3s` (is there a concrete reason to keep watching within 3 s?), `specifico` (is the opening specific to this story?), `curiosita` (does the video keep curiosity high?), `nulla_di_superfluo` (no superfluous parts), `fonti_verificate` (verified facts, reliable sources), `finale` (does the ending leave something to the viewer?). The renderer's QC also blocks: no hook scene, first sentence ending after ~3.6 s, banned openers, missing or repeated technique, missing closing.

## Formats

| Format | Use | Length |
| --- | --- | --- |
| BREAKING NOW | Major confirmed developments of the same day only | 20–35 s |
| THE DEAL | Acquisitions, mergers, OPA | 35–60 s |
| CEO DOWNFALL | Leadership changes and corporate crises | 35–60 s |
| THE BIG PICTURE | Economic and geopolitical analysis | 60–90 s |
| BILLION-DOLLAR STORY | Corporate and financial stories with the numbers | 35–60 s |
| WHAT HAPPENED? | Clear explanation of a complex development | 35–60 s |
| WHO WINS? | Winners, losers, consequences | 35–60 s |
| THE REAL REASON | The documented rationale behind a move | 35–60 s |
| 60 SECONDS OF ECONOMY | One concept, taught through today's news | 45–60 s |
| MARKET ALERT | Important market moves, with data and time | 20–35 s |

Pick the format that best explains the event. Never BREAKING for ordinary stories. No headline the facts do not support.

## Sources and verification

Only sources in `sources/registry.json`. For each story, `research/<date>_<slug>.json` records, for every source: name, tier, URL, publication date, event date, retrieval time, verified claims, status (`verificata`, `fonte unica`, `non confermata`, `versioni in conflitto`) and how it was accessed.

1. Find the primary source and open it. If it cannot be opened, say so in the record; never claim to have read it.
2. At least one independent Tier 2 confirmation; two for controversial or geopolitical claims. Simple official data releases can rest on the official source.
3. Check every number, name and date against a sentence in a source. Conversions carry their date.
4. Duplicates: skip an event already covered in the last 14 days unless there is a genuine new development (check `log.csv`).
5. Unverified claim → it does not go in the video.

## Priority score (0–100, not a truth score)

Economic impact 25 · strategic relevance 20 · audience relevance 15 · freshness 15 · source quality 15 · storytelling 10.
85–100 top · 70–84 high · 55–69 consider · below 55 reject.

## Risk and publishing

**Publishing (Matteo's decision, 2 December 2026): every video that passes QC (85+, no blocker) and `guard.py` is published automatically, at every risk level. Matteo's consent is no longer requested and nothing waits in Buffer drafts.** The risk class is still recorded on every story and still decides how strict the verification is:

- **Low**: official data releases, evergreen explainers, previously verified stories → official source.
- **Medium**: confirmed acquisitions, CEO changes, important announcements → official release plus one Tier 2 confirmation.
- **High**: conflicts, allegations, investigations, lawsuits, market-sensitive breaking news, uncertain geopolitics → official source plus two independent Tier 2 confirmations (sources rule 2); allegations and investigations attributed to whoever makes them, never stated as fact.

When in doubt, the higher class applies. If a story cannot meet its class's verification, it is dropped, not published.

## Quality control (publish at 85+)

| Criterion | Points |
| --- | --- |
| Factual accuracy (event real, current, numbers/names/dates checked) | 25 |
| Sources (recognised, cited on screen and in the caption) | 15 |
| Clarity of the explanation and facts/analysis/scenarios kept apart | 15 |
| Hook (true to the story, no clickbait) | 10 |
| Pacing and retention | 10 |
| Visual quality and brand identity | 10 |
| Natural Italian, accurate subtitles | 5 |
| Audio | 5 |
| Correct destination, caption, hashtags, CTA | 5 |

Blockers regardless of score: any unverified or wrong fact; missing source reference; opinion presented as fact; image or likeness of a real person; logos or footage of other outlets; Money Behind content; wrong language or wrong channel; failed technical check.

## Visual and sound identity

Graphite `#16181C`, white `#F4F4F2`, gold only as a thin thread `#B8963E`, red `#C0392B` only for urgent developments. Headlines in Source Serif 4, data and captions in IBM Plex Sans Condensed. A faint world map moves behind every scene. Maps, timelines, data charts, source cards, the Fatti/Analisi/Scenari marker. No faces or likenesses of real people, no company or outlet logos, no AI imagery presented as real. Own synthesized score (`pc_news`) and sting; no Money Behind sounds.

## Package per video

Hook technique and three hooks with the selected one · script with layers · voiceover · storyboard (the episode JSON) · on-screen text · subtitles · sound · caption · hashtags · CTA · sources · publication status. Caption ends with "Fonti: …" (principal sources, with links where practical) and "Non è consulenza finanziaria." for market topics. Hashtags: 3–5, Italian, specific (#economia #BCE #inflazione…), no generic spam.

## Corrections

If a published story turns out materially wrong: recheck sources, identify the error, correct (pinned comment or correction video), tell Matteo the same day (removing a post is done by him in the app), record it in `corrections.md`. Never leave misleading content silently online.
