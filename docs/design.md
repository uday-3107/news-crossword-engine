# Design

**Status:** the Streamlit viewer is planned and not built. The engine runs from the command line.

## Engine decisions
- The model proposes words and clues; code builds the grid.
- The creator learns from play records.
- News is cached per day.

## Viewer theme
| Element | Value |
|---|---|
| Background | `#FAFAF7` |
| Text | `#1F2328` |
| Accent | `#2F5D8C` |
| Solved | `#2E7D4F` |
| Missed | `#B23A3A` |

## Typography
- Font: Streamlit's default sans serif; monospace for grid letters.
- Title large and bold, section headings medium, clues at body size.

## Screens
1. Pick a puzzle.
2. Grid with across and down clues.
3. Persona results and improvement log.
