# Rules

## Use
- Python standard library.
- Keys from `.env` only.
- Code, not the model, to enforce grid and format rules.

## Avoid
- Agent frameworks and third-party packages in the core engine.
- Committing or printing `.env`.
- Editing puzzle JSON or strategy by hand.

## Error handling
- Retry 429, 500 and 503 with backoff, then fall back to the next model.
- Stop with a clear message when a key, news or a legal grid is missing.
- Reuse saved rounds after an interruption.

## Boundaries for AI
- The player never receives answers or sources.
- Answers must appear in the source article.
- AI coding tools must not read `.env`.
- Code is frozen for the final run.
