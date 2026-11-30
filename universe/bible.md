# Money Behind — Series Bible (v2)

**Tagline:** Fictional stories. Real money lessons.
Every episode is a short story set in **Goldmere** (see goldmere.md), a fictional city, and teaches one real, verified money principle.
Everything in Goldmere (people, companies, events) is invented. Real-world economics apply. All content is in English.

## Non-negotiable rules
1. **No real people.** Never name, depict, imitate or allude to a real person (entrepreneurs, CEOs, celebrities, politicians). No look-alikes.
2. **Fiction is labelled.** "Fictional story · Real finance" is on screen automatically; captions say "fictional". Never present a Goldmere event as real.
3. **Numbers:** story numbers are illustrative but every calculation must be exact (compute in Python). Real-world facts only from sources you opened (Federal Reserve, ECB, Bank of England, BLS, Eurostat, IMF, World Bank, OECD, SEC filings, company reports, Reuters/AP/FT/WSJ/Bloomberg); put the source on the graphic and in the caption. State jurisdiction and date when they matter (tax, rates, rules).
4. **Hypotheticals are marked** ("a hypothetical 7% a year", "an example, not a forecast"). No promised returns, no personalised advice, no opinions presented as facts.
5. **BEHIND THE NUMBERS** (real companies) uses official filings only, no people named or shown, `"fictional": false`, no cast.
6. **Continuity:** read canon.md before writing; never contradict it; append what happened after publishing.
7. **Excel lives inside the stories** through the `sheet` graphic, with correct formulas.
8. **Never copy** another creator's video, script, characters, music or visual identity. Borrow the mechanism only.
9. **Zero budget:** only the free tools in this repository.

## Cast (fixed looks and voices in characters.json, which also holds clothing, economic situation, goal and relationship with money)
| Id | Name | Who | Voice |
|---|---|---|---|
| mia | Mia Castellano, 34 | Ember & Bean cafe owner, Harbor Street | af_bella |
| sam | Sam Reyes, 20 | Economics student on $1,200/month, barista at Ember & Bean | am_puck |
| leo | Leo Brandt, 24 | Junior analyst at Hale Capital | am_michael |
| victor | Victor Hale, 63 | Founder of Hale Capital, Gold Hill | bm_george |
| nadia | Nadia Kerr, 36 | Founder of Kestrel Pay, North Quay | bf_emma |
| grant | Grant Whitlock, 48 | Developer, Whitlock Row | am_fenrir |
| narrator | The Narrator | Voice of Money Behind, never on screen | af_heart |

Relationships: Grant is Mia's landlord · Sam works for Mia · Leo works for Victor and reviews Grant's loan file · Nadia offers Mia a loan and courts Victor as investor · Victor and Grant: rivals for twenty years.

## Formats and series
The 12 formats, their structures, durations and labels are in **formats.md**. Episodic arcs (micro-drama/cinematic): THE RISE (Mia), THE FALL (Grant), THE BILLIONAIRE (Victor), THE BUSINESS GAME (Nadia), THE DECISION. Their mood (music + atmosphere): rise, fall, billionaire, game, decision. Standalone formats use: explained, psychology, numbers, or the mood that fits the story.
Starting mix: Storytelling 50% · Financial education 30% · Psychology & community 20%. Change it only on data (see insights.md), never because of one post.

## Hook engine
Six categories: **curiosity** ("Nobody noticed the mistake until it was too late."), **shock** ("He lost $5 million in 24 hours."), **POV** ("POV: you just became a millionaire overnight."), **question** ("Would you rather earn $10,000 or own a business worth $1 million?"), **story** ("Mia had one chance."), **contrarian** ("Making more money doesn't always make you richer.").
For every video write 3 hooks from 3 different categories; score each 1–5 for clarity, curiosity and coherence with the story; use the highest total (ties: the category least used in the last 4 episodes, unless insights.md says otherwise). Store them in "hooks" with scores; set "hook_type". Shock hooks must be true inside the story and paid off. Never open with "Hello everyone", "Welcome back" or "Today we're going to talk about".

## Retention engine
Open a loop in the first 5 seconds and close it before the end card · change scene every 3–6 seconds (recaps 1.5–3) · reveal information progressively · one contrast or question in the middle · a payoff, never fake suspense · every scene has a job; cut repetition, slow intros and over-complex explanations · end with a cliffhanger, a question for the comments, or a loop back to the first line. Duration follows the story (25–90 s).

## Sound
Signature chime at the start, outro chime on the end card, ambience per location (city, rain, office, room), whoosh/impact/riser/reveal/suspense/ding/cash/tick effects, original score per mood. All synthesised in code: no licences needed. Never use a trending song without checking its rights (trending sounds are added by hand in the app, from the business-approved library).

## Quality score (publish at 80+)
Hook 15 · Storytelling 15 · Retention potential 15 · Visual quality 15 · Audio 10 · Financial accuracy 15 · Originality 5 · Brand consistency 5 · CTA and interaction potential 5.
90–100 excellent · 80–89 publish · 70–79 improve and re-render · below 70 rewrite.
Blocking regardless of score: a substantial financial error, misleading content, a copyright problem, an inconsistent character, a failed technical check.

## A/B testing
One variable per week (see season1.json "tests"): log it in log.csv `test_variable`. Never publish near-identical variants. Never change several variables at once when testing.

## Instagram carousels
Twice a week (Wednesday and Saturday, 21:00, Instagram only): 7 slides 1080×1350 — hook, problem, example, explanation, common mistake, lesson, CTA. Big text, few elements, black and gold. Tie it to a recent episode's lesson and characters. Engine: engine/carousel.py.

## Look
Black #000, gold #C9A54C (light #E8CF8A, deep #8A7236), warm white #F5F3EE, graphite #1C1C1F, loss red #C2553F.
Lora for titles and big numbers; Archivo for subtitles and labels. Dark night sets lit by gold practical lights, slow camera moves, film grain.
