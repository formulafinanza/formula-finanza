# POWER & CAPITAL — daily programme

Status: **active from 2 December 2026** (approved by Matteo on 1 December). Italian edition on TikTok @powerandcapital.it (Buffer channel `6b0ef7de8541f09ecb0ba85d`) and Instagram @powerandcapital_it (Buffer channel `6b0f51558541f09ecb117d48`, connected on 2 December in place of Money Behind's Instagram, which Matteo now posts by hand). Voices: Daily Brief and Breaking `if_sara` / `bf_isabella`, Daily Recap `im_nicola` / `bm_daniel`. From 2 December 2026 (Matteo's decision) every video that passes QC and the guard is published automatically at every risk level, without asking for his consent. Money Behind's tasks (daily 13:43, weekly Monday 09:31) are not touched.

| Slot | Task runs (Europe/Rome) | Goes out | What it is |
| --- | --- | --- | --- |
| THE DAILY BRIEF | 06:37 | 07:45 | What happened overnight and in the last 24 h, plus what is scheduled today. 3–4 stories, 45–90 s. |
| Breaking check | 11:23 and 14:23 | only if needed | Looks for an exceptional, verified development that cannot wait for the evening. Usually ends with nothing to publish. |
| THE DAILY RECAP | 19:17 | 20:30 | The 3–5 most important stories of the day, what changed since the morning, who gains and who loses, what to watch tomorrow. 60–90 s. |
| Weekly report | Monday 10:17 | — | Buffer metrics, separate for Italia and Global, into `insights.md`. |

Times are written as `CRON_TZ=Europe/Rome`, so the daylight-saving change in March and October moves nothing. Buffer `dueAt` is built from `get_account` (`currentTime` with its UTC offset) for the publishing day, never assumed.

## Rules shared by every slot

- Repository `formulafinanza/formula-finanza`, folder `power-and-capital/` only. Never edit, move or delete anything of Money Behind (`engine/`, `universe/`, `episodes/`, `carousels/`, root `log.csv`, `plan.json`, `trends*`, Money Behind media) and never use its Buffer channels (`brand.json → money_behind_channel_ids`).
- Read `editorial.md`, `brand.json`, `sources/registry.json` and today's rows of `log.csv` first.
- Recognised sources only; open the primary source; record every source in `research/<date>_<slot>.json` with name, URL, publication date, event date, retrieval time, verified claims, status and how it was accessed. If a page cannot be opened, say so in the record. Never bypass a paywall.
- One verified research pass; two scripts written natively (`_it.json`, `_en.json`), never translated line by line, never two languages in one video.
- Render with `python3 power-and-capital/engine/render_pc.py SCRIPT OUTDIR`. Fix and re-render at most twice if QC fails. Editorial score ≥ 85 and no blocker.
- Run `python3 power-and-capital/engine/guard.py SCRIPT QC CHANNEL_ID` for each destination. If it prints PUBLISH: Buffer `create_post` on that channel (`schedulingType: automatic`, `mode: customScheduled`, `isAiGenerated: true`), with no approval from Matteo. If it fails: publish nothing there and tell Matteo why.
- Global (English) edition: produce it and keep script, research and QC in the repo; no publication while there is no free Buffer channel.
- Same story twice in a day only with a substantial new development, stated on screen.
- Any failure stops only this task. Never retry by touching Money Behind.

## Task prompts (to be created after approval)

### THE DAILY BRIEF — 06:37
Produce today's POWER & CAPITAL "THE DAILY BRIEF" following power-and-capital/schedule.md and editorial.md in formulafinanza/formula-finanza. Cover developments of the last 24 hours (overnight markets, official releases, deals, central banks, energy and geopolitics affecting Western economies) and the economic events scheduled for today with their times. Select 3–4 stories by priority score, separate Fatti/Analisi/Scenari, end with what to watch today. Write Italian and English scripts natively from one research record, render both, run QC and guard, schedule the Italian video at 07:45 Europe/Rome on the Italia Buffer channel, keep the English one in the repo, log both, commit and push power-and-capital/ only.

### Breaking check — 11:23 and 14:23
Check for an exceptional development since the last POWER & CAPITAL post, following power-and-capital/schedule.md. Publish a BREAKING NOW only if all are true: it is genuinely important for Western economies or markets; it is confirmed by an official primary source plus a recognised outlet; there is a concrete reason not to wait for the 20:30 recap; it passes every check. Conflicts, allegations, investigations, market-sensitive or uncertain geopolitical news are high risk: they need two independent Tier 2 confirmations, then publish automatically like everything else. If nothing qualifies, stop without committing anything. At most one breaking per day unless there is a further major development.

### THE DAILY RECAP — 19:17
Produce today's POWER & CAPITAL "THE DAILY RECAP" following power-and-capital/schedule.md and editorial.md. Use what actually happened today, read this morning's Brief research and log first and say what changed since the morning (never repeat it without new information). 3–5 stories: deals and takeover bids, central bank decisions, company results, markets, geopolitics; who benefited and who may bear the consequences; the economic, financial and strategic effects; what to watch tomorrow. Write Italian and English scripts natively, render, QC, guard, schedule the Italian video at 20:30 Europe/Rome, keep the English one, log, commit and push power-and-capital/ only.

### Weekly report — Monday 10:17
Read Buffer metrics for the POWER & CAPITAL Italia channel only (never Money Behind's), compare by show, category, format, hook, duration and time slot, using real data only, and write the week into power-and-capital/insights.md with three concrete changes for next week. English edition: report that it has no channel yet.

## Capacity check

- Buffer free plan: 10 scheduled posts per channel, a slot frees when a post goes out. Two posts a day plus a rare breaking stay well inside it.
- Runs per day: 2 productions + 2 light checks for P&C, 1 for Money Behind. Each production renders two editions (about 3–5 minutes each). The first week is watched to confirm the Claude plan's usage limits are enough.
- Repository size: each published Italian video adds about 5–9 MB to the history. Videos are removed after 21 days like Money Behind's, but git keeps history; if the repository grows too much, P&C media move to a separate branch that can be cleaned without touching `main`.
