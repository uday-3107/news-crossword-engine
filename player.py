"""Play a puzzle as three fixed personas. Usage: python player.py puzzles/2026-12-17.json"""
import json, re, sys
from pathlib import Path
from fetch_news import fetch_day
from llm import ask_json

# persona: (topic read in full, misses in a row before giving up)
PERSONAS = {
    "sports_fan": ("sports", 3),
    "entertainment_fan": ("entertainment", 4),
    "current_affairs_fan": ("current_affairs", 6),
}


def reading(articles, topic):
    full = [f"{a['title']}\n{a['body']}" for a in articles if a["topic"] == topic]
    heads = [f"- {a['title']}" for a in articles if a["topic"] != topic]
    return "ARTICLES YOU READ:\n" + "\n\n".join(full) + "\n\nHEADLINES YOU SAW:\n" + "\n".join(heads)


def cells(word):
    down = word["direction"] == "down"
    return [(word["row"] - 1 + i * down, word["col"] - 1 + i * (not down))
            for i in range(len(word["answer"]))]


def pattern(word, known):
    return "".join(known.get(p, "_") for p in cells(word))


def matches(guess, pat):
    return len(guess) == len(pat) and all(p in ("_", g) for g, p in zip(guess, pat))


def think(memory, open_words, known):
    """Ask for a guess per open word. Answers are never put in the prompt."""
    clues = "\n".join(f"{w['id']}: {w['clue']} ({len(w['answer'])} letters, {pattern(w, known)})"
                      for w in open_words)
    prompt = f"""You are a casual reader solving a news crossword.
Answer from what you read below. If the news there does not give you the answer and
you cannot work it out from the clue and letters, return an empty guess. Do not pretend
to know stories you only saw as a headline.

{memory}

CLUES (_ is an unknown letter):
{clues}

Return a JSON list, one object per clue:
{{"word": "<id>", "guess": "<ONE WORD or empty>", "confidence": <0 to 1>}}"""
    out = {}
    for item in ask_json(prompt, temperature=0.2):
        try:
            guess = re.sub(r"[^A-Z]", "", str(item["guess"]).upper())
            out[item["word"]] = (guess, float(item["confidence"]))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def play(persona, words, articles):
    topic, limit = PERSONAS[persona]
    memory = reading(articles, topic)
    todo, known, attempts, streak, solved = list(words), {}, [], 0, 0
    ideas, asked = {}, {}
    while todo and streak < limit:
        fitting = [w for w in todo if matches(ideas.get(w["id"], ("", 0))[0], pattern(w, known))]
        # rethink when nothing fits and new crossing letters have appeared
        if not fitting and any(asked.get(w["id"]) != pattern(w, known) for w in todo):
            ideas.update(think(memory, todo, known))
            asked.update({w["id"]: pattern(w, known) for w in todo})
            continue
        word = max(fitting or todo, key=lambda w: ideas.get(w["id"], ("", 0))[1])
        guess = ideas.get(word["id"], ("", 0))[0] if fitting else ""
        attempts.append({"word": word["id"], "guess": guess})
        todo.remove(word)
        if guess == word["answer"]:
            solved, streak = solved + 1, 0
            known.update(zip(cells(word), word["answer"]))
        else:
            streak += 1
    return {"persona": persona, "attempts": attempts,
            "gave_up": streak >= limit, "words_solved": solved}


def play_all(puzzle):
    articles = fetch_day(puzzle["news_date"])
    puzzle["plays"] = [play(p, puzzle["words"], articles) for p in PERSONAS]
    return puzzle


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python player.py puzzle.json")
    path = Path(sys.argv[1])
    puzzle = play_all(json.loads(path.read_text(encoding="utf-8")))
    path.write_text(json.dumps(puzzle, indent=2, ensure_ascii=False), encoding="utf-8")
    for p in puzzle["plays"]:
        print(f"{p['persona']:20} solved {p['words_solved']}/8" + (" (gave up)" if p["gave_up"] else ""))