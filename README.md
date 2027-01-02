# News Crossword Engine

A creator agent builds 9×9, 8-word crosswords from one day's news. A fixed player agent solves them as three personas. The creator updates itself from how they played.

## Quick start

Requirements: Python 3.8+, no third-party packages, a [Guardian API key](https://open-platform.theguardian.com/access/) and a Gemini API key.

Create a `.env` file:

```
GUARDIAN_API_KEY=your_key
GEMINI_API_KEY=your_key
GEMINI_MODELS=gemini-3.5-flash-lite,gemini-3.1-flash-lite,gemini-3.6-flash,gemini-3.8-flash
```

Run the 5 improvement rounds:

```bash
python loop.py
```

Saved rounds in `runs/` are reused, so an interrupted run resumes. To start from scratch, move `runs/` aside first.

| Command | Purpose |
| --- | --- |
| `python loop.py` | 5 self-improvement rounds |
| `python loop.py compare D1 D2 ...` | First vs final strategy on chosen days |
| `python loop.py final D1 D2 D3` | Build and play the 3 submission puzzles |
| `python check_puzzle.py final/*.json` | Validate the puzzle format |

## How it works

```
Guardian API → Creator → 9×9 puzzle → Player (3 personas)
                  ↑                          │
                  └──── strategy update ←────┘
```

**Creator** (`creator.py`)

1. Gemini proposes answers and clues from the day's articles.
2. Code rejects answers that are not in the source article or that appear in their own clue.
3. A second Gemini pass drops clues the article does not support.
4. Plain code places 8 connected words on the grid.

**Player** (`player.py`)

- Reads full articles for its own topic and headlines for the rest.
- Never receives the answers. It sees clues, word lengths and letters from solved crossings.
- Stops after 3, 4 or 6 consecutive misses, depending on the persona.

**Improvement loop** (`loop.py`)

- Rules in code adjust the headline-answer target and the topic mix.
- Gemini adds a short clue-writing lesson from the play records.
- Each update builds on the best-scoring strategy so far.
- The final strategy is the update made after round 5.

## Results

Score = how many words the three personas are away from the 5–6 target, summed. **Lower is better; 0 is ideal.**

| Unseen day | First strategy | Final strategy |
| --- | --- | --- |
| 10 Dec 2026 | 4 | 1 |
| 11 Dec 2026 | 1 | 1 |
| 14 Dec 2026 | 3 | 0 |
| **Total** | **8** | **2** |

Read this as promising, not conclusive:

- The sample is three days.
- The player is not deterministic. Replaying identical puzzles gave totals of 6 and 4 (`comparison_noise_test.json`).
- The rule for choosing the final strategy was changed after the noise test, then these days were compared again.
- Rate limits sometimes switched the Gemini model during a run.

## Final run

Words solved out of 8. All three files pass `check_puzzle.py`.

| Puzzle | News date | Sports | Entertainment | Current affairs |
| --- | --- | --- | --- | --- |
| final-1 | 30 Dec 2026 | 7 | 6 | 4 |
| final-2 | 31 Dec 2026 | 6 | 7 | 6 |
| final-3 | 1 Jan 2027 | 5 | 7 | 6 |

5 of 9 persona plays solved 5-6 words. The other 4 were off by one.

## Project structure

```
crossword/
├── README.md
├── .env.example                # key names (copy to .env)
├── .gitignore
├── fetch_news.py               # downloads and caches one day of news
├── llm.py                      # Gemini client: retries and model fallback
├── creator.py                  # creator agent
├── player.py                   # player agent (3 personas)
├── loop.py                     # improvement loop, compare and final runs
├── check_puzzle.py             # format checker
├── strategy.json               # starting strategy
├── final_strategy.json         # learned strategy
├── improvement_log.json        # scores and changes per round
├── comparison.json             # held-out comparison
├── comparison_noise_test.json  # same strategy played twice
├── data/                       # cached news and model replies (not committed)
├── runs/                       # round records
├── final/                      # submission puzzles
├── docs/
│   ├── ONE_PAGER.md
│   ├── prd.md
│   ├── architecture.md
│   ├── rules.md
│   ├── phases.md
│   ├── design.md
│   └── memory.md
├── failed_v1/                  # earlier attempts, kept as evidence
├── failed_v2/
└── failed_v3/
```

## Limitations

- The fact check is done by a language model and can miss errors.
- The player can draw on the model's own knowledge, unlike a reader limited to the day's news.
- The player gets one attempt per word.
- Quality rules were added by hand between full runs, never between rounds.
