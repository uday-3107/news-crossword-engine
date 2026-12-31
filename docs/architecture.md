# Architecture

## Flow
```
fetch_news → creator → puzzle → player → improve → next round
```
1. `fetch_news.py` downloads one day from the Guardian and caches it in `data/`.
2. `creator.py` asks for candidates, filters, fact-checks and builds the grid.
3. `player.py` plays the puzzle as three personas.
4. `loop.py` scores the play, updates the strategy and writes the log.

## Structure
```
crossword/
├── fetch_news.py  llm.py  creator.py  player.py  loop.py
├── check_puzzle.py
├── strategy.json  final_strategy.json  improvement_log.json
├── data/    news and model cache
├── runs/    round records
├── final/   submission puzzles
└── docs/    project documents
```

## Tech stack
Python 3.8+ (standard library), Guardian Content API, Gemini API, JSON files for storage. No database and no agent framework.
