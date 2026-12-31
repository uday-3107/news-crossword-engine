# Project requirements

## Goal
Build a creator agent that makes news crosswords and improves only from how a player agent solves them.

## Users
- **Solvers:** sports, entertainment and current affairs readers (simulated by the player agent).
- **Reviewers:** the dubdub team running and checking the project.

## Features
| Feature | Requirement |
|---|---|
| Puzzle | 9×9 grid, exactly 8 connected words, all from one day's news |
| Player | 3 personas; give up after 3, 4 and 6 misses in a row |
| Loop | 5 rounds on different days with one command |
| Output | 3 final puzzle JSON files and an improvement log |

## Success measure
Each persona solves 5 or 6 of 8 words.

## Out of scope
Accounts, hosting and a web interface.
