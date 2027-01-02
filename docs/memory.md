# Project memory

Last updated: 2 Jan 2027, 11:17 IST

## Assignment

- dubdub, AI Engineer Intern (Content Engine). Due 3 Jan 2027, 11:59 pm IST.
- Send to <supan@godubdub.com>, subject `Crossword Assignment - Your Full Name`.
- Deliverables: repo, 3 puzzle JSON files with plays, improvement log, one page.

## Build history

1. **Setup:** chose Python, Guardian API and Gemini free tier.
2. **News fetcher:** `fetch_news.py`. 17 Dec gave 16 sports, 15 entertainment, 27 current affairs articles.
3. **Creator:** `creator.py`, `llm.py`, `strategy.json`.
4. **Fix (Gemini 503):** added backoff and model fallback in `llm.py`, using another AI model (DeepSeek in OpenCode).
5. **Fix (no grid):** all candidates were sports. Added per-topic retries, a flexible topic mix and caching (same tool).
6. **Player:** `player.py`. First run on 17 Dec solved 5, 2, 3; format check passed.
7. **Loop:** `loop.py` with `compare` and `final` commands. Fixed "in headline" to mean the article title only.

## Experiments

Score = words away from the 5–6 target. Lower is better.

| Run | Change | Rounds 1–5 | Unseen days (first vs final) | Saved in |
| --- | --- | --- | --- | --- |
| 1 | Model rewrites all clue rules | 1, 11, 7, 0, 4 | 28–29 Dec: 4 vs 19 | `failed_v1/` |
| 2 | Concrete-answer rules; build on best; short lessons | 2, 2, 3, 5, 4 | 26–27 Dec: 2 vs 2 | `failed_v2/` |
| 3 | No names in clues, no minor details | 1, 3, 8, 7, 1 | 15–16 Dec: 4 vs 0 | `failed_v3/` |
| 4 | Added clue fact check | 0, 1, 3, 1, 3 | 10, 11, 14 Dec: 6 vs 4 | `comparison_noise_test.json` |
| 5 | Final strategy = update after round 5 | same rounds as run 4 | 10, 11, 14 Dec: **8 vs 2** | `comparison.json` |

## What we learned

- Run 1 failed because vague answers such as AMBIGUITY could not be tied to a story.
- In run 4 the "best" round was round 1, so first and final strategies were identical. The 6 vs 4 gap was player noise.
- Gemini rate limits (429) and overload (503) were handled by retries and fallback.

## Current state

- Code is frozen.
- Pushed to GitHub: `uday-3107/news-crossword-engine` (31 Dec).
- Final run done on 2 Jan; all three puzzles pass the checker.

| Puzzle | News date | Sports | Entertainment | Current affairs |
| --- | --- | --- | --- | --- |
| final-1 | 30 Dec 2026 | 7 | 6 | 4 |
| final-2 | 31 Dec 2026 | 6 | 7 | 6 |
| final-3 | 1 Jan 2027 | 5 | 7 | 6 |

5 of 9 persona plays solved 5-6 words. The other 4 were off by one.

## Still to do

1. Check clues against their sources; note any errors in the one-pager.
2. Commit and push `final/`, `docs/` and `README.md`.
3. Send the email (today).

## Rules for any AI helping

- Never read or print `.env`.
- Don't tune the creator or edit puzzle JSON by hand.
- Report weak results as they are.
