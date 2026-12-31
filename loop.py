"""One command for everything.
  python loop.py                      5 self-improvement rounds
  python loop.py compare D1 D2 ...    first vs final strategy on unseen days
  python loop.py final D1 D2 D3       the 3 puzzles to submit
"""
import json, re, sys
from pathlib import Path
from creator import create
from llm import ask_json
from player import PERSONAS, play_all

DAYS = ["2026-12-17", "2026-12-18", "2026-12-21", "2026-12-22", "2026-12-23"]
RUNS, FINAL = Path("runs"), Path("final_strategy.json")


def save(path, obj):
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def solved(puzzle):
    return {p["persona"]: p["words_solved"] for p in puzzle["plays"]}


def miss_distance(scores):
    """0 means every persona solved 5 or 6."""
    return sum(max(5 - n, 0, n - 6) for n in scores.values())


def report(puzzle):
    """What happened to each word, taken from the play records."""
    rows = []
    for w in puzzle["words"]:
        plays = {p["persona"]: next((a["guess"] or "(no idea)" for a in p["attempts"]
                                     if a["word"] == w["id"]), "(not reached)")
                 for p in puzzle["plays"]}
        in_title = bool(re.search(rf"\b{w['answer']}\b", w["source"]["title"], re.I))
        rows.append({"answer": w["answer"], "clue": w["clue"], "topic": w["topic"],
                     "answer_in_headline": in_title, "headline": w["source"]["title"],
                     "guesses": plays})
    return rows


def improve(strategy, puzzle):
    """Change the best strategy so far, using the latest play records."""
    new = json.loads(json.dumps(strategy))
    scores = solved(puzzle)
    low = [p for p, n in scores.items() if n < 5]
    high = [p for p, n in scores.items() if n > 6]
    # numeric levers are plain rules, so every change can be explained
    if low and not high:
        new["headline_answers"] = min(8, new["headline_answers"] + 1)
    elif high and not low:
        new["headline_answers"] = max(0, new["headline_answers"] - 1)
    weak, strong = min(scores, key=scores.get), max(scores, key=scores.get)
    w, s, mix = PERSONAS[weak][0], PERSONAS[strong][0], new["topic_mix"]
    if scores[strong] - scores[weak] >= 2 and mix[w] < 4 and mix[s] > 2:
        mix[w] += 1
        mix[s] -= 1
    # clue writing rules are rewritten by the model from the evidence
    prompt = f"""You improve a news crossword creator using how three players played.
Target: each solves 5 or 6 of 8. Players read full articles only in their own topic
and just headlines for the rest.

Solved: {json.dumps(scores)}
Current clue rules: {strategy['clue_guidance']}
Words: {json.dumps(report(puzzle), ensure_ascii=False)}

Lessons already learned: {json.dumps(strategy.get('lessons', []))}

Find why clues failed or were too easy. Give ONE new short lesson that works on any day's
news, without specific names or stories. Do not ask for synonym or vaguer clues.
Return JSON: {{"lesson": "<max 25 words>"}}"""
    out = ask_json(prompt, temperature=0.4)
    lesson = str(out["lesson"])[:200]
    new["lessons"] = (strategy.get("lessons", []) + [lesson])[-4:]
    base = strategy.get("base_guidance", strategy["clue_guidance"])
    new["base_guidance"] = base
    new["clue_guidance"] = base + " " + " ".join(new["lessons"])
    return new, lesson


def build_and_play(day, strategy, puzzle_id):
    return play_all(create(day, strategy, puzzle_id))


def run_rounds():
    strategy, history, log = load("strategy.json"), [], []
    for n, day in enumerate(DAYS, 1):
        path = RUNS / f"round_{n}.json"
        if path.exists():  # resume after a rate limit or crash
            done = load(path)
        else:
            puzzle = build_and_play(day, strategy, f"round-{n}")
            tried = history + [(miss_distance(solved(puzzle)), -n, strategy)]
            best = min(tried, key=lambda h: h[:2])
            new, lesson = improve(best[2], puzzle)
            done = {"puzzle": puzzle, "strategy": strategy, "next": new, "lesson": lesson,
                    "built_on_round": -best[1]}
            save(path, done)
        scores = solved(done["puzzle"])
        changes = {k: {"from": done["strategy"].get(k), "to": v}
                   for k, v in done["next"].items() if done["strategy"].get(k) != v}
        log.append({"round": n, "news_date": day, "solved": scores,
                    "distance_from_target": miss_distance(scores),
                    "lesson": done["lesson"], "next_built_on_round": done["built_on_round"],
                    "changes": changes})
        history.append((miss_distance(scores), -n, done["strategy"]))
        strategy = done["next"]
        save(Path("improvement_log.json"), log)
        print(f"Round {n} {day}: {scores} distance={miss_distance(scores)}")
        save(FINAL, strategy)
        print("Final strategy = the update made after round 5")


def compare(days):
    rows = []
    for day in days:
        row = {"news_date": day}
        for name, file in (("first", "strategy.json"), ("final", FINAL)):
            puzzle = build_and_play(day, load(file), f"{name}-{day}")
            save(RUNS / f"compare_{name}_{day}.json", puzzle)
            row[name] = {"solved": solved(puzzle), "distance": miss_distance(solved(puzzle))}
        rows.append(row)
        print(day, "first:", row["first"]["distance"], "final:", row["final"]["distance"])
    save(Path("comparison.json"), rows)


def final(days):
    for n, day in enumerate(days, 1):
        puzzle = build_and_play(day, load(FINAL), f"final-{n}")
        save(Path("final") / f"final-{n}.json", puzzle)
        print(f"final-{n} {day}: {solved(puzzle)}")


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        run_rounds()
    elif args[0] == "compare" and len(args) > 1:
        compare(args[1:])
    elif args[0] == "final" and len(args) == 4:
        final(args[1:])
    else:
        sys.exit(__doc__)