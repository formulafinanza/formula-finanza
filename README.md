# Money Behind (repo: formula-finanza)

English-language financial storytelling for TikTok and Instagram (@moneybehindhq).
**Fictional stories. Real money lessons.** One episode a day at 18:30 Europe/Rome, published through Buffer.

- `universe/` — the series bible, character sheets (`characters.json`), continuity log (`canon.md`), season plan (`season1.json`)
- `engine/` — the free video engine (voice, original music, animation, subtitles, quality checks). See `engine/README.md`
- `episodes/` — one JSON script per episode
- `media/` — published videos and covers (served to Buffer via raw.githubusercontent.com; files older than 21 days are removed)
- `qc/` — automatic quality reports
- `log.csv` — what was published, with Buffer post IDs (used by the weekly analytics)
- `insights.md` — weekly recommendations written by the analytics task
- `make_lesson.py` — the earlier slide renderer (kept, no longer used daily)

Automation: a daily scheduled task (13:43 Rome) writes, renders, checks and schedules the episode; a weekly task (Mondays 9:31) reads Buffer analytics and updates `insights.md`.
