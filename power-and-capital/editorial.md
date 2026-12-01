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

- **Low**: official data releases, evergreen explainers, previously verified stories → automatic after QC.
- **Medium**: confirmed acquisitions, CEO changes, important announcements → automatic only with the official release plus one Tier 2 confirmation (from week 2; in week 1 they go to draft).
- **High**: conflicts, allegations, investigations, lawsuits, market-sensitive breaking news, uncertain geopolitics → Buffer draft (`saveToDraft: true`) and a message to Matteo. Never published without his explicit yes.

When in doubt, the higher class applies.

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

Headline · three hooks with the selected one · script with layers · voiceover · storyboard (the episode JSON) · on-screen text · subtitles · sound · caption · hashtags · CTA · sources · publication status. Caption ends with "Fonti: …" (principal sources, with links where practical) and "Non è consulenza finanziaria." for market topics. Hashtags: 3–5, Italian, specific (#economia #BCE #inflazione…), no generic spam.

## Corrections

If a published story turns out materially wrong: recheck sources, identify the error, correct (pinned comment or correction video), tell Matteo the same day (removing a post is done by him in the app), record it in `corrections.md`. Never leave misleading content silently online.
