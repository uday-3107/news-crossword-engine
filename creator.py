"""Build one crossword. Usage: python creator.py 2026-12-17"""
import hashlib, json, random, re, sys
from pathlib import Path
from fetch_news import fetch_day
from llm import ask_json

SIZE, WORDS = 9, 8
CACHE_DIR = Path("data/llm_cache")


def cached_ask_json(prompt):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path = CACHE_DIR / (hashlib.sha256(prompt.encode()).hexdigest()[:16] + ".json")
    if path.exists():
        print(f"Using cached model response {path.name}")
        return json.loads(path.read_text(encoding="utf-8"))
    out = ask_json(prompt)
    path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    print(f"Cached model response {path.name}")
    return out


def fact_check(words, picked):
    """Drop clues that the source article does not support."""
    if not words:
        return words
    urls = {w["source"]["url"] for w in words}
    texts = "\n\n".join(f"SOURCE {a['url']}\n{a['title']}\n{a['summary']}\n{a['body'][:1500]}"
                        for a in picked if a["url"] in urls)
    items = "\n".join(f"{i}. answer={w['answer']} | clue={w['clue']} | source={w['source']['url']}"
                      for i, w in enumerate(words))
    verdict = cached_ask_json(f"""You are a strict fact checker. For each item, approve it only if every
claim in the clue is stated in its source text AND the answer is correct for that clue.
Return a JSON list of the approved item numbers only, for example [0, 3].

{texts}

ITEMS:
{items}""")
    approved = {int(i) for i in verdict if str(i).isdigit()}
    kept = [w for i, w in enumerate(words) if i in approved]
    print(f"Fact check: kept {len(kept)} of {len(words)} clues")
    return kept


def candidates(articles, strategy, topics=None, seen=None, avoid=()):
    topics = list(topics or strategy["topic_mix"])
    seen = set() if seen is None else seen
    picked, ranges, start = [], [], 0
    for topic in topics:
        matches = [a for a in articles if a["topic"] == topic][:10]
        if matches:
            ranges.append(f"{topic} = articles {start}-{start + len(matches) - 1}")
        picked += matches
        start += len(matches)
    listing = "\n\n".join(
        f"[{i}] ({a['topic']}) {a['title']}\n{a['summary']}\n{a['body'][:700]}"
        for i, a in enumerate(picked))
    avoid_text = f"\nDo not reuse these answers: {', '.join(sorted(avoid))}." if avoid else ""
    prompt = f"""You write news crosswords. From the articles below, propose {15 * len(topics)} candidate entries: exactly 15 per requested topic ({', '.join(topics)}).
Use only articles from the matching topic: {'; '.join(ranges)}.
Each answer is ONE word of 3-9 English letters that appears in that article.
The answer must be concrete: a person, place, team, organisation, title of a work, or physical object
central to the story. Never abstract words (like history, mystery, genre, agreement, decade).
Every clue must name or clearly describe the story's specific subject, so that someone who knows the
news can tell which story it is. Never write a dictionary definition or synonym clue.
Never put the answer person's first name, surname or nickname in the clue. Use the story's main fact,
not a minor detail. Prefer answers a general reader has heard of. Keep clues under 16 words.
Clue rules: {strategy['clue_guidance']}
A clue must not contain its answer and must have only one sensible answer.{avoid_text}
Return a JSON list of objects: {{"article": <number>, "answer": "...", "clue": "..."}}

{listing}"""
    raw = cached_ask_json(prompt)
    rejected = {"malformed": 0, "format": 0, "duplicate": 0,
                "not_in_source": 0, "clue_has_answer": 0}
    returned_by_topic = {t: 0 for t in topics}
    out = []
    for c in raw:
        try:
            a, ans, clue = picked[int(c["article"])], c["answer"].strip().upper(), c["clue"].strip()
        except (KeyError, IndexError, ValueError, TypeError, AttributeError):
            rejected["malformed"] += 1
            continue
        returned_by_topic[a["topic"]] = returned_by_topic.get(a["topic"], 0) + 1
        text = f"{a['title']} {a['summary']} {a['body']}"
        if not re.fullmatch(r"[A-Z]{3,9}", ans):
            rejected["format"] += 1
            continue
        if ans in seen:
            rejected["duplicate"] += 1
            continue
        if not re.search(rf"\b{ans}\b", text, re.I):
            rejected["not_in_source"] += 1
            continue
        if ans.lower() in re.sub(r"[^a-z]", "", clue.lower()):
            rejected["clue_has_answer"] += 1
            continue
        seen.add(ans)
        out.append({"answer": ans, "clue": clue, "topic": a["topic"],
                    "in_headline": bool(re.search(rf"\b{ans}\b", a['title'], re.I)),
                    "source": {"title": a["title"], "url": a["url"],
                               "published_date": a["published_date"]}})
    out = fact_check(out, picked)
    survivors = {t: sum(w["topic"] == t for w in out) for t in topics}
    print(f"Model returned {len(raw)} candidates (requested {', '.join(topics)})")
    print("Rejected: " + ", ".join(f"{k}={v}" for k, v in rejected.items()))
    for t in topics:
        print(f"  {t}: {returned_by_topic[t]} returned, {survivors[t]} survived")
    return out


