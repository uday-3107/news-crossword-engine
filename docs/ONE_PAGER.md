# News Crossword Engine: one page

## Key choices

| Choice | Why |
| --- | --- |
| Gemini writes answers and clues; plain code builds the grid | Code can guarantee the 9×9, 8-word, connected rules |
| Code filters plus a second model pass | Answers must appear in the source; unsupported clues are dropped |
| Player never receives answers | Feedback stays honest |
| Loop changes headline-answer target, topic mix and clue lessons | Each change is logged and explainable |
| Python standard library only | One command, nothing to install |

## What I rejected

- **Letting the model rewrite all clue rules each round.** On unseen days the final creator did far worse (distance 15 vs 3, and 4 vs 1).
- **Picking the best-scoring round as final.** One puzzle per strategy is too noisy; it once selected the unchanged starting strategy.

## What the creator learned

| Setting | Start | Final |
| --- | --- | --- |
| Words per topic (sports, entertainment, current affairs) | 3, 2, 3 | 3, 3, 2 |
| Target answers found in headlines | 4 | 5 |
| Clue lessons added | 0 | 1 |

The lesson: when an answer is not in a headline, point the clue at details in the headline rather than obscure article facts. It fits the player, which sees only headlines outside its topic.

The change is small. Each update builds on round 1, the best round, so lessons from rounds 1 to 4 were not carried forward. I have not tested which of the three changes made the difference.

## Did it improve?

Score = words away from the 5–6 target, summed over personas (lower is better). On three held-out days the first strategy scored 8 and the final one 2.

This is promising, not proof:

- Three days is a small sample.
- Identical puzzles replayed scored 6 and then 4, so the player is noisy.
- I changed the final-strategy rule after seeing that test, then reused the same three days.
- Quality rules and the fact check were added by hand between full runs, not between rounds.

## Final run

| Puzzle | News date | Sports | Entertainment | Current affairs |
| --- | --- | --- | --- | --- |
| final-1 | 30 Dec 2026 | 7 | 6 | 4 |
| final-2 | 31 Dec 2026 | 6 | 7 | 6 |
| final-3 | 1 Jan 2027 | 5 | 7 | 6 |

5 of 9 persona plays solved 5-6 words. The other 4 were off by one.

## What I would change next

The misses go both ways (7, 7, 7 and 4), so making every clue easier or harder would not fix them. I would set difficulty per topic, and score each strategy over several days and repeated plays to reduce player noise.

## Where the player is unlike a real person

- It can use the model's background knowledge.
- It reads every article in its topic and forgets nothing within a puzzle.
- It gets one try per word and does not revisit misses.
- It attempts words in order of its own confidence.
- It is told at once whether a word is right.