def fits(cells, word, r, c, down):
    """Return number of crossings if the word can legally go here, else 0."""
    dr, dc = (1, 0) if down else (0, 1)
    end_r, end_c = r + dr * (len(word) - 1), c + dc * (len(word) - 1)
    if r < 0 or c < 0 or end_r >= SIZE or end_c >= SIZE:
        return 0
    if (r - dr, c - dc) in cells or (end_r + dr, end_c + dc) in cells:
        return 0
    crosses = 0
    for i, letter in enumerate(word):
        y, x = r + dr * i, c + dc * i
        if (y, x) in cells:
            ch, dirs = cells[(y, x)]
            if ch != letter or down in dirs:
                return 0
            crosses += 1
        elif (y + dc, x + dr) in cells or (y - dc, x - dr) in cells:
            return 0
    return crosses


def place(cells, word, r, c, down):
    for i, letter in enumerate(word):
        pos = (r + i if down else r, c if down else c + i)
        dirs = cells.get(pos, (letter, frozenset()))[1]
        cells[pos] = (letter, dirs | {down})


def attempt(pool, rng, quota=None):
    cells, used, left = {}, [], dict(quota) if quota else None
    order = sorted(pool, key=lambda w: rng.random() - 0.04 * len(w["answer"]))
    if not order:
        return None
    first = order[0]
    if left is not None and left.get(first["topic"], 0) < 1:
        return None
    r, c = rng.randrange(SIZE), rng.randrange(SIZE - len(first["answer"]) + 1)
    place(cells, first["answer"], r, c, False)
    used.append((first, r, c, False))
    if left is not None:
        left[first["topic"]] -= 1
    progress = True
    while len(used) < WORDS and progress:
        progress = False
        for w in order:
            if any(u[0] is w for u in used):
                continue
            if left is not None and left.get(w["topic"], 0) < 1:
                continue
            spots = []
            for (y, x), (ch, _) in cells.items():
                for i, letter in enumerate(w["answer"]):
                    if letter == ch:
                        for down in (False, True):
                            pos = (y - i if down else y, x if down else x - i)
                            n = fits(cells, w["answer"], *pos, down)
                            if n:
                                spots.append((n, rng.random(), *pos, down))
            if spots:
                _, _, r, c, down = max(spots)
                place(cells, w["answer"], r, c, down)
                used.append((w, r, c, down))
                if left is not None:
                    left[w["topic"]] -= 1
                progress = True
                if len(used) == WORDS:
                    break
    return (cells, used) if len(used) == WORDS else None


def build_grid(pool, strategy, tries=4000, seed=0):
    rng, best = random.Random(seed), None
    target = strategy["topic_mix"]
    strict_possible = (sum(target.values()) == WORDS and
                       all(sum(w["topic"] == t for w in pool) >= n for t, n in target.items()))
    strict_tries = tries * 3 // 4 if strict_possible else 0
    for n in range(tries):
        quota = target if n < strict_tries else None
        result = attempt(pool, rng, quota)
        if not result:
            continue
        cells, used = result
        counts = {}
        for word, *_ in used:
            counts[word["topic"]] = counts.get(word["topic"], 0) + 1
        mix_error = sum(abs(counts.get(t, 0) - target.get(t, 0))
                        for t in target.keys() | counts.keys())
        headline = sum(u[0]["in_headline"] for u in used)
        crossings = sum(len(d) == 2 for _, d in cells.values())
        score = (-mix_error, -abs(headline - strategy["headline_answers"]), crossings)
        if best is None or score > best[0]:
            best = (score, cells, used)
    return best


def to_puzzle(cells, used, day, puzzle_id):
    grid = ["".join(cells.get((r, c), ("#",))[0] for c in range(SIZE)) for r in range(SIZE)]
    numbers = {pos: n for n, pos in enumerate(sorted({(r, c) for _, r, c, _ in used}), 1)}
    words = []
    for w, r, c, down in sorted(used, key=lambda u: (numbers[(u[1], u[2])], u[3])):
        words.append({"id": f"{numbers[(r, c)]}{'D' if down else 'A'}",
                      "direction": "down" if down else "across", "row": r + 1, "col": c + 1,
                      "answer": w["answer"], "clue": w["clue"], "topic": w["topic"],
                      "source": w["source"]})
    return {"puzzle_id": puzzle_id, "news_date": day, "grid": grid, "words": words, "plays": []}


def topics_needed(pool, strategy, minimum=4):
    counts = {t: sum(w["topic"] == t for w in pool) for t in strategy["topic_mix"]}
    return [t for t, target in strategy["topic_mix"].items()
            if counts[t] < max(minimum, target)]


def create(day, strategy, puzzle_id):
    articles = fetch_day(day)
    pool, seen = [], set()
    for _ in range(3):
        topics = topics_needed(pool, strategy) or list(strategy["topic_mix"])
        new = candidates(articles, strategy, topics, seen,
                         avoid={w["answer"] for w in pool})
        pool += new
        counts = {t: sum(w["topic"] == t for w in pool) for t in strategy["topic_mix"]}
        print(f"Pool: {len(pool)} candidates (" +
              ", ".join(f"{t}={n}" for t, n in counts.items()) + ")")
        if len(pool) >= WORDS:
            best = build_grid(pool, strategy)
            if best:
                return to_puzzle(best[1], best[2], day, puzzle_id)
            print("No valid grid yet; asking the model for more candidates")
        else:
            print("Too few candidates; asking the model for more")
    sys.exit("Could not build a grid; try another date")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python creator.py YYYY-MM-DD")
    day = sys.argv[1]
    puzzle = create(day, json.loads(Path("strategy.json").read_text()), f"dev-{day}")
    Path("puzzles").mkdir(exist_ok=True)
    path = Path("puzzles") / f"{day}.json"
    path.write_text(json.dumps(puzzle, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\n".join(puzzle["grid"]))
    for w in puzzle["words"]:
        print(f"{w['id']:3} {w['answer']:10} {w['clue']}")
    print("Saved", path)